(* Supplement the original timed database.exe with the same workloads,
   batch sizes and inspections, keeping just one result across collection. *)
external now : unit -> float = "logibra_monotonic"
let sample label _source batch run inspect =
  let held = run () in
  let status,work,wire = inspect held in
  Gc.full_major ();
  let bytes = Gc.allocated_bytes () in
  let start_cpu = Sys.time () in
  let start = now () in
  for _ = 1 to batch do ignore (Sys.opaque_identity (run ())) done;
  let elapsed = now () -. start in
  let cpu = Sys.time () -. start_cpu in
  let allocated = Gc.allocated_bytes () -. bytes in
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  ignore (Sys.opaque_identity held);
  let per x = `Float (x /. float batch) in
  print_endline (Yojson.Basic.to_string
    (`Assoc ["name",`String label; "status",`String status; "work",`String work;
             "wire",`String wire; "batch",`Int batch; "live_words",`Int live;
             "cpu_ms",per (cpu *. 1000.); "wall_ms",per (elapsed *. 1000.);
             "allocated",per allocated]))
