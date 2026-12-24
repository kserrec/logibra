(* Query-only positions in a fixed relation. Scan one ordinary token at
   a time so quoted question marks and suffixes keep the core meaning. *)
open Ast
module G = Ground_terms
type value = Fixed of Atomic.atom | Variable of string
type slot = { value : value; span : Source.span; role : int }
type t = {
  source : string;
  head : string;
  relation : G.relation;
  head_span : Source.span;
  positive : bool;
  slots : slot list;
  variables : string list;
}

let parse_in ?anonymous ?(max_arity=2) ~has_relation ~has_name source =
  let open Notation in
  let where = "query" in
  let exception Invalid of Safe.failure in
  let fail kind message range =
    raise (Invalid (Safe.locate source range
      { Safe.kind; message; where=Some where; pos=None; end_pos=None;
        source_line=None; span=None }))
  in
  match Safe.source_too_large ~where source with
  | Some f -> Error f
  | None ->
    try
      let cps = decode source and i = ref 0 in
      let n = Array.length cps in
      let space () = while !i < n && is_whitespace cps.(!i) do incr i done in
      let range (t:token) = Source.range ~start_offset:t.pos ~end_offset:t.end_pos in
      let take () =
        let token = first_token ~start:!i cps in
        i := token.end_pos;
        token
      in
      let need kind message =
        let t = take () in
        if t.kind <> kind then fail Syntactic message (range t)
      in
      let variable () =
        let start_offset = !i in
        incr i;
        while !i < n && (is_ascii_letter cps.(!i) || is_ascii_digit cps.(!i)
                         || cps.(!i) = 0x5f) do incr i done;
        let r = Source.range ~start_offset ~end_offset:!i in
        match anonymous with
        | Some fresh when !i = start_offset+2 && cps.(start_offset+1) = 0x5f ->
            Variable (fresh ()), r
        | _ ->
            if !i = start_offset+1 || not (is_ascii_letter cps.(start_offset+1)) then
              fail Syntactic "Expected a variable beginning with a letter" r;
            Variable (Program.cps_to_string (Array.sub cps start_offset (!i-start_offset))),r
      in
      let participant () =
        need Tok_wild "Expected ± before a participant";
        space ();
        if !i < n && cps.(!i) = 0x3f then variable ()
        else
          let token = take () in
          match token.kind with
          | Tok_name {text;singular} when Infer.is_fixed_ref (Atom {name=text;singular}) ->
              Fixed (text,singular), range token
          | _ -> fail Syntactic "Expected a fixed name or variable" (range token)
      in
      let first = participant () in
      let sign = take () in
      let positive = match sign.kind with
        | Tok_plus -> true | Tok_minus -> false
        | _ -> fail Syntactic "Expected a predicate sign" (range sign)
      in
      need Tok_lparen "Expected a relation";
      let token = take () in
      let head = match token.kind with
        | Tok_name {text;singular=false} -> text
        | _ -> fail Syntactic "Expected a relation head" (range token)
      in
      let second = participant () in
      let rec more arity rev =
        if arity>=min 9 max_arity then List.rev rev
        else (
          space ();
          if !i<n && cps.(!i)<>0x29 then more (arity+1) (participant ()::rev)
          else List.rev rev)
      in
      let participants=more 2 [second;first] in
      let arity=List.length participants in
      need Tok_rparen "Expected the end of the relation";
      need Tok_eof "Unexpected input after the query";
      let base,roles =
        match G.head_roles head arity with
        | value -> value
        | exception Infer.Engine_error message -> fail Outside_fragment message (range token)
      in
      let relation = base,arity in
      if not (has_relation relation) then
        fail Name_resolution
          (if max_arity=2 then "Unknown binary relation" else "Unknown relation or wrong arity")
          (range token);
      let slots = List.map2 (fun (value,r) role ->
          (match value with
          | Fixed key when not (has_name key) ->
              fail Name_resolution "Unknown fixed participant" r
          | _ -> ());
          {value;role;span=Source.span_of_range source r}) participants roles in
      let variables = List.fold_left (fun names s ->
          match s.value with
          | Variable v when not (List.mem v names) -> v::names
          | _ -> names) [] slots |> List.rev in
      if variables = [] then
        fail Syntactic "Expected a free participant" (Source.range ~start_offset:0 ~end_offset:n);
      Ok {source;head;relation;head_span=Source.span_of_range source (range token);
          positive;slots;variables}
    with
    | Invalid f -> Error f
    | Parse_error {message;pos;end_pos} ->
        Error (Safe.locate source (Source.range ~start_offset:pos ~end_offset:end_pos)
          {Safe.kind=Lexical; message;where=Some where;pos=None;end_pos=None;
           source_line=None;span=None})
    | exn -> Error (Safe.unexpected ~where exn)

let parse ?anonymous k source =
  parse_in ?anonymous
    ~has_relation:(fun r -> G.Relations.mem r (G.relations k))
    ~has_name:(fun key -> Atomic.Atoms.mem key (G.vocabulary k).indices) source

let substitute b t resolve =
  Derive.consume_work b (128 + String.length t.source);
  let fill slot =
    let name,singular = match slot.value with
      | Fixed key -> key
      | Variable v -> resolve v in
    Derive.consume_work b (64 + String.length name);
    Infer.st Wild (Atom {name;singular})
  in
  let parts = List.map fill t.slots in
  let head = Atom {name=t.head;singular=false} in
  let predicate = Infer.st (if t.positive then Plus else Minus)
      (Rel {head;objects=List.tl parts}) in
  Notation.print_proposition {subject=List.hd parts;predicate}

let ground b t bindings =
  substitute b t (fun v -> (List.assoc v bindings : Object_catalog.entry).key)

(* A reported ground question must fit both limits when replayed on its
   own. Compute the allowance once for all substitutions of a template. *)
let check_expansion premises =
  let available = List.fold_left (fun n text -> n - String.length text)
      Safe.max_argument_bytes premises in
  fun text ->
    if String.length text > Safe.max_source_bytes then
      Safe.refuse_limit ~where:"query" "Ground substitution exceeds the source byte limit";
    if String.length text > available then
      Safe.refuse_limit ~where:"query" "Ground substitution exceeds the argument byte limit"

(* Preserve first-variable order and charge each partial assignment
   before visiting its descendants. A repeated slot reuses its key. *)
let map_assignments b ~charge pattern names emit =
  let rec enumerate acc rev = function
    | v::vs ->
        List.fold_left (fun acc key ->
            Derive.consume_work b charge;
            enumerate acc ((v,key)::rev) vs) acc names
    | [] ->
        let values=List.rev rev in
        let text=substitute b pattern (fun v -> List.assoc v values) in
        emit values text::acc
  in List.rev (enumerate [] [] pattern.variables)
