let profile program req =
  Gc.full_major ();
  let measure = Signed_meter.measure in
  let answer,stats,solve_cost = measure (fun () -> solve req program) in
  let evidence = Result.get_ok answer in
  let verified,again,check_cost = measure (fun () -> checked (Evidence.check req evidence)) in
  let wire,export,export_cost = measure (fun () -> checked (Evidence.export verified)) in
  let _,replayed,replay_cost = measure (fun () -> replay req wire) in
  require (stats=again && stats=replayed) "different verification scan";
  let shared,fresh = match evidence with
    | Signed_rows r ->
        List.fold_left (fun (a,b) (row:S.binding) ->
            a + Bool.to_int (r.base.inputs == row.evidence.inputs),
            b + Bool.to_int (r.base.vocabulary != row.evidence.vocabulary))
          (0,0) r.rows
    | _ -> failwith "expected signed scan" in
  `Assoc ["result",`Assoc (describe answer); "wire",`String wire; "scan",stats;
          "shared_inputs",int shared; "fresh_vocabulary",int fresh;
          "export_scan",export; "solve",solve_cost; "check",check_cost;
          "export",export_cost; "replay",replay_cost]
