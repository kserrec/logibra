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
external pipe_ready : Unix.file_descr -> int -> bool = "logibra_pipe_ready"
external watch_parent : int -> bool = "logibra_watch_parent"

(* A blocked read can outlive its supervisor. Arm the backup only in the
   worker, before calling user code. Parent timers and masks stay intact. *)
let arm_worker ~parent ~deadline =
  if not (watch_parent parent) then Unix._exit 1;
  Sys.set_signal Sys.sigint Sys.Signal_ignore;
  Sys.set_signal Sys.sigalrm Sys.Signal_default;
  ignore (Unix.sigprocmask Unix.SIG_UNBLOCK [Sys.sigalrm]);
  let left = deadline -. monotonic () in
  if left <= 0. then Unix._exit 1;
  ignore (Unix.setitimer Unix.ITIMER_REAL
            {it_interval=0.; it_value=max 0.000001 left})

(* The only writer is our trusted fork, running the same executable. No
   user-supplied wire format is ever decoded by Marshal. Keep sharing so
   that repeated subproofs retain their original space cost. *)
let child ~parent ~deadline read_end write_end compute =
  try
    Unix.close read_end;
    arm_worker ~parent ~deadline;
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

(* Read the private frame header first. This keeps an oversized result
   out of the parent heap and avoids a growing buffer plus a full copy.
   The child still owns the cost of constructing and encoding the value. *)
let read_frame ~remaining ~max_bytes fd =
  let rec read bytes offset length =
    let delay = remaining () in
    if not (pipe_ready fd (int_of_float (ceil (delay *. 1000.)))) then
      read bytes offset length
    else
      match Unix.read fd bytes offset length with
      | n -> n
      | exception Unix.Unix_error (Unix.EINTR,_,_) -> read bytes offset length
  in
  let rec fill bytes offset =
    let length = Bytes.length bytes - offset in
    if length > 0 then (
      let count = read bytes offset length in
      if count = 0 then (ignore (remaining ()); raise (Stopped Worker_failed));
      fill bytes (offset + count))
  in
  let header = Bytes.create Marshal.header_size in
  fill header 0;
  let size = Marshal.total_size header 0 in
  if size > max_bytes then raise (Stopped Result_too_large);
  let frame = Bytes.create size in
  Bytes.blit header 0 frame 0 Marshal.header_size;
  fill frame Marshal.header_size;
  if read header 0 1 <> 0 then raise (Stopped Worker_failed);
  frame

let rec await_exit ~remaining pid =
  let delay = remaining () in
  match wait [Unix.WNOHANG] pid with
  | 0,_ ->
      (try ignore (Unix.select [] [] [] (min 0.001 delay))
       with Unix.Unix_error (Unix.EINTR,_,_) -> ());
      await_exit ~remaining pid
  | _,status -> status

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
  let remaining () =
    if cancelled () then raise (Stopped Cancelled);
    let left = deadline -. monotonic () in
    if left <= 0. then raise (Stopped Timed_out);
    min 0.01 left
  in
  close write_end;
  Fun.protect ~finally:cleanup (fun () ->
      let frame = read_frame ~remaining ~max_bytes read_end in
      let status = await_exit ~remaining pid in
      reaped := true;
      if status <> Unix.WEXITED 0 then raise (Stopped Worker_failed);
      let value = Marshal.from_bytes frame 0 in
      ignore (remaining ());
      Ok value)

let run ~timeout_ms ?(cancelled=fun () -> false) ?(max_bytes=Limits.worker_bytes) compute =
  if timeout_ms <= 0 || timeout_ms > Limits.timeout_ms || max_bytes <= 0 then Error Invalid_limit
  else try
    let deadline = monotonic () +. float timeout_ms /. 1000. in
    if cancelled () then Error Cancelled
    else
      let parent = Unix.getpid () in
      let read_end, write_end = Unix.pipe ~cloexec:true () in
      match Unix.fork () with
      | 0 -> child ~parent ~deadline read_end write_end compute
      | pid -> supervise ~deadline ~cancelled ~max_bytes:(min max_bytes Limits.worker_bytes)
                 read_end write_end pid
      | exception e -> close read_end; close write_end; raise e
  with Stopped reason -> Error reason | _ -> Error Worker_failed
