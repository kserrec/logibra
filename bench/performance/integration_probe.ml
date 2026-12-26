(* Linked after the unmodified 37.7 request, compilation, and solve
   functions. Include checking, canonical export and external replay
   in the private end-to-end measurement, even for a partial prefix. *)
let run_cell j =
  let req = request j in
  let result =
    try
      let program = match req with
        | Numerical_exact _ -> None
        | _ -> Some (compile (Runtime.compile (text "source" j))) in
      Ok (solve req program)
    with Refused (kind, message) -> Error (kind, message) in
  match result with
  | Error (kind, message) ->
      `Assoc ["status",`String kind; "reason",`String message]
  | Ok (status,answer,work,proof) ->
      let checked = verified (Evidence.check req proof) in
      let wire = verified (Evidence.export checked) in
      let replayed = verified (Evidence.replay ~expected:req wire) in
      if Evidence.export replayed <> Ok wire then failwith "re-export";
      let unchecked = match proof with
        | Signed_rows { coverage = Partial {unchecked;_};_ } ->
            List.map (fun (c:Object_catalog.entry) -> `String (fst c.key)) unchecked
        | _ -> [] in
      `Assoc ["status",`String status; "answer",answer; "work",`Int work;
              "unchecked",`List unchecked; "wire",`String wire]

let () =
  let j = J.from_channel stdin in
  Gc.full_major ();
  let bytes = Gc.allocated_bytes () in
  let cpu = Sys.time () in
  let start = now () in
  let result = run_cell j in
  let elapsed = now () -. start in
  let used = Sys.time () -. cpu in
  let allocated = Gc.allocated_bytes () -. bytes in
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  print_endline (J.to_string result);
  print_endline (J.to_string (`Assoc ["wall_ms",`Float (elapsed *. 1000.);
        "cpu_ms",`Float (used *. 1000.); "allocated",`Float allocated;
        "live_words",`Int live; "peak_kib",`Int (peak_kib ())]))
