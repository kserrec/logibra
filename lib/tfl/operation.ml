type stop = Cancelled | Timed_out | Result_too_large | Invalid_limit | Worker_failed

let class_name = function
  | Cancelled -> "cancelled"
  | Timed_out -> "timeout"
  | Result_too_large -> "resource_limit"
  | Invalid_limit -> "usage"
  | Worker_failed -> "internal"

let message = function
  | Cancelled -> "Operation cancelled. No result."
  | Timed_out -> "Operation exceeded its wall-time limit. No result."
  | Result_too_large -> "Worker result exceeds the transfer byte limit"
  | Invalid_limit -> Printf.sprintf "Expected a timeout of 1 to %d milliseconds and a positive transfer limit" Limits.timeout_ms
  | Worker_failed -> "Operation worker failed. No result."

external monotonic : unit -> float = "logibra_monotonic"

(* The only writer is our trusted fork, running the same executable. No
   user-supplied wire format is ever decoded by Marshal. Keep sharing so
   that repeated subproofs retain their original space cost. *)
let child read_end write_end compute =
  try
    Unix.close read_end;
    Sys.set_signal Sys.sigint Sys.Signal_ignore;
    let out = Unix.out_channel_of_descr write_end in
    let value = compute () in
    Marshal.to_channel out value [];
    flush out;
    (* Never run inherited at_exit hooks or flush the parent's buffers. *)
    Unix._exit 0
  with _ -> Unix._exit 1

exception Stopped of stop

let rec wait flags pid =
  try Unix.waitpid flags pid
  with Unix.Unix_error (Unix.EINTR,_,_) -> wait flags pid

let close fd = try Unix.close fd with Unix.Unix_error _ -> ()

let supervise ~deadline ~cancelled ~max_bytes read_end write_end pid =
  let reaped = ref false in
  let cleanup () =
    close read_end;
    if not !reaped then
      try
        if fst (wait [Unix.WNOHANG] pid) = 0 then (
          (try Unix.kill pid Sys.sigkill with Unix.Unix_error (Unix.ESRCH,_,_) -> ());
          ignore (wait [] pid))
      with Unix.Unix_error (Unix.ECHILD,_,_) -> ()
  in
  close write_end;
  Fun.protect ~finally:cleanup (fun () ->
      let remaining () =
        if cancelled () then raise (Stopped Cancelled);
        let left = deadline -. monotonic () in
        if left <= 0. then raise (Stopped Timed_out);
        min 0.01 left
      in
      let chunk = Bytes.create 65536 and bytes = Buffer.create 4096 in
      let rec receive () =
        let delay = remaining () in
        match Unix.select [read_end] [] [] delay with
        | [],_,_ -> receive ()
        | _ ->
            (match Unix.read read_end chunk 0 (Bytes.length chunk) with
             | 0 -> finish ()
             | n ->
                 if n > max_bytes - Buffer.length bytes then raise (Stopped Result_too_large);
                 Buffer.add_subbytes bytes chunk 0 n;
                 receive ()
             | exception Unix.Unix_error (Unix.EINTR,_,_) -> receive ())
        | exception Unix.Unix_error (Unix.EINTR,_,_) -> receive ()
      and finish () =
        let delay = remaining () in
        match wait [Unix.WNOHANG] pid with
        | 0,_ ->
            (try ignore (Unix.select [] [] [] (min 0.001 delay))
             with Unix.Unix_error (Unix.EINTR,_,_) -> ());
            finish ()
        | _,status ->
            reaped := true;
            if status <> Unix.WEXITED 0 then raise (Stopped Worker_failed);
            let data = Buffer.to_bytes bytes in
            if Bytes.length data < Marshal.header_size ||
               Marshal.total_size data 0 <> Bytes.length data then raise (Stopped Worker_failed);
            let value = Marshal.from_bytes data 0 in
            ignore (remaining ());
            Ok value
      in
      receive ())

let run ~timeout_ms ?(cancelled=fun () -> false) ?(max_bytes=Limits.worker_bytes) compute =
  if timeout_ms <= 0 || timeout_ms > Limits.timeout_ms || max_bytes <= 0 then Error Invalid_limit
  else try
    let deadline = monotonic () +. float timeout_ms /. 1000. in
    if cancelled () then Error Cancelled
    else
      let read_end, write_end = Unix.pipe ~cloexec:true () in
      match Unix.fork () with
      | 0 -> child read_end write_end compute
      | pid -> supervise ~deadline ~cancelled ~max_bytes:(min max_bytes Limits.worker_bytes)
                 read_end write_end pid
      | exception e -> close read_end; close write_end; raise e
  with Stopped reason -> Error reason | _ -> Error Worker_failed
