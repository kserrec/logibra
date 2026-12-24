(* A case is an observer. No expected value enters the logical request. *)
open Tfl
open Program_suite
module S = Runtime.Signed
module Data = Evidence_data

type observation = { actual:outcome; checked:Evidence.t option; work:int option }

let verdict a = Runtime.answer_verdict_name (Answer_policy.verdict a)
let consistency = function Answer_policy.Model _ -> "consistent" | Closed _ -> "inconsistent"

let bindings (r:S.bindings) =
  let key (e:Object_catalog.entry) = Support_view.show_atom e.key in
  let answers = List.fold_left (fun map (b:S.binding) ->
      Names.add (key b.candidate) (verdict b.evidence.result.answer) map) Names.empty r.rows in
  let coverage,unchecked=match r.coverage with
    | Complete -> "complete",[]
    | Partial {reason;unchecked} ->
        (match reason with Work_limit -> "work_limit" | Ground_size -> "ground_size"),
        List.map key unchecked in
  Rows {consistency=consistency r.base.result;coverage;answers;unchecked}

let evaluate loaded c =
  let source=File.source loaded and program=File.runtime loaded and max_work=c.max_work in
  let observe request encode = function
    | Error (f:Safe.failure) ->
        if f.kind=Internal then fail c.at File.Internal "Internal test operation failure";
        {actual=Refusal (Safe.kind_name f.kind,f.where);checked=None;work=None}
    | Ok result ->
        let actual,work,proof=encode result in
        match Evidence.check ~max_work request proof with
        | Ok checked -> {actual;checked=Some checked;work=Some work}
        | Error Limit -> limit c.at "Evidence verification exceeded its limit"
        | Error _ -> fail c.at File.Internal "The engine returned unverifiable evidence" in
  match c.operation with
  | Ask query ->
      S.ask ~max_work program query
      |> observe (Data.Signed_ask {source;query}) (fun (r:S.question S.report) ->
          Answer (verdict r.result.answer),r.work,Data.Signed_answer r)
  | Consistency ->
      S.consistency ~max_work program
      |> observe (Data.Signed_consistency source) (fun (r:Signed_terms.check S.report) ->
          Answer (consistency r.result),r.work,Data.Signed_check r)
  | Support goal ->
      Support.ask ~max_work program goal
      |> observe (Data.Support {source;rules=[];goal}) (fun (r:Support.report) ->
          Answer (Support.name r.result.state),r.work,Data.Support_report r)
  | Find query ->
      S.find ~max_work program query
      |> observe (Data.Signed_find {source;query;limit=max_work}) (fun r ->
          bindings r,r.spent,Data.Signed_rows r)

let mismatch c observed =
  match c.expected,observed with
  | Refusal _,Refusal _ -> if c.expected=observed then None else Some "wrong_refusal"
  | Refusal _,_ -> Some "expected_refusal"
  | _,Refusal _ -> Some "unexpected_refusal"
  | Answer expected,Answer actual ->
      if expected=actual then None else Some (match c.operation with
          | Consistency -> "wrong_consistency" | Support _ -> "wrong_support"
          | Ask _ -> "wrong_verdict" | Find _ -> assert false)
  | Rows a,Rows b ->
      if a.consistency<>b.consistency then Some "wrong_consistency"
      else if a.coverage<>b.coverage then Some "wrong_coverage"
      else if Names.exists (fun key _ -> not (Names.mem key b.answers)) a.answers then Some "missing_binding"
      else if Names.exists (fun key _ -> not (Names.mem key a.answers)) b.answers then Some "unexpected_binding"
      else if not (Names.equal String.equal a.answers b.answers) then Some "wrong_binding"
      else if a.unchecked<>b.unchecked then Some "wrong_unchecked"
      else None
  | _ -> assert false

let outcome_json : outcome -> Yojson.Safe.t = function
  | Answer s -> `String s
  | Refusal (kind,where) ->
      `Assoc ["refusal",`String kind;"where",Runtime_json.option_json (fun x -> `String x) where]
  | Rows r ->
      `Assoc ["consistency",`String r.consistency;"coverage",`String r.coverage;
              "answers",`Assoc (List.map (fun (k,v) -> k,`String v) (Names.bindings r.answers));
              "unchecked",Support_view.strings r.unchecked]

let render c entry observation reason =
  let line=c.at.span.start_pos.line and column=c.at.span.start_pos.column in
  let expected=outcome_json c.expected and actual=outcome_json observation.actual in
  let snapshot=match entry with
    | Program_snapshot.Verify {at;_} -> ["snapshot_span",Runtime_json.source_span_json at.span]
    | _ -> [] in
  let json=`Assoc (["name",`String c.name;"method",`String (method_name c.operation);
                   "line",`Int line;"column",`Int column;"span",Runtime_json.source_span_json c.at.span;
                   "passed",`Bool (reason=None);
                   "reason",Runtime_json.option_json (fun s -> `String s) reason;
                   "expected",expected;"actual",actual;
                   "work",Runtime_json.option_json (fun n -> `Int n) observation.work] @ snapshot) in
  let msg=match reason,entry with
    | None,_ -> "PASS " ^ c.name
    | Some why,Verify {at;_} when expected=actual ->
        Printf.sprintf "FAIL %s  %s  %s:%d  current %s" c.name why
          at.path at.span.start_pos.line (Yojson.Safe.to_string actual)
    | Some why,_ ->
        Printf.sprintf "FAIL %s  %s  expected %s  got %s" c.name why
          (Yojson.Safe.to_string expected) (Yojson.Safe.to_string actual) in
  let escape=Terminal_field.escape_terminal_field in
  let human=Printf.sprintf "%s:%d:%d  %s" (escape c.at.path) line column (escape msg) in
  human,json

let run mode loaded path =
  let cases=load path in
  let entries,buffer=Program_snapshot.prepare mode loaded cases in
  let failed=ref 0 and remaining=ref (8 * Safe.max_program_bytes) in
  let lines,results=List.split (List.map2 (fun c entry ->
      let observation=evaluate loaded c in
      let reason=match mismatch c observation.actual with
        | Some _ as mismatch -> mismatch
        | None -> Program_snapshot.compare entry c (outcome_json observation.actual) observation.checked in
      if reason<>None then incr failed;
      let human,json=render c entry observation reason in
      remaining:= !remaining - String.length human - String.length (Yojson.Safe.to_string json);
      if !remaining<0 then limit c.at "Test report exceeds the display limit";
      human,json) cases entries) in
  let passed=List.length cases - !failed in
  let status=if !failed=0 then Command_status.Success else Test_failed in
  let summary=Printf.sprintf "%d passed, %d failed" passed !failed in
  let snapshot=match mode with
    | Program_snapshot.Compare file -> ["snapshot",`String file;"snapshot_schema",`String Program_snapshot.schema]
    | Plain | Record -> [] in
  buffer,status,String.concat "\n" (lines @ [summary]),
  ["suite",`String path;"test_schema",`String schema;"passed",`Int passed;
   "failed",`Int !failed;"tests",`List results] @ snapshot
