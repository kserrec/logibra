open Ast

type kind = Object | Term | Relation of int
type declaration = {
  kind : kind;
  key : Atomic.atom;
  text : string;
  span : Source.span;
  name_span : Source.span;
  arity_span : Source.span option;
  statement_id : int option;
}

type t = {
  ordered : declaration list;
  relations : declaration Atomic.Atoms.t;
}

let extension = "declarations-0.1"
let entries table = table.ordered

let diagnostic raw (line_span : Source.span) kind message (span : Source.span) =
  let start = line_span.start_pos in
  let relative p = Some (p.Source.column - start.column) in
  (start.line,
   { Safe.kind; message; where = Some (Printf.sprintf "line %d" start.line);
     pos = relative span.start_pos; end_pos = relative span.end_pos;
     span = Some span; source_line = Some raw })

(* A permutation uses single subscript digits 1..9. For larger arities
   there is no possible suffix, and no reason to allocate a role list. *)
let base name arity =
  if arity > 9 then name else fst (Infer.head_roles name arity)

let parse_checked_line ~code ~raw ~span ~next_id =
  let cps = Notation.decode code in
  let n = Array.length cps in
  let at start_offset end_offset = Source.within_line span ~start_offset ~end_offset in
  let rec skip space i =
    if i < n && Notation.is_whitespace cps.(i) = space then skip space (i + 1)
    else i
  in
  let exception Invalid of (int * Safe.failure) in
  let reject kind message location =
    raise (Invalid (diagnostic raw span kind message location))
  in
  let syntax message i = reject Safe.Syntactic message (at i (skip false i)) in
  let arity start =
    let stop = skip false start in
    let bad () = syntax "Expected an ASCII decimal arity from 2 to 32768" start in
    if start = n || stop - start > 5 || cps.(start) = 0x30 then bad ();
    let count = ref 0 in
    for i = start to stop - 1 do
      if not (Notation.is_ascii_digit cps.(i)) then bad ();
      count := 10 * !count + cps.(i) - 0x30
    done;
    if !count < 2 || !count > 32768 then bad ();
    if stop <> n then syntax "Unexpected field after relation arity" (skip true stop);
    (!count, at start stop)
  in
  try
    let stop = skip false 0 in
    let keyword = Program.cps_to_string (Array.sub cps 0 stop) in
    if not (List.mem keyword [ "@object"; "@term"; "@relation" ]) then
      syntax "Expected @object, @term or @relation" 0;
    let token = Notation.first_token ~start:stop cps in
    let name_span = at token.pos token.end_pos in
    let name, singular =
      match token.kind with
      | Tok_name key -> (key.text, key.singular)
      | _ -> reject Safe.Syntactic "Expected a name in the declaration" name_span
    in
    let tail = skip true token.end_pos in
    let atom = Atom { name; singular } in
    let fixed = Infer.is_fixed_ref atom in
    let invalid message = reject Safe.Name_resolution message name_span in
    let kind, arity_span, statement_id =
      if keyword = "@relation" then (
        if tail = token.end_pos then syntax "Expected whitespace and an arity" tail;
        let count, location = arity tail in
        if fixed || base name count <> name then
          invalid "Declare a general relation base without a role permutation";
        (Relation count, Some location, None))
      else (
        if tail <> n then syntax "Unexpected field after declaration name" tail;
        if keyword = "@object" then (
          if not fixed then invalid "An object requires a star or a final prime";
          (Object, None, Some next_id))
        else (
          if fixed then invalid "A general term cannot be a fixed name";
          (Term, None, Some next_id)))
    in
    Ok { kind; key = (name, singular); text = code; span; name_span;
         arity_span; statement_id }
  with
  | Invalid error -> Error error
  | Notation.Parse_error { message; pos; end_pos } ->
      Error (diagnostic raw span Safe.Lexical message (at pos end_pos))

let parse ~code ~raw ~span ~next_id =
  let line = span.Source.start_pos.line in
  if String.length code > Safe.max_source_bytes || String.length raw > Safe.max_source_bytes
  then Error (line, Safe.resource_failure "Declaration exceeds the line byte limit")
  else
    match parse_checked_line ~code ~raw ~span ~next_id with
    | result -> result
    | exception Notation.Parse_error {message;pos;end_pos} ->
        let at = Source.within_line span ~start_offset:pos ~end_offset:end_pos in
        Error (diagnostic raw span Safe.Lexical message at)

