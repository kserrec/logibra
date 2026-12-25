(* Term Logibra phase review. Reuse the ground-call checks from 41.3.
   Each input supplies both catalog and question separately from the wire. *)
module S = Runtime.Signed
(* GROUND CHECKS *)

let cap=Derive.default_max_work
let make source query limit=Signed_find {source;query;limit}

let generate source program query opposite =
  let find n=Result.get_ok (S.find ~max_work:n program query) in
  let all=find cap in
  require (all.coverage=Complete && List.length all.rows=2) "incomplete scan";
  let short=find (all.spent-1) in
  let last=(List.nth all.rows 1).candidate in
  require (short={all with rows=[List.hd all.rows];spent=all.spent-1;limit=all.spent-1;
                          coverage=Partial {reason=Work_limit;unchecked=[last]}}) "prefix";
  require (find all.spent={all with limit=all.spent} &&
           find (all.spent+1)={all with limit=all.spent+1}) "exact boundary";
  require (S.find ~max_work:1 program opposite=S.find ~max_work:1 (compile source) opposite &&
           S.find program opposite=S.find (compile source) opposite && find cap=all) "recovery";
  let one (r:S.bindings) =
    ignore (direct program r);
    let proof=Signed_rows r in
    let wire=record (make source query r.limit) proof in
    `Assoc ["wire",`String wire;"result",`Assoc (describe (Ok proof))] in
  `List [one all;one short]

let verify source query opposite wires =
  let verify_one limit item =
    let wire=member "wire" item |> to_string in
    let q=make source query limit in
    let check () =
      let value=replay q wire in
      require (checked (Evidence.export value)=wire) "cross export" in
    check ();
    require (Evidence.replay ~expected:(make source opposite limit) wire=
             Error Evidence.Different_request) "substitution";
    require (Evidence.replay ~expected:(make source query (limit-1)) wire=
             Error Evidence.Different_request) "other limit";
    require (Evidence.replay ~expected:q ~max_work:(limit-1) wire=Error Evidence.Limit) "allowance";
    let edited=member "edited" item |> to_string in
    require (Evidence.replay ~expected:q edited=Error Evidence.Invalid) "changed proof";
    check () in
  match to_list wires with
  | [all;short] ->
      verify_one cap all;
      verify_one (member "work" (member "result" all) |> to_int |> pred) short;
      `Bool true
  | _ -> failwith "record pair"

let () =
  let solve j =
    let source=member "source" j |> to_string in
    let yes="±?who+(+Reader−Staff)" and no="±?who−(+Reader−Staff)" in
    match Sys.argv.(1) with
    | "produce" ->
        let p=compile source in
        `List [generate source p yes no; generate source p no yes]
    | "cross" ->
        (match member "pairs" j |> to_list with
         | [a;b] -> `List [verify source yes no a;verify source no yes b]
         | _ -> failwith "opposite questions")
    | _ -> failwith "mode" in
  let inputs=read_line () |> J.from_string |> to_list in
  print_endline (J.to_string (`List (List.map solve inputs)))
