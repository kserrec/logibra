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
      put "a" "";
      let with_data = manifest ~data:["a"] () in
      let trailing text n = String.sub text 0 (String.length text-n) ^ "," ^
                            String.sub text (String.length text-n) n in
      let comment = "{/*c*/" ^ String.sub valid 1 (String.length valid-1) in
      List.iter reject [comment;trailing valid 1;trailing with_data 2];
      refused file Syntactic ~prefix:"Expected a comma or ] after data[1]"
        (build {|{"data":["a","b" "c"]}|});
      refused file Syntactic ~prefix:"Expected a comma or } after entry"
        (build {|{"entry":"main.tfl" "data":[]}|});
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
      let overlap () =
        let text = {|{"entry":"main.tfl","data":["missing",
    "lib/./lib.tfl"],"profile":"positive-rules-0.1","language":"core-0.1","schema":"logibra-project-0.1"}|} in
        refused file Name_resolution ~line:2 ~column:5
          ~prefix:"data[1] repeats a module path: lib/lib.tfl" (build text) in
      overlap ();
      List.iter (fun content -> put "lib/lib.tfl" content; overlap ())
        [dep;"malformed source";"\255\000"]));
  test "manifest, data and intermediate directories refuse symlinks and special files" (fun () ->
    project (fun file build put create ->
      put "main.tfl" main;
      put "lib/data" "bytes";
      create "alias" (Unix.symlink "lib");
      create "sym" (Unix.symlink "lib/data");
      create "pipe" (fun p -> Unix.mkfifo p 0o600);
      List.iter (fun name ->
          refused file File ~line:1 ~prefix:("data[0]: " ^ name) (build (manifest ~data:[name] ())))
        ["sym";"pipe";"lib";"alias/data"];
      put "lib/project" (manifest ());
      put "lib/main.tfl" main;
      create "lib/logibra.json" (Unix.symlink "project");
      let nested = path (Filename.dirname file) "lib/logibra.json" in
      refused nested File ~prefix:"Cannot read project manifest" (M.build nested);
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
      refused file Resource_limit ~prefix:"data[127]: Declared data exceeds" (build text);
      put (name 127) "";
      refused file Resource_limit ~prefix:"More than 128" (build (manifest ~data:(name 128::data) ()));
      let trailing = String.sub text 0 (String.length text-2) ^ ", ]}" in
      refused file Syntactic ~prefix:"Expected a JSON string for data[128]" (build trailing);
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
  test "missing fields, inaccessible targets and nested errors point to their original sites" (fun () ->
    project (fun file build put _ ->
      refused file File ~prefix:"Cannot read project manifest" (M.build file);
      let alternate = path (Filename.dirname file) "other.json" in
      refused alternate File ~prefix:"Expected an explicit path to logibra.json" (M.build alternate);
      let fields = Yojson.Safe.Util.to_assoc (Yojson.Safe.from_string (manifest ())) in
      List.iter (fun (key,_) ->
          let text = "\n  " ^ json (`Assoc (List.remove_assoc key fields)) in
          refused file Syntactic ~line:2 ~column:3 ~prefix:("Missing project member " ^ key)
            (build text)) fields;
      let text =
        "{\n  \"entry\": \"./main.tfl\",\n  \"data\": [\"z\",\n    \"./a\"],\n" ^
        "  \"profile\":\"positive-rules-0.1\", \"language\":\"core-0.1\",\"schema\":\"logibra-project-0.1\"}" in
      refused file File ~line:2 ~column:12 ~prefix:"entry: main.tfl" (build text);
      put "main.tfl" (main ^ import);
      refused "main.tfl" File ~line:2 ~prefix:"lib/lib.tfl" (build text);
      put "lib/lib.tfl" (dep ^ "@module Again acyclic-rules-0.1");
      refused "lib/lib.tfl" Syntactic ~line:2 ~prefix:"Duplicate module header" (build text);
      put "lib/lib.tfl" dep;
      refused file File ~line:4 ~column:5 ~prefix:"data[1]: a" (build text);
      put "a" "\255";
      refused file File ~line:3 ~prefix:"data[0]: z" (build text);
      put "z" "";
      let p = ok (build text) in
      check (p.data=["a";"z"] && p.entry="main.tfl") "recovery and canonical paths"));
  test "reading club builds reproduce linked rules, answers and replay across clean roots" (fun () ->
    reading_club (fun original _ -> reading_club (fun root put ->
      let open Tfl.Answer_policy in
      let load root = ok (M.build (path root filename)) in
      let run (p:M.project) ben =
        let source,rules = M.program p.snapshot in
        let ask person expected =
          let goal = "±People." ^ person ^ "*+Eligible" in
          let r = ok (M.ask p.snapshot goal) in
          let linked = "±\"People." ^ person ^ "\"*+\"Main.Eligible\"" in
          let direct = Result.get_ok (Tfl.Rule_engine.ask ~mode:Recursive ~source ~rules ~goal:linked ()) in
          check (direct.evidence=r.evidence.proof && verdict r.evidence.proof.answer=expected
                 && ok (M.verify p.snapshot goal r.evidence)) ("verdict or proof for " ^ person);
          goal,r.evidence in
        refused "<query>" Name_resolution (M.ask p.snapshot "±People.Ada*+People.Staff");
        [ask "Ada" Yes; ask "Ben" ben] in
      let p = load original in
      let evidence = run p Open in
      let unchanged () =
        let q = load root in
        check (M.files q.snapshot=["People","people.tfl";"Members","club/members.tfl";"Main","club/main.tfl"]
               && q.fingerprint=p.fingerprint && M.program q.snapshot=M.program p.snapshot
               && run q Open=evidence) "relocation";
        List.iter (fun (goal,e) -> check (ok (M.verify q.snapshot goal e)) "cross-replay") evidence in
      unchanged ();
      put "roster.csv" "Ben\n";
      put "main.tfl" "ambient invalid source";
      unchanged ();
      let people = club_source "people.tfl" in
      List.iter (fun (suffix,expected) ->
          put "people.tfl" (people ^ suffix);
          let q = load root in
          check (q.fingerprint<>p.fingerprint && run q expected<>evidence) "stale project";
          check ((M.program p.snapshot=M.program q.snapshot)=(expected=Open)) "linked source change";
          List.iter (fun (goal,e) ->
              check (not (ok (M.verify q.snapshot goal e))) "stale evidence replayed") evidence)
        ["-- a source comment\n",Open;"±Ben*+Staff\n",Yes];
      check (run p Open=evidence) "changed files affected the immutable project")));
  test "fingerprints distinguish declared paths and binary bytes under equivalent spellings" (fun () ->
    reading_club (fun root put ->
      let load ?(entry="club/main.tfl") data =
        put filename (manifest ~entry ~data ());
        ok (M.build (path root filename)) in
      let base = load [] in
      let fp ?entry data =
        let p = load ?entry data in
        check (M.program p.snapshot=M.program base.snapshot) "data affected the linked program";
        p.fingerprint in
      put "roster.csv" "Ben\n";
      let first = fp ["roster.csv"] in
      put "roster.csv" "Ben\000";
      let changed = fp ["roster.csv"] in
      put "other" "Ben\000";
      let renamed = fp ["other"] in
      put "empty" "";
      let pair = fp ["roster.csv";"empty"] in
      check_eq (fp ~entry:"./club/main.tfl" ["./empty";"lib/../roster.csv"]) pair;
      let ids = [base.fingerprint;first;changed;renamed;pair;fp ["empty"]] in
      check (List.length (List.sort_uniq String.compare ids)=List.length ids)
        "an input change reused a build identity"));
  test "the published byte framing binds the compiler, entry, module identity and binary data" (fun () ->
    project (fun _ build put _ ->
      put "main.tfl" main;
      put "β" "\000\255";
      put "a" "";
      let p = ok (build (manifest ~entry:"./main.tfl" ~data:["β";"a"] ())) in
      (* Hand-framed vector with literal byte lengths, including the
         two-byte data filename. Only the compiler varies by build. *)
      let bytes = "19:logibra-project-0.179:" ^ M.compiler ^
          "8:core-0.118:positive-rules-0.18:main.tfl8:max_work7:8000000" ^
          "1:14:Main8:main.tfl32:@module Main positive-rules-0.1\n" ^
          "1:21:a0:2:β2:\000\255" in
      let module H = Digestif.SHA256 in
      check_eq p.fingerprint ("sha256:" ^ H.to_hex (H.digest_string bytes))));
  test "project work covers both the input to the digest and the expanded program output" (fun () ->
    project (fun file build put _ ->
      let body = List.init 256 (fun i -> Printf.sprintf "@term Name%d" i) in
      let source = main ^ String.concat "\n" body in
      put "main.tfl" source;
      let p = ok (build (manifest ())) in
      let root = Filename.dirname file in
      (* Measure the existing loader independently. Avoid pinning any
         particular price for parsing, declarations or linking. *)
      let rec minimum lo hi =
        if hi-lo<=1 then hi else
        let mid = (lo+hi)/2 in
        match M.load ~max_work:mid ~root ~entry:"main.tfl" () with
        | Ok _ -> minimum lo mid
        | Error {kind=Resource_limit;_} -> minimum mid hi
        | Error e -> failwith e.message in
      let linked,_ = M.program p.snapshot in
      let floor = minimum 0 p.work + String.length source + String.length linked in
      check (p.work>=floor) "source digest or expanded output was free"));
  test "compiler stamp sorts normalized inputs and binds source bytes and tool versions" (fun () ->
    let exe = path (Filename.dirname (Unix.realpath Sys.executable_name)) Compiler_stamp_path.relative in
    fixture (fun root put _ ->
      put "first.ml" "a";
      put "second.ml" "b";
      let stamp yojson digestif a b =
        let args = [|exe;yojson;digestif;a;b|] in
        let ch = Unix.open_process_args_in exe args in
        let result = In_channel.input_all ch in
        check (Unix.close_process_in ch=Unix.WEXITED 0) "compiler stamp command";
        result in
      let cwd = Sys.getcwd () in
      Fun.protect ~finally:(fun () -> Sys.chdir cwd) (fun () ->
        Sys.chdir root;
        let original = stamp "1" "2" "first.ml" "second.ml" in
        check_eq (stamp "1" "2" "./second.ml" "first.ml") original;
        check (stamp "3" "2" "first.ml" "second.ml"<>original) "ignored Yojson version";
        check (stamp "1" "3" "first.ml" "second.ml"<>original) "ignored Digestif version";
        put "second.ml" "c";
        check (stamp "1" "2" "first.ml" "second.ml"<>original) "ignored compiler source change")));
  finish "projects"
