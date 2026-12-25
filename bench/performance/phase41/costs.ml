let process_cpu_seconds () =
  let times = Unix.times () in
  times.tms_utime +. times.tms_stime


let () =
  for i=1 to 12 do
    List.iteri (fun j (premise,conclusion) ->
          let start = process_cpu_seconds () in
          let outcome = Tfl.Safe.check ~premises:[premise] ~conclusion in
          let cpu = process_cpu_seconds () -. start in

          let ok=match outcome with
            | Error {kind = Tfl.Safe.Resource_limit; where = Some "argument"; message; _} ->
                message=Tfl.Derive.work_limit_message Tfl.Derive.default_max_work
            | _ -> false in
          Printf.printf "%d %d %.6f %b\n%!" i (j+1) cpu ok)
        [ ("−(s+N')−[Qo_RY4']", "+\"bvd-qta\"−A5_");
          ("−(a+a')−(−aAa')", "+baa−A");
          ({|+("amil-liquj"−a5ma1)−(−q'')|}, "+N'+M");
          ({|+("aaaa aaaaa"−aaaa1)−(−a'')|}, "+a'+a") ]
  done