let location d =
  let p = d.name_span.start_pos in
  Printf.sprintf "line %d, column %d" p.line p.column

let duplicate original current =
  match original.kind, current.kind with
  | Relation a, Relation b when a <> b ->
      Printf.sprintf "Conflicting arity %d, originally declared with arity %d at %s"
        b a (location original)
  | _ -> "Duplicate declaration, first declared at " ^ location original

let mismatch relations (name, singular) arity =
  match Atomic.Atoms.find_opt (base name arity, singular) relations with
  | Some ({ kind = Relation expected; _ } as d) when expected <> arity ->
      Some (Printf.sprintf "Relation has arity %d but requires arity %d as declared at %s"
              arity expected (location d))
  | _ -> None

let check iterate table input =
  if Atomic.Atoms.is_empty table.relations then None
  else
    let error = ref None in
    iterate (fun role name singular ->
        match role with
        | Relation_head arity when !error = None ->
            error := mismatch table.relations (name, singular) arity
        | _ -> ()) input;
    !error

let check_term = check iter_term_atoms
let check_prop = check iter_prop_atoms

let parse_program source =
  let catalog = ref Object_catalog.empty in
  let unary = ref Atomic.Atoms.empty and relations = ref Atomic.Atoms.empty in
  let written = ref [] and uses = ref [] and errors = ref [] in
  let entry_count = ref 0 in
  let may_declare =
    String.length source <= Safe.max_program_bytes && String.contains source '@' in
  let on_entry (entry : Program.program_entry) tokens =
    incr entry_count;
    let on_relation key arity span =
      if may_declare then uses := (entry, key, arity, span) :: !uses
    in
    catalog := Object_catalog.add ~on_relation !catalog entry tokens
  in
  let on_directive ~code ~raw ~span =
    match parse_checked_line ~code ~raw ~span ~next_id:(Object_catalog.next_id !catalog) with
    | Error ((_, failure) as error) ->
        (* Like parsed propositions outside the fragment, a syntactically
           valid declaration still counts if name resolution fails. *)
        if failure.kind = Safe.Name_resolution then incr entry_count;
        errors := error :: !errors;
        None
    | Ok d ->
        incr entry_count;
        let names = match d.kind with Relation _ -> relations | _ -> unary in
        (match Atomic.Atoms.find_opt d.key !names with
        | Some first ->
            errors := diagnostic raw span Safe.Name_resolution (duplicate first d)
                        d.name_span :: !errors
        | None -> names := Atomic.Atoms.add d.key d !names);
        written := d :: !written;
        match d.kind with
        | Relation _ -> None
        | Object | Term ->
            catalog := (if d.kind = Object then Object_catalog.declare !catalog d.key d.name_span
                        else Object_catalog.advance !catalog);
            let name, singular = d.key in
            let atom = Atom { name; singular } in
            let quantity = if d.kind = Object then Wild else Minus in
            let prop = { subject = Infer.st quantity atom; predicate = Infer.st Plus atom } in
            Some { Program.prop; text = code; source_line = raw;
                   line = span.start_pos.line; span }
  in
  match Safe.parse_program_with_tokens ~on_directive ~on_entry source with
  | Error _ as error -> error
  | Ok parsed ->
      if !entry_count > Safe.max_program_propositions then
        Error (Safe.resource_failure ~where:"program"
                 (Printf.sprintf "Program exceeds the %d-entry limit" Safe.max_program_propositions))
      else (
        (* A later declaration also constrains earlier uses. Retain at
           most one mismatch per line, bounding repeated source excerpts. *)
        let last_error = ref 0 in
        if not (Atomic.Atoms.is_empty !relations) then
          List.iter (fun ((entry : Program.program_entry), key, arity, span) ->
              if entry.line <> !last_error then
                match mismatch !relations key arity with
                | None -> ()
                | Some message ->
                    last_error := entry.line;
                    errors := diagnostic entry.source_line entry.span Safe.Name_resolution
                                message span :: !errors)
            (List.rev !uses);
        Ok (parsed, !catalog, { ordered = List.rev !written; relations = !relations },
            List.sort (fun (a, _) (b, _) -> Int.compare a b) !errors))
