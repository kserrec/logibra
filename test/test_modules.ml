open Harness
module M = Tfl.Modules
module F = Tfl.Source_file

let path = Filename.concat

let reading_club_exe =
  path (Filename.dirname (Unix.realpath Sys.executable_name)) Reading_club_path.relative

let write root name contents =
  let ch = open_out_bin (path root name) in
  Fun.protect ~finally:(fun () -> close_out ch) (fun () -> output_string ch contents)

let fixture f =
  let root = Filename.temp_file "logibra-modules" "" |> Unix.realpath in
  Sys.remove root;
  Unix.mkdir root 0o700;
  let created = ref [] in
  let create name make =
    let file = path root name in
    if not (List.mem file !created) then created := file :: !created;
    make file in
  let put name contents = create name (fun _ -> write root name contents) in
  let clean () = List.iter (fun file -> match (Unix.lstat file).st_kind with
      | S_DIR -> Unix.rmdir file
      | _ -> Unix.unlink file) !created;
    Unix.rmdir root in
  Fun.protect ~finally:clean (fun () ->
      create "lib" (fun name -> Unix.mkdir name 0o700);
      f root put create)

let header name = "@module " ^ name ^ " positive-rules-0.1\n"
let main = header "Main"
let dep = header "Lib"
let import = "@import Lib \"lib/lib.tfl\"\n"
let simple root = M.load ~root ~entry:"main.tfl" ()
let ok = function
  | Ok x -> x
  | Error (e:F.diagnostic) -> failwith (e.path ^ " " ^ e.message)
let refused ?line ?column ?(prefix="") path kind = function
  | Ok _ -> failwith ("accepted input expecting " ^ F.kind_name kind ^ " " ^ prefix)
  | Error (e:F.diagnostic) ->
      check (e.kind=kind && e.path=path && String.starts_with ~prefix e.message
             && (line=None || e.line=line) && (column=None || e.column=column))
        (Printf.sprintf "expected %s %s %s, got %s %s %d:%d %s" path (F.kind_name kind)
           prefix e.path (F.kind_name e.kind) (Option.value e.line ~default:0)
           (Option.value e.column ~default:0) e.message)

