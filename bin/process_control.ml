(* Install a temporary handler only for the duration of a supervised call.
   The parent owns publication. The worker never writes a reply directly. *)
let run ~timeout_ms compute =
  let interrupted = ref false in
  let previous = Sys.signal Sys.sigint (Sys.Signal_handle (fun _ -> interrupted := true)) in
  Fun.protect ~finally:(fun () -> Sys.set_signal Sys.sigint previous) (fun () ->
      let result = Tfl.Operation.run ~timeout_ms ~cancelled:(fun () -> !interrupted) compute in
      if !interrupted then Error Tfl.Operation.Cancelled else result)

let status : Tfl.Operation.stop -> Command_status.t = function
  | Cancelled | Timed_out -> Incomplete_search
  | Invalid_limit | Result_too_large -> Input_failure
  | Worker_failed -> Internal_failure
