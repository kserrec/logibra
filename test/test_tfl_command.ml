open Harness
open Command_status

let executable =
  let path =
    if Sys.file_exists "../bin/tfl_command.exe" then "../bin/tfl_command.exe"
    else "_build/default/bin/tfl_command.exe"
  in
  Unix.realpath path

let process_exit_code = function
  | Unix.WEXITED code -> code
  | Unix.WSIGNALED signal | Unix.WSTOPPED signal -> 128 + signal

let exec_tfl directory arguments =
  try
    Unix.chdir directory;
    Unix.execv executable (Array.of_list ("tfl" :: arguments))
  with error ->
    prerr_endline (Printexc.to_string error);
    exit 127

let read_streams stdout_descriptor stderr_descriptor =
  let stdout_buffer = Buffer.create 256 and stderr_buffer = Buffer.create 256 in
  let chunk = Bytes.create 4_096 in
  let open_descriptors = ref [ stdout_descriptor; stderr_descriptor ] in
  while !open_descriptors <> [] do
    let readable, _, _ = Unix.select !open_descriptors [] [] (-1.) in
    List.iter
      (fun descriptor ->
        match Unix.read descriptor chunk 0 (Bytes.length chunk) with
        | 0 ->
            Unix.close descriptor;
            open_descriptors :=
              List.filter (( <> ) descriptor) !open_descriptors
        | count ->
            let buffer =
              if descriptor = stdout_descriptor then stdout_buffer
              else stderr_buffer
            in
            Buffer.add_subbytes buffer chunk 0 count
        | exception
            Unix.Unix_error ((Unix.EINTR | Unix.EAGAIN | Unix.EWOULDBLOCK), _, _)
          ->
            ())
      readable
  done;
  (Buffer.contents stdout_buffer, Buffer.contents stderr_buffer)

let run_from_streams ?stdin_fd directory arguments =
  let stdout_read, stdout_write = Unix.pipe ~cloexec:true ()
  and stderr_read, stderr_write = Unix.pipe ~cloexec:true () in
  match Unix.fork () with
  | 0 ->
      Unix.close stdout_read;
      Unix.close stderr_read;
      Option.iter (fun fd -> Unix.dup2 fd Unix.stdin) stdin_fd;
      Unix.dup2 stdout_write Unix.stdout;
      Unix.dup2 stderr_write Unix.stderr;
      Unix.close stdout_write;
      Unix.close stderr_write;
      exec_tfl directory arguments
  | pid ->
      Unix.close stdout_write;
      Unix.close stderr_write;
      let stdout, stderr = read_streams stdout_read stderr_read in
      let _, process_status = Unix.waitpid [] pid in
      (process_exit_code process_status, stdout, stderr)

let run_from directory arguments =
  let status, stdout, stderr = run_from_streams directory arguments in
  (status, stdout ^ stderr)

let run_from_input_streams directory arguments input =
  let stdin_read, stdin_write = Unix.pipe ~cloexec:true ()
  and stdout_read, stdout_write = Unix.pipe ~cloexec:true ()
  and stderr_read, stderr_write = Unix.pipe ~cloexec:true () in
  match Unix.fork () with
  | 0 ->
      Unix.close stdin_write;
      Unix.close stdout_read;
      Unix.close stderr_read;
      Unix.dup2 stdin_read Unix.stdin;
      Unix.dup2 stdout_write Unix.stdout;
      Unix.dup2 stderr_write Unix.stderr;
      Unix.close stdin_read;
      Unix.close stdout_write;
      Unix.close stderr_write;
      exec_tfl directory arguments
  | pid ->
      Unix.close stdin_read;
      Unix.close stdout_write;
      Unix.close stderr_write;
      let input_channel = Unix.out_channel_of_descr stdin_write in
      output_string input_channel input;
      close_out input_channel;
      let stdout, stderr = read_streams stdout_read stderr_read in
      let _, process_status = Unix.waitpid [] pid in
      (process_exit_code process_status, stdout, stderr)

type running_session = {
  pid : int;
  input : out_channel;
  output : Unix.file_descr;
  errors : Unix.file_descr;
  mutable stopped : bool;
}

let start_session directory arguments =
  let stdin_read, stdin_write = Unix.pipe ~cloexec:true ()
  and stdout_read, stdout_write = Unix.pipe ~cloexec:true ()
  and stderr_read, stderr_write = Unix.pipe ~cloexec:true () in
  match Unix.fork () with
  | 0 ->
      Unix.close stdin_write;
      Unix.close stdout_read;
      Unix.close stderr_read;
      Unix.dup2 stdin_read Unix.stdin;
      Unix.dup2 stdout_write Unix.stdout;
      Unix.dup2 stderr_write Unix.stderr;
      Unix.close stdin_read;
      Unix.close stdout_write;
      Unix.close stderr_write;
      exec_tfl directory arguments
  | pid ->
      Unix.close stdin_read;
      Unix.close stdout_write;
      Unix.close stderr_write;
      {
        pid;
        input = Unix.out_channel_of_descr stdin_write;
        output = stdout_read;
        errors = stderr_read;
        stopped = false;
      }

let send session line =
  output_string session.input line;
  output_char session.input '\n';
  flush session.input

let event session =
  let buffer = Buffer.create 256 and byte = Bytes.create 1 in
  let rec read () =
    match Unix.read session.output byte 0 1 with
    | 0 -> failwith "REPL output ended before the next event"
    | _ when Bytes.get byte 0 = '\n' ->
        Buffer.contents buffer |> Yojson.Safe.from_string
    | _ ->
        Buffer.add_char buffer (Bytes.get byte 0);
        read ()
    | exception Unix.Unix_error (Unix.EINTR, _, _) -> read ()
  in
  read ()

let rec read_all descriptor buffer =
  let bytes = Bytes.create 256 in
  match Unix.read descriptor bytes 0 (Bytes.length bytes) with
  | 0 -> Buffer.contents buffer
  | count ->
      Buffer.add_subbytes buffer bytes 0 count;
      read_all descriptor buffer

let read_exact descriptor length =
  let bytes = Bytes.create length in
  let rec read offset =
    if offset = length then Bytes.to_string bytes
    else
      match Unix.read descriptor bytes offset (length - offset) with
      | 0 -> failwith "stream ended before the expected bytes"
      | count -> read (offset + count)
      | exception Unix.Unix_error (Unix.EINTR, _, _) -> read offset
  in
  read 0

