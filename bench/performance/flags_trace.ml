(* Observer in temporary exports. Stage markers and charges go to
   stderr. Split profiling uses the ordinary work function directly. *)
module Trace = struct
  let mode = if Array.length Sys.argv > 1 then Sys.argv.(1) else ""
  let enabled = mode="trace"
  let word = output_binary_int stderr
  let current = ref 0
  let charge b amount =
    word 0; word amount; word b.Derive.remaining;
    Derive.consume_work b amount
  let during phase f =
    let previous = !current in
    word phase;
    current:=phase;
    Fun.protect f ~finally:(fun () -> current:=previous; word (-phase))
  let done_split = ref false
end
let pay = if Trace.enabled then Trace.charge else Derive.consume_work
