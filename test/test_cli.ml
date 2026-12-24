(* The CLI process boundary (PLAN 11.4, pulled ahead).

   The threat this guards is specific to a line protocol: one crash does not
   lose one answer, it loses every request behind it — and the caller cannot
   tell that from a hang. `Tfl.Safe` already guarantees the engine never raises;
   this checks that the guarantee survives the process boundary, where the new
   failure modes are JSON that will not parse, fields of the wrong type, and
   commands that do not exist. Requests and replies are exchanged in lockstep,
   so a large reply cannot fill stdout while the caller is still filling stdin.

   So the batch below deliberately interleaves garbage with real work: if any
   line kills the process, the *later* good requests go missing and the reply
   count is short. Counting replies is the test. *)

let checks = ref 0

let check name b =
  incr checks;
  if not b then failwith ("test_cli: " ^ name)

(* `dune test` runs from _build/default/test/; `dune exec` runs from the repo
   root. Same resolution the shim client uses. *)
let exe =
  if Sys.file_exists "../bin/tfl_cli.exe" then "../bin/tfl_cli.exe"
  else "_build/default/bin/tfl_cli.exe"

let rec read_lines ic acc =
  match input_line ic with
  | line -> read_lines ic (line :: acc)
  | exception End_of_file -> List.rev acc

(* Send each nonblank request and read its reply before sending the next. *)
let run (lines : string list) : string list =
  (* cloexec matters: without it the child inherits copies of the parent's own
     pipe ends, so closing our write end never delivers EOF to the child's
     stdin and both sides block forever. This test hung until it was set. *)
  let out_r, out_w = Unix.pipe ~cloexec:true ()
  and in_r, in_w = Unix.pipe ~cloexec:true () in
  let pid = Unix.create_process exe [| exe |] in_r out_w Unix.stderr in
  Unix.close in_r;
  Unix.close out_w;
  let oc = Unix.out_channel_of_descr in_w
  and ic = Unix.in_channel_of_descr out_r in
  let rec exchange acc = function
    | [] -> List.rev acc
    | line :: rest -> (
        output_string oc (line ^ "\n");
        flush oc;
        if String.trim line = "" then exchange acc rest
        else
          match input_line ic with
          | reply -> exchange (reply :: acc) rest
          | exception End_of_file ->
              failwith "CLI closed stdout before replying to every request")
  in
  let replies = exchange [] lines in
  close_out oc;
  let unexpected_replies = read_lines ic [] in
  close_in ic;
  let _, status = Unix.waitpid [] pid in
  check "the process exits cleanly even after malformed input"
    (status = Unix.WEXITED 0);
  replies @ unexpected_replies

let run_help invoked_as =
  let out_r, out_w = Unix.pipe ~cloexec:true () in
  let pid =
    Unix.create_process exe [| invoked_as; "--help" |] Unix.stdin out_w
      Unix.stderr
  in
  Unix.close out_w;
  let ic = Unix.in_channel_of_descr out_r in
  let lines = read_lines ic [] in
  close_in ic;
  let _, status = Unix.waitpid [] pid in
  check "help exits cleanly" (status = Unix.WEXITED 0);
  lines

let field name line =
  match Yojson.Safe.Util.member name (Yojson.Safe.from_string line) with
  | `String s -> s
  | `Bool b -> string_of_bool b
  | `Null -> "<absent>"
  | v -> Yojson.Safe.to_string v

(* The "kind" discriminators of an evidence array, in order. These strings are
   the logibra-runtime-0.1 variant tags a caller switches on; a renamed tag or a
   renamed "kind" field is silent interface drift (proven survivable by the
   2026-08-10 test audit until pinned here). *)
let evidence_kinds json =
  Yojson.Safe.Util.member "evidence" json
  |> Yojson.Safe.Util.to_list
  |> List.map (fun e ->
      match Yojson.Safe.Util.member "kind" e with
      | `String k -> k
      | _ -> "<missing>")

let occurrence json id text line column offset last =
  let open Yojson.Safe.Util in
  let span = member "span" json in
  let at key c i =
    let point = member key span in
    member "line" point = `Int line && member "column" point = `Int c
    && member "codepoint_offset" point = `Int i
  in
  member "id" json = `Int id && member "text" json = `String text
  && at "start" column offset && at "end" (column + last - offset) last

(* Consume the flat reply following the checked tree. Merely counting
   branches would allow a detached subtree or an empty clash to pass. *)
let check_shared_proof nodes =
  let open Yojson.Safe.Util in
  let open Tfl.Scoped in
  let premise=Plain "±Ada*+(+Reader−Staff)" in
  let rule=Each {binder="r";guard="+Reader-Staff";effect=Same
      {binder="b";target="+Book";body="±r'+(+(Chose±b')+(Kept±b'))"}} in
  let goal=Shared {binder="b";target="+Book";body="±Ada*+(+(Kept±b')+(Chose±b'))"} in
  let report=Result.get_ok (ask ~premises:[premise;rule] ~goal ()) in
  let atom (name,singular) json =
    member "name" json=`String name && member "singular" json=`Bool singular in
  let id=ref 0 in
  let rec visit parent remaining tree =
    let open Tfl.Binary_tableau in
    let node,rest=match remaining with
      | node::rest -> node,rest | [] -> failwith "missing scoped proof node" in
    incr id;
    if member "id" node<>`Int !id || member "parent" node<>`Int parent then
      failwith "detached scoped proof node";
    match tree with
    | Split (rule,children) ->
        let arg=member "argument" node in
        let kind,correct=match rule with
          | Name a -> "name",atom a arg
          | Witness -> "witness",arg=`Null
          | Universal i -> "universal",arg=`Int i
          | Complement i -> "complement",arg=`Int i in
        if not correct || member "split" node<>`String kind ||
           member "children" node<>`Int (List.length children) then failwith "wrong scoped split";
        List.fold_left (visit !id) rest children
    | Clash clash ->
        let f=member "fact" node in
        let correct=match clash with
          | Literal_clash (Class (a,i)) ->
              f<>`Null && atom a (member "class" f) && member "point" f=`Int i
          | Literal_clash (Edge (v,i,j)) ->
              f<>`Null && member "relation" f=`String v && member "from" f=`Int i && member "to" f=`Int j
          | Opposed (i,All [Member ("Reader",false);Not (Member ("Staff",false))]) ->
              member "point" node=`Int i && member "test" node=`String "(Reader and complement of Staff)"
          | Opposed _ -> failwith "unexpected opposed term in shared-reader proof" in
        if member "clash" node<>`Bool true || not correct then failwith "wrong scoped clash";
        rest in
  match report.answer with
  | Compared {positive=Closed proof;_} ->
      check "scoped trace follows every checked branch" (visit 0 nodes proof=[])
  | _ -> failwith "shared proof missing from scoped solver"

(* Matching a relation at one role needs no substitution in the other.
   The first written root below needs both identities. A later one only
   needs the link for the role that still differs. *)
let explanation_identity_paths () =
  let open Yojson.Safe.Util in
  let request program goal rules =
    let query=`Assoc ["method",`String "support";"goal",`String goal;"rules",`List rules] in
    Yojson.Safe.to_string (`Assoc ["cmd",`String "why-not";"program",`String program;"query",query]) in
  let reply line=run [line] |> List.hd |> Yojson.Safe.from_string |> member "explanation" in
  let expect side root size premises links =
    let ids field f=member field side |> to_list |> List.map f |> List.sort compare in
    check "selected proof cites just the connecting identities and recorded steps"
      (member "root" side=`Int root && member "size" side=`Int size
       && ids "premises" (fun p -> member "id" p |> to_int)=premises
       && ids "identities" (fun l -> member "via" l |> member "premise" |> to_int)=links) in
  List.iter (fun (sign,side) ->
      let edge a x="±"^a^"*"^sign^"(Read±"^x^"*)" in
      List.iter (fun (a,x,link) ->
          let source=String.concat "\n" ["±a*+b*";"±x*+y*";edge "a" "x";edge a x] in
          List.iter (fun q ->
              let r=reply (request source q []) in
              expect (member side r) 4 2 [link;4] [link])
            ["±b*+(Read±y*)";"±y*+(Read₂₁±b*)"])
        ["b","x",2;"a","y",1]) ["+","support";"−","opposition"];
  let both=reply (request "±a*+b*\n±b*+c*\n±b*−c*" "±c*+b*" []) in
  expect (member "support" both) 2 1 [2] [];
  expect (member "opposition" both) 3 1 [3] [];
  let separate="±a*+b*\n±x*+y*\n±b*−x*" in
  List.iter (fun (goal,size,premises,links) ->
      let answer=reply (request separate goal []) in
      expect (member "opposition" answer) 3 size premises links)
    ["±x*+b*",1,[3],[]; "±b*+y*",2,[2;3],[2]; "±y*+a*",3,[1;2;3],[1;2]];
  let link i=Printf.sprintf "±p%d*+p%d*" i (i+1) in
  let chain=String.concat "\n" (List.init 256 link) in
  (* Repeated walks to the representative used up the display budget
     before reaching the exact match near the end of a long chain. *)
  let last=reply (request chain (link 255) []) in
  expect (member "support" last) 256 1 [256] [];
  let rule=`Assoc ["body",`List [`String "±b*+A"];"head",`String "±a*+B"] in
  let derived=reply (request "±a*+b*\n±b*+c*\n±c*+A\n@term B" "±a*+B" [rule]) in
  expect (member "support" derived) 5 3 [2;3] [2]

