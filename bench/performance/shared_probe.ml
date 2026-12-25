(* Linked with probe.ml and the 41.1 independent ground prediction. *)
let live () =
  Gc.full_major ();
  (Gc.stat ()).live_words

let heap program req =
  ignore (Result.get_ok (solve req program));
  let before = live () in
  let gc = Gc.quick_stat () in
  let bytes = Gc.allocated_bytes () in
  let cpu = Sys.time () in
  let start = now () in
  let answer = solve req program in
  let elapsed = now () -. start in
  let used = Sys.time () -. cpu in
  let allocated = Gc.allocated_bytes () -. bytes in
  let collected = Gc.quick_stat () in
  let after = live () in
  ignore (Sys.opaque_identity program);
  let proof = Result.get_ok (Sys.opaque_identity answer) in
  let high = peak () in
  let wire = record req proof in
  `Assoc ["before",int before; "live_words",int after; "peak_kib",int high;
          "stages",`Assoc ["solve",`Assoc ["wall_ms",`Float (elapsed *. 1000.);
               "cpu_ms",`Float (used *. 1000.); "allocated",`Float allocated;
               "minor_gc",int (collected.minor_collections - gc.minor_collections);
               "major_gc",int (collected.major_collections - gc.major_collections) ]];
          "result",`Assoc (describe answer); "wire",`String wire]

let alternate data =
  let programs = member "programs" data |> to_list |> List.map (fun j ->
      let source = member "source" j |> to_string in
      let query = member "query" j |> to_string in
      let p = compile source in
      let expected,cuts,_ = prediction p query in
      (source,query,p,expected,cuts)) in
  let run (source,query,p,expected,cuts) =
    let one n =
      let limit = min n cap in
      let req = Signed_find {source;query;limit} in
      let answer = solve req p in
      let wire = match expected n, answer with
        | None, Error {kind=Resource_limit;_} -> `Null
        | Some r, Ok (Signed_rows actual as proof) when r=actual ->
            let wire = record req proof in
            let checked_again = checked (Evidence.replay ~max_work:limit ~expected:req wire) in
            require (checked (Evidence.export checked_again)=wire) "changed prefix";
            require (Evidence.replay ~max_work:(limit-1) ~expected:req wire=Error Evidence.Limit)
              "replay accepted insufficient work";
            `String wire
        | _ -> failwith "different alternated result" in
      `List [int n; `Assoc (describe answer); wire] in
    `List (List.map one cuts) in
  `List (List.map run (programs @ List.rev programs))
