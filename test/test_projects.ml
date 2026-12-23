open Harness
open Module_fixture

let json = Yojson.Safe.to_string
let manifest ?(entry="main.tfl") ?(profile="positive-rules-0.1") ?(data=[]) () =
  json (`Assoc ["schema",`String "logibra-project-0.1";"language",`String "core-0.1";
         "profile",`String profile;"entry",`String entry;
         "data",`List (List.map (fun p -> `String p) data)])

let filename = "logibra.json"
let project f =
  fixture (fun root put create ->
      let file = path root filename in
      let build ?max_work text = put filename text; M.build ?max_work file in
      f file build put create)

let () =
  test "strict manifest syntax, decoded member identity and original Unicode columns" (fun () ->
    project (fun file build put _ ->
      put "main.tfl" main;
      let valid = manifest () in
      let reject text = refused file Syntactic (build text) in
      List.iter reject
        ["";"[]";"{unquoted:1}";"{/*c*/}";"{\"data\":[],}";"{\"data\":[\"a\",]}";
         "{\"data\":null}";"{\"entry\":true}";"{\"entry\":\"a\nb\"}";
         "{\"entry\":\"\\uD800\"}";"{\"entry\":\"\\uDC00\"}";"{\"entry\":\"\\x30\"}";
         "{\"schema\":\"x\", \"\\u0073chema\":\"y\"}";
         "\xef\xbb\xbf" ^ valid;valid ^ "false";valid ^ " /*comment*/"];
      let duplicate = build "{\n \"data\":[\"β\"], \"d\\u0061ta\":[]}" in
      refused file Syntactic ~line:2 ~column:16 ~prefix:"Duplicate project member data" duplicate;
      let broken = build "{\n \"entry\":\"λ\xff\"}" in
      refused file Lexical ~line:2 ~column:12 broken;
      let span = Option.get (Result.get_error broken).span in
      check (span.start_pos=span.end_pos) "bad encoding must be zero-width";
      refused file Resource_limit (build "{\"data\":[[]]}");
      refused file Syntactic ~prefix:"Unknown project member root" (build "{\"root\":\".\"}");
      put "λ.tfl" main;
      ignore (ok (build (manifest ~entry:"λ.tfl" ())))));
  test "all versions and module headers must match the requested language and profile" (fun () ->
    project (fun file build put _ ->
      let bad text = refused file Outside_fragment (build text) in
      bad "{\"schema\":\"future\"}";
      bad "{\"schema\":\"logibra-project-0.1\",\"language\":\"core-0.2\"}";
      bad (manifest ~profile:"incremental-rules-0.1" ());
      put "main.tfl" (main ^ import);
      put "lib/lib.tfl" "@module Lib acyclic-rules-0.1";
      refused "main.tfl" Outside_fragment ~line:1 ~prefix:"Project expects acyclic-rules-0.1"
        (build (manifest ~profile:"acyclic-rules-0.1" ()));
      refused "lib/lib.tfl" Outside_fragment ~line:1 ~prefix:"Project expects positive-rules-0.1"
        (build (manifest ()));
      put "main.tfl" ("@module Main acyclic-rules-0.1\n" ^ import);
      let p = ok (build (manifest ~profile:"acyclic-rules-0.1" ())) in
      check_eq (M.profile p.snapshot) "acyclic-rules-0.1"));
  test "check every declared path before opening an entry and refuse overlapping inputs" (fun () ->
    project (fun file build put _ ->
      let data xs = build (manifest ~data:xs ()) in
      List.iter (fun name ->
          refused file File ~prefix:"data[1]" (data ["absent";name]))
        ["";".";"/abs";"../other";"a/../../b";"a//b";"a/.";"a/..";"b/";"a\\b";"a\000b";"a\nb"];
      refused file File ~prefix:"data[0]" (build "{\"data\":[\"\\u002e\\u002e/out\"]}");
      refused file File ~prefix:"entry" (build (manifest ~entry:"../outside.tfl" ()));
      List.iter (fun paths -> refused file Name_resolution (data paths))
        [["data";"./data"];["lib/../main.tfl"];["./logibra.json"]];
      put "main.tfl" (main ^ import);
      put "lib/lib.tfl" dep;
      refused file Name_resolution ~prefix:"Module also declared as data"
        (data ["missing";"lib/./lib.tfl"])));
  test "manifest, data and intermediate directories refuse symlinks and special files" (fun () ->
    project (fun file build put create ->
      put "main.tfl" main;
      put "lib/data" "bytes";
      create "alias" (Unix.symlink "lib");
      create "sym" (Unix.symlink "lib/data");
      create "pipe" (fun p -> Unix.mkfifo p 0o600);
      List.iter (fun name ->
          refused file File ~line:1 ~prefix:name (build (manifest ~data:[name] ())))
        ["sym";"pipe";"lib";"alias/data"];
      put "lib/project" (manifest ());
      create "lib/logibra.json" (Unix.symlink "project");
      let nested = path (Filename.dirname file) "lib/logibra.json" in
      refused nested File (M.build nested);
      ignore (ok (build (manifest ~data:["lib/data"] ())))));
  test "binary inputs stop at the separate count and aggregate byte limits" (fun () ->
    project (fun file build put _ ->
      put "main.tfl" main;
      let name n = Printf.sprintf "item%03d" n in
      let data = List.init 128 name in
      List.iter (fun n -> put n "") data;
      let chunk = String.make 524288 '\255' in
      put (name 1) chunk;
      put (name 2) chunk;
      let text = manifest ~data () in
      ignore (ok (build text));
      put (name 127) "\000";
      refused file Resource_limit ~prefix:"Declared data exceeds" (build text);
      put (name 127) "";
      refused file Resource_limit ~prefix:"More than 128" (build (manifest ~data:(name 128::data) ()));
      ignore (ok (build text))));
  test "project work is shared across linking, input reads and output, with exact retry" (fun () ->
    project (fun file build put _ ->
      put "main.tfl" (main ^ "@object a*\n@term A\n±a*+A");
      put "blob" (String.make 6000 '\000');
      let base = manifest ~data:["blob"] () in
      let exact = base ^ String.make (65536 - String.length base) ' ' in
      let p = ok (build exact) in
      refused file Resource_limit ~prefix:"Project manifest exceeds" (build (exact ^ " "));
      refused file Resource_limit (build ~max_work:(p.work-1) exact);
      let q = ok (build ~max_work:p.work exact) in
      check (q.work=p.work && q.max_work=p.work && q.fingerprint<>p.fingerprint)
        "effective work option was ignored";
      check_eq (ok (build base)).fingerprint p.fingerprint;
      check_eq (ok (build ~max_work:max_int base)).fingerprint p.fingerprint));
  finish "projects"