let explanation_commands () =
  explanation_identity_paths ();
  let open Yojson.Safe.Util in
  let replies = run [
      {|{"cmd":"signed-ask","program":"±Ada*+Reader","query":"±Ada*+Reader"}|};
      {|{"cmd":"why","program":"±Ada*+Reader","query":"±Ada*+Reader"}|};
      {|{"cmd":"why","program":"±a*+A\n±a*+B\n@term C","query":{"method":"support","rules":[{"body":["±?x+A","±?x+B"],"head":"±?x+C"},{"body":["±?x+A"],"head":"±?x+C"}],"goal":"±a*+C"}}|};
      {|{"cmd":"why","program":"±a*+b*\n±b*+B","query":{"method":"support","goal":"±a*+B"}}|};
      {|{"cmd":"why","program":"","query":{"method":"signed-ask","goal":"±a*+A","goal":"±b*+B"}}|};
      {|{"cmd":"why","program":"","max_work":10,"query":{"method":"signed-ask","goal":"+A+A","max_work":10}}|};
      {|{"cmd":"why","program":"","query":{"method":"signed-ask","premises":["+A+A"],"goal":"+A+A"}}|};
      {|{"cmd":"why","program":"±Ada*+(+Reader−Staff)","query":{"method":"scoped-project","premises":[{"each":"r","guard":"+Reader-Staff","same":{"binder":"b","target":"+Book","body":"±r'+(+(Chose±b')+(Kept±b'))"}}],"goal":{"shared":{"binder":"b","target":"+Book","body":"±Ada*+(+(Kept±b')+(Chose±b'))"}}}}|}
    ] |> List.map Yojson.Safe.from_string in
  match replies with
  | [native;why;rules;alias;duplicate;limit;ignored;shared] ->
      let detail = member "explanation" in
      let proof = detail why |> member "answer" |> member "proof" |> member "positive" in
      check "why preserves the entire signed refutation"
        (proof <> `Null && proof = (native |> member "answer" |> member "positive" |> member "refutation"));
      let side = detail rules |> member "support" in
      let step = member "steps" side |> index 1 in
      check "smaller second root, original binding and exact parent"
        (member "alternatives" side = `Int 2 && member "size" side = `Int 2
         && member "root" side = member "id" step && member "rule" step = `Int 2
         && (member "binding" step |> index 0 |> member "variable") = `String "?x"
         && (member "binding" step |> index 0 |> member "value" |> member "name") = `String "a"
         && (member "parents" step |> index 0 |> member "step") = `Int 1
         && List.length (member "premises" side |> to_list) = 1);
      let alias = detail alias |> member "support" in
      check "substitution includes its identity premise"
        (member "size" alias = `Int 2 && List.length (member "premises" alias |> to_list) = 2
         && (member "identities" alias |> index 0 |> member "via" |> member "premise") = `Int 1);
      List.iter (fun r -> check "no ambiguous or ignored fields"
          (member "ok" r = `Bool false && detail r = `Null)) [duplicate;limit;ignored];
      let p = detail shared in
      let answer = member "answer" p in
      let nodes = member "proof" answer |> member "positive" |> to_list in
      check_shared_proof nodes;
      check "shared witness proved independently of names"
        (member "verdict" answer = `String "yes" && member "named_witness" p = `Bool false
         && (member "rows" p |> index 0 |> member "answer" |> member "verdict") = `String "open")
  | _ -> failwith "explanation stream"

let why_not_commands () =
  let open Yojson.Safe.Util in
  let partial command=Printf.sprintf
      {|{"cmd":"%s","program":"±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff\n","query":"±?who+Reader","max_work":20000}|} command in
  (match run (List.map partial ["signed-find";"why";"why-not"]) |> List.map Yojson.Safe.from_string with
   | [native;why;why_not] ->
       let r=member "answer" native in
       let candidate field c=member field c,member "statement_id" c,member "span" c in
       let expected=member "coverage" r |> member "unchecked" |> to_list |> List.map (candidate "key") in
       List.iter (fun reply ->
           let p=member "explanation" reply in
           check "partial trace retains each unchecked key, order and original position"
             (List.length expected=2 && member "complete" p=`Bool false
              && member "stop" p=`String "work_limit" && member "work" p=member "work" r
              && (member "unchecked" p |> to_list |> List.map (candidate "value"))=expected))
         [why;why_not]
   | _ -> failwith "partial explanations");
  let replies=run [
      {|{"cmd":"signed-ask","program":"±Cal*+Staff\n@term Reader","query":"±Cal*+Reader"}|};
      {|{"cmd":"why-not","program":"±Cal*+Staff\n@term Reader","query":"±Cal*+Reader"}|};
      {|{"cmd":"why-not","program":"±Ben*−Reader","query":"±Ben*+Reader"}|};
      {|{"cmd":"why-not","program":"±Ada*+Reader\n±Ada*−Reader","query":"±Ada*+Reader"}|};
      {|{"cmd":"why-not","program":"±Ada*+Reader\n±Ada*−Reader","query":{"method":"support","goal":"±Ada*+Reader"}}|};
      {|{"cmd":"why-not","program":"±Cal*+Staff\n@term Reader","query":{"method":"support","goal":"±Cal*+Reader"}}|};
      {|{"cmd":"why-not","program":"±Cal*+Staff","query":"±Cal*+(Read+Book)"}|};
      {|{"cmd":"why-not","program":"±Ada*+Reader","query":"±Ada*+Reader","max_work":1}|};
      {|{"cmd":"why-not","program":"±Ada*+Reader","query":"±Ada*+Reader"}|}
    ] |> List.map Yojson.Safe.from_string in
  let detail=member "explanation" in
  let answer r=member "answer" (detail r) in
  let suggested a=(member "suggestions" a |> index 0 |> member "kind")=`String "suggestion" in
  (match replies with
   | [native;cal;ben;conflict;both;neither;unsupported;limited;ada] ->
       let model side=member "answer" native |> member side |> member "model" in
       let a=answer cal in
       check "open shows the native models in the correct directions"
         (member "operation" cal=`String "why-not" && member "reason" a=`String "open"
          && suggested a && member "countermodel" a=model "positive"
          && member "model_for_question" a=model "negative" && model "positive"<>model "negative");
       let a=answer ben in
       check "contrary evidence includes a refutation and only the countermodel"
         (member "reason" a=`String "contrary" && member "countermodel" a<>`Null
          && member "model_for_question" a=`Null && member "suggestions" a=`Null
          && (member "proof" a |> member "negative")<>`Null);
       let c=answer conflict and b=detail both in
       check "inconsistent base vs independent support for both signs"
         (member "reason" c=`String "conflict" && member "countermodel" c=`Null
          && (member "proof" c |> member "base")<>`Null && member "state" b=`String "both"
          && (member "support" b |> member "root")=`Int 1
          && (member "opposition" b |> member "root")=`Int 2 && member "suggestions" b=`Null);
       check "no invented countermodel for absent support"
         (member "state" (detail neither)=`String "neither" && suggested (detail neither)
          && member "countermodel" (detail neither)=`Null);
       List.iter (fun (r,kind) -> check ("refused "^kind^" without a verdict")
           (member "ok" r=`Bool false && detail r=`Null
            && (member "errors" r |> index 0 |> member "class")=`String kind))
         [unsupported,"outside_fragment"; limited,"resource_limit"];
       check "positive recovery does not invent missing premises"
         (member "reason" (answer ada)=`String "established"
          && member "countermodel" (answer ada)=`Null && member "suggestions" (answer ada)=`Null)
   | _ -> failwith "why-not stream");
  let scoped=run [
      {|{"cmd":"why-not","program":"±Ada*+(+Reader−Staff)","query":{"method":"scoped-project","premises":["−(+Reader−Staff)+(+(Chose+Book)+(Kept+Book))"],"goal":{"shared":{"binder":"b","target":"+Book","body":"±Ada*+(+(Kept±b')+(Chose±b'))"}}}}|};
      {|{"cmd":"why-not","program":"-Barber-Barber","query":{"method":"scoped","goal":{"self":"s","body":"+Barber+(Shaves±s')"}}}|};
      {|{"cmd":"why-not","program":"-Barber-Barber","query":{"method":"scoped","goal":{"self":"s","body":"+Barber+(Shaves±x')"}}}|};
      {|{"cmd":"why-not","program":"−(+Student+Cheats)+Found","query":{"method":"scoped","goal":{"each":"s","guard":"+Student+Cheats","test":"±s'+Found"}}}|}
    ] |> List.map Yojson.Safe.from_string in
  match scoped with
  | [weak;empty;capture;conditional] ->
      let a=answer weak in
      let validate model same =
        let ada=member "owners" model |> index 0 |> member "point" in
        let facts=member "facts" model |> to_list in
        let objects verb=List.filter_map (fun f ->
            if member "relation" f=`String verb && member "from" f=ada
            then Some (member "to" f) else None) facts in
        let members name=List.filter_map (fun f ->
            if member "class" f<>`Null && (member "class" f |> member "name")=`String name
            then Some (member "point" f) else None) facts in
        let books=members "Book" in
        let choices verb=List.filter (fun p -> List.mem p books) (objects verb) in
        let chosen=choices "Chose" and kept=choices "Kept" in
        List.mem ada (members "Reader") && not (List.mem ada (members "Staff"))
        && chosen<>[] && kept<>[] && List.exists (fun p -> List.mem p kept) chosen=same in
      check "weak rule admits separate books and also a common book"
        (member "verdict" a=`String "open" && validate (member "countermodel" a) false
         && validate (member "model_for_question" a) true && suggested a);
      check "empty countermodel survives encoding"
        ((member "countermodel" (answer empty) |> member "size")=`Int 0);
      check "unbound local refused before distributed conditional succeeds"
        (member "ok" capture=`Bool false && member "verdict" (answer conditional)=`String "yes")
  | _ -> failwith "scoped explanation stream"

