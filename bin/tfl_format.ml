(* Format the original statement trees. Normalizing for inference can
   change participant order, spelling and the scope of bound terms. *)
open Tfl

let name (name,singular) = Notation.print_term (Ast.Atom {name;singular})

let declaration (d : Declarations.declaration) =
  match d.kind with
  | Object -> "@object " ^ name d.key
  | Term -> "@term " ^ name d.key
  | Relation n -> Printf.sprintf "@relation %s %d" (name d.key) n

let comment raw =
  let cps = Notation.decode raw in
  let start = Array.length (Program.strip_comment cps) in
  Program.cps_to_string (Array.sub cps start (Array.length cps - start))

let render loaded =
  let program = Source_file.runtime loaded in
  let lines = String.split_on_char '\n' (Source_file.source loaded) |> Array.of_list in
  let put (span : Source.span) code =
    let i = span.start_pos.line - 1 in
    let raw = lines.(i) in
    let suffix = match comment raw with
      | "" -> if String.ends_with ~suffix:"\r" raw then "\r" else ""
      | text -> " " ^ text in
    lines.(i) <- code ^ suffix
  in
  List.iter (fun (s : Source_file.statement) -> put s.span s.proposition.tfl)
    (Source_file.statements loaded);
  (* Object and term declarations also have synthetic premises. *)
  List.iter (fun (d : Declarations.declaration) -> put d.span (declaration d))
    (Runtime.declarations program);
  String.concat "\n" (Array.to_list lines)

let meaning loaded =
  let program = Source_file.runtime loaded in
  let premise ((o : Runtime.occurrence),p) = o.id,o.span.start_pos.line,p in
  let binding (d : Declarations.declaration) =
    d.span.start_pos.line,d.kind,d.key,d.statement_id in
  List.map premise (Runtime.premises program),
  List.map binding (Runtime.declarations program),
  List.map comment (String.split_on_char '\n' (Source_file.source loaded))

let check_output loaded source =
  if source = Source_file.source loaded then Ok source
  else
    match Source_file.compile ~path:(Source_file.path loaded) source with
    | Ok again when meaning loaded = meaning again -> Ok source
    | Error errors when List.exists (fun (d : Source_file.diagnostic) ->
        d.kind = Resource_limit) errors -> Error (Source_file.Resource_limit,
          "Formatted source exceeds the compiler limits")
    | _ -> Error (Source_file.Internal, "Formatted source failed the round-trip check")

let format loaded = check_output loaded (render loaded)
