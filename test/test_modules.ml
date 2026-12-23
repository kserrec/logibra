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
      check (List.length p.sources=3 && List.length p.premises=8 &&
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
      refused "<query>" Lexical ~column:3 (M.ask project "±a\xff");
      refused "<query>" Syntactic (M.ask project "±a*\n+A")));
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