let explanation_diagnostics () =
  let open Yojson.Safe.Util in
  List.iter (fun directive ->
      let raw="   "^directive^" -- here" in
      let program=`String ("-- α\n"^raw^"\n+T+T") in
      let request cmd fields=Yojson.Safe.to_string
          (`Assoc (["cmd",`String cmd;"program",program] @ fields)) in
      let query=`Assoc ["method",`String "scoped";"goal",`String "+T+T"] in
      match run [request "compile" [];request "why-not" ["query",query]]
            |> List.map Yojson.Safe.from_string with
      | [compiled;error] ->
          let declared=member "declarations" compiled |> index 0 |> member "span" in
          let failure=member "errors" error |> index 0 in
          check ("refusal identifies the original "^directive)
            (declared<>`Null && member "span" failure=declared &&
             member "where" failure=`String "line 2" && member "source_line" failure=`String raw)
      | _ -> failwith "declaration refusal replies")
    ["@object Ada*";"@term A";"@relation R 2"];
  (* The same local field label can denote a program line or an extra
     premise supplied by the caller. Only the former has a file offset. *)
  let located=run [
      {|{"cmd":"why-not","program":"-- αβ\n  +B+B\n  +A¹+B  -- doc","query":{"method":"scoped","goal":"+B+B"}}|};
      {|{"cmd":"why","program":"-- αβ\n  +B+B","query":{"method":"scoped","premises":["+A¹+B"],"goal":"+B+B"}}|}
    ] |> List.map (fun line -> Yojson.Safe.from_string line |> member "errors" |> index 0) in
  let at err where raw line col offset =
    let span=member "span" err in
    let start=member "start" span in
    member "class" err=`String "outside_fragment" && member "where" err=`String where &&
    member "source_line" err=`String raw && member "line" start=`Int line &&
    member "column" start=`Int col && member "codepoint_offset" start=`Int offset &&
    (member "end" span |> member "codepoint_offset")=`Int (offset+5) in
  (match located with
   | [source;extra] ->
       check "scoped program refusal points into the original Unicode source"
         (at source "line 3" "  +A¹+B  -- doc" 3 3 15);
       check "scoped extra premise stays local to its own body"
         (at extra "premise 2 body" "+A¹+B" 1 1 0)
   | _ -> failwith "scoped diagnostic count");
  (* The repeated verb fits the source limit but its many occurrences
     across the checked tree exceed the independent display budget. *)
  let verb=String.make 61000 'K' in
  let crowded=Printf.sprintf
      {|{"cmd":"why","program":"±Ada*+(+Reader−Staff)\n±Ben*+Staff","query":{"method":"scoped-project","premises":[{"each":"r","guard":"+Reader-Staff","same":{"binder":"b","target":"+Book","body":"±r'+(+(Chose±b')+(%s±b'))"}}],"goal":{"shared":{"binder":"b","target":"+Book","body":"±Ada*+(+(%s±b')+(Chose±b'))"}}}}|}
      verb verb in
  let replies=run [
      {|{"cmd":"why-not","program":"±Ada*+Reader","query":"±?who+(Read+Book)"}|};
      {|{"cmd":"why","program":"±Ada*+Reader","query":"+-  ?x+(Read+Book)"}|};
      {|{"cmd":"why-not","program":"±Ada*+Reader","max_work":null,"query":"±Ada*+Reader"}|};
      {|{"cmd":"why","program":"±Ada*+Reader","max_work":null,"query":{"method":"signed-ask","max_work":10000,"goal":"±Ada*+Reader"}}|};
      {|{"cmd":"why","program":"","query":{"method":"signed-find"}}|};
      {|{"cmd":"why","program":"","query":{"method":"scoped","goal":{"shared":{}}}}|};
      crowded;
      {|{"cmd":"why-not","program":"±\"?who\"*+Reader","query":"±\"?who\"*+Reader"}|}
    ] |> List.map Yojson.Safe.from_string in
  let failure r=member "errors" r |> index 0 in
  match replies with
  | [named;alias;limit;twice;missing;bad;large;quoted] ->
      List.iter (fun (r,column) ->
          check "unsupported named predicate keeps the predicate location"
            (member "class" (failure r)=`String "outside_fragment" &&
             (failure r |> member "span" |> member "start" |> member "column")=`Int column))
        [named,6;alias,7];
      List.iter (fun r -> check "null work limit must be refused"
          (member "error" r<>`Null && member "explanation" r=`Null)) [limit;twice];
      List.iter (fun r -> check "malformed explanation retains its own source"
          (member "where" (failure r)=`String "explanation request")) [missing;bad];
      check "display refusal never truncates an explanation"
        (member "class" (failure large)=`String "resource_limit"
         && member "where" (failure large)=`String "explanation" && member "explanation" large=`Null);
      check "quoted question mark stays ground"
        ((quoted |> member "explanation" |> member "method")=`String "signed-ask")
  | _ -> failwith "diagnostic reply count"

let signed_commands () =
  let open Yojson.Safe.Util in
  let cmd name fields = Yojson.Safe.to_string (`Assoc (("cmd", `String name) :: fields)) in
  let ask program query =
    cmd "signed-ask" [ ("program", `String program); ("query", `String query) ]
  and consistent program = cmd "signed-consistency" [ ("program", `String program) ]
  and compare left right =
    cmd "signed-equivalence" [ ("left", `String left); ("right", `String right) ]
  in
  (* n owners, n+1 witnesses forced into disjoint classes. At four
     owners the reply exceeds a typical pipe, at five search runs out. *)
  let crowded n =
    let names = List.init n (Printf.sprintf "−s%d*") |> String.concat "" in
    let witness i =
      let bit j = Printf.sprintf "%sX%d" (if i land (1 lsl j) = 0 then "−" else "+") j in
      "+A+(" ^ String.concat "" (List.init 3 bit) ^ ")"
    in
    String.concat "\n" (("−(" ^ names ^ ")+(+A−A)") :: List.init (n + 1) witness)
  in
  let timed = cmd "signed-consistency" ["program",`String (crowded 5); "timeout_ms",`Int 1] in
  let valid = {|{"cmd":"parse","tfl":"-A+B","timeout_ms":5000}|} in
  let bad = List.map (fun n ->
      Printf.sprintf {|{"cmd":"parse","tfl":"-A+B","timeout_ms":%s}|} n)
      ["0"; "-1"; "86400001"; "1.5"; "null"; "\"100\""; "1,\"timeout_ms\":5000"] in
  let results = run (bad @ [timed;valid;{|{"cmd":"parse","tfl":"-A+B"}|}]) in
  List.iteri (fun i _ -> check "invalid or duplicate timeout"
                 (field "class" (List.nth results i)="usage")) bad;
  (match List.rev results with
   | normal::success::expired::_ ->
       check "deadline returned a protocol stop, followed by a successful request"
         (field "class" expired="timeout" && field "ok" expired="<absent>" &&
          field "error" expired<>"<absent>" && success=normal && field "ok" success="true")
   | _ -> failwith "short supervised transcript");
  let refusals =
    [ (ask "−A+(+B+(R+C))" "−A+B", "outside_fragment");
      (consistent "−A+(+B+[+Y+Z])", "outside_fragment");
      (compare "+A+B" "+C¹+D", "outside_fragment");
      (ask "−A+(+B−C)" "+A+Z", "name_resolution");
      (compare "+A+\"\xff\"" "+A+\"�\"", "lexical");
      (consistent (crowded 5), "resource_limit");
      (ask (crowded 5) "+A+A", "resource_limit") ]
  in
  let queries =
    [ ask "−X+(+Y+Z)" "  −X+Y ";
      ask "−X−(+Y+Z)" "−X−Y";
      ask "+A+B\n+A+C" "+A+(+B+C)";
      ask "±Ada*+(+Reader−Staff)" "±Ada*+Staff";
      ask "±Ada*+(+Reader−Staff)\n±Ada*+Staff" "±Ada*+Reader";
      consistent "±Ada*+(+Reader−Staff)\n±Ada*+Staff";
      compare "+a+a" "−(−a)+a";
      compare "−D+(+A+(+B−C))" "−D+(+A+B−C)";
      consistent (crowded 4);
      consistent "";
      compare "−A+(+B+C)" "−A+B" ]
  in
  let invalid =
    [ cmd "signed-ask" [ ("program", `String "") ];
      cmd "signed-consistency" [ ("program", `Bool false) ];
      cmd "signed-equivalence" [ ("left", `String "+A+B") ] ]
  in
  let requests = invalid @ List.map fst refusals @ queries in
  let replies = run requests |> List.map Yojson.Safe.from_string |> Array.of_list in
  check "one reply per line including large signed proofs" (Array.length replies = List.length requests);
  let no_answer r = not (List.mem_assoc "answer" (to_assoc r)) in
  List.iteri (fun i _ ->
      let reply = replies.(i) in
      check "refuse malformed signed requests"
        (to_string (member "error" reply) <> "" && no_answer reply)) invalid;
  List.iteri (fun i (_, kind) ->
      let r = replies.(List.length invalid + i) in
      check ("no partial signed answer on " ^ kind)
        (member "ok" r = `Bool false && no_answer r &&
         member "class" (index 0 (member "errors" r)) = `String kind)) refusals;
  let results =
    List.mapi (fun i request ->
        let r = replies.(List.length invalid + List.length refusals + i) in
        let a = member "answer" r in
        check "explicit profile and schema survive the process boundary"
          (member "ok" r = `Bool true && member "schema" r = `String "logibra-runtime-0.1"
           && member "operation" r = member "cmd" (Yojson.Safe.from_string request)
           && member "schema" a = `String "logibra-signed-0.1"
           && member "profile" a = `String "signed-terms-0.1"
           && to_int (member "work" a) > 0);
        a) queries |> Array.of_list
  in
  let side i name status key evidence =
    let r = member name results.(i) in
    member "complete" r = `Bool true && member "status" r = `String status
    && member key r = Yojson.Safe.from_string evidence && List.length (to_assoc r) = 3
  in
  let verdict i v = member "verdict" results.(i) = `String v in
  let yes = results.(0) in
  check "ordered case proof, source IDs, denial and dictionary"
    (verdict 0 "yes" && occurrence (member "goal" yes) 0 "  −X+Y " 1 3 2 6
     && occurrence (index 0 (member "inputs" yes)) 1 "−X+(+Y+Z)" 1 1 0 9
     && member "tfl" (member "query" yes) = `String "−X+Y"
     && member "tfl" (member "denial" yes) = `String "+X−Y"
     && List.map (member "name") (to_list (member "vocabulary" yes))
        = [ `String "X"; `String "Y"; `String "Z" ]
     && side 0 "positive" "established" "refutation"
          {|[{"impossible":4},{"test":1},{"fails":0},{"test":2},{"fails":1},{"fails":0}]|}
     && side 0 "negative" "not-entailed" "model" "[]");
  check "negative group and separate witnesses remain open"
    (List.map (member "id") (to_list (member "inputs" results.(2))) = [ `Int 1; `Int 2 ]
     && occurrence (index 1 (member "inputs" results.(2))) 2 "+A+C" 2 1 5 9
     && verdict 1 "open" && side 1 "positive" "not-entailed" "model" "[[1,2]]"
     && verdict 2 "open" && side 2 "positive" "not-entailed" "model" "[[1,2],[1,3]]");
  check "no has a proof of the denial"
    (verdict 3 "no" && side 3 "negative" "established" "refutation"
      {|[{"impossible":1},{"test":3},{"fails":0},{"fails":1}]|});
  check "conflict skips both sides and retains the standalone check"
    (verdict 4 "conflict" && List.assoc "positive" (to_assoc results.(4)) = `Null
     && List.assoc "negative" (to_assoc results.(4)) = `Null
     && member "consistency" results.(4) = member "consistency" results.(5)
     && side 5 "consistency" "inconsistent" "refutation"
          {|[{"impossible":1},{"test":3},{"fails":2},{"fails":1}]|});
  check "class comparison uses two directional checks"
    (member "equivalent" results.(6) = `Bool false
     && side 6 "forward" "countermodel" "model" "[[1],[]]"
     && side 6 "reverse" "countermodel" "model" "[]"
     && member "equivalent" results.(7) = `Bool true
     && List.for_all (fun name ->
         let r = member name results.(7) in
         member "status" r = `String "established" && member "complete" r = `Bool true
         && to_list (member "refutation" r) <> []) [ "forward"; "reverse" ]
     && member "equivalent" results.(10) = `Bool false
     && member "forward" results.(10) = member "positive" yes
     && side 10 "reverse" "countermodel" "model" "[[1,2]]");
  check "the unqualified legacy operation still uses the one-world table"
    (match run [ {|{"cmd":"equivalence","left":"+a+a","right":"−(−a)+a"}|} ] with
     | [ line ] ->
         let r = Yojson.Safe.from_string line in
         member "method" r = `String "dnf" && member "equivalent" r = `Bool true && no_answer r
     | _ -> false);
  let events = member "consistency" results.(8) |> member "refutation" |> to_list in
  (* Reconstruct the proof solely from the wire events. A well-shaped
     tree can still put a child under the wrong owner or cite a premise
     before that premise has actually failed in this branch. *)
  let open Tfl.Signed_terms in
  let rec local = function
    | `Assoc [ ("test", `Int id) ] :: rest ->
        let no, rest = local rest in
        let yes, rest = local rest in
        (Cases (id, no, yes), rest)
    | `Assoc [ ("fails", `Int id) ] :: rest -> (Fails id, rest)
    | _ -> failwith "invalid local proof event"
  in
  let rec tree = function
    | `Assoc [ ("impossible", `Int point) ] :: rest ->
        let reason, rest = local rest in
        (Impossible (point, reason), rest)
    | (`Assoc fields as join) :: rest when List.length fields = 2 ->
        let point = to_int (member "join" join) in
        let owners = to_list (member "owners" join) |> List.map to_int in
        let reason, rest = local rest in
        let rest, children =
          List.fold_left_map (fun remaining owner ->
              let child, rest = tree remaining in
              (rest, (owner, child))) rest owners
        in
        (Join (point, reason, children), rest)
    | _ -> failwith "invalid join event"
  in
  let proof, remaining = tree events in
  let module S = Tfl.Runtime.Signed in
  let k = Tfl.Runtime.compile (crowded 4) |> Result.get_ok in
  let report = S.consistency k |> Result.get_ok in
  check "one complete signed proof replays on the original program"
    (remaining = [] &&
     S.verify_consistency k { report with result = Tfl.Answer_policy.Closed proof } = Ok true);
  check "next model is empty" (side 9 "consistency" "consistent" "model" "[]")

let declarations () =
  let open Yojson.Safe.Util in
  let compile source =
    Yojson.Safe.to_string (`Assoc [ "cmd", `String "compile"; "program", `String source ])
  in
  match run [ compile "@object a*\n@relation R 2\n@term T";
              compile "@term A\n@term A"; compile "@relation R 3"; compile "+X+Y" ]
        |> List.map Yojson.Safe.from_string with
  | [ first; fail; rel; plain ] ->
      let ds = member "declarations" first |> to_list in
      let cols d f =
        let span = member f d in
        let col side = member side span |> member "column" |> to_int in
        (col "start", col "end")
      in
      check "compilation separates ordered declarations from logical occurrences"
        (member "extension" first = `String "declarations-0.1"
         && List.map (member "statement_id") ds = [`Int 1; `Null; `Int 2]
         && List.map (member "kind") ds = [`String "object"; `String "relation"; `String "term"]
         && List.map (member "arity") ds = [`Null; `Int 2; `Null]
         && List.map (member "text") ds = [`String "@object a*"; `String "@relation R 2"; `String "@term T"]
         && member "key" (List.hd ds) = `Assoc ["name", `String "a"; "singular", `Bool true]
         && cols (List.hd ds) "name_span" = (9,11)
         && cols (List.nth ds 1) "arity_span" = (13,14)
         && cols (List.nth ds 1) "span" = (1,14)
         && member "arity_span" (List.hd ds) = `Null
         && member "statements" first |> to_list |> List.length = 2);
      let absent j = not (List.mem "extension" (keys j) || List.mem "declarations" (keys j)) in
      check "bad files expose no partial table and the next request starts fresh"
        (absent fail && member "ok" fail = `Bool false && not (List.mem "statements" (keys fail))
         && member "statements" rel = `List []
         && (member "declarations" rel |> index 0 |> member "arity") = `Int 3
         && absent plain && member "ok" plain = `Bool true)
  | _ -> failwith "declaration protocol lost a reply"

let named_bindings () =
  let open Yojson.Safe.Util in
  let program = "±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff" in
  let request cmd fields =
    Yojson.Safe.to_string (`Assoc (("cmd", `String cmd) :: ("program", `String program) :: fields))
  in
  let query src = ("query", `String src) in
  let find fields = request "signed-find" (query "±?who+Reader" :: fields) in
  let asks = List.map (fun name -> request "signed-ask" [query ("±" ^ name ^ "*+Reader")])
      ["Ada";"Ben";"Cal"] in
  let invalid =
    List.map (fun value -> find ["max_work", value])
      [`String "20000"; `Bool true; `Float 1.5; `Int 0; `Int (-1); `Int 8000001; `Null]
    @ [ find ["max_work", `Int 1; "max_work", `Int 20000]; request "signed-find" [] ]
  in
  let replies = run (invalid @ [find ["max_work", `Int 1];
      request "signed-find" [query "±?who+Missing"]; find ["max_work", `Int 20000];
      request "signed-consistency" []; find []] @ asks)
    |> List.map Yojson.Safe.from_string |> Array.of_list in
  let n = List.length invalid in
  for i = 0 to n-1 do
    check "bad or duplicate work limit or missing query is a protocol error"
      (member "error" replies.(i) <> `Null && not (List.mem "answer" (keys replies.(i))))
  done;
  List.iteri (fun i kind ->
      let j = replies.(n+i) in
      check "named input failure has no coverage or answer"
        (member "ok" j = `Bool false && not (List.mem "answer" (keys j))
         && (member "errors" j |> index 0 |> member "class") = `String kind))
    ["resource_limit";"name_resolution"];
  let answer i = member "answer" replies.(n+i) in
  let complete = answer 4 and partial = answer 2 in
  let template = member "template" complete in
  check "named protocol and template bind the original token"
    (member "operation" replies.(n+4) = `String "signed-find" &&
     member "schema" complete = `String "logibra-bindings-0.1"
     && member "profile" complete = `String "named-unary-0.1"
     && member "base" complete = answer 3 && member "base" partial = answer 3
     && member "source" template = `String "±?who+Reader" && member "variable" template = `String "?who"
     && (member "variable_span" template |> member "start" |> member "column") = `Int 2
     && (member "variable_span" template |> member "end" |> member "column") = `Int 6
     && (member "span" template |> member "end" |> member "column") = `Int 13);
  let rows = member "rows" complete |> to_list in
  let candidates = List.map (member "candidate") rows in
  check "the three full evidence objects match three separate ground requests"
    (List.map (member "evidence") rows = [answer 5; answer 6; answer 7]
     && List.map (member "statement_id") candidates = [`Int 1;`Int 2;`Int 3]
     && List.map (fun c -> member "key" c |> member "name") candidates =
        [`String "Ada";`String "Ben";`String "Cal"]
     && List.for_all (fun c -> (member "key" c |> member "singular") = `Bool true) candidates
     && List.map (fun c -> member "span" c |> member "start" |> member "codepoint_offset")
        candidates = [`Int 1; `Int 23; `Int 36]);
  let cov c = member "coverage" c in
  check "a work cutoff preserves the completed prefix and cites each unchecked key"
    (member "limit" partial = `Int 20000 && member "work" partial = `Int 20000
     && member "rows" partial = `List [List.hd rows]
     && member "status" (cov partial) = `String "partial"
     && member "reason" (cov partial) = `String "work_limit"
     && member "unchecked" (cov partial) = `List (List.tl candidates)
     && member "status" (cov complete) = `String "complete"
     && List.assoc "reason" (to_assoc (cov complete)) = `Null
     && member "unchecked" (cov complete) = `List []);
  let huge = String.make 65527 'X' in
  let special src = Yojson.Safe.to_string
      (`Assoc ["cmd", `String "signed-find"; "program", `String src; query "±?x+Reader"]) in
  match run [special ("@term Reader\n±" ^ huge ^ "*+T"); special "±n′+Reader"]
        |> List.map (fun line -> Yojson.Safe.from_string line |> member "answer") with
  | [limited; recovered] ->
      check "a grounded byte refusal differs from exhaustion and preserves the full key"
        (member "rows" limited = `List [] && member "status" (cov limited) = `String "partial"
         && member "reason" (cov limited) = `String "ground_size"
         && (member "unchecked" (cov limited) |> index 0 |> member "key" |> member "name")
            = `String huge && to_int (member "work" limited) < to_int (member "limit" limited));
      check "a primed candidate stays unstarred on the following request"
        ((member "rows" recovered |> index 0 |> member "candidate" |> member "key")
         = `Assoc ["name", `String "n'"; "singular", `Bool false])
  | _ -> failwith "missing large binding reply or recovery"

let fuzz_stream () =
  let open Boundary_samples in
  let request i =
    let query = mutate i fact in
    let fields = ["cmd",`String "signed-ask";"program",`String program;"query",`String query] in
    let wire = Yojson.Safe.to_string (`Assoc fields) in
    match (i/16) mod 3 with
    | 0 -> let raw = line i wire in if String.trim raw="" then "?" else raw
    | 1 -> wire
    | _ -> Yojson.Safe.to_string (`Assoc (("timeout_ms",`Int 5000)::fields)) in
  let probe = {|{"cmd":"parse","tfl":"-A+B"}|} in
  let inputs = List.init 192 (fun i -> [request i;probe]) |> List.concat in
  let results = run inputs |> Array.of_list in
  check "fuzz response framing" (Array.length results=384);
  let accepted=ref 0 in
  for i=0 to 191 do
    let response=Yojson.Safe.from_string results.(2*i) in
    let next=results.(2*i+1) in
    check (Printf.sprintf "engine recovery after sample %d" i)
      (ordinary response && field "ok" next="true" && field "tfl" next="−A+B");
    if Yojson.Safe.Util.member "ok" response=`Bool true then incr accepted
  done;
  check "engine fuzz mix" (!accepted>0 && !accepted<192);
  Printf.printf "engine fuzz: %d accepted, %d refused, 192 successful follow-ups\n%!"
    !accepted (192 - !accepted)

let () =
  fuzz_stream ();
  named_bindings ();
  declarations ();
  explanation_commands ();
  why_not_commands ();
  explanation_diagnostics ();
  signed_commands ();
  (match
     run
       [
         {|{"cmd":"check","premises":["−(−a*)+b*","+X+Y","+X−Y"],"conclusion":"−(−X)+X"}|};
         {|{"cmd":"query","program":"−(−a*)+b*\n+X+Y\n+X−Y","query":"−(−X)+X"}|};
         {|{"cmd":"consistency","program":"−(−a*)+b*\n+X+Y\n+X−Y\n+(−X)+(−X)"}|};
       ]
   with
  | [ argument; query; consistency ] ->
      check "singleton argument is valid"
        (field "verdict" argument = "valid" && field "method" argument = "PZ");
      let decided line =
        let info = field "completeness" line in
        field "method" line = "PZ" && field "complete" info = "true"
      in
      let support = Yojson.Safe.from_string (field "support" query) in
      check "joint proof in query response"
        (field "verdict" query = "yes" && decided query
        && evidence_kinds support = [ "singleton-refutation" ]);
      let c = Yojson.Safe.from_string consistency in
      check "joint proof in consistency response"
        (field "status" consistency = "inconsistent" && decided consistency
        && evidence_kinds c = [ "singleton-refutation" ]);
      let open Yojson.Safe.Util in
      let tree json = member "evidence" json |> index 0 |> member "tree" in
      let proof = tree support in
      (* The three witnesses are pairwise incompatible. Assigning a
         second one to the same owner must close exactly that branch.
         Check all nested identifiers independently of the serializer. *)
      let rec replay assigned witness node =
        let cases = to_list (member "cases" node) in
        witness <= 3 && member "split" node = `Int witness
        && not (List.mem_assoc "closed" (to_assoc node))
        && List.map (member "owner") cases = [ `Int 4; `Int 5 ]
        && List.for_all
             (fun branch ->
               let owner = member "owner" branch and reason = member "reason" branch in
               if List.mem owner assigned then reason = `Assoc [ ("closed", owner) ]
               else replay (owner :: assigned) (witness + 1) reason)
             cases
      in
      check "the query and its denial close both named branches"
        (proof = tree c && replay [] 1 proof);
      let checked =
        run [ {|{"cmd":"ask","program":"−(−a*)+b*\n+X+Y\n+X−Y","query":"−(−X)+X"}|} ]
        |> List.hd |> Yojson.Safe.from_string |> member "answer"
      in
      check "checked positive support retains the same complete split tree"
        (member "verdict" checked = `String "yes" &&
         member "refutation" (member "positive" checked) = proof)
  | _ -> failwith "lost a singleton coverage reply");
  let help = run_help "logibra-engine" in
  check "help names the installed executable"
    (match help with
    | first_line :: _ ->
        first_line = "logibra-engine — JSON over stdio, one request per line."
    | [] -> false);

  let requests =
    let malformed_utf8 = String.make 1 (Char.chr 0xC3) in
    [
      {|{"cmd":"check","premises":["-M+P","-S+M"],"conclusion":"-S+P"}|};
      (* garbage, sandwiched so anything it kills is visible downstream *)
      {|not json at all|};
      {|{"cmd":"nope"}|};
      {|{"cmd":"parse"}|};
      {|{"cmd":"parse","tfl":42}|};
      {|{"cmd":"check","premises":"not a list","conclusion":"-S+P"}|};
      {|{"cmd":"parse","tfl":"every man is mortal"}|};
      {|{"cmd":"parse","tfl":"-Man+Mortal"}|};
      (* the 5.3 abstention has to reach the caller as `unknown`, never
         `invalid` — this is the boundary the Python client will read *)
      {|{"cmd":"check","premises":["+S^2+P","+S^2+Q"],"conclusion":"+P+Q"}|};
      {|{"cmd":"render","tfl":"+Officer^1+(Sign+Contract)"}|};
      {|{"cmd":"compile","program":"-Man+Animal\n+-Socrates*+Man"}|};
      {|{"cmd":"compile","program":"-Man+Animal\n+oops("}|};
      {|{"cmd":"query","program":"+-Socrates*+Man\n-Man+Mortal","query":"+-Socrates*+Mortal"}|};
      {|{"cmd":"describe","program":"+-Socrates*+Man\n-Man+Animal\n-Man+Mortal","term":"Socrates*"}|};
      {|{"cmd":"consistency","program":"+-Socrates*+Man\n-Man+Mortal\n+-Socrates*-Mortal"}|};
      {|{"cmd":"equivalence","left":"-Dog+Mammal","right":"-(−Mammal)+(−Dog)"}|};
      (* the fifth evidence variant: a numerical decision record *)
      {|{"cmd":"query","program":"+C^3-H\n-C+E","query":"-E+H"}|};
      "{\"cmd\":\"parse\",\"tfl\":\"+S+" ^ malformed_utf8 ^ "(\"}";
    ]
  in
  let replies = run requests in
  check "every request got exactly one reply — nothing was lost to a crash"
    (List.length replies = List.length requests);
  let r = Array.of_list replies in
  check "a valid syllogism is certified" (field "verdict" r.(0) = "valid");
  check "unparseable JSON is an error, not a crash"
    (field "error" r.(1) = "line is not valid JSON");
  check "an unknown command names the ones that exist"
    (field "error" r.(2) <> "<absent>"
    && Yojson.Safe.Util.member "commands" (Yojson.Safe.from_string r.(2))
       <> `Null);
  check "a missing field is reported by name"
    (field "error" r.(3) = {|missing field "tfl"|});
  check "a field of the wrong type is reported by name"
    (field "error" r.(4) = {|field "tfl" must be a string|});
  check "a premises field that is not a list is reported"
    (field "error" r.(5) = {|field "premises" must be a list of strings|});
  (* The taxonomy class is the router's escalation signal (5.1) and the
     coverage statistic 4.6 counts, so it has to survive serialization. *)
  check "a refused formula carries its taxonomy class"
    (field "ok" r.(6) = "false" && field "class" r.(6) = "syntactic");
  check "a parsed formula comes back canonical, with its English"
    (field "ok" r.(7) = "true" && field "english" r.(7) = "every man is mortal");
  check "the numerical abstention reaches the caller as unknown (5.3)"
    (field "verdict" r.(8) = "unknown" && field "method" r.(8) = "numerical");
  check "render speaks the quantity word on a relational predicate (5.0)"
    (field "english" r.(9) = "many officer sign some contract");
  check "compile returns stable statement records"
    (field "ok" r.(10) = "true"
    && field "schema" r.(10) = "logibra-runtime-0.1"
    &&
    let statements =
      Yojson.Safe.Util.member "statements" (Yojson.Safe.from_string r.(10))
      |> Yojson.Safe.Util.to_list
    in
    List.length statements = 2
    && Yojson.Safe.Util.member "source_line" (List.hd statements)
       = `String "-Man+Animal"
    && Yojson.Safe.Util.member "span" (List.hd statements) <> `Null);
  let compile_errors =
    Yojson.Safe.Util.member "errors" (Yojson.Safe.from_string r.(11))
    |> Yojson.Safe.Util.to_list
  in
  check "a malformed program is refused as one complete unit"
    (field "ok" r.(11) = "false"
    && field "schema" r.(11) = "logibra-runtime-0.1"
    && List.length compile_errors = 1
    && Yojson.Safe.Util.member "where" (List.hd compile_errors)
       = `String "line 2"
    && Yojson.Safe.Util.member "end_position" (List.hd compile_errors) = `Int 6
    && Yojson.Safe.Util.member "source_line" (List.hd compile_errors)
       = `String "+oops("
    && Yojson.Safe.Util.member "span" (List.hd compile_errors) <> `Null);
  let query_json = Yojson.Safe.from_string r.(12) in
  check "program query exposes support and explicit completeness"
    (field "verdict" r.(12) = "yes"
    && field "method" r.(12) = "PZ"
    && Yojson.Safe.Util.member "complete"
         (Yojson.Safe.Util.member "completeness" query_json)
       = `Bool true
    && List.mem "closure-certificate"
         (evidence_kinds (Yojson.Safe.Util.member "support" query_json)));
  let describe_json = Yojson.Safe.from_string r.(13) in
  let describe_answers =
    Yojson.Safe.Util.member "answers" describe_json |> Yojson.Safe.Util.to_list
  in
  check "term descriptions carry proof support"
    (field "method" r.(13) = "bounded-saturation"
    && List.length describe_answers = 3
    && List.for_all
         (fun answer ->
           Yojson.Safe.Util.member "lines"
             (Yojson.Safe.Util.member "support" answer)
           |> Yojson.Safe.Util.to_list <> [])
         describe_answers);
  let consistency_json = Yojson.Safe.from_string r.(14) in
  check "program consistency exposes its refutation evidence"
    (field "status" r.(14) = "inconsistent"
    && Yojson.Safe.Util.member "complete"
         (Yojson.Safe.Util.member "completeness" consistency_json)
       = `Bool true
    && List.mem "proof" (evidence_kinds consistency_json));
  let equivalence_json = Yojson.Safe.from_string r.(15) in
  check "equivalence exposes its bounded rewrite witness"
    (field "equivalent" r.(15) = "true"
    && field "method" r.(15) = "rewrite"
    && Yojson.Safe.Util.member "complete"
         (Yojson.Safe.Util.member "completeness" equivalence_json)
       = `Bool false
    && evidence_kinds equivalence_json = [ "rewrite-path" ]);
  let numerical_support =
    Yojson.Safe.Util.member "support" (Yojson.Safe.from_string r.(16))
  in
  check "a numerical no carries its decision record across the boundary"
    (field "verdict" r.(16) = "no"
    && field "method" r.(16) = "numerical"
    && field "tfl" (field "query" r.(16)) = "−E+H"
    && field "tfl" (field "proposition" (field "support" r.(16))) = "+E−H"
    && List.mem "numerical-decision" (evidence_kinds numerical_support));
  (match run [ {|{"cmd":"query","program":"−S−P","query":"+S^2+P"}|} ] with
  | [ line ] ->
      let info = field "completeness" line in
      check "a quantified question survives numerical abstention"
        (field "tfl" (field "query" line) = "+S²+P"
        && field "verdict" line = "unknown" && field "method" line = "numerical"
        && field "complete" info = "false" && field "reason" info = "numerical-rule-set"
        && List.assoc_opt "support" (Yojson.Safe.Util.to_assoc (Yojson.Safe.from_string line))
           = Some `Null)
  | _ -> failwith "expected one quantified query response");
  (match run [
     {|{"cmd":"describe","program":"−[+C+P]+A","term":"[+C^2+P]"}|};
     {|{"cmd":"describe","program":"−[+C+P]+A","term":"[+C+P]"}|};
   ] with
  | [ refused; accepted ] ->
      let open Yojson.Safe.Util in
      let error = Yojson.Safe.from_string refused in
      check "describe refuses a quantified term without a substitute answer"
        (member "ok" error = `Bool false
        && not (List.mem_assoc "answers" (to_assoc error))
        && match to_list (member "errors" error) with
           | [ e ] -> member "class" e = `String "outside_fragment"
                      && member "where" e = `String "term"
           | _ -> false);
      let answers = Yojson.Safe.from_string accepted |> member "answers" |> to_list in
      check "the following ordinary description returns the original fact"
        (match answers with
        | [ answer ] -> member "tfl" (member "proposition" answer) = `String "−[+C+P]+A"
        | _ -> false)
  | _ -> failwith "lost a description reply");
  check "malformed UTF-8 source cannot corrupt a JSON response"
    (field "ok" r.(17) = "false"
    && field "class" r.(17) = "lexical"
    && field "source_line" r.(17) = "+S+\\xC3(");
  let ask program query =
    Yojson.Safe.to_string
      (`Assoc [ ("cmd", `String "ask"); ("program", `String program); ("query", `String query) ])
  in
  let valid = "+A+\"�\"" and invalid = "+A+\"\xff\"" in
  (match run [ ask valid invalid; ask invalid valid; ask invalid "+A+\"\xfe\"";
               ask valid valid ] with
   | [ bad_query; bad_program; both; recovered ] ->
       List.iter
         (fun line ->
           let open Yojson.Safe.Util in
           let json = Yojson.Safe.from_string line in
           check "invalid bytes cannot select another quoted name"
             (member "ok" json = `Bool false && not (List.mem_assoc "answer" (to_assoc json)) &&
              member "class" (index 0 (member "errors" json)) = `String "lexical"))
         [ bad_query; bad_program; both ];
       check "literal U+FFFD still denotes the intended atom"
         (field "verdict" (field "answer" recovered) = "yes")
   | _ -> failwith "malformed input lost a reply");

  (* A truth table near the public atom limit is much larger than an OS pipe.
     Reading it before sending the following request proves the documented
     lockstep protocol remains live in both directions. *)
  let replies =
    run
      [
        {|{"cmd":"equivalence","left":"-a+(+b+c+d+e+f+g+h+i+j+k+l+m+n+o)","right":"-a+(+b+c+d+e+f+g+h+i+j+k+l+m+n+o)"}|};
        {|{"cmd":"parse","tfl":"-Man+Mortal"}|};
      ]
    |> Array.of_list
  in
  check "a response larger than an OS pipe completes without deadlock"
    (Array.length replies = 2
    && String.length replies.(0) > 500_000
    && field "method" replies.(0) = "dnf"
    && evidence_kinds (Yojson.Safe.from_string replies.(0)) = [ "truth-table" ]
    );
  check "the request after a large response is still processed"
    (field "ok" replies.(1) = "true");

  (* An empty line is not a request and must not produce a reply, or the
     caller's reply-to-request pairing silently shifts by one. *)
  let replies = run [ ""; "   "; {|{"cmd":"parse","tfl":"-Man+Mortal"}|} ] in
  check "blank lines are skipped rather than answered" (List.length replies = 1);

  (* The limit has to apply while reading, before Yojson allocates a complete
     hostile line. Draining the rejected line is equally important: the valid
     request after it proves the long-lived process remains synchronized. The
     overflow tail must be well past the cap — with a single excess byte the
     undrained remainder is only the newline, and the 2026-08-10 test audit
     proved a drain-free reader passes that. Leftover junk this long instead
     surfaces as a spurious extra reply and fails the reply count. *)
  let oversized = String.make (1_048_576 + 1_024) 'x' in
  let replies =
    run [ oversized; {|{"cmd":"parse","tfl":"-Man+Mortal"}|} ] |> Array.of_list
  in
  check "an oversized protocol line gets one structured refusal"
    (Array.length replies = 2 && field "class" replies.(0) = "resource_limit");
  check "the request after an oversized line is still processed"
    (field "ok" replies.(1) = "true");

  (* A line-count bound alone did not constrain candidate construction between
     accepted lines: this 69-byte valid program used to block the lockstep
     stream for more than five seconds. The refusal and following success pin
     both the work budget and stream recovery. *)
  let compound =
    "+(" ^ String.concat "" (List.init 32 (fun _ -> "+A")) ^ ")+P"
  in
  let started = Unix.gettimeofday () in
  let replies =
    run
      [
        Printf.sprintf {|{"cmd":"query","program":"%s","query":"-X+Y"}|}
          compound;
        {|{"cmd":"parse","tfl":"-Man+Mortal"}|};
      ]
    |> Array.of_list
  in
  let elapsed = Unix.gettimeofday () -. started in
  let resource_errors =
    Yojson.Safe.Util.member "errors" (Yojson.Safe.from_string replies.(0))
    |> Yojson.Safe.Util.to_list
  in
  check "a pathological valid query is refused within the process latency gate"
    (elapsed < 2.0
    && Array.length replies = 2
    &&
    match resource_errors with
    | [ failure ] ->
        Yojson.Safe.Util.member "class" failure = `String "resource_limit"
    | _ -> false);
  check "the request after inference work exhaustion is still processed"
    (field "ok" replies.(1) = "true");

  (* The describe operation had its own unbounded path: its candidate-
     subsumption step is quadratic in the collected candidate count, and that
     count follows the program's proposition count, not the line cap. A legal
     ~7 KB program of many same-subject facts blocked the lockstep stream for
     seconds (audit 2026-08-11). The deterministic regression signal is the
     class of the reply: with the shared work budget the search refuses with
     `resource_limit`, and the following request still gets a reply; without it
     the same input returns a successful answer set (and blocks the stream on
     the way). No wall-clock bound is asserted — `dune test` runs the suites in
     parallel, so elapsed time here is contended and not a reliable signal; the
     bounded-latency guarantee is pinned deterministically by the raised work
     limit in the Program regression. *)
  let dense_program =
    String.concat "\\n" (List.init 900 (fun i -> Printf.sprintf "-A+B%d" i))
  in
  let replies =
    run
      [
        Printf.sprintf {|{"cmd":"describe","program":"%s","term":"A"}|}
          dense_program;
        {|{"cmd":"parse","tfl":"-Man+Mortal"}|};
      ]
    |> Array.of_list
  in
  (* Extract the refusal class without assuming a refusal: a non-refused
     describe (the pre-fix behavior) has no "errors" array, and that must read
     as a clean assertion failure, not a crash inside the test. *)
  let refusal_class reply =
    match Yojson.Safe.Util.member "errors" (Yojson.Safe.from_string reply) with
    | `List (failure :: _) -> Yojson.Safe.Util.member "class" failure
    | _ -> `Null
  in
  check
    "a pathological valid describe is refused as resource_limit, not answered"
    (Array.length replies = 2
    && refusal_class replies.(0) = `String "resource_limit");
  check "the request after describe work exhaustion is still processed"
    (field "ok" replies.(1) = "true");

  (* The last three points cannot share two named individuals. The
     preceding choices consume the search budget before that proof ends. *)
  let points =
    "−(−a*)+b*" :: List.init 14 (fun i -> Printf.sprintf "+P%d+P%d" i i)
    @ [ "+X+Y"; "+X−Y" ]
  in
  let program = String.concat "\\n" points in
  let replies =
    run [
      Printf.sprintf {|{"cmd":"query","program":"%s","query":"−(−X)+X"}|} program;
      Printf.sprintf {|{"cmd":"consistency","program":"%s\n+(−X)+(−X)"}|} program;
      {|{"cmd":"query","program":"±s*+A","query":"±s*+A"}|};
    ] |> Array.of_list
  in
  check "joint assignment exhaustion refuses both operations without a verdict"
    (Array.length replies = 3 && refusal_class replies.(0) = `String "resource_limit"
    && refusal_class replies.(1) = `String "resource_limit"
    && field "verdict" replies.(0) = "<absent>"
    && field "status" replies.(1) = "<absent>");
  check "a normal query after singleton exhaustion still works"
    (field "verdict" replies.(2) = "yes");

  let checked =
    run
      [ {|{"cmd":"ask","program":"−A+B","query":"+A+Z"}|};
        {|{"cmd":"ask","program":"−A+B\n+C¹+D","query":"−A+B"}|};
        Printf.sprintf {|{"cmd":"ask","program":"%s","query":"−(−X)+X"}|} program;
        {|{"cmd":"ask","program":"−A+B","query":"+A+B"}|};
        {|{"cmd":"ask","program":"±a*+A\n±a*−A\n−Z+Z","query":"+Z+Z"}|};
        {|{"cmd":"ask","program":"−A+B\n±a*+A","query":"±a*+B"}|} ]
    |> Array.of_list
  in
  check "one checked reply per request" (Array.length checked = 6);
  (* The generic [field] helper conflates null and absent, and turns
     booleans into text. These distinctions are part of the answer schema. *)
  let get key line =
    List.assoc_opt key (Yojson.Safe.Util.to_assoc (Yojson.Safe.from_string line))
  in
  List.iteri
    (fun i kind ->
      check ("checked refusal: " ^ kind)
        (refusal_class checked.(i) = `String kind
         && field "schema" checked.(i) = "logibra-runtime-0.1"
         && get "ok" checked.(i) = Some (`Bool false)
         && get "answer" checked.(i) = None))
    [ "name_resolution"; "outside_fragment"; "resource_limit" ];
  let answer i = field "answer" checked.(i) in
  let open_result = answer 3 and conflict = answer 4 and yes = answer 5 in
  check "checked result version is independent of the engine"
    (field "schema" checked.(3) = "logibra-runtime-0.1"
     && field "operation" checked.(3) = "ask"
     && field "schema" open_result = "logibra-answer-0.1"
     && field "profile" open_result = "atomic-0.1"
     && field "method" open_result = "PZ"
     && match get "work" open_result with Some (`Int n) -> n > 0 | _ -> false);
  let model result key status rows =
    let evidence = field key result in
    get "model" evidence = Some (Yojson.Safe.from_string rows)
    && get "complete" evidence = Some (`Bool true)
    && field "status" evidence = status && get "refutation" evidence = None
  in
  check "open carries two models in the right order"
    (field "verdict" open_result = "open"
     && model open_result "consistency" "consistent" "[]"
     && model open_result "positive" "not-entailed" "[]"
     && model open_result "negative" "not-entailed" "[[1,2]]");
  check "a conflict withholds both sides, even on an unrelated question"
    (field "verdict" conflict = "conflict"
     && field "status" (field "consistency" conflict) = "inconsistent"
     && get "refutation" (field "consistency" conflict) = Some (`Assoc [ ("closed", `Int 1) ])
     && get "model" (field "consistency" conflict) = None
     && get "positive" conflict = Some `Null && get "negative" conflict = Some `Null);
  check "recovery retains atom keys, denial, proof and model"
    (field "verdict" yes = "yes" && field "tfl" (field "query" yes) = "±a*+B"
     && field "tfl" (field "denial" yes) = "−B−a*"
     && get "vocabulary" yes = Some (Yojson.Safe.from_string
        {|[{"name":"A","singular":false},{"name":"B","singular":false},{"name":"a","singular":true}]|})
     && field "status" (field "positive" yes) = "established"
     && get "complete" (field "positive" yes) = Some (`Bool true)
     && get "refutation" (field "positive" yes) = Some (`Assoc [ ("closed", `Int 1) ])
     && get "model" (field "positive" yes) = None
     && model yes "negative" "not-entailed" "[[1,2,3]]");
  check "evidence refers to ordered source occurrences, including duplicates"
    (match run
       [ {|{"cmd":"ask","program":"-- 𐐀\n  −A+B -- omit\n\n−A+B\n±a*+A","query":"  ±a*+B "}|} ]
     with
     | [ line ] -> (
         let answer = field "answer" line in
         match (get "goal" answer, get "premises" answer) with
         | Some goal, Some (`List [ a; b; c ]) ->
             occurrence goal 0 "  ±a*+B " 1 3 2 7
             && occurrence a 1 "−A+B" 2 3 7 11
             && occurrence b 2 "−A+B" 4 1 21 25
             && occurrence c 3 "±a*+A" 5 1 26 31
         | _ -> false)
     | _ -> false);

  (* Valid JSON is not necessarily a request object. Yojson's member helper
     raises on these shapes, so the object check must happen before lookup. *)
  let replies =
    run
      [
        "[]";
        {|"scalar"|};
        "null";
        "42";
        {|{"cmd":"parse","tfl":"-Man+Mortal"}|};
      ]
    |> Array.of_list
  in
  check "valid non-object JSON is refused without killing the stream"
    (Array.length replies = 5
    && Array.for_all
         (fun reply -> field "error" reply = "request must be a JSON object")
         (Array.sub replies 0 4));
  check "a request after non-object JSON is still processed"
    (field "ok" replies.(4) = "true");

  let support_rows = run [
    {|{"cmd":"support","program":"±a*+P","query":"±a*+P","query":"±a*−P"}|};
    {|{"cmd":"support","program":"±a*+P","query":"±a*+P","max_work":1}|};
    {|{"cmd":"support","program":"±a*+P","query":{"goal":"±a*+P","goal":"±a*−P"}}|};
    {|{"cmd":"support","program":"±a*+P","query":{"goal":"±a*+P","max_work":1}}|};
    {|{"cmd":"support","program":"±a*+P\n±a*−P","query":"±a*+P"}|};
    {|{"cmd":"support","program":"±a*+P\n@term Q","query":{"goal":"±a*+Q","rules":[{"body":["±?x+P"],"head":"±?x+Q"}]}}|};
    {|{"cmd":"support","program":"±a*+P\n±a*−P","query":{"conditions":["±?x+P"],"columns":["?x"]}}|}
  ] |> Array.of_list in
  check "invalid support fields and budget exhaustion withhold the state"
    (Array.for_all (fun r -> field "state" r="<absent>") (Array.sub support_rows 0 4) &&
     Array.for_all (fun r -> field "error" r="support expects exactly cmd, program and query")
       (Array.sub support_rows 0 2) &&
     Array.for_all (fun r -> field "ok" r="false") (Array.sub support_rows 2 2) &&
     List.map (fun i -> Yojson.Safe.from_string support_rows.(i)
          |> Yojson.Safe.Util.member "errors" |> Yojson.Safe.Util.index 0
          |> Yojson.Safe.Util.member "class") [2;3] =
       [`String "syntactic";`String "resource_limit"]);
  check "independent reasons survive protocol recovery"
    (field "state" support_rows.(4)="both" &&
     field "support" support_rows.(4)={|{"reason":"derived","steps":[1]}|} &&
     field "opposition" support_rows.(4)={|{"reason":"derived","steps":[2]}|});
  check "support rule and selection operations"
    (field "state" support_rows.(5)="supported-only" &&
     field "opposition" support_rows.(5)={|{"reason":"no-derivation","steps":[]}|} &&
     field "groups" support_rows.(6)={|[{"values":[{"name":"a","singular":true}],"members":[0],"state":"both","witnesses":[0],"opponents":[0]}]|});
  let denial fields =
    Printf.sprintf {|{"cmd":"support","program":"±a*+P\n±a*−Q\n±b*+P","query":{"constraints":[["±?x+Q","±?x−Q"]],"rules":[{"body":["±?x+P"],"head":"±?x+Q"}]%s}}|} fields in
  let integrity=run [denial {|,"goal":"±a*+P"|};denial {|,"columns":[]|};
                     denial {|,"constraints":[]|};denial ""] |> Array.of_list in
  check "mixed or duplicate constraint requests withhold all findings"
    (Array.for_all (fun r -> field "ok" r="false" && field "violations" r="<absent>")
       (Array.sub integrity 0 3));
  let complete=Yojson.Safe.from_string integrity.(3) in
  let open Yojson.Safe.Util in
  let violation=member "violations" complete |> index 0 in
  let first=member "row" violation |> member "checks" |> index 0 in
  check "a rule creates a disputed violation with both proof references"
    (member "integrity" complete=`String "violations" && member "complete" complete=`Bool true &&
     member "constraint" violation=`Int 1 && member "state" first=`String "both" &&
     member "steps" (member "opposition" first)=`List [`Int 2] &&
     member "steps" (member "support" first)=`List [`Int 6] &&
     (member "steps" complete |> index 5 |> member "rule")=`Int 1);
  let limit=to_int (member "work" complete)-1 in
  let limited=run [denial (Printf.sprintf {|,"max_work":%d|} limit)]
      |> List.hd |> Yojson.Safe.from_string in
  check "an unfinished suffix has its own status even with known violations"
    (member "ok" limited=`Bool true && member "complete" limited=`Bool false &&
     member "integrity" limited=`String "incomplete" && member "checked" limited=`Int 1 &&
     member "total" limited=`Int 2 && member "violations" limited=`List [violation] &&
     (member "next" limited |> member "reason" |> member "class")=`String "resource_limit");
  let nested n = {|{"cmd":"compile","program":"","unused":|} ^ String.make n '[' ^
      {|"a\"[[[]]"|} ^ String.make n ']' ^ "}" in
  let replies=run [nested 63;nested 64;nested 0] |> List.map Yojson.Safe.from_string in
  (match replies with
   | [a;b;c] ->
       check "JSON nesting ignores escaped delimiters and recovers"
         (member "ok" a=`Bool true && member "class" b=`String "resource_limit" &&
          member "error" b=`String "JSON request exceeds 64 levels of nesting" &&
          member "ok" c=`Bool true)
   | _ -> failwith "lost request after JSON nesting refusal");
  Printf.printf "cli boundary: %d checks passed\n" !checks