let input_result_json = function
  | Repl_input.Line line ->
      `Assoc [ ("kind", `String "line"); ("line", `String line) ]
  | Repl_input.End_of_input -> `Assoc [ ("kind", `String "end-of-input") ]
  | Repl_input.Interrupted -> `Assoc [ ("kind", `String "interrupted") ]
  | Repl_input.Line_too_long -> `Assoc [ ("kind", `String "line-too-long") ]
  | Repl_input.Display_limit -> `Assoc [ ("kind", `String "display-limit") ]

let run_editing_reader ?output_limit ?(history_entries = []) input =
  let input_read, input_write = Unix.pipe ~cloexec:true ()
  and output_read, output_write = Unix.pipe ~cloexec:true ()
  and report_read, report_write = Unix.pipe ~cloexec:true () in
  match Unix.fork () with
  | 0 ->
      Unix.close input_write;
      Unix.close output_read;
      Unix.close report_read;
      Unix.dup2 input_read Unix.stdin;
      Unix.dup2 output_write Unix.stdout;
      Unix.close input_read;
      Unix.close output_write;
      let report_channel = Unix.out_channel_of_descr report_write in
      let report =
        try
          let history = Repl_input.create_history () in
          List.iter (Repl_input.remember history) history_entries;
          let entered_terminal_scope = ref false in
          let editing_reader history ~prompt ~display =
            let terminal_scope run =
              entered_terminal_scope := true;
              run ()
            in
            Repl_input.read_terminal_line ~terminal_scope ?output_limit history
              ~prompt ~display
          in
          let result =
            Repl_input.read_line ~editing_reader history
              ~mode:Repl_input.Editing_terminal ~prompt:"tfl> "
              ~display:(fun text -> text)
          in
          let next = Repl_input.read_plain_line stdin in
          `Assoc
            [
              ("result", input_result_json result);
              ("next", input_result_json next);
              ( "history",
                `List (List.map (fun line -> `String line) history.entries) );
              ("history_bytes", `Int history.bytes);
              ("entered_terminal_scope", `Bool !entered_terminal_scope);
            ]
        with error -> `Assoc [ ("error", `String (Printexc.to_string error)) ]
      in
      flush stdout;
      Yojson.Safe.to_channel report_channel report;
      output_char report_channel '\n';
      close_out report_channel;
      Unix._exit 0
  | pid ->
      Unix.close input_read;
      Unix.close output_write;
      Unix.close report_write;
      let input_channel = Unix.out_channel_of_descr input_write in
      output_string input_channel input;
      close_out input_channel;
      let output = read_all output_read (Buffer.create 64) in
      let report =
        read_all report_read (Buffer.create 128) |> Yojson.Safe.from_string
      in
      let _, process_status = Unix.waitpid [] pid in
      Unix.close output_read;
      Unix.close report_read;
      check
        (process_exit_code process_status = 0)
        "the editing-reader probe exits successfully";
      (output, report)

let stop_session session =
  if not session.stopped then (
    session.stopped <- true;
    close_out_noerr session.input;
    let _, process_status = Unix.waitpid [] session.pid in
    let stderr = read_all session.errors (Buffer.create 32) in
    Unix.close session.output;
    Unix.close session.errors;
    (process_exit_code process_status, stderr))
  else (0, "")

let replace_file path contents =
  let channel = open_out_bin path in
  output_string channel contents;
  close_out channel

let with_extension suffix contents run =
  let path, channel = Filename.open_temp_file "logibra-command-" suffix in
  output_string channel contents;
  close_out channel;
  Fun.protect ~finally:(fun () -> Sys.remove path) (fun () -> run path)

let with_temp contents run = with_extension ".tfl" contents run
let with_jsonl contents run = with_extension ".jsonl" contents run
let suite cases = String.concat "\n" ({|{"schema":"logibra-tests-1"}|}::cases) ^ "\n"

let example_file name =
  let examples=if Sys.file_exists "../examples/readers.tfl" then "../examples" else "examples" in
  Filename.concat examples name

let read_text path =
  let file=open_in_bin path in
  Fun.protect ~finally:(fun () -> close_in file)
    (fun () -> really_input_string file (in_channel_length file))

let json output = Yojson.Safe.from_string output

let json_records output =
  output |> String.split_on_char '\n'
  |> List.filter (fun line -> line <> "")
  |> List.map json

let well_formed_utf8 text =
  let rec scan byte =
    if byte >= String.length text then true
    else
      let decoded = String.get_utf_8_uchar text byte in
      Uchar.utf_decode_is_valid decoded
      && scan (byte + Uchar.utf_decode_length decoded)
  in
  scan 0

let string_field name value =
  match Yojson.Safe.Util.member name value with
  | `String result -> result
  | _ -> failwith ("missing string field " ^ name)

let int_field name value =
  match Yojson.Safe.Util.member name value with
  | `Int result -> result
  | _ -> failwith ("missing integer field " ^ name)

let bool_field name value =
  match Yojson.Safe.Util.member name value with
  | `Bool result -> result
  | _ -> failwith ("missing Boolean field " ^ name)

let result_or_fail label = function
  | Ok value -> value
  | Error _ -> failwith (label ^ " unexpectedly failed")

let check_json_fields label record fields =
  List.iter
    (fun (name, expected) ->
      let actual = Yojson.Safe.Util.member name record in
      check (actual = expected)
        (Printf.sprintf "%s field %S differs from the runtime serializer" label
           name))
    fields

let contains text fragment =
  let text_length = String.length text
  and fragment_length = String.length fragment in
  let rec search offset =
    offset + fragment_length <= text_length
    && (String.sub text offset fragment_length = fragment || search (offset + 1))
  in
  fragment = "" || search 0

let with_non_utf8_temp contents run =
  let path, channel =
    Filename.open_temp_file "logibra-command-\255-" ".tfl"
  in
  output_string channel contents;
  close_out channel;
  Fun.protect
    ~finally:(fun () -> if Sys.file_exists path then Sys.remove path)
    (fun () -> run path)

let terminal_controls =
  [
    ("\007", "\\x07");
    ("\r", "\\x0D");
    ("\027", "\\x1B");
    ("\n", "\\x0A");
    ("\127", "\\x7F");
    ("\xC2\x85", "\\u{0085}");
    ("\xC2\x9B", "\\u{009B}");
    ("\xD8\x9C", "\\u{061C}");
    ("\xE2\x80\x8B", "\\u{200B}");
    ("\xE2\x80\xA8", "\\u{2028}");
    ("\xE2\x80\xAE", "\\u{202E}");
    ("\xE2\x81\xA6", "\\u{2066}");
    ("\xEF\xBB\xBF", "\\u{FEFF}");
    ("\xEF\xBF\xB9", "\\u{FFF9}");
  ]

let with_terminal_control_temp contents run =
  let controls = terminal_controls |> List.map fst |> String.concat "" in
  let path, channel =
    Filename.open_temp_file ("logibra-command-" ^ controls ^ "spoof-") ".tfl"
  in
  output_string channel contents;
  close_out channel;
  Fun.protect
    ~finally:(fun () -> if Sys.file_exists path then Sys.remove path)
    (fun () -> run path)

let count_char text wanted =
  String.fold_left
    (fun count character -> if character = wanted then count + 1 else count)
    0 text

let () =
  test "format preserves raw output, leaves the file alone and shares check errors" (fun () ->
      let original = "  - A + B   -- comment  \r\n\t+ A+B " in
      let expected = "−A+B -- comment  \r\n+A+B" in
      with_temp original (fun path ->
          let run args = run_from_streams "." (args @ [path]) in
          check (run ["--timeout-ms";"5000";"format"] = (0,expected,"")) "raw stream";
          let code,out,err = run ["format";"--json"] in
          check (code=0 && err="" && string_field "source" (json out)=expected) "JSON source";
          check (Tfl.Source_file.read_text path = Ok original) "input was modified");
      with_temp "+A+B\n@term B*" (fun path ->
          let errors command =
            let code,out,_ = run_from_streams "." [command;"--json";path] in
            check (code<>0) "accepted bad binding";
            Yojson.Safe.Util.member "errors" (json out) in
          check (errors "format" = errors "check") "diagnostic drift";
          let _,out,_ = run_from_streams "." ["format";path] in
          check_eq out ""));
  test "supervised REPL recovers after every mutated edit" (fun () ->
      let open Boundary_samples in
      let open Yojson.Safe.Util in
      with_temp program (fun path ->
          let session=start_session "." ["--timeout-ms";"5000";"repl";"--json";path] in
          Fun.protect ~finally:(fun () -> ignore (stop_session session)) (fun () ->
              check (string_field "operation" (event session)="ready") "initial load";
              let submit text = send session text; event session in
              let last=ref fact and accepted=ref 0 in
              for i=0 to 95 do
                let candidate=line i fact in
                let reply=submit ("replace 3 " ^ candidate) in
                if member "ok" reply=`Bool true then (incr accepted; last:=String.trim candidate);
                let next=submit "lines" in
                check (ordinary reply && member "ok" next=`Bool true &&
                       member "lines" next=`List [`String "@term Reader";`String "@object a*";`String !last])
                  (Printf.sprintf "wrong session after sample %d" i)
              done;
              check (!accepted>0 && !accepted<96) "session fuzz mix";
              check (string_field "operation" (submit "quit")="quit") "quit";
              check (stop_session session=(0,"")) "unclean exit";
              Printf.printf "REPL fuzz: %d accepted, %d refused, 96 successful follow-ups\n%!"
                !accepted (96 - !accepted))));
  test "the REPL reader skips blank input before dispatch" (fun () ->
      let open Repl_input in
      let read following =
        let inputs=ref [Line "";Line "\t\r\012";Line (String.make max_line_bytes ' ');following] in
        let editing_reader _ ~prompt:_ ~display:_ =
          match !inputs with
          | next::rest -> inputs:=rest; next
          | [] -> failwith "reader went past command" in
        check (read_line ~editing_reader (create_history ()) ~mode:Editing_terminal
                 ~prompt:"" ~display:Fun.id = following) "dispatched blank input" in
      List.iter read [Line "  lines ";Line "　";Line_too_long;Display_limit;Interrupted;End_of_input]);
  test "supervised blank input never owns a reply" (fun () ->
      with_temp "" (fun path ->
          let padding = String.make Repl_input.max_line_bytes ' ' in
          let input = "\n\r\t\012\n" ^ padding ^ "\nlines\nquit\n" in
          let code,out,err = run_from_input_streams "."
              ["--timeout-ms";"5000";"repl";"--json";path] input in
          check (code=0 && err="" &&
                 List.map (string_field "operation") (json_records out)=["ready";"lines";"quit"])
            "unexpected reply for empty, whitespace-only or full-size blank input"));
  test "repeated cancellation restores the caller's interrupt handler" (fun () ->
      let owner=Unix.getpid () and outside=ref 0 in
      let previous=Sys.signal Sys.sigint (Sys.Signal_handle (fun _ -> incr outside)) in
      let r,w=Unix.pipe ~cloexec:true () in
      Fun.protect ~finally:(fun () ->
          Sys.set_signal Sys.sigint previous;
          Unix.close r;
          Unix.close w) (fun () ->
          let check_restored () =
            let before= !outside in
            Unix.kill owner Sys.sigint;
            check (!outside=before+1) "previous interrupt handler was lost" in
          for _=1 to 8 do
            let stopped=Process_control.run ~timeout_ms:2000 (fun () ->
                Unix.kill owner Sys.sigint;
                ignore (Unix.read r (Bytes.create 1) 0 1)) in
            check (stopped=Error Tfl.Operation.Cancelled) "worker interrupt escaped";
            check_restored ();
            check (Process_control.run ~timeout_ms:2000 (fun () -> false)=Ok false)
              "interrupt carried into the next result";
            check_restored ()
          done;
          check (Process_control.run ~timeout_ms:1 (fun () ->
              Unix.read r (Bytes.create 1) 0 1)=Error Tfl.Operation.Timed_out) "timeout";
          check_restored ();
          check (Process_control.run ~timeout_ms:2000 (fun () -> failwith "failure")
                 =Error Tfl.Operation.Worker_failed) "wrong failure";
          check_restored ()));
  test "timeout and interrupt stop a blocked replay before EOF" (fun () ->
      let open Yojson.Safe.Util in
      List.iter (fun (duration,reason) ->
          let session=start_session "." ["--timeout-ms";duration;"replay";"--json"] in
          Fun.protect ~finally:(fun () -> ignore (stop_session session)) (fun () ->
              if reason="cancelled" then (
                (* More than a pipe buffer. Completion proves the worker is
                   consuming stdin before SIGINT is sent to its parent. *)
                send session (String.make 1_048_576 ' ');
                Unix.kill session.pid Sys.sigint);
              check (let readable,_,_=Unix.select [session.output] [] [] 3. in readable<>[])
                "replay waited for EOF";
              let reply=event session in
              let status,err=stop_session session in
              check (status=3 && err="" && member "ok" reply=`Bool false &&
                     member "operation" reply=`String "command" &&
                     member "status" reply=`String "incomplete-search" &&
                     member "outcome" reply=`Null &&
                     (member "errors" reply |> index 0 |> member "class")=`String reason)
                ("unexpected stop: "^Yojson.Safe.to_string reply)))
        ["50","timeout";"10000","cancelled"]);
  test "supervised replies and sessions preserve framing, status and edits" (fun () ->
      with_temp "@object a*\n@term Reader" (fun path ->
          let prefix=["--timeout-ms";"5000"] in
          let compare args =
            let direct=run_from_streams "." args in
            check (direct=run_from_streams "." (prefix@args)) "different command streams" in
          compare ["check";"--json";path];
          compare ["render";"±a*+"];
          compare ["evidence";"signed-ask";path;"±a*+Reader"];
          compare ["bad-command"];
          let args=["repl";"--json";path] in
          let run options=run_from_input_streams "." (options@args)
              "add ±a*+Reader\nreplace 3 ±a*+\nlines\nsigned-ask ±a*+Reader\nquit\n" in
          check (run prefix=run []) "changed interactive session";
          List.iter (fun n ->
              let code,out,err=run_from_streams "." ["--timeout-ms";n;"check";"--json";path] in
              check (code=2 && err="" && string_field "status" (json out)="input-failure")
                "invalid timeout accepted") ["0";"-1";"1.2";"86400001"]));
  test "test runs both published suites and reports all checked outcomes" (fun () ->
      let open Yojson.Safe.Util in
      List.iter (fun (base,count) ->
          let path=example_file base in
          let args=[path^".tfl";path^".test.jsonl"] in
          let code,out,err=run_from_streams "." ("test"::"--json"::args) in
          let r=json out in
          let rows=member "tests" r |> to_list in
          check (code=0 && err="" && string_field "operation" r="test" &&
                 int_field "passed" r=count && int_field "failed" r=0 &&
                 List.length rows=count && List.for_all (fun a ->
                   bool_field "passed" a && member "expected" a=member "actual" a) rows)
            ("unexpected test result for "^base);
          let code,human=run_from "." ("test"::args) in
          check (code=0 && contains human (string_of_int count^" passed, 0 failed")) "summary")
        ["readers",7;"disputed",6]);
  test "two independent facts distinguish named support from classical conflict" (fun () ->
      (* Exhaust the four choices of signs on each individual. A conflict
         affects the whole classical program, but only the disputed name
         has both signs of named support. *)
      let states=[[], "neither", "open"; ["+"], "supported-only", "yes";
                  ["−"], "opposed-only", "no"; ["+";"−"], "both", "conflict"] in
      let exercise (a,sa,va) (b,sb,vb) =
        let facts name signs=String.concat "" (List.map (fun sign -> "±"^name^"*"^sign^"A\n") signs) in
        let program="@object a*\n@object b*\n@term A\n"^facts "a" a^facts "b" b in
        let conflict=sa="both" || sb="both" in
        let consistency=if conflict then "inconsistent" else "consistent" in
        let sign v=if conflict then "conflict" else v in
        let ask method_name name expected=Printf.sprintf
            {|{"name":"%s %s","method":"%s","query":"±%s*+A","expect":"%s"}|}
            method_name name method_name name expected in
        let cases=suite [
            ask "support" "a" sa; ask "signed-ask" "a" (sign va);
            ask "signed-ask" "b" (sign vb); ask "support" "b" sb;
            Printf.sprintf {|{"name":"base","method":"signed-consistency","expect":"%s"}|} consistency;
            Printf.sprintf {|{"name":"set","method":"signed-find","query":"±?x+A","expect":{"consistency":"%s","coverage":"complete","answers":{"a*":"%s","b*":"%s"}}}|}
              consistency (sign va) (sign vb)] in
        with_temp program (fun source -> with_jsonl cases (fun tests ->
            let code,out=run_from "." ["test";"--json";source;tests] in
            check (code=0 && int_field "passed" (json out)=6) ("signs "^sa^", "^sb))) in
      List.iter (fun a -> List.iter (exercise a) states) states);
  test "test snapshots pin checked evidence separately from answers" (fun () ->
      let open Yojson.Safe.Util in
      let source=example_file "readers.tfl" and tests=example_file "readers.test.jsonl" in
      let code,raw,err=run_from_streams "." ["test";"--record";source;tests] in
      check (code=0 && err="" && raw=read_text (example_file "readers.snapshot.jsonl"))
        "versioned reader record changed";
      let run saved=run_from_streams "." ["test";"--json";"--snapshot";saved;source;tests] in
      with_jsonl raw (fun saved ->
          let code,out,err=run saved in
          check (code=0 && err="" && int_field "passed" (json out)=7) "snapshot replay";
          let original=json_records raw in
          let change row key value =
            let records=List.mapi (fun i r ->
                if row=i then `Assoc (List.map (fun (k,v) -> k,(if k=key then value else v)) (to_assoc r))
                else r) original in
            replace_file saved (String.concat "\n" (List.map Yojson.Safe.to_string records)^"\n") in
          let assert_failure row key value reason =
            change row key value;
            let code,out,err=run saved in
            let result=json out in
            let item=member "tests" result |> index (row-1) in
            check (code=1 && err="" && int_field "failed" result=1 &&
                   member "reason" item=`String reason &&
                   (member "snapshot_span" item |> member "start" |> member "line")=`Int (row+1))
              ("snapshot mutation missed "^reason) in
          let proof i=List.nth original i |> member "evidence" in
          List.iter (fun (key,value) ->
              change 7 key value;
              let code,out,err=run saved in
              let result=json out in
              let problem=match member "errors" result with `List xs -> xs | _ -> [] in
              check (code=2 && err="" && member "tests" result=`Null &&
                     (match problem with
                      | [p] -> member "source" p=`String saved && member "line" p=`Int 8 &&
                               member "source_line" p=`Null
                      | _ -> false))
                ("malformed snapshot field treated as a result: "^key))
            ["name",`Null; "method",`Bool true; "query",`List []; "max_work",`String "1";
             "max_work",`Int 0; "answer",`Null; "answer",`Assoc ["refusal",`String "lexical"];
             "answer",`Assoc ["answers",`Assoc []; "coverage",`String "complete"];
             "evidence",`Assoc []];
          let original_proof=proof 2 |> to_string in
          let altered_proof before after =
            let rec change : Yojson.Safe.t -> Yojson.Safe.t = function
              | x when x=before -> after
              | `List xs -> `List (List.map change xs)
              | `Assoc xs -> `Assoc (List.map (fun (k,v) -> k,change v) xs)
              | x -> x in
            let edited=json original_proof |> change |> Yojson.Safe.to_string in
            check (edited<>original_proof) "proof editing missed its target";
            edited in
          let forged=altered_proof (`List [`String "Fails";`Int 1]) (`List [`String "Fails";`Int 99]) in
          assert_failure 2 "evidence" (`String forged) "invalid_evidence";
          let code,human=run_from "." ["test";"--snapshot";saved;source;tests] in
          check (code=1 && contains human (saved^":3") && contains human "invalid_evidence"
                 && not (contains human forged)) "unlocated or exposed proof";
          assert_failure 2 "answer" (`String "no") "snapshot_answer_changed";
          assert_failure 2 "name" (`String "renamed") "snapshot_case_changed";
          assert_failure 2 "method" (`String "support") "snapshot_case_changed";
          assert_failure 2 "max_work" (`Int 7999999) "snapshot_case_changed";
          assert_failure 2 "query" (`String "±Ben*+Reader") "snapshot_case_changed";
          assert_failure 2 "evidence" (proof 3) "evidence_request_changed";
          assert_failure 2 "evidence" (`String (altered_proof (`Int 9600) (`Int 9601))) "evidence_changed";
          assert_failure 2 "evidence" (`String (altered_proof (`String "logibra-evidence-1")
                                                (`String "future"))) "incompatible_evidence";
          assert_failure 2 "evidence" `Null "invalid_evidence";
          assert_failure 7 "evidence" (proof 2) "invalid_evidence";
          let answer i=List.nth original i |> member "answer" |> to_assoc in
          let reorder (k,v) = if k="answers" then k,`Assoc (List.rev (to_assoc v)) else k,v in
          change 5 "answer" (`Assoc (List.rev_map reorder (answer 5)));
          let code,_,_=run saved in
          check (code=0) "object field order changed a saved answer";
          let reverse (k,v) = if k="unchecked" then k,`List (List.rev (to_list v)) else k,v in
          assert_failure 6 "answer" (`Assoc (List.map reverse (answer 6))) "snapshot_answer_changed";
          change 0 "source" (`String "-- different program");
          let code,out,_=run saved in
          check (code=1 && List.for_all (fun t -> member "reason" t=`String "snapshot_source_changed")
                   (json out |> member "tests" |> to_list)) "accepted stale source";
          change 0 "schema" (`String "unknown");
          let code,out,_=run saved in
          check (code=2 && member "tests" (json out)=`Null) "accepted incompatible snapshot";
          replace_file saved (raw^"{}\n");
          let code,out,_=run saved in
          check (code=2 && member "tests" (json out)=`Null) "ignored extra snapshot row"));
  test "record emits no prefix after a failed assertion or size limit" (fun () ->
      let cases=suite [
          {|{"name":"ok","method":"signed-consistency","expect":"consistent"}|};
          {|{"name":"bad","method":"signed-ask","query":"±a*+A","expect":"no"}|}] in
      with_jsonl cases (fun path -> with_temp "±a*+A" (fun source ->
          let code,out,err=run_from_streams "." ["test";"--record";source;path] in
          check (code=1 && out="" && contains err "wrong_verdict") "published failed fixture"));
      let cases=suite [{|{"name":"valid","method":"signed-consistency","expect":"consistent"}|}] in
      let source=String.concat "\n" (List.init 11 (fun _ -> "-- "^String.make 50000 'a')) in
      with_jsonl cases (fun path -> with_temp source (fun program ->
          let code,out,err=run_from_streams "." ["test";"--record";program;path] in
          check (code=2 && out="" && contains err "snapshot exceeds" &&
                 not (contains err "aaaaaaaaaa")) "oversized or leaked snapshot")));
  test "assertions cannot supply premises, introduce names or change subsequent tests" (fun () ->
      let open Yojson.Safe.Util in
      let cases=suite [
          "";{|   {"name":"±a*+A","method":"signed-ask","query":"±a*+A","expect":"yes"}|};
          {|{"name":"still open","method":"signed-ask","query":"±a*+A","expect":"open"}|};
          {|{"name":"not declared","method":"signed-ask","query":"±x*+A","expect":{"refusal":"name_resolution","where":"query"}}|};
          {|{"name":"unknown is not false","method":"support","query":"±a*+A","expect":"opposed-only"}|};
          {|{"name":"no new candidate","method":"signed-find","query":"±?who+A","expect":{"coverage":"complete","answers":{"a*":"open"}}}|};
          {|{"name":"limited","method":"signed-ask","query":"±a*+A","max_work":1,"expect":{"refusal":"resource_limit","where":"program"}}|};
          {|{"name":"wrong method","method":"signed-ask","query":"±a*+(Read+A)","expect":{"refusal":"lexical","where":"query"}}|}] in
      with_temp "@object a*\n@term A\n" (fun path -> with_jsonl cases (fun tests ->
          let code,out,err=run_from_streams "." ["test";"--json";path;tests] in
          let r=json out in
          let rows=member "tests" r |> to_list in
          check (code=1 && err="" && string_field "status" r="test-failed"
                 && int_field "failed" r=3 && int_field "passed" r=4
                 && List.map (member "reason") rows =
                    [`String "wrong_verdict";`Null;`Null;`String "wrong_support";`Null;`Null;`String "wrong_refusal"]
                 && int_field "line" (List.hd rows)=3 && int_field "column" (List.hd rows)=4 &&
                 member "actual" (List.hd rows)=`String "open") "self-support or mislabeled refusal";
          let status,human=run_from "." ["test";path;tests] in
          check (status=1 && contains human (tests^":3:4") && contains human "wrong_verdict" &&
                 contains human "4 passed, 3 failed") "unlocated failure")));
  test "refusals require the same class and input, and never substitute for an answer" (fun () ->
      let open Yojson.Safe.Util in
      let cases=suite [
          {|{"name":"valid","method":"signed-ask","query":"±Ada*+Reader","expect":{"refusal":"outside_fragment","where":"query"}}|};
          {|{"name":"outside","method":"signed-ask","query":"±Ada*+(Read+Book)","expect":"open"}|};
          {|{"name":"input","method":"signed-ask","query":"±Ada*+(Read+Book)","expect":{"refusal":"outside_fragment","where":"program"}}|};
          {|{"name":"location","method":"signed-ask","query":"±Ada*+(Read+Book)","expect":{"refusal":"outside_fragment","where":null}}|};
          {|{"name":"consistency","method":"signed-consistency","expect":"inconsistent"}|}] in
      with_jsonl cases (fun path ->
          let code,out,err=run_from_streams "." ["test";"--json";example_file "readers.tfl";path] in
          let r=json out in
          let rows=member "tests" r |> to_list in
          check (code=1 && err="" && int_field "failed" r=5 &&
                 List.map (member "reason") rows =
                   List.map (fun s -> `String s) ["expected_refusal";"unexpected_refusal";
                                                  "wrong_refusal";"wrong_refusal";"wrong_consistency"] &&
                 member "actual" (List.hd rows)=`String "yes" &&
                 (List.nth rows 1 |> member "actual" |> member "where")=`String "query")
            "accepted a refusal in place of an answer or attributed it to the wrong input"));
  test "test labels remain data in the terminal and preserve exact JSON spelling" (fun () ->
      let open Yojson.Safe.Util in
      let name="case\nPASS\027[2J\u{202E}txt" in
      let cases=suite [Printf.sprintf {|{"name":%s,"method":"signed-consistency","expect":"consistent"}|}
                         (Yojson.Safe.to_string (`String name))] in
      with_jsonl cases (fun path ->
          let args=[example_file "readers.tfl";path] in
          let code,out,err=run_from_streams "." ("test"::args) in
          check (code=0 && err="" && count_char out '\n'=2 &&
                 contains out {|case\x0APASS\x1B[2J\u{202E}txt|}) "unescaped human label";
          let code,out,_=run_from_streams "." ("test"::"--json"::args) in
          check (code=0 && (json out |> member "tests" |> index 0 |> member "name")=`String name)
            "the machine label was rewritten"));
  test "answer sets separate lost names, wrong signs, coverage and unchecked order" (fun () ->
      let open Yojson.Safe.Util in
      let row n tail=Printf.sprintf
          {|{"name":"case%d","method":"signed-find","query":"±?who+Reader","expect":%s}|} n tail in
      let cases=suite (List.mapi row [
          {|{"coverage":"complete","answers":{"Cal*":"open","Ada*":"yes","Ben*":"no"}}|};
          {|{"coverage":"complete","answers":{"Ada*":"yes","Cal*":"open"}}|};
          {|{"coverage":"complete","answers":{"Ada*":"yes","Ben*":"no","Cal*":"open","Dee*":"yes"}}|};
          {|{"coverage":"complete","answers":{"Ada*":"yes","Ben*":"no","Cal*":"no"}}|};
          {|{"coverage":"complete","answers":{"Ada*":"yes","Ben*":"no","Cal*":"open"}},"max_work":20000|};
          {|{"coverage":"work_limit","answers":{"Ada*":"yes"},"unchecked":["Cal*","Ben*"]},"max_work":20000|};
          {|{"coverage":"complete","consistency":"inconsistent","answers":{}}|}]) in
      with_temp "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff\n" (fun path ->
          with_jsonl cases (fun tests ->
              let code,out=run_from "." ["test";path;tests;"--json"] in
              check (code=1 && (json out |> member "tests" |> to_list |> List.map (member "reason"))=
                     [`Null;`String "unexpected_binding";`String "missing_binding";`String "wrong_binding";
                      `String "wrong_coverage";`String "wrong_unchecked";`String "wrong_consistency"])
                "collapsed set failure")) );
  test "malformed suite and snapshot bytes retain locations without printing the line" (fun () ->
      let open Yojson.Safe.Util in
      let source=example_file "readers.tfl" and tests=example_file "readers.test.jsonl" in
      with_jsonl " \nprivate line\255\n" (fun path ->
          List.iter (fun args ->
              let code,out,err=run_from_streams "." ("test"::"--json"::args) in
              let e=json out |> member "errors" |> index 0 in
              check (code=2 && err="" && member "source_line" e=`Null && member "line" e=`Int 2
                     && member "source" e=`String path && not (contains out "private line"))
                "machine diagnostic exposed input or lost location";
              let code,human=run_from "." ("test"::args) in
              check (code=2 && contains human (path^":2:") && not (contains human "private line"))
                "human diagnostic exposed input or lost location")
            [[source;path];["--snapshot";path;source;tests]]));
  test "blank names cannot label a test, a checked answer or an unchecked name" (fun () ->
      let open Yojson.Safe.Util in
      let run record =
        with_jsonl (suite [record]) (fun tests ->
            run_from "." ["test";"--json";example_file "readers.tfl";tests]) in
      let consistency name=Printf.sprintf
          {|{"name":"%s","method":"signed-consistency","expect":"consistent"}|} name in
      List.iter (fun blank ->
          List.iter (fun line ->
              let code,out=run line in
              check (code=2 && member "tests" (json out)=`Null)
                "a whitespace-only name was accepted")
            [consistency blank;
             Printf.sprintf {|{"name":"set","method":"signed-find","query":"±?x+Reader","expect":{"coverage":"complete","answers":{"%s":"yes"}}}|} blank;
             Printf.sprintf {|{"name":"set","method":"signed-find","query":"±?x+Reader","expect":{"coverage":"work_limit","answers":{},"unchecked":["%s"]}}|} blank])
        [{|\u000b|};{|\u00a0|};{| \u3000\t\u2028|}];
      let label=" \u{3000}読者 " in
      let code,out=run (consistency label) in
      check (code=0 && (json out |> member "tests" |> index 0 |> member "name")=`String label)
        "a nonblank label lost its exact spelling");
  test "test rejects invalid declarations and limits atomically" (fun () ->
      let open Yojson.Safe.Util in
      let valid={|{"name":"ok","method":"signed-consistency","expect":"consistent"}|} in
      with_temp "±a*+A\n" (fun path ->
          let invalid input =
            with_jsonl input (fun tests ->
                let code,out,err=run_from_streams "." ["test";"--json";path;tests] in
                let r=json out in
                check (code=2 && err="" && not (bool_field "ok" r) && member "tests" r=`Null
                       && (member "errors" r |> index 0 |> member "source")=`String tests)
                  "partial or successful run of invalid suite") in
          List.iter (fun line -> invalid (suite [valid;line])) [
            valid;valid^" // ignored";"{";"\255";String.make 80 '[';
            {|{name:"bad","method":"signed-consistency","expect":"consistent"}|};
            {|{"name":"x","method":"signed-ask","query":"±a*+A","expect":"yes","expect":"no"}|};
            {|{"name":"x","method":"support","query":"±a*+A","premises":["±a*+A"],"expect":"both"}|};
            {|{"name":"x","method":"signed-consistency","expect":{"refusal":"internal","where":null}}|};
            {|{"name":"x","method":"signed-find","query":"±?x+A","expect":{"coverage":"work_limit","answers":{"a*":"yes"},"unchecked":["a*"]}}|};
            {|{"name":"x","method":"signed-find","query":"±?x+A","expect":{"coverage":"complete","answers":{"a*":"yes","a*":"no"}}}|}];
          invalid (suite []); invalid {|{"schema":"future"}|};
          invalid ("\012" ^ suite [valid]); invalid (suite [valid ^ "\012"]);
          invalid (suite ["\012";valid]);
          invalid (suite (List.init 17 (fun i -> Printf.sprintf
              {|{"name":"%d","method":"signed-consistency","expect":"consistent"}|} i)));
          invalid (String.make 1048577 ' ')));
  test "suite limits include the endpoint and fail before reporting any cases" (fun () ->
      let open Yojson.Safe.Util in
      let case name work=Printf.sprintf
          {|{"name":"%s","method":"signed-consistency","max_work":%d,"expect":"consistent"}|} name work in
      let valid=suite [case "ok" 8000000] in
      with_temp "±a*+A" (fun source ->
          let check_input label text expected =
            with_jsonl text (fun path ->
                let code,out,err=run_from_streams "." ["test";"--json";source;path] in
                let result=json out in
                let observed=match code with
                  | 0 -> "pass" | 1 -> "mismatch"
                  | 2 when member "tests" result=`Null ->
                      member "errors" result |> index 0 |> string_field "class"
                  | _ -> "unexpected status "^string_of_int code in
                check (observed=expected && err="") (label^" returned "^observed)) in
          List.iter (fun delta ->
              let label name=name^" delta "^string_of_int delta in
              let limit success=if delta>0 then "resource_limit" else success in
              check_input (label "bytes") (valid^String.make (1048576+delta-String.length valid) ' ') (limit "pass");
              check_input (label "lines") (valid^String.make (9998+delta) '\n') (limit "pass");
              check_input (label "name") (suite [case ("é"^String.make (254+delta) 'a') 8000000]) (limit "pass");
              check_input (label "cases")
                (suite (List.init (128+delta) (fun i -> case (string_of_int i) 100000))) (limit "pass");
              check_input (label "maximum") (suite [case "ceiling" (8000000+delta)])
                (if delta>0 then "syntactic" else "pass");
              check_input (label "minimum") (suite [case "floor" (1+delta)])
                (if delta<0 then "syntactic" else "mismatch");
              let full=List.init 15 (fun i -> case (string_of_int i) 8000000) in
              check_input (label "reserved work")
                (suite (full @ [case "x" 4000000;case "y" (4000000+delta)])) (limit "pass");
              (* Arrays are never declarations. Only excessive depth should be a resource error. *)
              check_input (label "depth") (suite [String.make (8+delta) '['^String.make (8+delta) ']'])
                (limit "syntactic");
              let names=List.init (32768+delta) (fun i -> Printf.sprintf {|"a%d*"|} i) in
              let scan fields=suite [Printf.sprintf
                  {|{"name":"scan","method":"signed-find","query":"±?who+A","expect":{%s}}|} fields] in
              let checked=String.concat "," (List.map (fun k -> k^{|:"yes"|}) names) in
              check_input (label "checked") (scan ({|"coverage":"complete","answers":{|}^checked^"}"))
                (limit "mismatch");
              check_input (label "unchecked") (scan ({|"coverage":"work_limit","answers":{},"unchecked":[|}^
                                                    String.concat "," names^"]")) (limit "mismatch"))
            [-1;0;1]));
  test "snapshot size counts each newline and never publishes a truncated proof" (fun () ->
      let source n=String.concat "" (List.init 10 (fun i ->
          "-- "^String.make (n/10 + if i<n mod 10 then 1 else 0) 'a'^"\n")) in
      let record name padding =
        let cases=suite [Printf.sprintf
            {|{"name":"%s","method":"signed-consistency","expect":"consistent"}|} name] in
        with_temp (source padding) (fun program -> with_jsonl cases (fun tests ->
            run_from_streams "." ["test";"--record";program;tests])) in
      let code,raw,_=record "x" 0 in
      check (code=0) "empty comments";
      (* Each added comment byte occurs in both the header and the evidence.
         The case name occurs only once, so it can fill an odd final byte. *)
      List.iter (fun size ->
          let extra=size-String.length raw in
          let code,out,err=record (if extra mod 2=0 then "x" else "xx") (extra/2) in
          check (if size<=1048576 then code=0 && String.length out=size && err=""
                 else code=2 && out="" && contains err "snapshot exceeds")
            ("record length "^string_of_int size)) [1048575;1048576;1048577]);
  test "the combined case display cap includes unchecked names and stops the report" (fun () ->
      (* The long name expands to two bytes per backslash in each of the
         two displays. Every scan stops before checking that candidate. *)
      let program="@object \""^String.make 65000 '\\'^"\"*\n@term A\n" in
      let cases=suite (List.init 33 (fun i -> Printf.sprintf
          {|{"name":"%d","method":"signed-find","query":"±?x+A","max_work":2000000,"expect":{"coverage":"complete","answers":{}}}|} i)) in
      with_temp program (fun source -> with_jsonl cases (fun tests ->
          let code,out,err=run_from_streams "." ["test";"--json";source;tests] in
          let open Yojson.Safe.Util in
          let r=json out in
          check (code=2 && err="" && member "tests" r=`Null &&
                 (member "errors" r |> index 0 |> member "class")=`String "resource_limit" &&
                 contains out "display limit") "emitted an over-limit or partial report")));
  test "public outcome classes have stable exit statuses" (fun () ->
      check (Command_status.exit_code Success = 0) "success";
      check (Command_status.exit_code Non_entailment = 1) "non-entailment";
      check (Command_status.exit_code Input_failure = 2) "input failure";
      check (Command_status.exit_code Incomplete_search = 3) "incomplete";
      check (Command_status.exit_code Internal_failure = 4) "internal";
      check (Command_status.exit_code Conflict = 5) "checked conflict";
      let unexpected =
        match Command_status.protect (fun () -> failwith "probe") with
        | Error failure -> failure
        | Ok _ -> failwith "an unexpected exception escaped its boundary"
      in
      check
        (unexpected.status = Internal_failure)
        "an unexpected exception retains internal-failure classification";
      check
        (contains unexpected.message "probe")
        "the unexpected exception remains diagnosable");
  test "checked file and REPL replies carry exactly the runtime evidence"
    (fun () ->
      List.iter
        (fun (source, question, verdict, code) ->
          with_temp source (fun path ->
              let dir = Filename.dirname path in
              let program = result_or_fail "compile" (Tfl.Runtime.compile source) in
              let expected =
                Tfl.Runtime.ask program question |> result_or_fail "ask"
                |> Runtime_json.ask_fields
              in
              let status, text, err =
                run_from_streams dir [ "ask"; path; question ]
              in
              check (status = code && err = "" && String.starts_with ~prefix:verdict text)
                "human checked answer";
              check (contains text "atomic-0.1" && contains text ("Query " ^ question) &&
                     contains text (if code = 5 then "Both sides skipped" else "Contradictory "))
                "missing check summary";
              let status, output, err =
                run_from_streams dir [ "--json"; "ask"; path; question ]
              in
              let record = json output in
              check (status = code && int_field "exit_status" record = code && err = "")
                "checked file exit";
              check_eq (string_field "schema" record) "tfl-cli-0.1";
              check_eq (string_field "operation" record) "ask";
              check (bool_field "ok" record) "logical result must be a success record";
              check_json_fields "checked file" record expected;
              let status, output, err =
                run_from_input_streams dir [ "repl"; path; "--json" ]
                  ("ask +Missing+Missing\nask " ^ question ^ "\nquit\n")
              in
              check (status = 0 && err = "") "checked REPL exit";
              match json_records output with
              | [ _; refused; answer; _ ] ->
                  check (int_field "command_exit_status" refused = 2 &&
                         not (List.mem_assoc "answer" (Yojson.Safe.Util.to_assoc refused)))
                    "unknown atom produced a result";
                  check_eq (string_field "schema" answer) "tfl-repl-0.1";
                  check_eq (string_field "operation" answer) "ask";
                  check_eq (string_field "command_status" answer) (string_field "status" record);
                  check (int_field "command_exit_status" answer = code) "command status";
                  check_json_fields "checked REPL" answer expected
              | _ -> failwith "lost checked REPL reply"))
        [ ("−A+B\n±a*+A", "±a*+B", "yes", 0);
          ("−A−B\n±a*+A", "±a*+B", "no", 1);
          ("−A+B\n±a*+B", "±a*+A", "open", 1);
          ("±a*+A\n±a*−A\n−Z+Z", "+Z+Z", "conflict", 5);
          ("−(−a*)+b*\n+X+Y\n+X−Y", "−(−X)+X", "yes", 0) ]);
  test "file and REPL signed operations preserve the complete checked reports"
    (fun () ->
      let module S = Tfl.Runtime.Signed in
      let exercise ?(summaries = []) path command args interactive code first expected =
        let dir = Filename.dirname path in
        let validate field record =
          check (bool_field "ok" record && int_field field record = code) command;
          check_eq (string_field "operation" record) command;
          check_json_fields command record expected
        in
        let status, text, err = run_from_streams dir (command :: args) in
        check (status = code && err = "" && String.starts_with ~prefix:first text &&
               contains text "signed-terms-0.1") ("human " ^ command);
        List.iter (fun summary -> check (contains text summary) summary) summaries;
        let status, output, err = run_from_streams dir ("--json" :: command :: args) in
        check (status = code && err = "") ("file " ^ command);
        validate "exit_status" (json output);
        let status, output, err =
          run_from_input_streams dir [ "repl"; path; "--json" ]
            ("signed-ask +Missing+Missing\n" ^ command ^ interactive ^ "\nquit\n")
        in
        check (status = 0 && err = "") "REPL exit";
        match json_records output with
        | [ _; refused; answer; _ ] ->
            check (int_field "command_exit_status" refused = 2 &&
                   not (List.mem_assoc "answer" (Yojson.Safe.Util.to_assoc refused)))
              "unknown atom gave an answer";
            validate "command_exit_status" answer
        | _ -> failwith ("missing signed reply for " ^ command)
      in
      List.iter (fun (source, q, code, verdict) ->
          with_temp source (fun path ->
              let k = result_or_fail "compile" (Tfl.Runtime.compile source) in
              exercise path "signed-ask" [ path; q ] (" " ^ q) code verdict
                (S.ask k q |> result_or_fail "ask" |> Runtime_json.signed_ask_fields);
              exercise path "signed-consistency" [ path ] "" 0
                (if code = 5 then "inconsistent" else "consistent")
                (S.consistency k |> result_or_fail "consistency"
                 |> Runtime_json.signed_consistency_fields)))
        [ ("−X+(+Y+Z)", "−X+Y", 0, "yes");
          ("−X−(+Y+Z)", "−X−Y", 1, "open");
          ("+A+B\n+A+C", "+A+(+B+C)", 1, "open");
          ("+A+B\n−A+C", "+A+(+B+C)", 0, "yes");
          ("±Ada*+(+Reader−Staff)", "±Ada*+Reader", 0, "yes");
          ("±Ada*+(+Reader−Staff)", "±Ada*−Staff", 0, "yes");
          ("±s*+t*\n−D+(+A−s*)", "−D+(+A−t*)", 0, "yes");
          ("±s*+A\n±t*+A", "±s*+t*", 1, "open");
          ("±Ada*+(+Reader−Staff)", "±Ada*+Staff", 1, "no");
          ("±Ada*+(+Reader−Staff)\n±Ada*+Staff", "±Ada*+Reader", 5, "conflict") ];
      (* Comparison is independent even when the loaded file is outside
         the signed fragment. A quoted delimiter is part of a name. *)
      with_temp "+A¹+B" (fun path ->
          let left = "−A+(+B+C)" and right = "−A+B" in
          exercise ~summaries:[ "Left implies right — established";
                                "Right implies left — disagree (model with 1 individual)" ]
            path "signed-equivalence" [ left; right ] (" " ^ left ^ " <=> " ^ right)
            1 "not equivalent"
            (S.equivalent ~left ~right () |> result_or_fail "comparison"
             |> Runtime_json.signed_equivalence_fields);
          List.iter (fun (left, right, code) ->
              exercise path "signed-equivalence" [ left; right ] (" " ^ left ^ " <=> " ^ right)
                code (if code = 0 then "equivalent" else "not equivalent")
                (S.equivalent ~left ~right () |> result_or_fail "comparison"
                 |> Runtime_json.signed_equivalence_fields))
            [ ("+a+a", "−(−a)+a", 1);
              ("−D+(+A+(+B−C))", "−D+(+A+B−C)", 0);
              ("−\"a<=>b\"+C", "−\"a<=>b\"+C", 0) ]));
  test "signed input errors retain their source and allow another command"
    (fun () ->
      with_temp "−A+B\n\n  −A+(+B+(R+C))" (fun path ->
          let dir = Filename.dirname path in
          let status, out, err =
            run_from_input_streams dir [ "--json"; "repl"; path ]
              "signed-ask −A+B\nsigned-consistency\nsigned-consistency A\nsigned-ask\nsigned-equivalence +A+A <=>\nsigned-equivalence +A+A <=> +A+\nsigned-equivalence +A+A <=> +A+A\nquit\n"
          in
          check (status = 0 && err = "") "signed error ended session";
          let refused kind r =
            let open Yojson.Safe.Util in
            check (int_field "command_exit_status" r = 2 && not (bool_field "ok" r)
                   && not (List.mem_assoc "answer" (to_assoc r))) "partial answer";
            let e = member "errors" r |> index 0 in
            check_eq (string_field "class" e) kind;
            e
          in
          match json_records out with
          | [ _; ask; consistency; extra; missing; partial; right; valid; _ ] ->
              List.iter (fun r ->
                  let e = refused "outside_fragment" r in
                  check_eq (string_field "source" e) path;
                  check (int_field "line" e = 3 && int_field "column" e = 3)
                    "wrong offending premise") [ ask; consistency ];
              List.iter (fun r -> ignore (refused "usage" r)) [ extra; missing; partial ];
              check_eq (string_field "source" (refused "syntactic" right)) "right";
              check (int_field "command_exit_status" valid = 0) "lost next comparison"
          | _ -> failwith "lost signed REPL reply"));
  test "a proof before exhaustion never leaks a verdict and the next ask works"
    (fun () ->
      (* For 110 predicates the base model and a local refutation fit.
         The second model fits alone but exceeds the remaining work. *)
      let source =
        "+X0+X0" :: List.init 110 (fun i -> Printf.sprintf "−X%d+X%d" i i)
        |> String.concat "\n"
      in
      with_temp source (fun path ->
          let dir = Filename.dirname path in
          let status, output, err =
            run_from_input_streams dir [ "repl"; path; "--json" ]
              "ask +X0+X0\nask −X0+X0\nquit\n"
          in
          check (status = 0 && err = "") "session died";
          match json_records output with
          | [ _; refused; recovery; _ ] ->
              let open Yojson.Safe.Util in
              let failure = member "errors" refused |> index 0 in
              check_eq (string_field "class" failure) "resource_limit";
              check (int_field "command_exit_status" refused = 2 &&
                     not (List.mem_assoc "answer" (to_assoc refused)))
                "partial answer returned";
              check_eq (string_field "verdict" (member "answer" recovery)) "yes"
          | _ -> failwith "missing recovery reply"));
  test "malformed argument and REPL bytes cannot match valid quoted atoms"
    (fun () ->
      with_temp "+A+\"�\"" (fun path ->
          let dir = Filename.dirname path in
          let q = "+A+\"\xff\"" in
          let status, stdout, stderr = run_from_streams dir [ "ask"; path; q ] in
          check (status = 2 && stdout = "" && contains stderr "lexical" &&
                 contains stderr "\\xFF") "argument must fail visibly";
          let status, out, err =
            run_from_input_streams dir [ "--json"; "repl"; path ]
              ("ask " ^ q ^ "\nask +A+\"�\"\nquit\n")
          in
          check (status = 0 && err = "") "bad argument ended session";
          match json_records out with
          | [ _; refusal; valid; _ ] ->
              check (int_field "command_exit_status" refusal = 2) "accepted bad bytes";
              check (int_field "command_exit_status" valid = 0) "valid atom lost"
          | _ -> failwith "missing REPL record"));
  test "checked diagnostics distinguish incompatible files from unknown query atoms"
    (fun () ->
      let probe program question kind in_file =
        with_temp program (fun path ->
            let dir = Filename.dirname path in
            let status, text, err =
              run_from_streams dir [ "ask"; path; question; "--json" ]
            in
            let record = json text in
            let failure = Yojson.Safe.Util.(member "errors" record |> index 0) in
            check (status = 2 && err = "" && not (bool_field "ok" record))
              "checked input error";
            check_eq (string_field "class" failure) kind;
            check_eq (string_field "source" failure) (if in_file then path else "query");
            check (int_field "line" failure = (if in_file then 3 else 1)
                   && int_field "column" failure = 3) "wrong span";
            let status, text, err = run_from_streams dir [ "ask"; path; question ] in
            check (status = 2 && text = "" && contains err kind && contains err "^")
              "missing human diagnostic")
      in
      probe "−A+B\n\n  +C¹+D" "−A+B" "outside_fragment" true;
      probe "−A+B" "  ±n*+A" "name_resolution" false);
  test "an installed-style tfl command checks a file outside the repository"
    (fun () ->
      with_temp "　±Socrates*+Man\n−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let status, output = run_from directory [ "check"; file ] in
          check (status = 0) "human check exit";
          check (contains output "OK (2 statements)") "human check output";
          let status, output = run_from directory [ "check"; "--json"; file ] in
          let response = json output in
          check
            (status = 0 && int_field "exit_status" response = 0)
            "JSON check exit";
          check_eq (string_field "schema" response) "tfl-cli-0.1";
          let statements =
            Yojson.Safe.Util.member "statements" response
            |> Yojson.Safe.Util.to_list
          in
          check (List.length statements = 2) "two statement records";
          let first = List.hd statements in
          check
            (Yojson.Safe.Util.member "column" first = `Int 2)
            "machine location uses a code-point column";
          check_eq (string_field "source_path" first) file;
          check_eq (string_field "source_line" first) "　±Socrates*+Man";
          let start =
            Yojson.Safe.Util.member "span" first
            |> Yojson.Safe.Util.member "start"
          and finish =
            Yojson.Safe.Util.member "span" first
            |> Yojson.Safe.Util.member "end"
          in
          check
            (Yojson.Safe.Util.member "codepoint_offset" start = `Int 1
            && Yojson.Safe.Util.member "column" start = `Int 2
            && Yojson.Safe.Util.member "column" finish = `Int 16)
            "the statement JSON carries a half-open code-point span"));
  test "terminal fallback keeps prompts and interrupt recovery" (fun () ->
      let choose ~json ~term ~stdin_is_terminal ~stdout_is_terminal =
        Repl_input.choose_input_mode ~json ~term ~stdin_is_terminal
          ~stdout_is_terminal
      in
      check
        (choose ~json:false ~term:(Some "dumb") ~stdin_is_terminal:true
           ~stdout_is_terminal:true
        = Repl_input.Plain_terminal)
        "a dumb terminal uses the interactive plain reader";
      check
        (choose ~json:false ~term:(Some "xterm") ~stdin_is_terminal:true
           ~stdout_is_terminal:true
        = Repl_input.Editing_terminal)
        "a capable terminal uses the history editor";
      check
        (choose ~json:false ~term:(Some "xterm") ~stdin_is_terminal:false
           ~stdout_is_terminal:true
        = Repl_input.Piped)
        "redirected input stays non-interactive";
      check
        (choose ~json:true ~term:(Some "xterm") ~stdin_is_terminal:true
           ~stdout_is_terminal:true
        = Repl_input.Piped)
        "JSON sessions remain non-interactive";
      let input_read, input_write = Unix.pipe ~cloexec:true ()
      and output_read, output_write = Unix.pipe ~cloexec:true () in
      match Unix.fork () with
      | 0 ->
          Unix.close input_write;
          Unix.close output_read;
          Unix.dup2 input_read Unix.stdin;
          Unix.dup2 output_write Unix.stdout;
          Unix.close input_read;
          Unix.close output_write;
          let result =
            Repl_input.read_line (Repl_input.create_history ())
              ~mode:Repl_input.Plain_terminal ~prompt:"tfl> "
              ~display:(fun text -> text)
          in
          print_endline
            (match result with
            | Repl_input.Interrupted -> "interrupted"
            | Repl_input.End_of_input -> "end-of-input"
            | Repl_input.Line _ -> "line"
            | Repl_input.Line_too_long -> "line-too-long"
            | Repl_input.Display_limit -> "display-limit");
          flush stdout;
          Unix._exit 0
      | pid ->
          Unix.close input_read;
          Unix.close output_write;
          check_eq (read_exact output_read 5) "tfl> ";
          Unix.kill pid Sys.sigint;
          let readable, _, _ = Unix.select [ output_read ] [] [] 2.0 in
          Unix.close input_write;
          let remainder = read_all output_read (Buffer.create 32) in
          let _, process_status = Unix.waitpid [] pid in
          Unix.close output_read;
          check (readable <> []) "the interrupted reader responds promptly";
          check
            (process_exit_code process_status = 0)
            "the fallback reader survives SIGINT";
          check
            (contains remainder "interrupted")
            "SIGINT returns an interrupted input result");
  test "terminal redraw restores the saved prompt origin" (fun () ->
      check_eq (Repl_input.prompt_text "tfl> ") "\0277tfl> ";
      check_eq
        (Repl_input.refresh_text ~prompt:"tfl> "
           ~display:(fun text -> text)
           "abcdefghijklmnopqrs")
        "\0278\027[Jtfl> abcdefghijklmnopqrs");
  test "the editing reader wires redraw, line results, and history" (fun () ->
      let output, report = run_editing_reader "ab\127\nnext\n" in
      check_eq output "\0277tfl> ab\0278\027[Jtfl> a\n";
      let result = Yojson.Safe.Util.member "result" report
      and next = Yojson.Safe.Util.member "next" report in
      check_eq (string_field "kind" result) "line";
      check_eq (string_field "line" result) "a";
      check_eq (string_field "kind" next) "line";
      check_eq (string_field "line" next) "next";
      check
        (Yojson.Safe.Util.member "history" report = `List [ `String "a" ])
        "the submitted editing line reaches history";
      check
        (int_field "history_bytes" report = 1)
        "the editing read accounts for retained history bytes";
      check
        (bool_field "entered_terminal_scope" report)
        "the editing path enters the terminal-management scope");
  test "the editing reader wires both history arrows and draft restoration"
    (fun () ->
      let output, report =
        run_editing_reader ~history_entries:[ "one"; "two" ]
          "draft\027[A\027[B\nnext\n"
      in
      check_eq output
        "\0277tfl> draft\0278\027[Jtfl> two\0278\027[Jtfl> draft\n";
      let result = Yojson.Safe.Util.member "result" report
      and next = Yojson.Safe.Util.member "next" report in
      check_eq (string_field "kind" result) "line";
      check_eq (string_field "line" result) "draft";
      check_eq (string_field "kind" next) "line";
      check_eq (string_field "line" next) "next";
      check
        (Yojson.Safe.Util.member "history" report
        = `List [ `String "one"; `String "two"; `String "draft" ])
        "history arrows return to the draft before submission";
      check
        (int_field "history_bytes" report = 11)
        "history accounting includes the restored draft");
  test "terminal rendering has a strict per-line output budget" (fun () ->
      let budget = Repl_input.create_output_budget ~limit:8 () in
      check (Repl_input.reserve_output budget 3) "first write fits";
      check (budget.used = 3) "accepted output is charged";
      check
        (not (Repl_input.reserve_output budget 6))
        "a write crossing the limit is refused atomically";
      check (budget.used = 3) "a refused write consumes no budget";
      check (Repl_input.reserve_output budget 5) "the exact remainder fits";
      check (budget.used = 8) "the budget has an exact ceiling");
  test "the editing reader enforces its budget and drains only that line"
    (fun () ->
      let output, report =
        run_editing_reader ~output_limit:23 "abcd\127forbidden\nnext\n"
      in
      check_eq output "\0277tfl> abcd\n";
      let result = Yojson.Safe.Util.member "result" report
      and next = Yojson.Safe.Util.member "next" report in
      check_eq (string_field "kind" result) "display-limit";
      check_eq (string_field "kind" next) "line";
      check_eq (string_field "line" next) "next";
      check
        (Yojson.Safe.Util.member "history" report = `List [])
        "a refused display line is not retained in history";
      check
        (int_field "history_bytes" report = 0)
        "a refused display line consumes no history bytes");
  test "an oversized terminal edit can return below the limit" (fun () ->
      let editor = Repl_input.create_editor_buffer ~limit:3 () in
      check (Repl_input.append_editor_byte editor 0x61) "first byte accepted";
      check (Repl_input.append_editor_byte editor 0x62) "second byte accepted";
      check (Repl_input.append_editor_byte editor 0x63) "limit byte accepted";
      check
        (not (Repl_input.append_editor_byte editor 0x64))
        "the byte beyond the limit is refused";
      check
        (Repl_input.editor_result editor = Repl_input.Line_too_long)
        "an uncorrected overflow is rejected";
      Repl_input.erase_editor_code_point editor;
      check
        (Repl_input.editor_result editor = Repl_input.Line "ab")
        "Backspace restores an acceptable edited line");
  test "interactive history is bounded and navigable without a runtime package"
    (fun () ->
      let history = Repl_input.create_history ~capacity:3 () in
      List.iter
        (Repl_input.remember history)
        [ "one"; "two"; "two"; "three"; "four" ];
      check
        (history.entries = [ "two"; "three"; "four" ])
        "history retains the newest bounded entries and removes adjacent \
         duplicates";
      let navigation = Repl_input.create_navigation () in
      check_eq (Repl_input.older history navigation "draft") "four";
      check_eq (Repl_input.older history navigation "four") "three";
      check_eq (Repl_input.older history navigation "three") "two";
      check_eq (Repl_input.older history navigation "two") "two";
      check_eq (Repl_input.newer history navigation "two") "three";
      check_eq (Repl_input.newer history navigation "three") "four";
      check_eq (Repl_input.newer history navigation "four") "draft");
  test "history is editing-only and bounded by total bytes" (fun () ->
      let history = Repl_input.create_history ~byte_capacity:7 () in
      let retain mode line =
        Repl_input.remember_result history ~mode (Repl_input.Line line)
      in
      retain Repl_input.Piped "secret";
      retain Repl_input.Plain_terminal "plain";
      check (history.entries = []) "non-editing input is not retained";
      retain Repl_input.Editing_terminal "abc";
      retain Repl_input.Editing_terminal "def";
      retain Repl_input.Editing_terminal "ghij";
      check
        (history.entries = [ "def"; "ghij" ] && history.bytes = 7)
        "oldest entries leave when the byte budget is crossed";
      retain Repl_input.Editing_terminal "12345678";
      check
        (history.entries = [ "def"; "ghij" ] && history.bytes = 7)
        "one over-budget entry cannot evict usable history");
  test "the non-interactive human transcript recovers from malformed input"
    (fun () ->
      with_temp "±Socrates*+Man\n−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let transcript =
            String.concat "\n"
              [
                "help";
                "query +oops(";
                "query ±Socrates*+Mortal";
                "consistency";
                "equivalence −Dog+Mammal <=> −(−Mammal)+(−Dog)";
                "quit";
                "";
              ]
          in
          let status, stdout, stderr =
            run_from_input_streams directory [ "repl"; file ] transcript
          in
          check (status = 0) "handled command failures do not fail the session";
          check (stderr = "")
            ("the human dialogue stays on standard output; stderr was "
           ^ String.escaped stderr);
          List.iter
            (fun fragment ->
              check (contains stdout fragment) ("transcript has " ^ fragment))
            [
              "Loaded";
              "Interactive commands:";
              "syntactic";
              "yes — the query follows";
              "consistent";
              "equivalent — the propositions are equivalent";
              "Goodbye.";
            ];
          check
            (not (contains stdout "tfl>"))
            "a pipe receives records without terminal prompts"));
  test "equivalence delimiters ignore quoted names and bare-name primes"
    (fun () ->
      with_temp "−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let transcript =
            String.concat "\n"
              [
                "equivalence +\"a<=>b\"+P <=> +\"a<=>b\"+P";
                "equivalence +A\"+P <=> +A\"+P";
                "quit";
                "";
              ]
          in
          let status, stdout, stderr =
            run_from_input_streams directory [ "repl"; "--json"; file ]
              transcript
          in
          let records = json_records stdout in
          check (status = 0 && stderr = "") "quoted delimiter session exit";
          check (List.length records = 4) "ready, two results, and quit";
          List.iter
            (fun record ->
              check_eq (string_field "operation" record) "equivalence";
              check (bool_field "equivalent" record) "reflexive equivalence")
            [ List.nth records 1; List.nth records 2 ]));
  test "many equivalence delimiters are rejected in bounded time" (fun () ->
      with_temp "−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let transcript = Buffer.create 40_032 in
          Buffer.add_string transcript "equivalence ";
          for _ = 1 to 10_000 do
            Buffer.add_string transcript "<=>"
          done;
          Buffer.add_string transcript "\nquit\n";
          let started = Unix.gettimeofday () in
          let status, stdout, stderr =
            run_from_input_streams directory [ "repl"; "--json"; file ]
              (Buffer.contents transcript)
          in
          let elapsed = Unix.gettimeofday () -. started in
          let records = json_records stdout in
          check (status = 0 && stderr = "") "ambiguous delimiter session exit";
          check
            (List.length records = 3)
            "ready, bounded failure, and quit are emitted";
          let failure = List.nth records 1 in
          check
            (not (bool_field "ok" failure))
            "many delimiters remain a handled input failure";
          check (elapsed < 5.0)
            (Printf.sprintf
               "40 KB of delimiters is rejected promptly (observed %.3fs)"
               elapsed)));
  test "end-of-input closes an initialized JSON session cleanly" (fun () ->
      with_temp "−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let status, stdout, stderr =
            run_from_input_streams directory [ "repl"; "--json"; file ] ""
          in
          let records = json_records stdout in
          check (status = 0) "end-of-input is a successful session exit";
          check (stderr = "") "JSON end-of-input leaves standard error empty";
          check (List.length records = 2) "ready and quit are the only records";
          check_eq (string_field "operation" (List.hd records)) "ready";
          let quit = List.hd (List.tl records) in
          check_eq (string_field "operation" quit) "quit";
          check_eq (string_field "reason" quit) "end-of-input";
          let status, stdout, stderr =
            run_from_input_streams directory [ "repl"; "--json"; file ]
              "consistency"
          in
          let records = json_records stdout in
          check (status = 0) "an unterminated final command is processed";
          check (stderr = "") "unterminated JSON input leaves stderr empty";
          check (List.length records = 3) "ready, result, and quit are emitted";
          check_eq
            (string_field "operation" (List.hd (List.tl records)))
            "consistency";
          let quit = List.hd (List.tl (List.tl records)) in
          check_eq (string_field "reason" quit) "end-of-input"));
  test "the offline named example, partial work, conflict and reload agree" (fun () ->
      let open Yojson.Safe.Util in
      let example = if Sys.file_exists "../examples/readers.tfl" then "../examples/readers.tfl"
                    else "examples/readers.tfl" in
      let file = open_in_bin example in
      let source = Fun.protect ~finally:(fun () -> close_in file)
          (fun () -> really_input_string file (in_channel_length file)) in
      with_temp source (fun path ->
          let dir = Filename.dirname path and query = "±?who+Reader" in
          let run args = run_from_streams dir ("signed-find" :: args @ [path; query]) in
          let status, human, err = run ["--max-work"; "20000"] in
          check (status = 3 && err = "" && contains human "partial coverage"
                 && contains human "1 of 3 names checked" && contains human "yes  Ada* (1:2)"
                 && contains human "unchecked  Ben*" && contains human "unchecked  Cal*")
            "partial human output";
          let file_result args code =
            let status, out, err = run ("--json" :: args) in
            check (status = code && err = "" && int_field "exit_status" (json out) = code)
              "named command status";
            member "answer" (json out)
          in
          let full = file_result [] 0 and partial = file_result ["--max-work";"20000"] 3 in
          let verdicts result =
            member "rows" result |> to_list
            |> List.map (fun row -> member "evidence" row |> string_field "verdict")
          in
          check (verdicts full = ["yes";"no";"open"] && verdicts partial = ["yes"])
            "wrong named classifications";
          let session = start_session dir ["repl";"--json";path] in
          let command line = send session line; event session in
          let ask q code =
            let record = command ("signed-find " ^ q) in
            check (int_field "command_exit_status" record = code &&
                   string_field "operation" record = "signed-find") "interactive status";
            member "answer" record
          in
          Fun.protect ~finally:(fun () -> ignore (stop_session session)) (fun () ->
              ignore (event session);
              check (ask query 0 = full && ask ("--max-work 20000 " ^ query) 3 = partial)
                "command and REPL evidence differ";
              check (verdicts (ask "±?who+(+Reader−Staff)" 0) = ["yes";"no";"no"])
                "compound membership";
              replace_file path (source ^ "±Ada*−Reader\n");
              ignore (command "reload");
              let conflict = file_result [] 5 in
              check (ask query 5 = conflict && verdicts conflict = ["conflict";"conflict";"conflict"])
                "conflict hidden after reload";
              let cut = file_result ["--max-work";"20000"] 5 in
              let coverage = member "coverage" cut in
              check (ask ("--max-work 20000 " ^ query) 5 = cut &&
                     verdicts cut = ["conflict"] && string_field "status" coverage = "partial"
                     && List.length (member "unchecked" coverage |> to_list) = 2)
                "a work cutoff masked a known conflict or lost the unchecked names";
              replace_file path source;
              ignore (command "reload");
              check (ask query 0 = full) "removing the fact did not restore exact evidence";
              ignore (command "quit"))));
  test "named failures, empty catalogs and terminal output remain distinct" (fun () ->
      with_temp "+Reader+Reader" (fun path ->
          let dir = Filename.dirname path in
          let run args q = run_from_streams dir ("signed-find" :: args @ [path; q]) in
          let status, human, err = run [] "±?who+Reader" in
          check (status = 0 && err = "" && contains human "0 of 0 names checked"
                 && contains human "consistent premises") "empty catalog";
          List.iter (fun text ->
              let status, _, _ = run ["--max-work";text] "±?who+Reader" in
              check (status = 2) "invalid command limit")
            ["0"; "0xff"; "2_000"; "8000001"; "1.0"; "-1"; "999999999999999999999"];
          let status, _, err = run [] "±?who+Typo" in
          check (status = 2 && contains err "query:1:7" && contains err "name_resolution")
            "lost spelling error";
          replace_file path "±\"A\u{200b}B\"*+\"Read\u{2028}er\"";
          let status, human, err = run [] "±?who+\"Read\u{2028}er\"" in
          check (status = 0 && err = "" && not (contains human "\u{200b}")
                 && not (contains human "\u{2028}") && contains human "yes")
            "unsafe display in candidate or claim";
          replace_file path "−A−A\n+A+A";
          let status, human, _ = run [] "±?x+A" in
          check (status = 5 && contains human "inconsistent premises") "empty catalog hid conflict"));
  test "file inspection and reload publish the same complete declaration table" (fun () ->
      let open Yojson.Safe.Util in
      with_temp "@object Ada*\n@term Reader\n@relation R 2" (fun path ->
          let dir = Filename.dirname path in
          let status, human = run_from dir [ "check"; path ] in
          check (status = 0 && contains human "(2 statements, 3 declarations)") "file totals";
          let status, text = run_from dir [ "check"; path; "--json" ] in
          let ds = member "declarations" (json text) in
          check (status = 0 && List.length (to_list ds) = 3 &&
                 member "extension" (json text) = `String "declarations-0.1") "file table";
          let session = start_session dir [ "repl"; "--json"; path ] in
          let command line = send session line; event session in
          let ask () = command "signed-ask ±Ada*+Reader" |> member "answer" |> member "verdict" in
          Fun.protect ~finally:(fun () -> ignore (stop_session session)) (fun () ->
              let ready = event session in
              check (member "declarations" ready = ds && ask () = `String "open") "initial symbols";
              replace_file path "  +A+(R+B+C)\n@relation R 2\n@object Ben*";
              let failed = command "reload" in
              let error = member "errors" failed |> index 0 in
              check (member "ok" failed = `Bool false && member "class" error = `String "name_resolution"
                     && member "source" error = `String path && member "line" error = `Int 1
                     && member "column" error = `Int 7 && ask () = `String "open")
                "invalid replacement changed the symbols or lost the offending file location";
              replace_file path "@term Reader\n±Ada*−Reader";
              let reload = command "reload" in
              let first = member "declarations" reload |> index 0 in
              check (member "text" first = `String "@term Reader"
                     && (member "span" first |> member "start" |> member "line") = `Int 1)
                "reload retained the old declaration location";
              check (member "extension" reload = `String "declarations-0.1"
                     && (member "declarations" reload |> to_list |> List.map (member "statement_id")) = [`Int 1]
                     && ask () = `String "no") "reload failed to replace the table and facts";
              ignore (command "quit"))));
  test "the JSON REPL covers every operation, reload, and state preservation"
    (fun () ->
      with_temp "±Socrates*+Man\n−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let runtime =
            Tfl.Source_file.load path
            |> result_or_fail "direct source load"
            |> Tfl.Source_file.runtime
          in
          let expected_query =
            Tfl.Runtime.query runtime "±Socrates*+Mortal"
            |> result_or_fail "direct query"
          and expected_description =
            Tfl.Runtime.describe runtime "Socrates*"
            |> result_or_fail "direct description"
          and expected_consistency =
            Tfl.Runtime.check_consistency runtime
            |> result_or_fail "direct consistency check"
          and expected_equivalence =
            Tfl.Runtime.equivalent ~left:"−Dog+Mammal"
              ~right:"−(−Mammal)+(−Dog)"
            |> result_or_fail "direct equivalence check"
          in
          let session = start_session directory [ "repl"; "--json"; file ] in
          Fun.protect
            ~finally:(fun () -> ignore (stop_session session))
            (fun () ->
              let ready = event session in
              check_eq (string_field "schema" ready) "tfl-repl-0.1";
              check_eq (string_field "operation" ready) "ready";
              check
                (List.length
                   (Yojson.Safe.Util.member "statements" ready
                   |> Yojson.Safe.Util.to_list)
                = 2)
                "ready exposes the loaded program";
              send session "help";
              let help = event session in
              check_eq (string_field "operation" help) "help";
              check
                (contains (string_field "usage" help) "reload")
                "session help documents reload";
              send session "query ±Socrates*+Mortal";
              let query = event session in
              check_eq (string_field "operation" query) "query";
              check_eq (string_field "verdict" query) "yes";
              check_eq (string_field "method" query) "PZ";
              check
                (Yojson.Safe.Util.member "support" query <> `Null)
                "query carries runtime proof support";
              check_json_fields "query" query
                (Runtime_json.query_fields expected_query);
              send session "describe Socrates*";
              let description = event session in
              check_eq (string_field "operation" description) "describe";
              check_eq
                (string_field "command_status" description)
                "incomplete-search";
              check
                (Yojson.Safe.Util.member "answers" description <> `Null)
                "description carries runtime answers";
              check_json_fields "description" description
                (Runtime_json.describe_fields expected_description);
              send session "consistency";
              let consistency = event session in
              check_eq (string_field "operation" consistency) "consistency";
              check_eq (string_field "status" consistency) "consistent";
              check
                (Yojson.Safe.Util.member "evidence" consistency <> `Null)
                "consistency carries runtime evidence";
              check_json_fields "consistency" consistency
                (Runtime_json.consistency_fields expected_consistency);
              send session "equivalence −Dog+Mammal <=> −(−Mammal)+(−Dog)";
              let equivalence = event session in
              check_eq (string_field "operation" equivalence) "equivalence";
              check (bool_field "equivalent" equivalence) "equivalence verdict";
              check
                (Yojson.Safe.Util.member "evidence" equivalence <> `Null)
                "equivalence carries runtime evidence";
              check_json_fields "equivalence" equivalence
                (Runtime_json.equivalence_fields expected_equivalence);
              send session "query +oops(";
              let malformed = event session in
              check
                (not (bool_field "ok" malformed))
                "malformed query is a recoverable failure";
              send session "query ±Socrates*+Mortal";
              check_eq (string_field "verdict" (event session)) "yes";
              send session "not-a-command";
              let unknown_command = event session in
              check_eq (string_field "operation" unknown_command) "command";
              check
                (not (bool_field "ok" unknown_command))
                "unknown command is recoverable";
              let oversized =
                String.make (Repl_input.max_line_bytes + 1) 'x'
                ^ "not-a-command"
              in
              send session oversized;
              let too_long = event session in
              check_eq (string_field "operation" too_long) "command";
              check_eq (string_field "command_status" too_long) "input-failure";
              let first_error =
                Yojson.Safe.Util.member "errors" too_long
                |> Yojson.Safe.Util.to_list |> List.hd
              in
              check_eq (string_field "class" first_error) "resource_limit";
              send session "consistency";
              let after_oversized = event session in
              check_eq (string_field "operation" after_oversized) "consistency";
              check_eq (string_field "status" after_oversized) "consistent";
              replace_file path "±Socrates*+Bird\n";
              send session "reload";
              let reloaded = event session in
              check_eq (string_field "operation" reloaded) "reload";
              check
                (List.length
                   (Yojson.Safe.Util.member "statements" reloaded
                   |> Yojson.Safe.Util.to_list)
                = 1)
                "reload replaces the complete program";
              send session "query ±Socrates*+Mortal";
              check_eq (string_field "verdict" (event session)) "unknown";
              send session "query ±Socrates*+Bird";
              check_eq (string_field "verdict" (event session)) "yes";
              replace_file path "+oops(\n";
              send session "reload";
              let failed_reload = event session in
              check
                (not (bool_field "ok" failed_reload))
                "a malformed replacement is refused";
              send session "query ±Socrates*+Bird";
              check_eq (string_field "verdict" (event session)) "yes";
              send session "quit";
              let quit = event session in
              check_eq (string_field "operation" quit) "quit";
              check_eq (string_field "reason" quit) "command";
              let status, stderr = stop_session session in
              check (status = 0) "quit exits the session successfully";
              check (stderr = "") "JSON session leaves standard error empty")));
  test "human and machine modes use their documented output streams" (fun () ->
      let directory = Filename.get_temp_dir_name () in
      let status, stdout, stderr =
        run_from_streams directory [ "render"; "−Man+Mortal" ]
      in
      check (status = 0) "human success exit";
      check (stdout <> "" && stderr = "") "human success uses stdout only";
      let status, stdout, stderr =
        run_from_streams directory [ "render"; "--json"; "−Man+Mortal" ]
      in
      check (status = 0) "machine success exit";
      check (stderr = "") "machine success leaves stderr empty";
      ignore (json stdout);
      let status, stdout, stderr =
        run_from_streams directory [ "render"; "+oops(" ]
      in
      check (status = 2) "human failure exit";
      check (stdout = "" && stderr <> "") "human failure uses stderr only";
      let status, stdout, stderr =
        run_from_streams directory [ "--json"; "render"; "+oops(" ]
      in
      check (status = 2) "machine failure exit";
      check (stderr = "") "machine failure leaves stderr empty";
      check
        (int_field "exit_status" (json stdout) = 2)
        "machine failure stays on stdout");
  test "singleton coverage exits with a complete proof" (fun () ->
      with_temp "−(−a*)+b*\n+X+Y\n+X−Y\n" (fun path ->
          let directory = Filename.dirname path and file = Filename.basename path in
          let status, output = run_from directory [ "query"; file; "−(−X)+X" ] in
          check (status = 0 && contains output "yes — the query follows") "human exit";
          let status, output =
            run_from directory [ "query"; "--json"; file; "−(−X)+X" ]
          in
          let response = json output in
          let completeness = Yojson.Safe.Util.member "completeness" response in
          check
            (status = 0 && int_field "exit_status" response = 0
            && string_field "status" response = "success"
            && string_field "verdict" response = "yes"
            && string_field "method" response = "PZ"
            && bool_field "complete" completeness
            && contains output "singleton-refutation")
            "machine exit"));
  test "query exits distinguish support, non-entailment, and incompleteness"
    (fun () ->
      with_temp "±Socrates*+Man\n−Man+Mortal\n" (fun atomic_path ->
          let directory = Filename.dirname atomic_path
          and file = Filename.basename atomic_path in
          let status, output =
            run_from directory [ "query"; file; "±Socrates*+Mortal" ]
          in
          check (status = 0 && contains output "yes — the query follows") "yes";
          let status, output =
            run_from directory [ "query"; file; "±Socrates*+Bird" ]
          in
          check
            (status = 1
            && contains output "neither the query nor its contradictory follows"
            )
            "complete open-world non-entailment";
          let status, output =
            run_from directory [ "query"; "--json"; file; "±Socrates*+Bird" ]
          in
          let response = json output in
          check
            (status = 1
            && string_field "status" response = "logical-non-entailment"
            && string_field "verdict" response = "unknown")
            "machine non-entailment record";
          let status, output =
            run_from directory [ "query"; file; "±Socrates*−Mortal" ]
          in
          check
            (status = 1 && contains output "no — the contradictory follows")
            "complete contradictory support is non-entailment");
      with_temp "+Boy+(Lov+Girl)\n−Boy−(Lov+Coward)\n" (fun relational_path ->
          let directory = Filename.dirname relational_path
          and file = Filename.basename relational_path in
          let status, output =
            run_from directory [ "query"; file; "+Girl+Coward" ]
          in
          check
            (status = 3
            && contains output "current procedure did not decide the query")
            "human incomplete result";
          let status, output =
            run_from directory [ "query"; "--json"; file; "+Girl+Coward" ]
          in
          let response = json output in
          check
            (status = 3
            && string_field "status" response = "incomplete-search"
            && int_field "exit_status" response = 3)
            "machine incomplete result");
      with_temp "−S−P\n" (fun path ->
          let status, output =
            run_from (Filename.dirname path)
              [ "query"; "--json"; Filename.basename path; "+S^2+P" ]
          in
          let response = json output in
          check
            (status = 3 && string_field "verdict" response = "unknown"
            && string_field "method" response = "numerical"
            && string_field "status" response = "incomplete-search"
            && string_field "tfl" (Yojson.Safe.Util.member "query" response) = "+S²+P")
            "a quantified question cannot receive complete categorical status");
      with_temp "+C^3-H\n-C+E\n" (fun numerical_path ->
          let directory = Filename.dirname numerical_path
          and file = Filename.basename numerical_path in
          let status, output =
            run_from directory [ "query"; "--json"; file; "-E+H" ]
          in
          let response = json output in
          check
            (status = 3
            && string_field "verdict" response = "no"
            && string_field "status" response = "incomplete-search")
            "incomplete contradictory support does not overclaim non-entailment"));
  test "file failures carry human and machine line-column locations" (fun () ->
      with_temp "　+É+P\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let status, output = run_from directory [ "check"; file ] in
          check
            (status = 2
            && contains output (file ^ ":1:3: lexical:")
            && contains output "\n  | 　+É+P\n"
            && contains output "^")
            "human compile diagnostic";
          let status, output = run_from directory [ "check"; "--json"; file ] in
          let response = json output in
          let first_error =
            Yojson.Safe.Util.member "errors" response
            |> Yojson.Safe.Util.to_list |> List.hd
          in
          check
            (status = 2
            && string_field "status" response = "input-failure"
            && Yojson.Safe.Util.member "line" first_error = `Int 1
            && Yojson.Safe.Util.member "column" first_error = `Int 3
            && string_field "source_line" first_error = "　+É+P"
            && Yojson.Safe.Util.member "column"
                 (Yojson.Safe.Util.member "start"
                    (Yojson.Safe.Util.member "span" first_error))
               = `Int 3
            && Yojson.Safe.Util.member "column"
                 (Yojson.Safe.Util.member "end"
                    (Yojson.Safe.Util.member "span" first_error))
               = `Int 4)
            "machine compile diagnostic"));
  test "every independent file diagnostic crosses the command boundary"
    (fun () ->
      with_temp "　+É+P\n  +oops(\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let status, stdout, stderr =
            run_from_streams directory [ "check"; file ]
          in
          check (status = 2 && stdout = "") "human multi-error exit";
          check
            (contains stderr (file ^ ":1:3:")
            && contains stderr (file ^ ":2:")
            && contains stderr "　+É+P" && contains stderr "+oops("
            && count_char stderr '^' >= 2)
            "human output includes both file diagnostics";
          let status, stdout, stderr =
            run_from_streams directory [ "check"; "--json"; file ]
          in
          let response = json stdout in
          let errors =
            Yojson.Safe.Util.member "errors" response
            |> Yojson.Safe.Util.to_list
          in
          check (status = 2 && stderr = "") "machine multi-error exit";
          check (List.length errors = 2) "machine output includes both errors";
          check
            (Yojson.Safe.Util.member "line" (List.hd errors) = `Int 1
            && Yojson.Safe.Util.member "line" (List.hd (List.tl errors))
               = `Int 2)
            "machine errors retain both physical lines"));
  test "query-input failures carry source excerpts and ranges in both modes"
    (fun () ->
      with_temp "−Man+Animal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path
          and query = "　+É+P" in
          let status, output = run_from directory [ "query"; file; query ] in
          check
            (status = 2
            && contains output "query:1:3: lexical:"
            && contains output query && contains output "^")
            "human query diagnostic has the source and caret";
          let status, output =
            run_from directory [ "query"; "--json"; file; query ]
          in
          let response = json output in
          let failure =
            Yojson.Safe.Util.member "errors" response
            |> Yojson.Safe.Util.to_list |> List.hd
          in
          let span = Yojson.Safe.Util.member "span" failure in
          check
            (status = 2
            && string_field "class" failure = "lexical"
            && string_field "source_line" failure = query
            && Yojson.Safe.Util.member "codepoint_offset"
                 (Yojson.Safe.Util.member "start" span)
               = `Int 2
            && Yojson.Safe.Util.member "column"
                 (Yojson.Safe.Util.member "start" span)
               = `Int 3
            && Yojson.Safe.Util.member "column"
                 (Yojson.Safe.Util.member "end" span)
               = `Int 4)
            "machine query diagnostic has an explicit code-point span";
          let status, output =
            run_from directory [ "query"; file; "  ±General+Thing " ]
          in
          check
            (status = 2
            && contains output "outside_fragment"
            && contains output "±General+Thing"
            && count_char output '^' = 14)
            "human fragment refusal is distinct and underlines the proposition";
          let status, output =
            run_from directory [ "query"; "--json"; file; "  ±General+Thing " ]
          in
          let refusal =
            Yojson.Safe.Util.member "errors" (json output)
            |> Yojson.Safe.Util.to_list |> List.hd
          in
          check
            (status = 2
            && string_field "class" refusal = "outside_fragment"
            && Yojson.Safe.Util.member "column"
                 (Yojson.Safe.Util.member "start"
                    (Yojson.Safe.Util.member "span" refusal))
               = `Int 3)
            "machine fragment refusal is separate from syntax and search status"));
  test "describe and render expose human text and corresponding JSON" (fun () ->
      with_temp "±Socrates*+Man\n−Man+Mortal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let status, output =
            run_from directory [ "describe"; file; "Socrates*" ]
          in
          check
            (status = 3 && contains output "Socrates is a mortal")
            "descriptions are supported but explicitly non-exhaustive";
          let status, output =
            run_from directory [ "describe"; "--json"; file; "Socrates*" ]
          in
          let response = json output in
          check
            (status = 3
            && string_field "method" response = "bounded-saturation"
            && Yojson.Safe.Util.member "answers" response <> `Null)
            "description JSON record");
      let status, output =
        run_from (Filename.get_temp_dir_name ()) [ "render"; "−Man+Mortal" ]
      in
      check
        (status = 0 && contains output "every man is mortal")
        "human rendering";
      let status, output =
        run_from
          (Filename.get_temp_dir_name ())
          [ "render"; "--json"; "−Man+Mortal" ]
      in
      let response = json output in
      check
        (status = 0 && Yojson.Safe.Util.member "proposition" response <> `Null)
        "render JSON record");
  test "project check and build share a fingerprint and only build emits the linked program"
    (fun () -> Module_fixture.fixture (fun root put _ ->
        put "main.tfl" (Module_fixture.main ^ "@object a*\n@term A\n@term B\n±a*+A\n@rule ±?x+A => ±?x+B");
        put "blob" "omitted-data\000\255";
        put "logibra.json"
          {|{"schema":"logibra-project-0.1","language":"core-0.1","profile":"positive-rules-0.1","entry":"main.tfl","data":["blob"]}|};
        let run args =
          let status,out,err = run_from_streams root ("--json"::args) in
          check (status=0 && err="" && not (contains out "omitted-data")) out;
          json out in
        let member = Yojson.Safe.Util.member in
        let checked = run ["check";"logibra.json"] in
        let built = run ["build";"--project";"./logibra.json"] in
        let project = member "project" built and program = member "program" built in
        let fp = string_field "fingerprint" built in
        check (String.starts_with ~prefix:"sha256:" fp && String.length fp=71
               && string_field "fingerprint" checked=fp && member "project" checked=project
               && member "program" checked=`Null && member "data" project=`List [`String "blob"]
               && string_field "compiler" project=Tfl.Modules.compiler
               && int_field "max_work" (member "options" project)=8_000_000)
          "check and build metadata";
        check (contains (string_field "source" program) {|±"Main.a"*+"Main.A"|}
               && member "rules" program=`List [`Assoc ["body",`List [`String {|±?x+"Main.A"|}];
                                                        "head",`String {|±?x+"Main.B"|}]])
          "qualified program";
        let custom = run ["build";"--max-work";"7000000";"logibra.json"] in
        check (member "program" custom=program && string_field "fingerprint" custom<>fp
               && int_field "max_work" (member "options" (member "project" custom))=7_000_000)
          "effective options";
        List.iter (fun command ->
            let status,human,err = run_from_streams root [command;"logibra.json"] in
            check (status=0 && err="" && String.ends_with ~suffix:(fp ^ "\n") human
                   && not (contains human "omitted-data" || contains human "Main.a"
                           || contains human "Main.A" || contains human "Main.B"))
              "human summary exposed private program text or data")
          ["check";"build"];
        put "single.tfl" "-Man+Animal";
        let single = run ["check";"single.tfl"] in
        put "logibra.json" "broken";
        check (run ["check";"single.tfl"]=single) "ambient manifest affected a single file";
        let status,out,err = run_from_streams root ["check";"wrong.TFL"] in
        check (status=2 && out="" && contains err "case-sensitive .tfl extension") err));
  test "project questions bind replay to the entry, dependencies and goal" (fun () ->
      Module_fixture.reading_club (fun dir put ->
          let query = "±People.Ada*+Eligible" in
          let request goal = ["project-ask";"logibra.json";goal] in
          let invoke args status =
            let code,out,err=run_from_streams dir ("--json"::args) in
            check (code=status && err="") (out ^ err);
            json out in
          let failure r = Yojson.Safe.Util.(member "errors" r |> index 0 |> string_field "class") in
          let verdict goal status name =
            let r=invoke (request goal) status in
            check_eq (string_field "verdict" r) name;
            check_eq (string_field "profile" r) "positive-rules-0.1";
            r in
          let positive=verdict query 0 "yes" in
          check_eq (string_field "fingerprint" positive)
            (string_field "fingerprint" (invoke ["build";"logibra.json"] 0));
          ignore (verdict "±People.Ben*+Eligible" 1 "open");
          ignore (verdict "±People.Ada*−Eligible" 1 "no");
          check_eq (failure (invoke (request "±People.Ada*+People.Staff") 2)) "name_resolution";
          check_eq (failure (invoke ["project-ask";"--max-work";"1";"logibra.json";query] 2))
            "resource_limit";
          let code,out,err=run_from_streams dir ("evidence"::"--max-bytes"::"1"::request query) in
          check (code=2 && out="" && err<>"") "project byte limit leaked a partial proof";
          let code,proof,err=run_from_streams dir ("evidence"::request query) in
          check (code=0 && err="" && contains proof "Staff") "missing private dependency";
          let replay args status =
            let code,out,err=run_from_input_streams dir ("replay"::"--json"::args) proof in
            check (code=status && err="" && not (contains out "Staff")) out;
            json out in
          let r=replay (request query) 0 in
          check_eq (string_field "inputs" r) "supplied";
          check_eq (string_field "method" r) "modules";
          check_eq (string_field "source_id" r) (string_field "source_id" positive);
          check_eq (failure (replay (request "±People.Ben*+Eligible") 2)) "different_request";
          let facts=Module_fixture.club_source "people.tfl" in
          put "people.tfl" (facts ^ "\n-- changed");
          check_eq (failure (replay (request query) 2)) "different_request";
          check_eq (string_field "outcome" (replay [] 0)) "yes";
          put "people.tfl" (facts ^ "\n±Ada*−Staff");
          ignore (verdict query 5 "conflict")));
  test "a project fingerprint checks the current build separately from the proof" (fun () ->
      Module_fixture.reading_club (fun dir put ->
          let manifest = "logibra.json" and goal = "±People.Ada*+Eligible" in
          let target = [manifest;goal] and expect id = ["--expect-fingerprint";id] in
          let command ?(unread=false) args status =
            In_channel.with_open_bin (Filename.concat dir "answer.record") (fun input ->
                let stdin_fd = Unix.descr_of_in_channel input in
                let code,out,err = run_from_streams ~stdin_fd dir ("--json"::args) in
                check (code=status && err="") (out ^ err);
                (* The child shares the file offset. A premature read could
                   block on a pipe even when the eventual error is right. *)
                if unread then check (Unix.lseek stdin_fd 0 Unix.SEEK_CUR=0)
                  "replay consumed evidence before rejecting the build";
                json out) in
          let reject args op kind =
            let open Yojson.Safe.Util in
            let r = command ~unread:(op="replay" && kind="different_build") args 2 in
            check_eq (string_field "operation" r) op;
            check_eq (member "errors" r |> index 0 |> string_field "class") kind;
            List.iter (fun field -> check (member field r=`Null) ("unexpected " ^ field))
              ["verdict";"outcome";"fingerprint";"source_id"] in
          let fingerprint options =
            string_field "fingerprint" (command ("check"::options @ [manifest]) 0) in
          let export options status =
            let code,out,err = run_from_streams dir ("evidence"::options) in
            check (code=status) err;
            if status=0 then (check_eq err ""; out)
            else (check_eq out ""; err) in
          let ask options = "project-ask"::options @ target in
          let replay options = "replay"::ask options in
          let proof = export (ask []) 0 in
          put "answer.record" proof;
          let original = fingerprint [] in
          let pin = expect original in
          check_eq (string_field "verdict" (command (ask pin) 0)) "yes";
          check_eq (export (ask pin) 0) proof;
          let checked = command (replay pin) 0 in
          check_eq (string_field "fingerprint" checked) original;
          check_eq (string_field "inputs" checked) "supplied";
          Module_fixture.reading_club (fun other write ->
              write manifest
                {|{"entry":"./club/main.tfl","language":"core-0.1","profile":"positive-rules-0.1","schema":"logibra-project-0.1","data":[]}|};
              let code,out,err = run_from_streams other ("evidence"::ask pin) in
              check (code=0 && err="" && out=proof) "relocated project should match");
          (* Even a second true question is a different request. Keep the
             valid envelope and original request, swap only its proof. *)
          let other = [manifest;"±People.Ada*+People.Reader"] in
          reject (["replay";"project-ask"] @ pin @ other) "replay" "different_request";
          let second = export ("project-ask"::other) 0 in
          let substitute = Yojson.Safe.Util.member "evidence" (json second) in
          let fields = Yojson.Safe.Util.to_assoc (json proof) in
          check_eq (Yojson.Safe.to_string (`Assoc fields)) proof;
          let replace = function "evidence",_ -> "evidence",substitute | pair -> pair in
          put "answer.record" (Yojson.Safe.to_string (`Assoc (List.map replace fields)));
          reject (replay pin) "replay" "invalid";
          put "answer.record" proof;
          let work = ["--max-work";"7000000"] in
          let custom = expect (fingerprint work) in
          let limited id = ["replay"] @ work @ ask id in
          reject (limited pin) "replay" "different_build";
          check (contains (export (ask (work @ pin)) 2) "different_build") "wrong export work limit";
          check_eq (string_field "outcome" (command (limited custom) 0)) "yes";
          check_eq (export (ask (work @ custom)) 0) proof;
          check (contains (export (["--max-bytes";"1"] @ ask (work @ custom)) 2)
                   "resource_limit") "project export lost its byte cap";
          reject (ask (["--max-work";"1"] @ pin)) "project-ask" "resource_limit";
          check (contains (export (ask (["--max-work";"1"] @ pin)) 2) "resource_limit")
            "work limit must stop the build before comparison";
          put manifest
            {|{"entry":"./club/main.tfl","language":"core-0.1","profile":"positive-rules-0.1","schema":"logibra-project-0.1","data":["roster.csv"]}|};
          reject (replay pin) "replay" "file";
          put "roster.csv" "Ben\n";
          let previous = expect (fingerprint []) in
          put "roster.csv" "Ada\n";
          reject (ask previous) "project-ask" "different_build";
          reject (replay previous) "replay" "different_build";
          check (contains (export (ask previous) 2) "different_build") "stale export";
          let current = expect (fingerprint []) in
          check_eq (export (ask current) 0) proof;
          check_eq (string_field "outcome" (command (replay current) 0)) "yes";
          let plain = command (replay []) 0 in
          check (Yojson.Safe.Util.member "fingerprint" plain=`Null) "unrequested build claim";
          check_eq (string_field "outcome" plain) "yes";
          put "people.tfl" (Module_fixture.club_source "people.tfl" ^ "\n-- revision");
          reject (replay current) "replay" "different_build";
          reject (replay (expect (fingerprint []))) "replay" "different_request"));
  test "project fingerprint options require one canonical ID and a project" (fun () ->
      let option = "--expect-fingerprint" and id = "sha256:" ^ String.make 64 'a' in
      let target = ["logibra.json";"±a*+Reader"] in
      let usage args =
        let code,out,err = run_from_streams "." ("--json"::args) in
        check (code=2 && err="") (out ^ err);
        check_eq Yojson.Safe.Util.(member "errors" (json out) |> index 0 |> string_field "class")
          "usage" in
      List.iter (fun bad -> usage ("project-ask"::option::bad::target))
        ["";String.sub id 0 70;id ^ "0";"sha256:" ^ String.make 64 'F';
         "sha256:" ^ String.make 64 'g';"sha512:" ^ String.make 64 '0'];
      usage (["project-ask";option;id;option;id] @ target);
      usage ["replay";"project-ask";option];
      usage ["replay";option;id];
      usage (["replay";"ask";option;id] @ target));
  test "project work limits reach the build, question, proof check and replay" (fun () ->
      let open Module_fixture in
      let manifest = "logibra.json" in
      let limit n = ["--max-work";string_of_int n] in
      let response operation expected (status,out,err) =
        check (status=expected && err="") (operation ^ ": " ^ out ^ err);
        let r = json out in
        check_eq (string_field "operation" r) operation;
        if expected=2 then (
          let open Yojson.Safe.Util in
          check_eq (member "errors" r |> index 0 |> string_field "class") "resource_limit";
          List.iter (fun field -> check (member field r=`Null) ("partial " ^ field))
            ["verdict";"outcome";"source_id"]);
        r in
      let invoke dir op n args status =
        run_from_streams dir ("--json"::op::limit n @ args) |> response op status in
      reading_club (fun dir put ->
          let goal = "±People.Ada*+Eligible" in
          let project = ok (M.build (path dir manifest)) in
          let asked = ok (M.ask project.snapshot goal) in
          let ask n = invoke dir "project-ask" n [manifest;goal] in
          let request = ["project-ask";manifest;goal] in
          let code,proof,err = run_from_streams dir ("evidence"::request) in
          check (code=0 && err="") "reading club export";
          (* A failed build may return before reading stdin. Avoid a pipe
             writer waiting for a reader that never starts. *)
          put "answer.record" proof;
          let replay n status =
            In_channel.with_open_bin (path dir "answer.record") (fun channel ->
                run_from_streams ~stdin_fd:(Unix.descr_of_in_channel channel) dir
                  ("--json"::"replay"::limit n @ request))
            |> response "replay" status in
          (* Separate the stages using measured work, not fixed performance targets.
             Loading fits before verification, which fits before proof search. *)
          let build n = invoke dir "build" n [manifest] 0 in
          ignore (build project.work);
          ignore (replay project.work 2);
          check_eq (string_field "outcome" (replay (asked.work-1) 0)) "yes";
          ignore (ask (asked.work-1) 2);
          let answer = ask asked.work 0 in
          check_eq (string_field "verdict" answer) "yes";
          check_eq (string_field "fingerprint" answer)
            (string_field "fingerprint" (build asked.work));
          (* Declared data changes the build, but supplies no premise.
             The same proof still verifies once the larger build fits. *)
          put manifest
            {|{"entry":"club/main.tfl","language":"core-0.1","profile":"positive-rules-0.1","schema":"logibra-project-0.1","data":["roster.csv"]}|};
          put "roster.csv" (String.make asked.work 'x');
          ignore (invoke dir "build" asked.work [manifest] 2);
          ignore (replay asked.work 2);
          let updated = ok (M.build (path dir manifest)) in
          check (updated.fingerprint<>project.fingerprint) "data omitted from build identity";
          let restored = replay updated.work 0 in
          check_eq (string_field "inputs" restored) "supplied";
          check_eq (string_field "source_id" restored) (string_field "source_id" answer);
          check_eq (string_field "outcome" restored) "yes");
      (* For a direct fact, relinking the proof costs more than answering.
         The short verdict must still wait for a successful proof check. *)
      fixture (fun dir put _ ->
          put manifest
            {|{"entry":"main.tfl","language":"core-0.1","profile":"positive-rules-0.1","schema":"logibra-project-0.1","data":[]}|};
          let goal = "±Ada*+Reader" in
          put "main.tfl" (main ^ "@object Ada*\n@term Reader\n" ^ goal ^ "\n");
          let project = ok (M.build (path dir manifest)) in
          let asked = ok (M.ask project.snapshot goal) in
          ignore (invoke dir "build" asked.work [manifest] 0);
          ignore (invoke dir "project-ask" asked.work [manifest;goal] 2);
          let code,out,err = run_from_streams dir ["project-ask";manifest;goal] in
          check (code=0 && out="yes\n" && err="") "direct question under the default limit"));
  test "clean project builds are byte-identical across directory, JSON and data order changes"
    (fun () ->
      let open Module_fixture in
      reading_club (fun left write -> reading_club (fun right put ->
          let build cwd file =
            let status,out,err = run_from_streams cwd ["build";"--json";file] in
            check (status=0 && err="" && not (contains out left || contains out right)) out;
            out in
          let original = build left "logibra.json" in
          let project = Yojson.Safe.Util.member "project" (json original) in
          let modules = Yojson.Safe.Util.member "modules" project |> Yojson.Safe.Util.to_list in
          let identity m = string_field "name" m, string_field "path" m in
          check (string_field "schema" project="logibra-project-0.1"
                 && string_field "language" project="core-0.1"
                 && string_field "profile" project="positive-rules-0.1"
                 && string_field "entry" project="club/main.tfl"
                 && List.map identity modules=
                    ["People","people.tfl";"Members","club/members.tfl";"Main","club/main.tfl"])
            "manifest, dependency order and normalized module paths";
          let relocated () = build (path left "lib") (path right "logibra.json") in
          let reorder data =
            put "logibra.json"
              ({|{"entry":"./club/main.tfl","language":"core-0.1","profile":"positive-rules-0.1",|} ^
               {|"sch\u0065ma":"logibra-project-0.1","data":|} ^ data ^ "}") in
          reorder "[]";
          put "roster.csv" "Ben\n";
          write "lib/logibra.json" "unrelated";
          write "lib/people.tfl" "unrelated";
          check_eq (relocated ()) original;
          put "empty" "";
          reorder {|["roster.csv","empty"]|};
          let declared = relocated () in
          reorder {|["empty","./roster.csv"]|};
          check_eq (relocated ()) declared;
          check (string_field "fingerprint" (json original)<>string_field "fingerprint" (json declared)
                 && Yojson.Safe.Util.member "program" (json original)=Yojson.Safe.Util.member "program" (json declared))
            "data changed the program or failed to change identity")));
  test "missing project configuration fails without publishing partial artifacts and recovers"
    (fun () -> Module_fixture.fixture (fun root put _ ->
        let reject args kind prefix =
          let status,out,err = run_from_streams root ("--json"::args) in
          let response = json out in
          let member = Yojson.Safe.Util.member in
          let errors = Yojson.Safe.Util.to_list (member "errors" response) in
          check (status=2 && err="" && not (bool_field "ok" response)
                 && member "program" response=`Null && member "fingerprint" response=`Null
                 && member "project" response=`Null && List.length errors=1
                 && string_field "class" (List.hd errors)=kind
                 && String.starts_with ~prefix (string_field "message" (List.hd errors))) out in
        List.iter (fun command ->
            reject [command;"--project"] "usage" command;
            reject [command;"--max-work";"0";"logibra.json"] "usage" "--max-work";
            reject [command;"logibra.json"] "file" "Cannot read project manifest")
          ["check";"build"];
        let build = ["build";"logibra.json"] in
        put "logibra.json" "{}";
        reject build "syntactic" "Missing project member schema";
        put "logibra.json"
          {|{"schema":"logibra-project-0.1","language":"core-0.1","profile":"positive-rules-0.1","entry":"main.tfl","data":["missing"]}|};
        reject build "file" "entry: main.tfl";
        put "main.tfl" Module_fixture.main;
        reject build "file" "data[0]: missing";
        reject ["build";"--max-work";"1";"logibra.json"] "resource_limit" "Project build exceeded";
        put "missing" "never-printed";
        let status,out,err = run_from_streams root ("--json"::build) in
        check (status=0 && err="" && bool_field "ok" (json out)
               && not (contains out "never-printed")) "project did not recover"));
  test "an indirect import cannot expose a declared data line in a source diagnostic"
    (fun () -> Module_fixture.fixture (fun root put _ ->
        put "logibra.json"
          {|{"schema":"logibra-project-0.1","language":"core-0.1","profile":"positive-rules-0.1","entry":"main.tfl","data":["./records.tfl"]}|};
        put "main.tfl" (Module_fixture.main ^ Module_fixture.import);
        put "lib/lib.tfl" (Module_fixture.dep ^ "@import Records \"../records.tfl\"\n");
        put "records.tfl" "unprintable-record\n";
        List.iter (fun command -> List.iter (fun flags ->
          let status,out,err = run_from_streams root (command::"logibra.json"::flags) in
          check (status=2 && not (contains (out ^ err) "unprintable-record")
                 && contains (out ^ err) "data[0] repeats a module path: records.tfl"
                 && (if flags=[] then out="" && contains err "logibra.json:1:"
                     else err="" && string_field "source"
                         (Yojson.Safe.Util.member "errors" (json out) |> Yojson.Safe.Util.index 0)="logibra.json"))
            "overlapping data must be refused at its declaration before source parsing")
          [[];["--json"]]) ["check";"build"]));
  test "help documents every public status" (fun () ->
      let status, output =
        run_from (Filename.get_temp_dir_name ()) [ "--help" ]
      in
      check (status = 0) "help exit";
      check
        (contains output "tfl repl [--json] FILE.tfl")
        "help documents the interactive shell";
      List.iter
        (fun fragment ->
          check (contains output fragment) ("help has " ^ fragment))
        [
          "0  success";
          "1  logical non-entailment or a failed test or snapshot comparison";
          "2  input, file, usage, or compile failure";
          "3  incomplete search";
          "4  internal failure";
        ];
      List.iter
        (fun arguments ->
          let status, output =
            run_from (Filename.get_temp_dir_name ()) arguments
          in
          check (status = 0) "machine help exit";
          check (well_formed_utf8 output) "machine help is valid UTF-8";
          let response = json output in
          check
            (Yojson.Safe.Util.member "ok" response = `Bool true)
            "machine help succeeds";
          check_eq (string_field "schema" response) "tfl-cli-0.1";
          check_eq (string_field "operation" response) "help";
          check_eq (string_field "status" response) "success";
          check (int_field "exit_status" response = 0) "machine help status";
          check
            (contains (string_field "usage" response) "4  internal failure")
            "machine help carries usage text")
        [
          [ "--json"; "--help" ];
          [ "--help"; "--json" ];
          [ "--json"; "-h" ];
          [ "-h"; "--json" ];
        ]);
  test "usage failures reject missing, malformed, and duplicate arguments"
    (fun () ->
      let directory = Filename.get_temp_dir_name () in
      List.iter
        (fun arguments ->
          let status, stdout, stderr = run_from_streams directory arguments in
          check (status = 2) "human usage exit";
          check (stdout = "") "human usage leaves stdout empty";
          check
            (contains stderr "usage" && contains stderr "Usage:")
            "human usage explains the refusal")
        [
          [];
          [ "bogus" ];
          [ "check" ];
          [ "repl" ];
          [ "render"; "−S+P"; "extra" ];
        ];
      List.iter
        (fun arguments ->
          let status, stdout, stderr = run_from_streams directory arguments in
          let response = json stdout in
          let first_error =
            Yojson.Safe.Util.member "errors" response
            |> Yojson.Safe.Util.to_list |> List.hd
          in
          check (status = 2 && stderr = "") "machine usage exit";
          check_eq (string_field "operation" response) "command";
          check_eq (string_field "status" response) "input-failure";
          check (int_field "exit_status" response = 2) "machine usage status";
          check_eq (string_field "class" first_error) "usage")
        [
          [ "--json" ];
          [ "bogus"; "--json" ];
          [ "--json"; "check" ];
          [ "--json"; "repl" ];
          [ "--json"; "--json"; "--help" ];
        ]);
  test "human output visibly escapes terminal controls in paths" (fun () ->
      with_terminal_control_temp "−Man+Animal\n" (fun path ->
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let assert_safe status expected output label =
            check (status = expected) (label ^ " exit");
            check (well_formed_utf8 output) (label ^ " UTF-8");
            List.iter
              (fun (raw, escaped) ->
                check (contains output escaped)
                  (label ^ " visibly escapes " ^ escaped);
                if raw <> "\n" then
                  check
                    (not (contains output raw))
                    (label ^ " contains raw " ^ escaped))
              terminal_controls;
            check
              (count_char output '\n' = 1)
              (label ^ " cannot forge another output line")
          in
          let status, output = run_from directory [ "check"; file ] in
          assert_safe status 0 output "success";
          Sys.remove path;
          let status, output = run_from directory [ "check"; file ] in
          assert_safe status 2 output "failure"));
  test "machine output safely represents non-UTF-8 Unix path bytes" (fun () ->
      with_non_utf8_temp "−Man+Animal\n" (fun path ->
          check
            (not (well_formed_utf8 path))
            "the probe path contains a malformed UTF-8 byte";
          let directory = Filename.dirname path
          and file = Filename.basename path in
          let status, output = run_from directory [ "check"; file ] in
          check (status = 0) "non-UTF-8 path human success exit";
          check (well_formed_utf8 output) "human success is valid UTF-8";
          check (contains output "\\xFF")
            "human success visibly escapes the malformed path byte";
          let status, output = run_from directory [ "check"; "--json"; file ] in
          check (status = 0) "non-UTF-8 path success exit";
          check (well_formed_utf8 output) "success JSON is valid UTF-8";
          let response = json output in
          check
            (contains (string_field "file" response) "\\xFF")
            "success JSON visibly escapes the malformed path byte";
          Sys.remove path;
          let status, output = run_from directory [ "check"; file ] in
          check (status = 2) "non-UTF-8 path human failure exit";
          check (well_formed_utf8 output) "human failure is valid UTF-8";
          check (contains output "\\xFF")
            "human failure visibly escapes the malformed path byte";
          let status, output = run_from directory [ "check"; "--json"; file ] in
          check (status = 2) "non-UTF-8 path failure exit";
          check (well_formed_utf8 output) "failure JSON is valid UTF-8";
          let response = json output in
          let first_error =
            Yojson.Safe.Util.member "errors" response
            |> Yojson.Safe.Util.to_list |> List.hd
          in
          check
            (contains (string_field "source" first_error) "\\xFF")
            "failure source visibly escapes the malformed path byte";
          check
            (contains (string_field "message" first_error) "\\xFF")
            "failure message visibly escapes the malformed path byte"));
  test "support keeps both reasons, reports all four statuses and recovers in the REPL" (fun () ->
      with_temp "±a*+Reader\n±a*−Reader\n±b*+Book\n" (fun path ->
          let dir=Filename.dirname path in
          let q="±a*+Reader" in
          let code,human=run_from dir ["support";path;q] in
          check (code=5 && contains human "both  Support #1  Opposition #2" &&
                 contains human "line 1" && contains human "line 2") "lost sides";
          List.iter (fun (query,state,code) ->
              let status,output=run_from dir ["support";"--json";path;query] in
              let r=json output in
              check (status=code && string_field "state" r=state &&
                     string_field "profile" r="named-support-0.1") "support state")
            [q,"both",5; "±b*+Book","supported-only",0; "±b*−Book","opposed-only",1;
             "±a*+Book","neither",1];
          let code,out,err=run_from_input_streams dir ["repl";"--json";path]
              ("support {bad}\nsupport "^q^"\nask "^q^"\nquit\n") in
          match json_records out with
          | [_;bad;both;classic;_] ->
              check (code=0 && err="" && not (bool_field "ok" bad) &&
                     string_field "state" both="both" && int_field "command_exit_status" both=5
                     && int_field "command_exit_status" classic=5 &&
                     Yojson.Safe.Util.member "state" classic=`Null) "profile contamination"
          | _ -> failwith "session desynchronized"));
  test "support preserves the original diagnostic and escapes human evidence" (fun () ->
      with_temp "±a*+P\n  −P+Q\n" (fun path ->
          let code,out=run_from (Filename.dirname path) ["support";"--json";path;"±a*+P"] in
          let member=Yojson.Safe.Util.member in
          let err=json out |> member "errors" |> Yojson.Safe.Util.index 0 in
          check (code=2 && member "source" err=`String path && member "line" err=`Int 2
                 && member "column" err=`Int 3 && member "source_line" err=`String "  −P+Q")
            "lost original statement");
      let q="±\"a\u{200B}b\"*+P" in
      with_temp q (fun path ->
          let code,out=run_from (Filename.dirname path) ["support";path;q] in
          check (code=0 && contains out "\\u{200B}" && not (contains out "\u{200B}"))
            "raw control in proof"));
  test "why traces just the checked bindings and uses current lines after an edit" (fun () ->
      let open Yojson.Safe.Util in
      with_temp "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff\n" (fun path ->
          let dir=Filename.dirname path in
          let q="±?who+Reader" in
          let code,human=run_from dir ["why";path;q] in
          check (code=0 && contains human "Binding ?who = Ada*" &&
                 contains human "Fails premise 1" && contains human "Neither side follows.")
            "human trace";
          let code,out=run_from dir ["why";"--json";"--max-work";"20000";path;q] in
          let p=member "explanation" (json out) in
          check (code=3 && member "complete" p=`Bool false && member "stop" p=`String "work_limit"
                 && List.length (member "rows" p |> to_list)=1
                 && List.length (member "unchecked" p |> to_list)=2) "lost partial coverage";
          let code,out,err=run_from_input_streams dir ["repl";"--json";path]
              ("why "^q^"\nreplace 1 ±Ada*−Reader\nwhy {bad}\nwhy ±Ada*+Reader\nquit\n") in
          match json_records out with
          | [_;before;_;bad;after;_] ->
              let p=member "explanation" after in
              let verdicts=member "explanation" before |> member "rows" |> to_list
                |> List.map (fun row -> row |> member "answer" |> member "verdict") in
              check (code=0 && err="" && verdicts=[`String "yes";`String "no";`String "open"]
                     && not (bool_field "ok" bad) && int_field "command_exit_status" after=1
                     && (member "premises" p |> index 0 |> member "text")=`String "±Ada*−Reader"
                     && (member "answer" p |> member "verdict")=`String "no") "stale answer"
          | _ -> failwith "why stream"));
  test "why displays the assigned rule, parents and escaped source" (fun () ->
      with_temp "±Ada*+Reader\n@term Member\n" (fun path ->
          let query={|{"method":"support","goal":"±Ada*+Member","rules":[{"body":["±?r+Reader"],"head":"±?r+Member"}]}|} in
          let code,out=run_from (Filename.dirname path) ["why";path;query] in
          check (code=0 && contains out "Rule 1" && contains out "?r" &&
                 contains out "Parent #1" && contains out "line 1") "lost rule");
      let q="±\"a\u{200B}b\"*+P" in
      with_temp q (fun path ->
          let code,out=run_from (Filename.dirname path) ["why";path;q] in
          check (code=0 && contains out "\\u{200B}" && not (contains out "\u{200B}"))
            "raw control in explanation"));
  test "why-not keeps refusals, partial replies and conflicts distinct in one session" (fun () ->
      let open Yojson.Safe.Util in
      with_temp "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff\n" (fun path ->
          let dir=Filename.dirname path in
          let q="±?who+Reader" in
          let code,out=run_from dir ["why-not";path;"±Cal*+Reader"] in
          check (code=1 && contains out "Countermodel" && contains out "Another model"
                 && contains out "Suggestion only") "missing models or guess presented as evidence";
          List.iter (fun (args,label) ->
              let code,out=run_from dir ("why-not"::args) in
              check (code=2 && contains out label && contains out "No conclusion"
                     && not (contains out "Suggestion")) "refusal appeared conclusive")
            [([path;"±Cal*+(Read+Book)"],"outside_fragment");
             (["--max-work";"1";path;q],"resource_limit")];
          let command="why-not "^q^"\n" in
          let code,out,err=run_from_input_streams dir ["repl";"--json";path]
              (command^"why-not ±?who+(+Reader−Staff)\nwhy-not --max-work 20000 "^q^
               "\nadd ±Ada*−Reader\n"^command^"reload\n"^command^"quit\n") in
          match json_records out with
          | [_;original;nonstaff;partial;_;conflict;_;again;_] ->
              let detail=member "explanation" in
              let reasons r=member "rows" (detail r) |> to_list
                |> List.map (fun row -> row |> member "answer" |> member "reason" |> to_string) in
              check (code=0 && err="" && detail original=detail again
                     && reasons original=["established";"contrary";"open"]
                     && reasons nonstaff=["established";"contrary";"contrary"]
                     && int_field "command_exit_status" partial=3 && reasons partial=["established"]
                     && int_field "command_exit_status" conflict=5
                     && reasons conflict=["conflict";"conflict";"conflict"]) "stale or partial answer"
          | _ -> failwith "why-not session"));
  test "scoped refusals keep the physical file line after session edits" (fun () ->
      let open Yojson.Safe.Util in
      with_temp "-- note\n\n   +A¹+B  -- original\n" (fun path ->
          let query={|{"method":"scoped-project","goal":{"shared":{"binder":"b","target":"+Book","body":"±Ada*+(+(Kept±b')+(Chose±b'))"}}}|} in
          let located r line =
            let e=member "errors" r |> index 0 in
            member "class" e=`String "outside_fragment" && member "source" e=`String path
            && member "line" e=`Int line && member "column" e=`Int 4
            && member "source_line" e=`String "   +A¹+B  -- original" in
          let dir=Filename.dirname path in
          let code,out=run_from dir ["why-not";"--json";path;query] in
          check (code=2 && located (json out) 3) "scoped-project file location";
          let code,out,err=run_from_input_streams dir ["repl";"--json";path]
              ("retract 1\nwhy "^query^"\nreplace 2 @relation Read 2\nwhy "^query^
               "\nreload\nwhy-not "^query^"\nquit\n") in
          match json_records out with
          | [_;_;edited;_;declared;_;reloaded;_] ->
              let e=member "errors" declared |> index 0 in
              check (member "source" e=`String path && member "line" e=`Int 2 &&
                     member "source_line" e=`String "@relation Read 2") "lost current declaration";
              check (code=0 && err="" && located edited 2 && located reloaded 3) "stale scoped location"
          | _ -> failwith "scoped location stream"));
  test "scoped REPL separates the existential answer from its candidate names" (fun () ->
      let open Yojson.Safe.Util in
      with_temp "±Ada*+(+Reader−Staff)\n" (fun path ->
          let strong={|{"method":"scoped-project","premises":[{"each":"r","guard":"+Reader-Staff","same":{"binder":"b","target":"+Book","body":"±r'+(+(Chose±b')+(Kept±b'))"}}],"goal":{"shared":{"binder":"b","target":"+Book","body":"±Ada*+(+(Kept±b')+(Chose±b'))"}}}|} in
          let weak={|{"method":"scoped-project","premises":["−(+Reader−Staff)+(+(Chose+Book)+(Kept+Book))"],"goal":{"shared":{"binder":"b","target":"+Book","body":"±Ada*+(+(Kept±b')+(Chose±b'))"}}}|} in
          let dir=Filename.dirname path in
          let code,human=run_from dir ["why";path;strong] in
          check (code=0 && contains human "same object" && contains human "No individual name"
                 && contains human "Candidate for b  Ada*") "lost distinction between existence and name";
          let subject={|{"method":"scoped","premises":["−City−Book"],"goal":{"shared":{"binder":"b","target":"+Book","body":"+(Lives+City)+(+(Kept±b')+(Chose±b'))"}}}|} in
          let code,human=run_from dir ["why-not";path;subject] in
          check (code=1 && contains human "predicate relations marked b'" &&
                 contains human "Lives(" && contains human "Kept(" && contains human "Chose(" &&
                 not (contains human "Every relation in the body")) "subject relation is independent";
          let code,out,err=run_from_input_streams dir ["repl";"--json";path]
              ("why "^strong^"\nwhy-not "^weak^"\nadd ±Blue*+(+Book+(Kept₂₁±Ada*)+(Chose₂₁±Ada*))\nwhy "^strong^"\nquit\n") in
          match json_records out with
          | [_;first;second;_;third;_] ->
              let detail=member "explanation" in
              let named r=member "named_witness" (detail r) in
              let verdict r=r |> member "answer" |> member "verdict" in
              check (code=0 && err="" && named first=`Bool false && verdict (detail first)=`String "yes"
                     && verdict (detail second)=`String "open" && named third=`Bool true
                     && List.exists (fun r -> (r |> member "value" |> member "name")=`String "Blue"
                         && verdict r=`String "yes") (member "rows" (detail third) |> to_list)) "projection"
          | _ -> failwith "scoped stream"));
  test "edits use current physical lines and preserve the file and prior answers" (fun () ->
      let open Yojson.Safe.Util in
      let text = "-- notes\n\n±a*+Reader\n" in
      with_temp text (fun path ->
          let session = start_session (Filename.dirname path) ["repl";"--json";path] in
          let command line = send session line; event session in
          let lines () = command "lines" |> member "lines" |> to_list |> List.map to_string in
          let support () = command "support ±a*+Reader" |> member "state" in
          Fun.protect ~finally:(fun () -> ignore (stop_session session)) (fun () ->
              let initial = member "statements" (event session) in
              check (lines () = ["-- notes";"";"±a*+Reader"]) "physical line numbering";
              let added = command "add  ±a*−Reader  " in
              check (string_field "operation" added="add" && member "file" added=`String path
                     && support ()=`String "both") "add";
              let replaced = command "replace\t3\t@term Reader" in
              check (member "declarations" replaced |> index 0 |> member "statement_id" = `Int 1
                     && support ()=`String "opposed-only") "replace";
              let before = lines () in
              List.iter (fun line ->
                  let r = command line in
                  check (member "ok" r=`Bool false && int_field "command_exit_status" r=2
                         && lines ()=before && support ()=`String "opposed-only") line)
                ["add";"add -- \255";"replace 3";"replace 3 ±a*+";"replace +1 --";
                 "retract 0";"retract 0x1";"retract 5";"retract 2 3";"lines 1"];
              let removed = command "retract 2" in
              check (member "statements" removed |> index 1 |> member "line" = `Int 3
                     && lines ()=["-- notes";"@term Reader";"±a*−Reader"]) "retract";
              check_eq (In_channel.with_open_bin path In_channel.input_all) text;
              replace_file path "±a*+";
              check (member "ok" (command "reload")=`Bool false &&
                     support ()=`String "opposed-only") "lost edits on failed reload";
              replace_file path text;
              check (member "statements" (command "reload")=initial &&
                     support ()=`String "supported-only") "reload retained unsaved changes";
              ignore (command "quit"))));
  test "human session shows editable line numbers and escapes source controls" (fun () ->
      with_temp "" (fun path ->
          let code,out,err = run_from_input_streams (Filename.dirname path) ["repl";path]
              "lines\nadd -- \027[1m\nadd ±a*+Reader\nlines\nretract 1\nlines\nquit\n" in
          check (code=0 && err="" && contains out "Empty source." &&
                 contains out "Updated in memory" && contains out "1  -- \\x1B[1m" &&
                 not (contains out "\027") && contains out "2  ±a*+Reader" &&
                 contains out "1  ±a*+Reader") "unsafe or ambiguous output"));
  test "integrity in a loaded session matches fresh checks across atomic reloads" (fun () ->
      let open Yojson.Safe.Util in
      with_temp "±a*+Reader\n±b*+Book\n" (fun path ->
          let dir=Filename.dirname path in
          let spec limit=Printf.sprintf {|{"constraints":[["±?x+Reader","±?x−Reader"]]%s}|} limit in
          let fresh q =
            let status,out=run_from dir ["support";"--json";path;q] in
            let r=json out in
            check (status=int_field "exit_status" r) "process status";
            r in
          let session=start_session dir ["repl";"--json";path] in
          let command line=send session line; event session in
          let compare_with reference query expected status =
            let r=command ("support "^query) in
            check (member "integrity" r=`String expected && member "ok" r=`Bool true &&
                   member "command_exit_status" r=`Int status &&
                   member "exit_status" reference=`Int status &&
                   member "command_status" r=member "status" reference) "session status";
            List.iter (fun k -> check (member k r=member k reference) ("different "^k))
              ["integrity";"checked";"total";"next";"complete";"violations";"steps";
               "constraints";"inputs";"identities";"work";"declarations";"rules"] in
          Fun.protect ~finally:(fun () -> ignore (stop_session session)) (fun () ->
              ignore (event session);
              let all=spec "" in
              let clean=fresh all in
              compare_with clean all "clear" 0;
              replace_file path "±a*+Reader\n\n  ±a*−Reader\n±b*+Book\n";
              let disputed=fresh all in
              compare_with clean all "clear" 0;
              ignore (command "reload");
              compare_with disputed all "violations" 5;
              let start=member "inputs" disputed |> index 1 |> member "span" |> member "start" in
              check (member "line" start=`Int 3 && member "column" start=`Int 3) "original source";
              let limited=spec (Printf.sprintf {|,"max_work":%d|} (int_field "work" disputed-1)) in
              let partial=fresh limited in
              compare_with partial limited "incomplete" 3;
              check (member "complete" partial=`Bool false && member "checked" partial=`Int 1 &&
                     member "total" partial=`Int 2 && member "assignment" (member "next" partial)=`Int 1 && List.length (member "violations" partial |> to_list)=1) "partial";
              let code,human=run_from dir ["support";path;limited] in
              check (code=3 && contains human "Integrity incomplete" &&
                     contains human "Violation of constraint 1" && contains human "line 3")
                "incomplete human response";
              replace_file path "±a*+\n";
              check (member "ok" (command "reload")=`Bool false) "invalid replacement accepted";
              compare_with disputed all "violations" 5;
              replace_file path "±b*+Book\n±a*−Reader\n";
              ignore (command "reload");
              compare_with (fresh all) all "clear" 0;
              let compare_edit ?(query=spec) line text expected status =
                check (member "ok" (command line)=`Bool true) line;
                (* Change just the independent one-shot reference on disk. *)
                replace_file path text;
                let all = query "" in
                let reference = fresh all in
                compare_with reference all expected status;
                let partial = query (Printf.sprintf {|,"max_work":%d|} (int_field "work" reference-1)) in
                compare_with (fresh partial) partial "incomplete" 3 in
              compare_edit "add ±a*+Reader" "±b*+Book\n±a*−Reader\n±a*+Reader" "violations" 5;
              compare_edit "replace 1 -- 🦉" "-- 🦉\n±a*−Reader\n±a*+Reader" "violations" 5;
              check (member "ok" (command "replace 3 ±a*+")=`Bool false) "accepted bad edit";
              compare_with (fresh all) all "violations" 5;
              compare_edit "retract 3" "-- 🦉\n±a*−Reader\n" "clear" 0;
              let query limit = Printf.sprintf
                  {|{"rules":[{"body":["±?x+Reader"],"head":"±?x+Flag"}],"constraints":[["±?x+Flag"]]%s}|}
                  limit in
              let base = "@term Flag\n±a*−Reader\n" in
              compare_edit ~query "replace 1 @term Flag" base "clear" 0;
              compare_edit ~query "add ±a*+Reader" (base ^ "±a*+Reader") "violations" 5;
              (* The two commands share an encoder. Follow the reference
                 all the way from the violation to the new physical line. *)
              let result = command ("support " ^ query "") in
              let steps = member "steps" result in
              let cited = member "violations" result |> index 0 |> member "row"
                |> member "checks" |> index 0 |> member "support" |> member "steps" in
              let derived = index 3 steps and written = index 1 steps in
              let parents = member "parents" derived |> to_list in
              let original = member "inputs" result |> index 2 in
              check (cited=`List [`Int 4] && member "id" derived=`Int 4 &&
                     member "rule" derived=`Int 1 && List.map (member "step") parents=[`Int 2] &&
                     List.map (member "key") parents=[member "key" written] &&
                     member "id" written=`Int 2 && member "premise" written=`Int 3 &&
                     member "id" original=`Int 3 && member "text" original=`String "±a*+Reader" &&
                     (member "span" original |> member "start" |> member "line")=`Int 3)
                "wrong applied parent or source after edit";
              compare_edit ~query "retract 3" base "clear" 0;
              ignore (command "quit"))));
  test "unreadable replay input is a file error with a fixed diagnostic" (fun () ->
      let check_input stdin_fd =
          let run args=run_from_streams ~stdin_fd "." ("replay"::args) in
          let code,out,err=run [] in
          check (code=2 && out="") "unreadable input misclassified";
          check_eq err "replay: file: Cannot read evidence from standard input\n";
          let code,out,err=run ["--json"] in
          check (code=2 && err="") "machine error misclassified";
          let response=json out in
          check_eq (string_field "operation" response) "replay";
          let error=Yojson.Safe.Util.(member "errors" response |> index 0) in
          check_eq (string_field "class" error) "file";
          check_eq (string_field "message" error) "Cannot read evidence from standard input" in
      let read,write=Unix.pipe ~cloexec:true () in
      Fun.protect ~finally:(fun () -> Unix.close read; Unix.close write) (fun () ->
          check_input write;
          (* Keep the writer open so an empty nonblocking read cannot return EOF. *)
          Unix.set_nonblock read;
          check_input read));
  test "save and replay in fresh processes with and without an original source" (fun () ->
      List.iter (fun (method_name,source,query,outcome) ->
          with_temp ("-- private text\n" ^ source) (fun path ->
              let dir=Filename.dirname path in
              let request=[method_name;path;query] in
              let export args=run_from_streams dir ("evidence"::args @ request) in
              let status,text,err=export [] in
              check (status=0 && err="" && contains text "private text") "full evidence";
              check_eq (string_field "schema" (json text)) "logibra-evidence-1";
              let size=String.length text in
              let bounded n=export ["--max-bytes";string_of_int n] in
              check (bounded size=(0,text,"")) "exact byte ceiling";
              List.iter (fun n ->
                  let status,out,err=bounded n in
                  check (status=2 && out="" && err<>"") "partial export")
                [0;size-1;Tfl.Evidence.max_bytes+1];
              let replay args bytes=run_from_input_streams dir ("replay"::args) bytes in
              let status,summary,err=replay ("--json"::request) text in
              let value=json summary in
              check (status=0 && err="" && not (contains summary "private text") &&
                     string_field "inputs" value="supplied" && int_field "bytes" value=size &&
                     string_field "outcome" value=outcome) "summary";
              replace_file path (source ^ " -- changed");
              let refuse args bytes =
                let status,out,err=replay args bytes in
                check (status=2 && out="" && err<>"" && not (contains err "private text")) "rejected replay" in
              refuse request text;
              refuse ["--max-work";"1"] text;
              refuse [] summary;
              refuse [] (text ^ "x");
              let status,human,err=replay [] text in
              check (status=0 && err="" && contains human "embedded" &&
                     contains human outcome && not (contains human "private text")) "standalone"))
        ["ask","±a*+A\n±b*+B","±a*+B","open";
         "signed-ask","±Ada*+(+Reader−Staff)","±Ada*+Reader","yes"]);
  test "reply allowance includes keys, punctuation, escapes and multibyte text" (fun () ->
      let value=`Assoc ["a\"b",`List [`Int 123;`String "読\n\000";`Bool true;`Null]] in
      let text=Yojson.Safe.to_string value in
      let n=String.length text in
      check_eq (Runtime_json.to_string ~max_bytes:n value) text;
      (match Runtime_json.to_string ~max_bytes:(n-1) value with
       | exception Runtime_json.Output_limit -> ()
       | _ -> failwith "oversized output published");
      check_eq (Runtime_json.to_string value) text);
  finish "tfl command tests"
