open Tfl
open Harness
module E=Embedding.V1
module D=Data_import
let base="@object Ada*\n@object Ben*\n@term Reader\n@term Member\n@relation Knows 2"
let csv="person,reads,friend\nAda*,true,Ben*\nBen*,false,\n"
let json={|[{"person":"Ada*","reads":true,"friend":"Ben*"},{"person":"Ben*","reads":false,"friend":null}]|}
let batch=E.{format=Csv;label="roster";contents=csv;
             mapping=D.{key="person";columns=["reads",Flag "Reader";"friend",Link ("Knows",Positive)]}}
let rules=Rule_syntax.[{body=["±?x+Reader"];head="±?x+Member"}]
let goal="±Ada*+Member"
let ok = function Ok x->x | Error _->failwith "unexpected rejection"
let query s=ok (E.ask ~rules s goal)
let version="logibra-embed-1"

let () =
  test "OCaml version selection refuses unknown offers" (fun () ->
      check (Embedding.negotiate ["future";version]=Ok V1 && version=E.version) "wrong version";
      List.iter (fun offers ->check (Embedding.negotiate offers=Error Incompatible)
          "implicit downgrade") [[];["logibra-embed-2"];["logibra-runtime-0.1"]]);
  test "edits rebuild provenance and failed changes retain both versions" (fun () ->
      let start=ok (E.compile base) in
      let loaded=ok (E.load start batch) in
      let added=ok (E.edit loaded (Add "±Ben*+Reader")) in
      let first s=(List.hd (E.origins s)).premise in
      check (first loaded=5 && first added=6) "stale premise references";
      check ((query start).result.state=Neither && (query loaded).result.state=Supported_only)
        "field alone made a fact";
      check ((ok (E.ask added "±Ben*+Reader")).result.state=Both) "lost conflict";
      check (match E.edit added (Retract 3) with
          | Error (Import {kind=Name_resolution;_})->true | _->false) "lost target";
      check (Result.is_error (E.load added {batch with contents=csv^"Ada*,true,"}))
        "duplicate record";
      let restored=ok (E.edit added (Retract 6)) in
      (* Retracting the last line preserves the preceding LF. *)
      let fresh=ok (E.load (ok (E.compile (base^"\n"))) batch) in
      check (E.snapshot restored=E.snapshot fresh && E.snapshot restored<>E.snapshot loaded &&
             query restored=query loaded) "identity must use exact base bytes";
      let cleared=ok (E.load loaded {batch with contents="person,friend,reads"}) in
      check (E.records cleared=0 && E.origins cleared=[] && (query cleared).result.state=Neither)
        "replacement appended data");
  test "checked evidence binds exact input even when expanded facts agree" (fun () ->
      let loaded=ok (E.load (ok (E.compile base)) batch) in
      let report=query loaded in
      let saved=ok (E.evidence ~rules loaded goal) in
      check (E.replay ~rules loaded goal saved=Ok report) "replay differs";
      check (E.replay loaded goal saved=Error (Proof Different_request)) "forgot rules";
      check (E.replay ~rules loaded "±Ben*+Member" saved=Error (Proof Different_request))
        "wrong question";
      check (E.replay ~rules loaded goal {saved with record=saved.record^" "}=Error (Proof Invalid))
        "trailing bytes accepted";
      List.iter (fun other ->
          let changed=ok (E.load loaded other) in
          check (query changed=report && E.replay ~rules changed goal saved=Error Stale_snapshot)
            "lost snapshot binding")
        [{batch with format=Json;contents=json};{batch with label="other"};
         {batch with contents=String.trim csv}];
      check (match E.evidence ~rules ~max_work:report.work loaded goal with
          | Error (Query {kind=Resource_limit;_})->true | _->false) "verification allowance reset";
      check (match E.replay ~rules ~max_work:1 loaded goal saved with
          | Error (Query {kind=Resource_limit;_})->true | _->false) "unbounded replay";
      check (E.replay ~rules loaded goal saved=Ok report) "failed replay corrupted state")

open Yojson.Safe.Util
let field name reply=member name reply |> to_string
let s x=`String x
let mapping=`Assoc ["key",s "person";"columns",`List [
    `Assoc ["field",s "reads";"term",s "Reader"];
    `Assoc ["field",s "friend";"relation",s "Knows";"sign",s "positive"]]]
let question=["goal",s goal;"rules",`List [`Assoc ["body",`List [s "±?x+Reader"];"head",s "±?x+Member"]]]
let exchange f =
  let exe=if Sys.file_exists "../bin/tfl_cli.exe" then "../bin/tfl_cli.exe"
    else "_build/default/bin/tfl_cli.exe" in
  let ic,oc=Unix.open_process_args exe [|exe|] in
  let send (json:Yojson.Safe.t) =
    output_string oc (Yojson.Safe.to_string json); output_char oc '\n'; flush oc;
    Yojson.Safe.from_string (input_line ic) in
  Fun.protect ~finally:(fun () ->
      check (Unix.close_process (ic,oc)=Unix.WEXITED 0) "engine exit") (fun () -> f send)

