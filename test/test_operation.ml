open Harness
open Tfl
open Operation

let pipe f =
  let r,w = Unix.pipe ~cloexec:true () in
  Fun.protect ~finally:(fun () -> Unix.close r; Unix.close w) (fun () -> f r w)

let block r = ignore (Unix.read r (Bytes.create 1) 0 1)
let signal w = ignore (Unix.write_substring w "!" 0 1)
let ready r () = let fds,_,_=Unix.select [r] [] [] 0. in fds<>[]

(* Children inherit both settings across fork. The deadline must still
   work in the child and leave the caller's signal policy intact. *)
let with_disabled_alarm f =
  let mask=Unix.sigprocmask Unix.SIG_BLOCK [Sys.sigalrm] in
  let previous=Sys.signal Sys.sigalrm Sys.Signal_ignore in
  Fun.protect ~finally:(fun () ->
      Sys.set_signal Sys.sigalrm previous;
      ignore (Unix.sigprocmask Unix.SIG_SETMASK mask)) (fun () ->
      f ();
      check (List.mem Sys.sigalrm (Unix.sigprocmask Unix.SIG_BLOCK []))
        "caller alarm unblocked";
      match Sys.signal Sys.sigalrm Sys.Signal_ignore with
      | Sys.Signal_ignore -> ()
      | _ -> failwith "caller alarm handler changed")

external parent_watch : unit -> bool = "logibra_test_parent_watch"

(* The public callback cannot send a second frame or choose a successful
   payload followed by a failed exit. Supply those worker states directly
   to the private supervisor, always using trusted, local Marshal data. *)
let simulated_worker ~trailing ~exit_status =
  let r,w=Unix.pipe ~cloexec:true () in
  let deadline=Worker_protocol.monotonic () +. 5. in
  match Unix.fork () with
  | 0 ->
      Unix.close r;
      let out=Unix.out_channel_of_descr w in
      Marshal.to_channel out 42 [];
      if trailing then output_char out '!';
      flush out;
      Unix._exit exit_status
  | pid ->
      Worker_protocol.supervise ~deadline ~cancelled:(fun () -> false)
        ~max_bytes:1024 r w pid
  | exception exn -> Unix.close r; Unix.close w; raise exn

let () =
  test "invalid controls and pre-cancellation never start work" (fun () ->
      pipe (fun r w ->
          let job () = signal w in
          List.iter (fun timeout_ms ->
              check (run ~timeout_ms job=Error Invalid_limit) "timeout")
            [-1;0;Limits.timeout_ms+1;max_int];
          check (run ~timeout_ms:1000 ~max_bytes:0 job=Error Invalid_limit) "bytes";
          check (run ~timeout_ms:1000 ~cancelled:(fun () -> true) job=Error Cancelled) "cancel";
          check (not (ready r ())) "started"));
  test "valid timeout endpoints allow cancellation before starting" (fun () ->
      List.iter (fun timeout_ms ->
          let called=ref false in
          let cancelled ()=called:=true; true in
          check (run ~timeout_ms ~cancelled (fun () -> 42)=Error Cancelled && !called)
            "refused an in-range timeout") [1;2;86_399_999;86_400_000];
      check (run ~timeout_ms:86_400_000 (fun () -> 42)=Ok 42) "upper endpoint");
  test "uncooperative computation and blocked read expire" (fun () ->
      pipe (fun r _ ->
          check (run ~timeout_ms:40 (fun () -> block r)=Error Timed_out) "read");
      check (run ~timeout_ms:40 (fun () -> while true do () done)=Error Timed_out) "loop");
  test "the worker installs its own deadline and Linux parent watch" (fun () ->
      let observe () =
        let timer=Unix.getitimer Unix.ITIMER_REAL in
        timer.it_value, timer.it_interval, parent_watch () in
      match run ~timeout_ms:500 observe with
      | Ok (left,interval,watched) ->
          check (left>0. && left<=0.51 && interval=0.) "wrong worker timer";
          check watched "missing parent death signal"
      | Error stop -> failwith (message stop));
  test "blocked workers release inherited handles even when the supervisor cannot poll" (fun () ->
      (* Delay the parent in the first post-fork poll. Only the worker then
         holds the write end. EOF proves it exited without a parent kill. *)
      with_disabled_alarm (fun () ->
        pipe (fun blocked _ ->
          pipe (fun r w ->
              let started=ref false and released=ref false in
              let cancelled () =
                if not !started then started:=true
                else if not !released then (
                  Unix.dup2 ~cloexec:true blocked w;
                  let readable,_,_ = Unix.select [r] [] [] 2. in
                  released:=readable<>[] && Unix.read r (Bytes.create 1) 0 1=0);
                false in
              let result=run ~timeout_ms:150 ~cancelled (fun () -> block blocked) in
              check !released "worker retained the pipe past its deadline";
              check (result=Error Timed_out) "delayed supervisor accepted a result"))));
  test "cancellation after candidate creation leaves the session usable" (fun () ->
      let source="@object a*\n@term Reader" in
      let original=Result.get_ok (Session.compile source) in
      let apply () = Session.apply original (Add "±a*+Reader") in
      pipe (fun r w -> pipe (fun blocked _ ->
          let result = run ~timeout_ms:5000 ~cancelled:(ready r) (fun () ->
              let candidate = Result.get_ok (apply ()) in
              signal w;
              block blocked;
              candidate) in
          check (result=Error Cancelled) "cancelled candidate published"));
      check_eq (Session.source original) source;
      let updated=Result.get_ok (Result.get_ok (run ~timeout_ms:5000 apply)) in
      check_eq (Session.source updated) (Session.source (Result.get_ok (apply ())));
      check (Session.check_consistency updated=Session.check_consistency (Result.get_ok (apply ())))
        "returned version cannot be queried");
  test "cancellation after worker exit still withholds the decoded result" (fun () ->
      (* Signal zero checks existence without delivering a signal. A zombie
         still exists until waitpid, so this is false throughout transfer. *)
      pipe (fun r w ->
          let worker=ref None in
          let cancelled () =
            if !worker=None && ready r () then (
              let bytes=Bytes.create 4 in
              check (Unix.read r bytes 0 4=4) "incomplete worker pid";
              worker:=Some (Int32.to_int (Bytes.get_int32_ne bytes 0)));
            match !worker with
            | None -> false
            | Some pid ->
                (try Unix.kill pid 0; false with Unix.Unix_error (Unix.ESRCH,_,_) -> true)
          in
          let result=run ~timeout_ms:5000 ~cancelled (fun () ->
              let bytes=Bytes.create 4 in
              Bytes.set_int32_ne bytes 0 (Int32.of_int (Unix.getpid ()));
              ignore (Unix.write w bytes 0 4);
              String.make 131072 'a') in
          check (result=Error Cancelled && !worker<>None) "completion beat cancellation"));
  test "the parent can cancel on memory consumed by decoding" (fun () ->
      (* Small integers occupy one byte on the wire and a whole word each
         in the decoded array. A two-byte allowance per element separates
         those stages without relying on the time it takes to decode. *)
      let n=262144 in
      let before=Gc.allocated_bytes () in
      let cancelled ()=Gc.allocated_bytes () -. before > float (2*n) in
      check (run ~timeout_ms:5000 ~cancelled (fun () -> Array.make n 0)=Error Cancelled)
        "decoded result published after cancellation");
  test "only a single complete frame and a normal exit publish a result" (fun () ->
      let refused ~trailing ~exit_status =
        match simulated_worker ~trailing ~exit_status with
        | exception Worker_protocol.Stopped Worker_failed -> true
        | _ -> false in
      check (simulated_worker ~trailing:false ~exit_status:0=Ok 42) "valid response";
      check (refused ~trailing:true ~exit_status:0) "trailing data accepted";
      check (refused ~trailing:false ~exit_status:1) "failed exit published a value");
  test "the 64 MiB cap includes framing even when the caller requests more" (fun () ->
      (* The sample uses the same string-length encoding as a 64 MiB
         value. Count its overhead without encoding a second large copy. *)
      let sample=String.make 65_536 'x' in
      let overhead=Bytes.length (Marshal.to_bytes sample []) - String.length sample in
      let receive size =
        run ~timeout_ms:10000 ~max_bytes:max_int (fun () -> String.make (size-overhead) 'x')
        |> Result.map (fun s -> String.length s + overhead) in
      (* Fork the oversized case before the parent holds a large result. *)
      check (receive 67_108_865=Error Result_too_large) "transfer cap bypassed";
      check (receive 67_108_864=Ok 67_108_864) "exact frame refused");
  test "complete transfer at the byte boundary and no partial prefix" (fun () ->
      let text=String.make 524288 'a' in
      let size=Bytes.length (Marshal.to_bytes text []) in
      List.iter (fun max_bytes ->
          check (run ~timeout_ms:5000 ~max_bytes (fun () -> text)=Ok text) "complete")
        [size;size+1];
      List.iter (fun max_bytes ->
          check (run ~timeout_ms:5000 ~max_bytes (fun () -> text)=Error Result_too_large) "excess")
        [1;65536;size-1]);
  test "worker failures stay distinct from logical results" (fun () ->
      check (run ~timeout_ms:5000 (fun () -> failwith "private")=Error Worker_failed) "exception";
      check (run ~timeout_ms:5000 (fun () -> Unix._exit 0)=Error Worker_failed) "empty result";
      check (run ~timeout_ms:5000 (fun () -> false)=Ok false) "false";
      check (run ~timeout_ms:5000 (fun () -> Runtime.compile "±a*+")=Ok (Runtime.compile "±a*+"))
        "refusal");
  test "supervision can use high descriptor numbers" (fun () ->
      let descriptors = ref [] in
      Fun.protect ~finally:(fun () -> List.iter Unix.close !descriptors) (fun () ->
          (* Exercise systems with a large descriptor allowance. On hosts
             with a low soft limit there is no high pipe to exercise. *)
          let room =
            try
              for _ = 1 to 1030 do
                let fd=Unix.openfile "/dev/null" [Unix.O_RDONLY;Unix.O_CLOEXEC] 0 in
                descriptors:=fd::!descriptors
              done;
              true
            with Unix.Unix_error ((Unix.EMFILE|Unix.ENFILE),_,_) -> false in
          if room then (
            List.iter Unix.close (List.filteri (fun i _ -> i<4) !descriptors);
            descriptors:=List.filteri (fun i _ -> i>=4) !descriptors;
            check (run ~timeout_ms:5000 (fun () -> 42)=Ok 42) "high descriptor pipe")));
  test "workers reaped after cancellation and timeout" (fun () ->
      for _ = 1 to 8 do
        pipe (fun r _ ->
            check (run ~timeout_ms:10 (fun () -> block r)=Error Timed_out) "timeout")
      done;
      match Unix.waitpid [Unix.WNOHANG] (-1) with
      | exception Unix.Unix_error (Unix.ECHILD,_,_) -> ()
      | _ -> failwith "worker left running or unreaped");
  finish "operation"
