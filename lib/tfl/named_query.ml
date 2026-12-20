type t = {
  source : string;
  span : Source.span;
  variable : string;
  variable_span : Source.span;
  predicate : Ast.signed_term;
}

type parsed = { template : t; tokens : Notation.token array }

let where = "query"
let range pos end_pos = Source.range ~start_offset:pos ~end_offset:end_pos

let failure source kind message pos end_pos =
  Safe.locate source (range pos end_pos)
    { Safe.kind; message; pos = Some pos; end_pos = Some end_pos;
      where = Some where; span = None; source_line = None }

(* Only the prefix has new syntax. The core scanner reads the wild
   quantity and all predicate tokens at their original offsets. Even a
   question mark inside a quoted name is left to the ordinary lexer. *)
let read allow_hidden source =
  let open Notation in
  let cps = decode source in
  let n = Array.length cps in
  let rec space i =
    if i < n && is_whitespace cps.(i) then space (i + 1) else i
  in
  let rec end_variable i =
    if i < n && (is_ascii_letter cps.(i) || is_ascii_digit cps.(i) || cps.(i) = 0x5F)
    then end_variable (i + 1) else i
  in
  let exception Invalid of Safe.failure in
  let syntax message a b = raise (Invalid (failure source Safe.Syntactic message a b)) in
  let expected message tok = syntax message tok.pos tok.end_pos in
  try
    let wild = first_token ~start:0 cps in
    if wild.kind <> Tok_wild then expected "Expected ± before the variable" wild;
    let start = space wild.end_pos in
    if start = n || cps.(start) <> 0x3F then
      expected "Expected a named subject variable" (first_token ~start cps);
    let stop = end_variable (start + 1) in
    let hidden = allow_hidden && stop = start+2 && cps.(start+1) = 0x5f in
    if not hidden && (stop = start + 1 || not (is_ascii_letter cps.(start + 1))) then
      syntax "Expected ? followed by a variable starting with a letter" start stop;
    let tail = space stop in
    if tail < n && (is_name_char cps.(tail) || List.mem cps.(tail) [0x2A;0x2032;0x2033]) then
      syntax "Expected a signed predicate after the variable" tail (tail + 1);
    let tokens = scan_tokens ~start:tail ~first_only:false cps in
    (match Safe.too_deep tokens with
     | Some r -> raise (Invalid (Safe.locate source r
          { (Safe.depth_failure r.start_offset r.end_offset) with where = Some where }))
     | None -> ());
    let state = state_of_tokens tokens in
    let predicate =
      try
        let s = parse_signed state in
        at_end state "signed predicate";
        s
      with Parse_error {message; pos; end_pos} -> syntax message pos end_pos
    in
    let span a b = Source.span_of_range source (range a b) in
    let predicate_range = range tail state.last_end in
    (match Safe.guard ~where (fun () ->
        Infer.validate_term predicate.term;
        Signed_terms.validate_predicate predicate) with
     | Error f -> Error (Safe.locate source predicate_range f)
     | Ok () ->
         let template =
           { source; span = span wild.pos state.last_end;
             variable = Program.cps_to_string (Array.sub cps start (stop - start));
             variable_span = span start stop; predicate }
         in
         Ok { template; tokens })
  with
  | Invalid f -> Error f
  | Parse_error {pos; _} when pos < n && cps.(pos) = 0x3F ->
      Error (failure source Safe.Syntactic "Only the subject may be a variable"
               pos (end_variable (pos + 1)))

let parse_with allow_hidden source =
  match Safe.source_too_large ~where source with
  | Some f -> Error f
  | None ->
      match read allow_hidden source with
      | result -> result
      | exception Notation.Parse_error {message; pos; end_pos} ->
          Error (failure source Safe.Lexical message pos end_pos)
      | exception error -> Error (Safe.unexpected ~where error)

(* After signed admission every name token is an atom in the predicate.
   Resolve tokens directly so a diagnostic identifies the first unknown
   spelling, including its quotes and any outside star. *)
let resolve (v : Atomic.vocabulary) {template; tokens} =
  let missing (tok : Notation.token) =
    match tok.kind with
    | Tok_name {text; singular} when not (Atomic.Atoms.mem (text, singular) v.indices) ->
        Some (failure template.source Safe.Name_resolution
                "Predicate name is absent from the compiled program" tok.pos tok.end_pos)
    | _ -> None
  in
  match Array.find_map missing tokens with
  | Some f -> Error f
  | None -> Ok template

let parse = parse_with false
let parse_condition = parse_with true