let protocol send =
  let request op fields =
    let reply=send (`Assoc (["cmd",s "embed";"op",s op] @ fields)) in
    check (field "schema" reply=version && field "op" reply=op) "wrong envelope";
    reply in
  let call op fields=request op (("version",s version)::fields) in
  let success r=check (member "ok" r=`Bool true) (Yojson.Safe.to_string r); r in
  let denied kind r=check (member "ok" r=`Bool false && field "class" r=kind &&
        member "state" r=`Null && member "snapshot" r=`Null && member "proof" r=`Null)
        ("expected "^kind^" response") in
  let snap r=["snapshot",member "snapshot" r] in
  let start=success (call "compile" ["program",s base]) in
  denied "incompatible" (request "negotiate" ["versions",`List [s "unknown"]]);
  let n=success (request "negotiate" ["versions",`List [s "future";s version]]) in
  check (field "version" n=version &&
         member "operations" n |> to_list |> List.mem (s "replay")) "negotiation";
  denied "incompatible" (request "compile" ["version",s "future";"program",s ""]);
  denied "syntactic" (call "compile" ["version",s version;"program",s ""]);
  denied "syntactic" (call "compile" ["program",s "±Ada*+"]);
  denied "usage" (call "compile" ["timeout_ms",`Int 0;"program",s ""]);
  let load old format contents=call "import"
      (snap old @ ["format",s format;"contents",s contents;"label",s "roster";"mapping",mapping;
                   "timeout_ms",`Int 5000]) in
  let first=success (load start "csv" csv) in
  let ask current=success (call "ask" (snap current @ question)) in
  let check_trace r line =
    check (field "state" r="supported-only" && field "profile" r="named-support-0.1") "state";
    let step id=List.find (fun step -> member "id" step=id) (member "steps" r |> to_list) in
    let top=member "support" r |> member "steps" |> index 0 |> step in
    let input=member "parents" top |> index 0 |> member "step" |> step |> member "premise" in
    let origin=List.find (fun o -> member "premise" o=input) (member "origins" r |> to_list) in
    let cell=member "value" origin in
    check (member "rule" top=`Int 1 && input=`Int 5 && field "key" origin="Ada*" &&
           member "record" origin=`Int 1 && field "field" cell="reads" && member "line" cell=line)
      "unsupported origin" in
  let workload current line =
    check_trace (ask current) line;
    List.iter (fun (q,expected) ->
        let fields=("goal",s q)::List.remove_assoc "goal" question in
        let r=success (call "ask" (snap current @ fields)) in
        check (field "state" r=expected) q)
      ["±Ada*+Reader","supported-only";"±Ben*+Member","neither";"±Ben*+Reader","opposed-only";
       "±Ada*+(Knows±Ben*)","supported-only"] in
  workload first (`Int 2);
  let saved=success (call "evidence" (snap first @ question)) |> member "proof" in
  let replay current=call "replay" (snap current @ question @ ["proof",saved]) in
  check_trace (success (replay first)) (`Int 2);
  let rejected=load first "csv" "person,reads,friend\nAda*,false,\nAda*,true," in
  denied "syntactic" rejected;
  check (member "record" rejected=`Int 2 && field "field" rejected="person") "lost data location";
  denied "stale_snapshot" (call "inspect" (snap start));
  denied "resource_limit" (call "ask" (snap first @ question @ ["max_work",`Int 1]));
  denied "name_resolution" (call "edit" (snap first @
        ["edit",`Assoc ["action",s "retract";"line",`Int 3];"timeout_ms",`Int 5000]));
  workload first (`Int 2);
  let large=String.concat "\n" (List.init 15 (fun _->"--"^String.make 62000 'x')) in
  denied "timeout" (call "compile" ["timeout_ms",`Int 1;"program",s large]);
  check_trace (ask first) (`Int 2);
  let legacy=send (`Assoc ["cmd",s "compile";"program",s ""]) in
  check (field "schema" legacy="logibra-runtime-0.1") "legacy operation changed";
  let second=success (load first "json" json) in
  denied "syntactic" (load second "json" {|[{"person":"Ada*","reads":false},{"person":"Ada*"}]|});
  workload second `Null;
  denied "stale_snapshot" (replay second);
  let changed=success (call "edit" (snap second @
        ["edit",`Assoc ["action",s "add";"text",s "±Ada*−Member"]; "timeout_ms",`Int 5000])) in
  check (field "state" (ask changed)="both") "edit failed to publish";
  ignore (success (call "close" (snap changed)));
  denied "no_session" (call "inspect" (snap changed));
  let general=success (call "compile" ["program",s (base^"\n+Reader+Reader")]) in
  denied "outside_fragment" (call "ask" (snap general @ question));
  (* A quoted byte is escaped in the original request and again when
     the evidence record is sent back as a JSON string. *)
  let comments=List.init 14 (fun _ -> "--" ^ String.make 30000 '"') in
  let program=String.concat "\n" (comments @ [base;"±Ada*+Reader"]) in
  let large=success (call "compile" ["program",s program]) in
  denied "resource_limit" (call "evidence" (snap large @ question));
  check (field "state" (success (call "ask" (snap large @ question)))="supported-only")
    "an oversized record should leave the query usable"

let () =
  test "engine negotiates, traces checked imports, replays, edits and recovers" (fun () ->
      exchange protocol);
  finish "embedding"
