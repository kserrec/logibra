(* Offline worked query, run from the repository root. *)
module G = Tfl.Runtime.Ground

let program =
  match Tfl.Source_file.load "examples/library.tfl" with
  | Ok p -> Tfl.Source_file.runtime p
  | Error _ -> failwith "Cannot load examples/library.tfl"

let conditions = G.[
  Class "±?reader+(+Reader−Staff)";
  Relation "±?reader+(Reads±?book)";
  Class "±?book+Book";
]

let print_key (name,singular) =
  Tfl.Notation.print_term (Tfl.Ast.Atom {name;singular}) |> String.escaped

let () =
  let selection =
    match G.select program conditions ~columns:["?reader"] with
    | Ok r -> r
    | Error _ -> failwith "The reading-list query could not be checked"
  in
  let rows = Array.of_list selection.checked.rows in
  if selection.inconsistent || selection.conflicts <> [] then failwith "Conflicting facts";
  Printf.printf "Checked %d of %d assignments\n" (Array.length rows) selection.checked.total;
  List.iter (fun (group:Tfl.Projection.group) ->
      Printf.printf "Non-staff reader  %s\n" (print_key (List.hd group.values));
      List.iter (fun index ->
          let row = rows.(index) in
          let book = List.assoc "?book" row.assignment in
          Printf.printf "  Reads %s" (print_key book.key);
          List.iter (fun (report:G.question G.report) ->
              if G.verify_answer program report.result.goal.text report <> Ok true then
                failwith "Ground verification failed";
              (* In this fixture each compact question is itself a fact. *)
              match List.find_opt (fun (o:Tfl.Runtime.occurrence) ->
                  o.text = report.result.question) report.inputs with
              | Some origin -> Printf.printf "  line %d" origin.span.start_pos.line
              | None -> Printf.printf "  derived")
            row.checks;
          print_newline ()) group.witnesses)
    selection.groups;
  match selection.checked.coverage with
  | Complete -> print_endline "Complete over the named catalog"
  | Partial {next;_} -> Printf.printf "Unchecked from assignment %d\n" (next+1)
