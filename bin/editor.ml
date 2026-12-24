(* LSP ranges use zero-based UTF-16 positions. Compiler spans contain
   absolute code-point offsets. Keep both sides of CRLF in that offset
   space but never offer a cursor between them. *)
open Tfl

type index = { cps : int array; starts : int array; physical_lines : int }

let index text =
  let cps = Notation.decode text in
  let ends i cp = cp = 10 || (cp = 13 && (i+1 = Array.length cps || cps.(i+1) <> 10)) in
  (* LSP also starts a line after a lone CR. The compiler counts LF only. *)
  let lines = ref 1 and physical_lines = ref 1 in
  Array.iteri (fun i c ->
      if c = 10 then incr physical_lines;
      if ends i c then incr lines) cps;
  let starts = Array.make !lines 0 and line = ref 0 in
  Array.iteri (fun i c -> if ends i c then (incr line; starts.(!line) <- i+1)) cps;
  {cps;starts;physical_lines= !physical_lines}

let units cp = if cp > 0xffff then 2 else 1
let point line character = `Assoc ["line",`Int line; "character",`Int character]

let position {cps;starts;_} offset =
  let offset = min offset (Array.length cps) in
  let rec find lo hi =
    if hi-lo <= 1 then lo else
    let mid = (lo+hi)/2 in
    if starts.(mid) <= offset then find mid hi else find lo mid in
  let line = find 0 (Array.length starts) in
  let n = ref 0 in
  for i = starts.(line) to offset-1 do
    if cps.(i) <> 13 then n := !n + units cps.(i)
  done;
  point line !n

let range idx a b = `Assoc ["start",position idx a; "end",position idx b]
let span idx (s : Source.span) = range idx s.start_pos.codepoint_offset s.end_pos.codepoint_offset

let diagnostic range code message =
  `Assoc ["source",`String "tfl"; "severity",`Int 1; "range",range;
          "code",`String code; "message",`String message]

let origin = `Assoc ["start",point 0 0; "end",point 0 0]

let diagnostics text = function
  | Ok _ -> []
  | Error errors ->
      let idx = lazy (index text) in
      List.map (fun (d : Source_file.diagnostic) ->
          let location = match d.span,d.line with
            | Some s,_ -> span (Lazy.force idx) s
            | None,Some line ->
                let idx = Lazy.force idx in
                let rec start i n =
                  if n = 1 || i = Array.length idx.cps then i
                  else start (i+1) (if idx.cps.(i) = 10 then n-1 else n) in
                let offset = start 0 line + Option.value d.column ~default:1 - 1 in
                range idx offset offset
            | _ -> origin in
          diagnostic location (Source_file.kind_name d.kind) d.message) errors

