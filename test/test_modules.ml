open Harness
module M = Tfl.Modules
module F = Tfl.Source_file

let path = Filename.concat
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
             && M.profile p="positive-rules-0.1") "diamond"));
  test "missing file, malformed import, incompatible profile and wrong identity" (fun () ->
    fixture (fun root put _ ->
      let reject kind prefix = refused "main.tfl" kind ~line:2 ~prefix (simple root) in
      put "main.tfl" (main ^ import);
      reject File "lib/lib.tfl";
      put "lib/lib.tfl" (header "Other");
      reject Name_resolution "lib/lib.tfl declares Other";
      put "lib/lib.tfl" "@module Lib acyclic-rules-0.1";
      reject Outside_fragment "Incompatible profile";
      put "main.tfl" (main ^ "@import Lib lib/lib.tfl");
      reject Syntactic "Expected a double-quoted";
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
      put "main.tfl" (prefix ^ "±a*+(Lib.R±a*±a*)");
      refused "main.tfl" Name_resolution ~line:4 ~column:6
        ~prefix:"Expected arity 2 as declared in lib/lib.tfl at line 2" (simple root)));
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
  finish "module graph"
