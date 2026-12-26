(* Private observers only. Positive words are debits, then the
   remaining balance before payment. Negative words tag events. *)
module Trace = struct
  let enabled = Array.length Sys.argv>1 && Sys.argv.(1)="trace"
  let word = output_binary_int stderr
  let slot x y z =
    if enabled then (word (-1); word x; word y; word z)
  let reject () = if enabled then word (-2)
  let replay () = if enabled then word (-3)
  let group n = if enabled then (word (-4); word n)
end
let pay b amount =
  if Trace.enabled then (Trace.word amount; Trace.word b.Derive.remaining);
  Derive.consume_work b amount
