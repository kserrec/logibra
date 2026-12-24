open Harness
open Tfl
open Operation

let pipe f =
  let r,w = Unix.pipe ~cloexec:true () in
  Fun.protect ~finally:(fun () -> Unix.close r; Unix.close w) (fun () -> f r w)

let block r = ignore (Unix.read r (Bytes.create 1) 0 1)
let signal w = ignore (Unix.write_substring w "!" 0 1)
let ready r () = let fds,_,_=Unix.select [r] [] [] 0. in fds<>[]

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
  test "uncooperative computation and blocked read expire" (fun () ->
      pipe (fun r _ ->
          check (run ~timeout_ms:40 (fun () -> block r)=Error Timed_out) "read");
      check (run ~timeout_ms:40 (fun () -> while true do () done)=Error Timed_out) "loop");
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
  test "complete transfer at the byte boundary and no partial prefix" (fun () ->
      let text=String.make 524288 'a' in
      let size=Bytes.length (Marshal.to_bytes text []) in
      check (run ~timeout_ms:5000 ~max_bytes:size (fun () -> text)=Ok text) "complete";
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