let formatting = function
  | Error _ -> Ok `Null
  | Ok loaded ->
      let text = Source_file.source loaded in
      match Tfl_format.format loaded with
      | Error (_,reason) -> Error reason
      | Ok replacement when replacement = text -> Ok (`List [])
      | Ok replacement ->
          let idx = index text in
          Ok (`List [`Assoc ["range",range idx 0 (Array.length idx.cps);
                            "newText",`String replacement]])

(* An offset inside a surrogate pair has no corresponding source cursor. *)
let cursor {cps;starts;_} ~line ~character =
  if line < 0 || line >= Array.length starts || character < 0 then None else
  let rec advance i left =
    if left < 0 then None
    else if left = 0 || i = Array.length cps || cps.(i) = 10 || cps.(i) = 13 then Some i
    else advance (i+1) (left - units cps.(i)) in
  advance starts.(line) character

let contains offset (span : Source.span) =
  span.start_pos.codepoint_offset <= offset && offset < span.end_pos.codepoint_offset

let describe (d : Declarations.declaration) =
  match d.kind with
  | Object -> "Fixed individual"
  | Term -> "General term"
  | Relation n -> Printf.sprintf "Relation with %d participants" n

let hover idx s text =
  `Assoc ["range",span idx s; "contents",`Assoc ["kind",`String "plaintext"; "value",`String text]]

let reading idx offset loaded =
  let declarations = Runtime.declarations (Source_file.runtime loaded) in
  match List.find_opt (fun (d : Declarations.declaration) -> contains offset d.span) declarations with
  | Some d -> hover idx d.span (Tfl_format.declaration d ^ "\n" ^ describe d)
  | None ->
      match List.find_opt (fun (s : Source_file.statement) -> contains offset s.span)
              (Source_file.statements loaded) with
      | None -> `Null
      | Some s -> hover idx s.span (s.proposition.tfl ^ "\n" ^ s.proposition.english)

(* As in Object_catalog, pair the original name tokens with the syntax
   tree in source order. A spelling alone cannot distinguish R from the
   relation head in (R+B) or recover the arity of R₂₁. *)
let relation_base name arity =
  if arity > 9 then name else fst (Infer.head_roles name arity)

let resolve declarations (role,name,singular) =
  let matches key kind =
    List.find_opt (fun (d : Declarations.declaration) -> d.key = key && kind d.kind)
      declarations in
  match role with
  | Ast.Other -> None
  | Individual ->
      matches (name,singular) (function Object | Term -> true | Relation _ -> false)
  | Relation_head arity ->
      let base = relation_base name arity in
      matches (base,singular) ((=) (Declarations.Relation arity))

let atom_at relative (tokens : Notation.token array) p =
  let i = ref 0 and found = ref None in
  Ast.iter_prop_atoms (fun role name singular ->
      while !i < Array.length tokens &&
            (match tokens.(!i).kind with Tok_name _ -> false | _ -> true) do incr i done;
      if !i < Array.length tokens then (
        let t = tokens.(!i) in
        incr i;
        match t.kind with
        | Tok_name key when t.pos <= relative && relative < t.end_pos
                            && key.text = name && key.singular = singular ->
            found := Some (role,name,singular)
        | _ -> ())) p;
  !found

let definition ~uri idx offset loaded =
  let program = Source_file.runtime loaded in
  let ds = Runtime.declarations program in
  let target =
    match List.find_opt (fun (d : Declarations.declaration) -> contains offset d.span) ds with
    | Some d -> if contains offset d.name_span then Some d else None
    | None -> List.find_map (fun ((o : Runtime.occurrence),p) ->
        if not (contains offset o.span) then None else
        let relative = offset - o.span.start_pos.codepoint_offset in
        Option.bind (atom_at relative (Notation.tokenize o.text) p) (resolve ds))
        (Runtime.premises program) in
  match target with
  | None -> `Null
  | Some d -> `Assoc ["uri",`String uri; "range",span idx d.name_span]

let inspect ~line ~character ~action = function
  | Error _ -> `Null
  | Ok loaded ->
      let uri = Source_file.path loaded in
      let idx = index (Source_file.source loaded) in
      match cursor idx ~line ~character with
      | None -> `Null
      | Some offset ->
          match action with
          | `Hover -> reading idx offset loaded
          | `Definition -> definition ~uri idx offset loaded

(* Isolate the line being typed. Compile the other lines as a unit so
   partial names and invalid declarations never become completion items. *)
let context idx offset =
  let cps = idx.cps and n = Array.length idx.cps in
  let rec left i = if i = 0 || cps.(i-1) = 10 then i else left (i-1) in
  let rec right i = if i = n || cps.(i) = 10 then i else right (i+1) in
  let a = left offset and b = right offset in
  let rest () =
    let before = Array.sub cps 0 a and after = Array.sub cps b (n-b) in
    Program.cps_to_string before ^ Program.cps_to_string after in
  (* The physical compiler line includes CR. The completion cursor at
     the end of a CRLF line sits before both line-ending characters. *)
  let raw = Array.sub cps a (b-a) in
  let bytes = String.length (Program.cps_to_string raw) in
  let body = if offset < b && cps.(b-1) = 13 then Array.sub raw 0 (b-a-1) else raw in
  a,body,bytes,rest

(* When the enclosing statement parses, its tree supplies the arity.
   Replacing a whole token must carry any written role permutation over
   to the selected base. With incomplete syntax, do not guess the meaning
   of an existing subscript. *)
let head_site code start stop =
  (* In an empty slot the original tree may be a compound. Parse the
     proposed shape with a one-character head to count its objects. *)
  let code =
    if start <> stop then code
    else Array.concat [Array.sub code 0 start; [|Char.code 'H'|];
                       Array.sub code start (Array.length code - start)] in
  let parse tokens =
    let p = Notation.parse_proposition_tokens tokens in
    atom_at start tokens p in
  match Safe.parse_with parse (Program.cps_to_string code) with
  | Ok (Some (Ast.Relation_head arity,name,_)) ->
      let base = relation_base name arity in
      let suffix = String.sub name (String.length base) (String.length name - String.length base) in
      Some (`Head (Some (arity,suffix)),start,stop)
  | _ when Array.exists Notation.is_subscript_digit (Array.sub code start (stop-start)) -> None
  | _ -> Some (`Head None,start,stop)

let completion_site raw pos =
  let code = Program.strip_comment raw in
  let n = Array.length code in
  let rec spaces i =
    if i < n && Notation.is_whitespace code.(i) then spaces (i+1) else i in
  let rec keyword i =
    if i < n && Notation.is_ascii_letter code.(i) then keyword (i+1) else i in
  let rec scan i previous =
    let start = spaces i in
    let site stop =
      match previous with
      | Some Notation.Tok_lparen -> head_site code (min pos start) stop
      | Some Tok_wild -> Some (`Fixed, min pos start, stop)
      | Some (Tok_plus | Tok_minus) -> Some (`Term, min pos start, stop)
      | _ -> None in
    if start = n then site pos else
    match Notation.first_token ~start code with
    | {kind=Tok_name _;end_pos;_} when start <= pos && pos <= end_pos -> site end_pos
    | token when token.end_pos <= pos -> scan token.end_pos (Some token.kind)
    (* In a gap, only insert before a delimiter. An existing operand
       ahead of the cursor must never acquire a second name. *)
    | {kind=(Tok_plus | Tok_minus | Tok_wild | Tok_rparen | Tok_rbracket);_}
        when pos <= start -> site pos
    | _ -> None
    | exception Notation.Parse_error _ ->
        if code.(start) = 0x22 && pos = n then site pos else None in
  let first = spaces 0 in
  if pos > n || (pos = n && n < Array.length raw) || pos < first then None
  else if first = n then Some (`Keyword,pos,pos)
  else if code.(first) = 0x40 then
    let stop = keyword (first+1) in
    if pos <= stop then Some (`Keyword,first,stop) else None
  else scan first None

let suggestions ~uri ~rest site prefix =
  let choices = Hashtbl.create 32 in
  let add label kind detail =
    if Hashtbl.length choices < 256 && String.starts_with ~prefix label
       && not (Hashtbl.mem choices label) then
      Hashtbl.add choices label (kind,detail) in
  let symbol key kind =
    match site,kind with
    | `Head context,Declarations.Relation n ->
        let arity,suffix = Option.value context ~default:(n,"") in
        if arity = n then (
          let name,singular = key in
          let base = relation_base name n in
          let candidate = if suffix = "" then name else base ^ suffix in
          if relation_base candidate n = base then
            add (Tfl_format.name (candidate,singular)) 3
              (Printf.sprintf "Relation with %d participants" n))
    | (`Term | `Fixed),Object -> add (Tfl_format.name key) 6 "Fixed individual"
    | `Term,Term -> add (Tfl_format.name key) 7 "General term"
    | _ -> () in
  let atom role name singular =
    if Hashtbl.length choices < 256 then
      match role with
      | Ast.Relation_head n -> symbol (name,singular) (Relation n)
      | Individual ->
          let fixed = Infer.is_fixed_ref (Ast.Atom {name;singular}) in
          symbol (name,singular) (if fixed then Object else Term)
      | Other -> () in
  (match site with
   | `Keyword -> List.iter (fun s -> add s 14 "Declaration") ["@object";"@term";"@relation"]
   | `Term | `Fixed | `Head _ ->
       match Source_file.compile ~path:uri (rest ()) with
       | Error _ -> ()
       | Ok loaded ->
           let program = Source_file.runtime loaded in
           List.iter (fun (d : Declarations.declaration) -> symbol d.key d.kind)
             (Runtime.declarations program);
           List.iter (fun (_,p) -> Ast.iter_prop_atoms atom p) (Runtime.premises program));
  Hashtbl.to_seq choices |> List.of_seq |> List.sort compare

let completion ~uri ~line ~character text =
  let idx = index text in
  match cursor idx ~line ~character with
  | None -> `List []
  | Some offset ->
      let base,raw,bytes,rest = context idx offset in
      if bytes > Limits.source_bytes || idx.physical_lines > Limits.program_lines
      then `List [] else
      match completion_site raw (offset-base) with
      | None -> `List []
      | Some (site,start,stop) ->
          let prefix = Program.cps_to_string (Array.sub raw start (offset-base-start)) in
          let location = range idx (base+start) (base+stop) in
          let item (label,(kind,detail)) =
            `Assoc ["label",`String label; "kind",`Int kind; "detail",`String detail;
                    "textEdit",`Assoc ["range",location; "newText",`String label]] in
          `List (List.map item (suggestions ~uri ~rest site prefix))