let () =
  test "one reachable instance per normalized path, dependency order and exact profile" (fun () ->
    fixture (fun root put _ ->
      put "base.tfl" (header "Base" ^ "@export term Reader\n");
      put "lib/lib.tfl" (dep ^ "@import Base \"../base.tfl\"\n@object a*\n±a*+Base.Reader");
      put "main.tfl" (main ^ import ^ "@import Base \"./base.tfl\"\n");
      put "lib.tfl" "this unrelated file must never be read";
      let p = ok (M.load ~root ~entry:"./lib/../main.tfl" ()) in
      check (M.files p=["Base","base.tfl";"Lib","lib/lib.tfl";"Main","main.tfl"]
             && M.profile p="positive-rules-0.1") "diamond";
      put "main.tfl" (main ^ import ^ "@import Other \"./base.tfl\"\n");
      refused "main.tfl" Name_resolution ~line:3
        ~prefix:"base.tfl declares Base, expected Other" (simple root);
      put "main.tfl" (main ^ "@import Base \"base.tfl\"\n" ^ import);
      put "lib/lib.tfl" (dep ^ "@import Wrong \"../base.tfl\"\n");
      refused "lib/lib.tfl" Name_resolution ~line:2
        ~prefix:"base.tfl declares Base, expected Wrong" (simple root)));
  test "missing file, malformed import, incompatible profile and wrong identity" (fun () ->
    fixture (fun root put _ ->
      let reject kind prefix = refused "main.tfl" kind ~line:2 ~prefix (simple root) in
      put "main.tfl" (main ^ import);
      reject File "lib/lib.tfl";
      put "lib/lib.tfl" (dep ^ "  @import Base \"../base.tfl\"");
      refused "lib/lib.tfl" File ~line:2 ~column:3 ~prefix:"base.tfl" (simple root);
      put "lib/lib.tfl" (header "Other");
      reject Name_resolution "lib/lib.tfl declares Other";
      put "lib/lib.tfl" "@module Lib acyclic-rules-0.1";
      reject Outside_fragment "Incompatible profile";
      put "main.tfl" (main ^ "@import Lib lib/lib.tfl");
      reject Syntactic "Expected a double-quoted";
      put "main.tfl" (main ^ "@import Lib \"lib/lib.tfl");
      let unclosed = simple root in
      refused "main.tfl" Lexical ~line:2 ~column:13 unclosed;
      check_eq (Result.get_error unclosed).message "Unclosed quote";
      put "main.tfl" (main ^ "@module Other acyclic-rules-0.1");
      reject Syntactic "Duplicate module";
      put "main.tfl" (main ^ "@term A\n" ^ import);
      refused "main.tfl" Syntactic ~line:3 (simple root);
      put "main.tfl" "@module Main modal";
      refused "main.tfl" Outside_fragment ~line:1 (simple root)));
  test "duplicate, ambiguous and cyclic graphs point to the offending edge or header" (fun () ->
    fixture (fun root put _ ->
      let reject path line prefix = refused path Name_resolution ~line ~prefix (simple root) in
      put "main.tfl" (main ^ import ^ "@import Lib \"./lib/lib.tfl\"");
      reject "main.tfl" 3 "Duplicate import";
      put "main.tfl" (main ^ import ^ "@import Lib \"lib.tfl\"");
      reject "main.tfl" 3 "Ambiguous import";
      put "main.tfl" (main ^ import ^ "@import Other \"other.tfl\"");
      put "lib/lib.tfl" dep;
      put "other.tfl" (header "Other" ^ "@import Lib \"lib.tfl\"");
      put "lib.tfl" dep;
      reject "lib.tfl" 1 "Duplicate module";
      put "lib/lib.tfl" (dep ^ "@import Main \"../main.tfl\"");
      reject "lib/lib.tfl" 2 "Import cycle";
      put "main.tfl" (main ^ "@import Main \"main.tfl\"");
      reject "main.tfl" 2 "Import cycle"));
  test "root, traversal, symlinks in either position and special files" (fun () ->
    fixture (fun root put create ->
      put "lib/lib.tfl" dep;
      put "lib/lib.TFL" dep;
      create "redirect.tfl" (Unix.symlink "lib/lib.tfl");
      create "alias" (Unix.symlink "lib");
      create "pipe.tfl" (fun name -> Unix.mkfifo name 0o600);
      List.iter (fun target ->
          put "main.tfl" (main ^ "@import Lib \"" ^ target ^ "\"");
          refused "main.tfl" File ~line:2 ~prefix:"Expected a relative" (simple root))
        ["../lib.tfl";"lib/../../lib.tfl";"lib//lib.tfl";path root "lib/lib.tfl";"lib/lib.TFL"];
      List.iter (fun target ->
          put "main.tfl" (main ^ "@import Lib \"" ^ target ^ "\"");
          refused "main.tfl" File ~line:2 (simple root))
        ["redirect.tfl";"alias/lib.tfl";"pipe.tfl"];
      refused "." File (simple ".");
      refused "redirect.tfl" File (M.load ~root ~entry:"redirect.tfl" ())));
  test "normalized paths allow 128 components and stop before opening a 129th" (fun () ->
    fixture (fun root put create ->
      let directories n = String.concat "" (List.init n (fun _ -> "d/")) in
      let entry n = directories n ^ "main.tfl" in
      for n=1 to 127 do
        create (directories n) (fun name -> Unix.mkdir name 0o700)
      done;
      put (entry 127) main;
      let load entry = M.load ~root ~entry () in
      ignore (ok (load (entry 127)));
      ignore (ok (load ("d/../" ^ entry 127)));
      refused (entry 128) Resource_limit ~prefix:"Module path exceeds" (load (entry 128));
      put "main.tfl" (main ^ "@import Lib \"" ^ entry 128 ^ "\"");
      refused "main.tfl" Resource_limit ~line:2 ~prefix:"Module path exceeds" (simple root)));
  test "imports do not expose private, unqualified, undeclared or transitive names" (fun () ->
    fixture (fun root put _ ->
      put "base.tfl" (header "Base" ^ "@export term A");
      put "lib/lib.tfl" (dep ^ "@import Base \"../base.tfl\"\n@export object a*\n" ^
          "@term Secret\n@export term A\n@relation A 2\n@object b*");
      List.iter (fun body ->
          put "main.tfl" (main ^ import ^ body);
          refused "main.tfl" Name_resolution ~line:3 (simple root))
        ["±Lib.a*+Base.A";"±Lib.a*+A";"±Lib.a*+Lib.Secret";"±Lib.b*+Lib.A";
         "±Lib.a*+(Lib.A±Lib.a*)";"@rule ±?x+Lib.Secret => ±?x+Lib.A";
         "@rule ±?x+Lib.A => ±?x+(Lib.A±Lib.a*)";"@rule ±Lib.b*+Lib.A => ±Lib.a*+Lib.A"];
      put "main.tfl" (main ^ import ^ "  ±Lib.a*+Lib.Secret -- 私");
      refused "main.tfl" Name_resolution ~line:3 ~column:11 ~prefix:"Private" (simple root);
      put "main.tfl" (main ^ import ^ "±Lib.a*+Lib.A\n@term A\n@object a*\n±a*−A");
      ignore (ok (simple root))));
  test "local rule bindings, quoted separators, role suffix admission, acyclic checks and UTF-8" (fun () ->
    fixture (fun root put _ ->
      let prefix = dep ^ "@export term \"A.β & => --\"\n@export relation Edge 2\n@object a*\n" in
      put "lib/lib.tfl" (prefix ^ "@rule ±?x+(Edge₂₁±a*) => ±?x+\"A.β & => --\"");
      let rule = "@rule ±?y+Lib.\"A.β & => --\" => " in
      put "main.tfl" (main ^ import ^ rule ^ "±?x+(Lib.Edge±?y)");
      refused "main.tfl" Outside_fragment ~line:3 ~prefix:"Unbound variable" (simple root);
      put "main.tfl" (main ^ import ^ rule ^ "±?y+(Lib.Edge±?y)");
      ignore (ok (simple root));
      put "lib/lib.tfl" (prefix ^ "  ±a*+\xff");
      refused "lib/lib.tfl" Lexical ~line:5 ~column:7 (simple root);
      put "main.tfl" "@module Main acyclic-rules-0.1\n@term A\n@rule ±?x+A => ±?x+A";
      refused "main.tfl" Outside_fragment ~line:3 ~prefix:"Dependency cycle" (simple root)));
  test "aggregate limits and retry without a partial graph" (fun () ->
    fixture (fun root put _ ->
      put "main.tfl" (main ^ import);
      let reject () = refused "lib/lib.tfl" Resource_limit (simple root) in
      put "lib/lib.tfl" (dep ^ String.make 9997 '\n');
      reject ();
      put "lib/lib.tfl" (dep ^ "--" ^ String.make 65535 'a');
      reject ();
      let block = "--" ^ String.make 65533 'a' ^ "\n" in
      let half = String.concat "" (List.init 8 (fun _ -> block)) in
      put "main.tfl" (main ^ import ^ half);
      put "lib/lib.tfl" (dep ^ half);
      reject ();
      put "main.tfl" (main ^ import);
      put "lib/lib.tfl" (dep ^ "@term A");
      refused "main.tfl" Resource_limit (M.load ~max_work:1 ~root ~entry:"main.tfl" ());
      ignore (ok (simple root))));
  test "load budgets stop reads before UTF-8 decoding, including in dependencies" (fun () ->
    fixture (fun root put _ ->
      let tail = "--" ^ String.make 4000 'a' ^ "\xff" in
      let limited path max_work =
        refused path Resource_limit ~prefix:"Module loading exceeded"
          (M.load ~max_work ~root ~entry:"main.tfl" ()) in
      put "main.tfl" (main ^ tail);
      (* At 5000 the file fits if only one unit per byte is charged. *)
      List.iter (limited "main.tfl") [600;3000;5000];
      refused "main.tfl" Lexical (simple root);
      put "main.tfl" (main ^ import);
      put "lib/lib.tfl" (dep ^ tail);
      limited "lib/lib.tfl" 1700;
      refused "lib/lib.tfl" Lexical (simple root);
      put "lib/lib.tfl" dep;
      ignore (ok (M.load ~max_work:1700 ~root ~entry:"main.tfl" ()))));
  test "rule count and byte limits stop qualification before the next token" (fun () ->
    fixture (fun root put _ ->
      let many n = String.concat " & " (List.init n (fun _ -> "±?x+A")) in
      let rule n head = "@rule " ^ many n ^ " => " ^ head in
      let run source = put "main.tfl" source; simple root in
      let limit result = refused "main.tfl" Resource_limit ~prefix:"Linked rule fields" result in
      let prefix = main ^ "@term A\n" in
      ignore (ok (run (prefix ^ rule 1023 "±?x+A")));
      refused "main.tfl" Lexical (run (prefix ^ rule 1023 "@"));
      limit (run (prefix ^ rule 1024 "@"));
      limit (run (prefix ^ rule 1 "±?x+A\n" ^ rule 1022 "@"));
      (* The written fields are short. Each A grows by over 2 KiB when linked. *)
      let prefix = header (String.make 2048 'B') ^ "@term A\n" in
      let large n =
        let rows = List.init n (fun _ -> rule 28 "±?x+A\n") in
        run (prefix ^ String.concat "" rows ^ rule 28 "@") in
      refused "main.tfl" Lexical (large 16);
      limit (large 17);
      (* 512 linked fields at exactly 2048 bytes each. *)
      let prefix = header (String.make 2039 'B') ^ "@term A\n" in
      let rows = List.init 256 (fun _ -> rule 1 "±?x+A") in
      let full = prefix ^ String.concat "\n" rows in
      ignore (ok (run full));
      List.iter (fun extra -> limit (run (full ^ extra))) ["@";" @";"\n@rule @"]));
  test "a shared dependency consumes one file but each written import consumes one edge" (fun () ->
    fixture (fun root put _ ->
      let id i = "N" ^ string_of_int i in
      let file i = id i ^ ".tfl" in
      let edge i = Printf.sprintf "@import %s %S\n" (id i) (file i) in
      let imports count = String.concat "" (List.init count edge) in
      for i=0 to 127 do put (file i) (header (id i)) done;
      put "main.tfl" (main ^ imports 127);
      check (List.length (M.files (ok (simple root)))=128) "file boundary";
      put "main.tfl" (main ^ imports 128);
      refused "main.tfl" Resource_limit ~prefix:"More than 128" (simple root);
      for i=32 to 63 do put (file i) (header (id i) ^ imports 31) done;
      put "main.tfl" (main ^ String.concat "" (List.init 32 (fun i -> edge (32+i))));
      check (List.length (M.files (ok (simple root)))=64) "edge boundary";
      put (file 63) (header (id 63) ^ imports 32);
      refused (file 63) Resource_limit ~prefix:"More than 1024" (simple root)));
  test "linked syntax and arity errors use source columns and real declaration paths" (fun () ->
    fixture (fun root put _ ->
      put "lib/lib.tfl" (dep ^ "@export relation R 2");
      let prefix = main ^ import ^ "@object a*\n" in
      put "main.tfl" (prefix ^ "　±a*+");
      let e = simple root in
      refused "main.tfl" Syntactic ~line:4 ~column:6 e;
      check_eq (Result.get_error e).message "Expected a term, found end of input";
      List.iter (fun (suffix,count) ->
          let objects = String.concat "" (List.init count (fun _ -> "±a*")) in
          put "main.tfl" (prefix ^ "±a*+(Lib.R" ^ suffix ^ objects ^ ")");
          refused "main.tfl" Name_resolution ~line:4 ~column:6
            ~prefix:"Expected arity 2 as declared in lib/lib.tfl at line 2" (simple root))
        ["",2;"₁₂₃",2;"₃₁₂",2;"₂₄₃₁",3;"",9];
      List.iter (fun suffix ->
          put "main.tfl" (prefix ^ "±a*+(Lib.R" ^ suffix ^ "±a*±a*)");
          refused "main.tfl" Name_resolution ~prefix:"Undeclared relation" (simple root))
        ["₂₁";"₁₁₁"]));
  test "diagnostics omit generated offsets and restore written names" (fun () ->
    fixture (fun root put _ ->
      let prefix = main ^ "@object a*\n@term A\n" in
      let diagnostic input kind column message =
        put "main.tfl" (prefix ^ input);
        let result = simple root in
        refused "main.tfl" kind ~line:4 ~column result;
        check_eq (Result.get_error result).message message in
      diagnostic "　@export term \"α" Lexical 15 "Unclosed quote";
      diagnostic "  @object \"a" Lexical 11 "Unclosed quote";
      diagnostic " @rule ±?x+A => ±?x+\"β" Lexical 21 "Unclosed quote";
      let unexpected name =
        "Expected end of input after the proposition, found '" ^ name ^ "'" in
      diagnostic "±a*+A A" Syntactic 7 (unexpected "A");
      put "lib/lib.tfl" (dep ^ "@export object a*");
      put "main.tfl" (main ^ import ^ "@object a*\n@term A");
      let p = ok (simple root) in
      List.iter (fun token ->
          let result = M.ask p (" ±a*+A " ^ token) in
          refused "<query>" Syntactic ~column:8 result;
          check_eq (Result.get_error result).message (unexpected token))
        ["Lib.a*";"\"δ.π\"";"a*"]));
  test "direct declaration checks guard byte limits and decoding" (fun () ->
    let check_line ?raw code kind =
      let raw = Option.value raw ~default:code in
      let span = Tfl.Source.(span_of_range code
          (range ~start_offset:0 ~end_offset:(codepoint_length code))) in
      match Tfl.Declarations.parse ~code ~raw ~span ~next_id:1 with
      | Error (1,e) -> check (e.kind=kind) "declaration refusal class"
      | _ -> failwith "accepted a malformed or oversized declaration" in
    check_line "@term \xff" Lexical;
    check_line ~raw:"@term A" ("@term " ^ String.make 65531 'A') Resource_limit;
    check_line ~raw:("@term A --" ^ String.make 65527 'x') "@term A" Resource_limit);
  test "a borrowed descriptor never consumes a byte beyond its allowance" (fun () ->
    fixture (fun root put _ ->
      let file = path root "bytes.tfl" in
      put "bytes.tfl" "xαyz";
      let fd = Unix.openfile file [O_RDONLY] 0 in
      Fun.protect ~finally:(fun () -> Unix.close fd) (fun () ->
        List.iter (fun (start,limit) ->
            ignore (Unix.lseek fd start SEEK_SET);
            refused file Resource_limit (F.read_utf8 ~limit file fd);
            check (Unix.lseek fd 0 SEEK_CUR <= start + max 0 limit) "read past limit")
          [0,0;0,4;1,1;3,1;0,(-1)];
        ignore (Unix.lseek fd 1 SEEK_SET);
        check_eq (ok (F.read_utf8 ~limit:4 file fd)) "αyz";
        check_eq (ok (F.read_utf8 ~limit:0 file fd)) "")));
  test "the borrowed reader checks readable bytes even when file size is unknown" (fun () ->
    (* Linux procfs can report a regular file of size zero with data. *)
    let file = "/proc/version" in
    match Unix.openfile file [O_RDONLY] 0 with
    | exception Unix.Unix_error _ -> ()
    | fd ->
        Fun.protect ~finally:(fun () -> Unix.close fd) (fun () ->
          let stats = Unix.fstat fd in
          if stats.st_kind=S_REG && stats.st_size=0 && Unix.read fd (Bytes.create 2) 0 2=2 then (
            ignore (Unix.lseek fd 0 SEEK_SET);
            refused file Resource_limit (F.read_utf8 ~limit:1 file fd);
            check (Unix.lseek fd 0 SEEK_CUR=1) "unexpected cursor position")));
  let people = header "People" ^
    "@export object Ada*\n@export object Ben*\n@export term Reader\n@term Staff\n" ^
    "  ±Ada*+Staff -- 📚\n−Staff+Reader\n" in
  let from_people = "@import People \"../people.tfl\"\n" in
  let members = header "Members" ^ from_people ^
    "@export term Member\n@rule ±?who+People.Reader => ±?who+Member\n" in
  let entry = main ^ from_people ^ "@import Members \"members.tfl\"\n@term Eligible\n" ^
    "@rule ±?who+Members.Member & ±?who+People.Reader => ±?who+Eligible\n" in
  let club put =
    put "people.tfl" people;
    put "lib/members.tfl" members;
    put "lib/main.tfl" entry in
  let load root = ok (M.load ~root ~entry:"lib/main.tfl" ()) in
  test "reading club escapes source text and diagnostic paths in terminal output" (fun () ->
    fixture (fun root put create ->
      put "stdout" "";
      put "stderr" "";
      let run args =
        let capture name f = Out_channel.with_open_bin (path root name)
            (fun ch -> f (Unix.descr_of_out_channel ch)) in
        let read name = In_channel.with_open_bin (path root name) In_channel.input_all in
        let status = capture "stdout" (fun out -> capture "stderr" (fun err ->
            let exe = reading_club_exe in
            let pid = Unix.create_process exe (Array.of_list (exe::args)) Unix.stdin out err in
            snd (Unix.waitpid [] pid))) in
        status,read "stdout",read "stderr" in
      let diagnostic args =
        let status,out,err = run args in
        check (status=Unix.WEXITED 1 && out="") "expected an error on stderr only";
        err in
      create "club" (fun name -> Unix.mkdir name 0o700);
      let replace text sep = String.concat sep (String.split_on_char ' ' text) in
      put "people.tfl" (replace people "\t");
      put "club/members.tfl" (replace members "\u{2028}");
      put "club/main.tfl" entry;
      let status,output,err = run [root] in
      check_eq err "";
      let lines = String.split_on_char '\n' output in
      let ends suffix = List.exists (String.ends_with ~suffix) lines in
      check (status=Unix.WEXITED 0 && not (String.contains output '\t') &&
             ends "@export\\x09object\\x09Ada*" &&
             ends "@rule\\u{2028}±?who+People.Reader\\u{2028}=>\\u{2028}±?who+Member")
        ("unexpected reading club output " ^ String.escaped output);
      let error = diagnostic ["bad\nroot\027\u{202E}"] in
      check (String.starts_with ~prefix:"bad\\x0Aroot\\x1B\\u{202E}:" error)
        ("unexpected reading club diagnostic " ^ String.escaped error);
      put "club/main.tfl" (main ^ "@import Lib \"gone\u{2028}.tfl\"");
      let error = diagnostic [root] in
      check (String.starts_with ~prefix:"club/main.tfl:2:1 club/gone\\u{2028}.tfl " error)
        ("unexpected import diagnostic " ^ String.escaped error);
      let cwd = Sys.getcwd () in
      let error = Fun.protect ~finally:(fun () -> Sys.chdir cwd) (fun () ->
          Sys.chdir root;
          diagnostic []) in
      let prefix = path root "examples/reading_club:0:0 " in
      check (String.starts_with ~prefix error)
        ("missing default directory " ^ String.escaped error)));
  let ada = "±People.Ada*+Eligible" and ben = "±People.Ben*+Eligible" in
  let ask project goal expected =
    let r = ok (M.ask project goal) in
    check (Tfl.Answer_policy.verdict r.evidence.proof.answer=expected) ("verdict for " ^ goal);
    check (ok (M.verify project goal r.evidence)) ("replay of " ^ goal);
    r in
  test "club matches handwritten linked theory from a conflicting working directory" (fun () ->
    fixture (fun root put _ ->
      club put;
      let project = load root in
      let source = String.concat "\n"
        ["@object \"People.Ada\"*";"@object \"People.Ben\"*";"@term \"People.Reader\"";
         "@term \"People.Staff\"";"±\"People.Ada\"*+\"People.Staff\"";
         "−\"People.Staff\"+\"People.Reader\"";"@term \"Members.Member\"";"@term \"Main.Eligible\""] in
      let reader = "±?who+\"People.Reader\"" and member = "±?who+\"Members.Member\"" in
      let rules = Tfl.Rule_syntax.[{body=[reader];head=member};
                                   {body=[member;reader];head="±?who+\"Main.Eligible\""}] in
      let checks = List.map (fun (goal,person,expected) ->
          let actual = ask project goal expected in
          let linked = "±\"People." ^ person ^ "\"*+\"Main.Eligible\"" in
          let direct = Tfl.Rule_engine.ask ~mode:Recursive ~source ~rules ~goal:linked () in
          check (actual.evidence.proof=(Result.get_ok direct).evidence) "linked theory";
          goal,expected,actual) [ada,"Ada",Yes;ben,"Ben",Open] in
      fixture (fun ambient write _ ->
        write "people.tfl" (header "People" ^ "@export term Bogus");
        write "members.tfl" "not a module";
        write "lib/main.tfl" main;
        let cwd = Sys.getcwd () in
        Fun.protect ~finally:(fun () -> Sys.chdir cwd) (fun () ->
            Sys.chdir ambient;
            let fresh = load root in
            List.iter (fun (goal,expected,r) ->
                check (ask fresh goal expected=r) "ambient input changed report") checks;
            write "people.tfl" "changed again";
            let _,_,original = List.hd checks in
            check (ok (M.verify (load root) ada original.evidence))
              "ambient change invalidated proof"))));
  test "source IDs, fields and substitutions survive grounding and reject independent edits" (fun () ->
    fixture (fun root put _ ->
      club put;
      let project = load root in
      let r = ask project ada Yes in
      let e = r.evidence in
      let p = e.provenance in
      let fact = List.nth p.premises 4 and first = List.hd p.rules in
      let second = List.nth p.rules 1 and declaration = List.hd p.declarations in
      let headers = List.map (fun (s:M.source) ->
          s.header.owner,s.header.path,s.header.text,s.contents) p.sources in
      check (headers=["People","people.tfl",String.trim (header "People"),people;
                      "Members","lib/members.tfl",String.trim (header "Members"),members;
                      "Main","lib/main.tfl",String.trim main,entry]) "ordered source headers and bytes";
      check (p.question.owner="Main" && p.question.path="<query>" && p.question.text=ada)
        "question origin";
      check (second.site.owner="Main" && second.site.path="lib/main.tfl" &&
             second.site.span.start_pos.line=5 && second.head.text="±?who+Eligible"
             && List.map (fun (s:M.origin) -> s.text) second.conditions =
                ["±?who+Members.Member";"±?who+People.Reader"]) "entry rule location";
      check (declaration.premise_id=Some 1 && declaration.kind=Object &&
             declaration.exported && declaration.key=("People.Ada",true) &&
             declaration.name.text="Ada*" && declaration.name.owner="People" &&
             declaration.name.path="people.tfl" && declaration.name.span.start_pos.line=2 &&
             declaration.name.span.start_pos.column=16 && declaration.name.span.end_pos.column=20)
        "declaration identity";
      check (List.length p.premises=8 &&
             fact.owner="People" && fact.path="people.tfl" && fact.text="±Ada*+Staff"
             && fact.span.start_pos.line=6 && fact.span.start_pos.column=3
             && fact.span.end_pos.column=14 && first.site.owner="Members"
             && first.site.path="lib/members.tfl" && first.head.span.start_pos.line=4
             && first.head.text="±?who+Member" && first.head.span.start_pos.column=30
             && (List.hd first.conditions).span.start_pos.column=7) "original spans";
      let ids = List.map (fun (g:M.grounding) ->
          g.round,g.rule_id,g.assignment,g.premise_id,g.bindings) p.groundings in
      check (ids=[1,1,0,Some 9,["?who",1];2,2,0,Some 10,["?who",1]]) "production order";
      let reject provenance =
        check (not (ok (M.verify project ada {e with provenance}))) "forged provenance" in
      let g = List.hd p.groundings and src = List.hd p.sources in
      reject {p with sources={src with contents=src.contents ^ " "}::List.tl p.sources};
      let moved = {src with header={src.header with path="other.tfl"}} in
      reject {p with sources=moved::List.tl p.sources};
      reject {p with question={p.question with owner="People"}};
      reject {p with question={p.question with path="lib/main.tfl"}};
      reject {p with premises=List.rev p.premises};
      reject {p with declarations=List.tl p.declarations};
      reject {p with rules={first with head={first.head with path="main.tfl"}}::List.tl p.rules};
      reject {p with groundings={g with bindings=["?who",2]}::List.tl p.groundings};
      reject {p with groundings={g with premise_id=Some 1}::List.tl p.groundings};
      check (not (ok (M.verify project (" " ^ ada) e))) "respelt goal";
      let round = List.hd e.proof.rounds in
      let proof = {e.proof with rounds={round with additions=[]}::List.tl e.proof.rounds} in
      check (not (ok (M.verify project ada {e with proof}))) "missing derivation";
      let open_answer = (ask project ben Open).evidence.proof.answer in
      let proof = {e.proof with answer=open_answer} in
      check (not (ok (M.verify project ada {e with proof}))) "unchecked final answer";
      put "people.tfl" (people ^ "-- comment only\n");
      check (not (ok (M.verify (load root) ada e))) "stale original source";
      check (ok (M.verify project ada e)) "old snapshot changed";
      put "people.tfl" (people ^ "±Ben*+Staff\n");
      ignore (ask (load root) ben Yes);
      ignore (ask project ben Open)));
  test "local and quoted dotted names stay distinct, including identical private spellings" (fun () ->
    fixture (fun root put _ ->
      put "lib/lib.tfl" (dep ^ "@export object a*\n@export term A\n@term Hidden\n±a*+A");
      put "main.tfl" (main ^ import ^ "@object a*\n@term A\n@object \"Lib.a\"*\n" ^
          "@term \"Lib.A\"\n±a*−A\n±\"Lib.a\"*−\"Lib.A\"");
      let project = ok (simple root) in
      List.iter (fun (q,v) -> ignore (ask project q v))
        ["±a*+A",No;"±Lib.a*+Lib.A",Yes;"±\"Lib.a\"*+\"Lib.A\"",No;
         "±Lib.a*+A",Open;"±a*+Lib.a*",Open];
      List.iter (fun q -> refused "<query>" Name_resolution (M.ask project q))
        ["±a*+Lib.Hidden";"±a*+Hidden";"±Lib.a*+\"Lib.Hidden\"";"±a*+Other.A"];
      List.iter (fun (text,line,column,excerpt) ->
          let result = M.ask project text in
          refused "<query>" Lexical ~line ~column result;
          let e = Result.get_error result in
          check_eq e.message "Source is not well-formed UTF-8";
          let span = Option.get e.span in
          check (span.start_pos=span.end_pos && e.source_line=Some excerpt)
            "invalid UTF-8 must be located before checking for newlines")
        ["±a\xff",1,3,"±a\xff";"±a\xff\n+A",1,3,"±a\xff";"±a\nβ\xe2\x82",2,2,"β\xe2\x82"];
      List.iter (fun (line,column) ->
          let result = M.ask project (line ^ "\n+A") in
          refused "<query>" Syntactic ~line:1 ~column result;
          let error = Result.get_error result in
          let finish = (Option.get error.span).end_pos in
          check (error.source_line=Some line && finish.line=2 && finish.column=1)
            "multiline query excerpt or span") ["±a*",4;"",1;"±\"β\"*\r",7]));
  test "binary roles, shared bindings and alternative producers retain original rule IDs" (fun () ->
    fixture (fun root put _ ->
      put "lib/lib.tfl" (dep ^ "@export relation Edge 2\n@export object a*\n" ^
          "@export object b*\n±a*+(Edge±b*)");
      put "main.tfl" (main ^ import ^
        "@relation Seen 2\n@rule ±?y+(Lib.Edge₂₁±?x) => ±?x+(Seen±?y)\n" ^
        "@rule ±?x+(Lib.Edge±?y) => ±?x+(Seen±?y)");
      let p = ok (simple root) in
      let r = ask p "±Lib.a*+(Seen±Lib.b*)" Yes in
      ignore (ask p "±Lib.b*+(Seen±Lib.a*)" Open);
      let meta = r.evidence.provenance in
      List.iter (fun tuples ->
          let altered = {r.evidence with provenance={meta with tuples}} in
          check (not (ok (M.verify p "±Lib.a*+(Seen±Lib.b*)" altered)))
            "accepted an edited tuple index") [[];[2];[3;3]];
      check (meta.tuples=[3] && List.map (fun (g:M.grounding) ->
          g.rule_id,g.premise_id,g.bindings) meta.groundings =
        [1,Some 4,["?y",2;"?x",1];2,None,["?x",1;"?y",2]]) "reversal or producer IDs"));
  test "two-name recursive reachability agrees with direct edge and two-hop enumeration" (fun () ->
    fixture (fun root put _ ->
      let name i = if i=0 then "a*" else "b*" in
      put "main.tfl" (main ^ import ^ "@relation Path 2\n" ^
          "@rule ±?x+(Lib.Edge±?y) => ±?x+(Path±?y)\n" ^
          "@rule ±?x+(Path±?m) & ±?m+(Lib.Edge±?y) => ±?x+(Path±?y)");
      for mask=0 to 15 do
        let edge i j = mask land (1 lsl (2*i+j)) <> 0 in
        let facts = List.init 4 (fun n ->
            let i=n/2 and j=n mod 2 in
            if edge i j then "±" ^ name i ^ "+(Edge±" ^ name j ^ ")" else "") in
        put "lib/lib.tfl" (dep ^ "@export object a*\n@export object b*\n" ^
            "@export relation Edge 2\n" ^ String.concat "\n" facts);
        let p = ok (simple root) in
        for i=0 to 1 do for j=0 to 1 do
          let connected = edge i j || (edge i 0 && edge 0 j) || (edge i 1 && edge 1 j) in
          let goal = "±Lib." ^ name i ^ "+(Path±Lib." ^ name j ^ ")" in
          ignore (ask p goal (if connected then Yes else Open))
        done done
      done));
  test "proof budgets, cancellation and recovery protect both query and replay" (fun () ->
    fixture (fun root put _ ->
      club put;
      let p = load root in
      let r = ask p ada Yes in
      let exact = String.make (65_536 - String.length ada) ' ' ^ ada in
      ignore (ask p exact Yes);
      List.iter (fun text ->
          refused "<query>" Resource_limit ~prefix:"Module question exceeds" (M.ask p text);
          refused "<query>" Resource_limit ~prefix:"Module question exceeds"
            (M.verify p text r.evidence)) [exact ^ " ";exact ^ "\xff"];
      refused "lib/main.tfl" Resource_limit (M.ask ~max_work:(r.work-1) p ada);
      refused "lib/main.tfl" Resource_limit (M.verify ~max_work:1 p ada r.evidence);
      refused "lib/main.tfl" Incomplete_search (M.ask ~cancelled:(fun () -> true) p ada);
      refused "lib/main.tfl" Incomplete_search
        (M.verify ~cancelled:(fun () -> true) p ada r.evidence);
      check (ok (M.ask ~max_work:r.work p ada)=r) "did not recover"));
  test "acyclic imports preserve negative conclusions and conflicts across files" (fun () ->
    fixture (fun root put _ ->
      let prefix = "@module Lib acyclic-rules-0.1\n@export term A\n@export object a*\n" in
      put "lib/lib.tfl" (prefix ^ "±a*+A");
      let body = "@module Main acyclic-rules-0.1\n" ^ import ^
        "@term B\n@rule ±?x+Lib.A => ±?x−B\n" in
      put "main.tfl" body;
      let r = ask (ok (simple root)) "±Lib.a*+B" No in
      check_eq r.evidence.proof.profile "acyclic-rules-0.1";
      put "main.tfl" (body ^ "±Lib.a*−Lib.A");
      let conflict = ask (ok (simple root)) "±Lib.a*+B" Conflict in
      let p = conflict.evidence.provenance in
      check (p.groundings=[] && List.map (fun (s:M.origin) -> s.owner) p.premises =
        ["Lib";"Lib";"Lib";"Main";"Main"]) "inconsistent base provenance"));
  finish "modules"
