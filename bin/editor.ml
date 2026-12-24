(* LSP ranges use zero-based UTF-16 positions. Compiler spans contain
   absolute code-point offsets. Keep both sides of CRLF in that offset
   space but never offer a cursor between them. *)
open Tfl

type index = { cps : int array; starts : int array }

let index text =
  let cps = Notation.decode text in
  let ends i cp = cp = 10 || (cp = 13 && (i+1 = Array.length cps || cps.(i+1) <> 10)) in
  let lines = ref 1 in
  Array.iteri (fun i c -> if ends i c then incr lines) cps;
  let starts = Array.make !lines 0 and line = ref 0 in
  Array.iteri (fun i c -> if ends i c then (incr line; starts.(!line) <- i+1)) cps;
  {cps;starts}

let units cp = if cp > 0xffff then 2 else 1
let point line character = `Assoc ["line",`Int line; "character",`Int character]

let position {cps;starts} offset =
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

let diagnostics ~uri text =
  match Source_file.compile ~path:uri text with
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

let formatting ~uri text =
  match Source_file.compile ~path:uri text with
  | Error _ -> Ok `Null
  | Ok loaded ->
      match Tfl_format.format loaded with
      | Error (_,reason) -> Error reason
      | Ok replacement when replacement = text -> Ok (`List [])
      | Ok replacement ->
          let idx = index text in
          Ok (`List [`Assoc ["range",range idx 0 (Array.length idx.cps);
                            "newText",`String replacement]])

(* An offset inside a surrogate pair has no corresponding source cursor. *)
let cursor {cps;starts} ~line ~character =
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
let resolve declarations role name singular =
  let matches key kind =
    List.find_opt (fun (d : Declarations.declaration) -> d.key = key && kind d.kind)
      declarations in
  match role with
  | Ast.Other -> None
  | Individual ->
      matches (name,singular) (function Object | Term -> true | Relation _ -> false)
  | Relation_head arity ->
      let base = if arity > 9 then name else fst (Infer.head_roles name arity) in
      matches (base,singular) ((=) (Declarations.Relation arity))

let reference offset declarations (o : Runtime.occurrence) p =
  let relative = offset - o.span.start_pos.codepoint_offset in
  let tokens = Notation.tokenize o.text and i = ref 0 and found = ref None in
  Ast.iter_prop_atoms (fun role name singular ->
      while !i < Array.length tokens &&
            (match tokens.(!i).kind with Tok_name _ -> false | _ -> true) do incr i done;
      if !i < Array.length tokens then (
        let t = tokens.(!i) in
        incr i;
        match t.kind with
        | Tok_name key when t.pos <= relative && relative < t.end_pos
                            && key.text = name && key.singular = singular ->
            found := resolve declarations role name singular
        | _ -> ())) p;
  !found

let definition ~uri idx offset loaded =
  let program = Source_file.runtime loaded in
  let ds = Runtime.declarations program in
  let target =
    match List.find_opt (fun (d : Declarations.declaration) -> contains offset d.span) ds with
    | Some d -> if contains offset d.name_span then Some d else None
    | None -> List.find_map (fun ((o : Runtime.occurrence),p) ->
        if contains offset o.span then reference offset ds o p else None)
        (Runtime.premises program) in
  match target with
  | None -> `Null
  | Some d -> `Assoc ["uri",`String uri; "range",span idx d.name_span]

let inspect ~uri ~line ~character ~action text =
  match Source_file.compile ~path:uri text with
  | Error _ -> `Null
  | Ok loaded ->
      let idx = index text in
      match cursor idx ~line ~character with
      | None -> `Null
      | Some offset ->
          match action with
          | `Hover -> reading idx offset loaded
          | `Definition -> definition ~uri idx offset loaded
