(* Inserted at the beginning of a separate copy of the real stdin loop.
   Count after flush and tail return, before reading another request.
   The public process supplies peak memory, throughput and timing. *)
let observed_length = int_of_string Sys.argv.(1)
let completed = ref 0
let baseline = ref None

let sample_boundary () =
  if !completed = 1 then (
    let stat = Gc.quick_stat () in
    baseline := Some (stat, Gc.allocated_bytes ()))
  else if !completed = 1 + observed_length then (
    let prior, bytes = Option.get !baseline in
    let allocated = Gc.allocated_bytes () -. bytes in
    let after = Gc.quick_stat () in
    baseline := None;
    Gc.full_major ();
    let live = (Gc.stat ()).live_words in
    Printf.eprintf "%d %.0f %d %d %d\n%!" observed_length allocated
      (after.minor_collections - prior.minor_collections)
      (after.major_collections - prior.major_collections) live);
  incr completed
