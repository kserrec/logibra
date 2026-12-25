(* Step 42.1. The builder prepends the 40.3 step projection, extended
   to classes, and the unchanged 40.1 timing and peak helpers. *)
module S = Session
module I = Integrity
module E = Embedding.V1

let ok = function Ok x -> x | Error _ -> failwith "expected success"
let field j k = member k j |> to_string
let strings j k = member k j |> to_list |> List.map to_string
let rules j = member "rules" j |> to_list |> List.map (fun r ->
    Rule_syntax.{body=strings r "body";head=field r "head"})
let constraints j = match member "mask" j with
  | `Null -> [["±?x+(Reach±?y)"];["±?x−(Reach±?y)"]]
  | _ -> [["±?x+Release"];["±?x−Release"]]
let edit j = match member "edit" j with
  | `List [`String "replace";`Int n;`String line] -> S.Replace (n,line)
  | `List [`String "add";`String line] -> S.Add line
  | `List [`String "retract";`Int n] -> S.Retract n
  | _ -> failwith "unknown edit"

let position (p:Source.position) = list int [p.codepoint_offset;p.line;p.column]
let occurrence (o:Runtime.occurrence) =
  `List [int o.id;str o.text;position o.span.start_pos;position o.span.end_pos]

let advance prior j =
  let source = field j "source" in
  let v = match prior with
    | None ->
        require (field j "kind"="open") "missing initial session";
        ok (E.compile source)
    | Some old ->
        let before = S.source (E.session old) and id = E.snapshot old in
        let next = match member "edit" j with
          | `Null -> old
          | _ ->
              let change = edit j in
              match E.edit old change with
              | Ok updated -> require (field j "kind"<>"invalid") "invalid edit accepted"; updated
              | Error (Embedding.Diagnostics ds) ->
                  require (field j "kind"="invalid" && ds<>[] &&
                           S.apply (E.session old) change=Error ds) "edit diagnostics";
                  let lines=String.split_on_char '\n' before in
                  let malformed = match change with
                    | Replace (1,line) -> String.concat "\n" (line::List.tl lines)
                    | _ -> failwith "expected a first-line replacement" in
                  require (S.compile malformed=Error ds) "different fresh diagnostics";
                  old
              | Error _ -> failwith "unexpected edit failure" in
        require (S.source (E.session old)=before && E.snapshot old=id) "old version changed";
        next in
  require (S.source (E.session v)=source) "source after edit";
  v

let marks = Sys.argv.(1)="trace"
let mark c = if marks then prerr_char c
let integrity v j =
  let rules=rules j and cs=constraints j and s=E.session v in
  let fresh=ok (S.compile (field j "source")) in
  let check ?max_work () = I.check ?max_work ~rules (S.runtime fresh) cs in
  let session ?max_work () = S.integrity ?max_work ~rules s cs in
  mark '[';
  let report=ok (session ()) in
  mark '|';
  require (session ()=Ok report) "repeat";
  mark ']';
  require (report.coverage=Complete && report.total=report.checked &&
           check ()=Ok report && I.check ~rules (S.runtime s) cs=Ok report)
    "fresh or compiled drift";
  let at n =
    let result=session ~max_work:n () in
    require (result=check ~max_work:n ()) "different stopping point"; result in
  require (at report.work=Ok report && at (report.work+1)=Ok report) "boundary";
  let short=ok (at (report.work-1)) in
  require (short.checked=report.checked-1 &&
           (match short.coverage with Incomplete {reason={kind=Resource_limit;_};_}->true|_->false))
    "missing partial suffix";
  require (match at 1 with Error {kind=Resource_limit;_}->true|_->false) "missing refusal";
  require (session ()=Ok report) "failed to recover";
  report

let check previous v j =
  let rules=rules j and source=field j "source" in
  let report=integrity v j in
  let yes,no=match strings j "goals" with [a;b]->a,b | _->failwith "two signs" in
  let a=ok (E.ask ~rules v yes) and b=ok (E.ask ~rules v no) in
  require (a.evidence=report.evidence && b.evidence=a.evidence &&
           a.result.support=b.result.opposition && a.result.opposition=b.result.support &&
           a.result.question=Support.opposite b.result.question) "signed explanations";
  let fresh=ok (E.compile source) in
  require (E.ask ~rules fresh yes=Ok a && E.ask ~rules fresh no=Ok b &&
           E.snapshot fresh=E.snapshot v) "fresh support";
  let proof=ok (E.evidence ~rules v yes) in
  require (proof.snapshot=E.snapshot v && E.replay ~rules fresh yes proof=Ok a &&
           E.replay ~rules v no proof=Error (Embedding.Proof Evidence.Different_request))
    "request replay";
  Option.iter (fun (old,old_rules) ->
      let replay=E.replay ~rules v yes old in
      require (if old.snapshot<>proof.snapshot then replay=Error Embedding.Stale_snapshot
               else if old_rules<>rules then replay=Error (Embedding.Proof Evidence.Different_request)
               else old=proof && replay=Ok a) "previous proof") previous;
  let violation (x:I.violation) = `List [int x.constraint_id;int x.row.index;binding x.row.binding] in
  let data=`Assoc ["snapshot",str proof.snapshot;"wire",str proof.record;
                   "steps",list step a.evidence.steps;"locations",list occurrence a.evidence.inputs;
                   "violations",list violation report.violations;
                   "assignments",int report.total;"work",int report.work;
                   "ask",int a.work;"opposite",int b.work;"state",str (Support.name a.result.state)] in
  (proof,rules),data

let history events =
  let versions=Array.make 2 None and proofs=Array.make 2 None in
  List.iter (fun j ->
      let i=member "client" j |> to_int in
      let v=advance versions.(i) j in
      let saved,answer=check proofs.(i) v j in
      proofs.(i)<-Some saved;
      versions.(i)<-Some v;
      print_endline (J.to_string answer)) events

let cross j =
  let v=ok (E.compile (field j "source")) and rules=rules j in
  let goal=List.hd (strings j "goals") in
  let proof=E.{snapshot=field j "snapshot";record=field j "wire"} in
  let request=Evidence_data.Support {source=field j "source";rules;goal} in
  let replay=ok (Evidence.replay ~expected:request proof.record) in
  require (Evidence.export replay=Ok proof.record &&
           E.replay ~rules v goal proof=Ok (ok (E.ask ~rules v goal))) "external replay"

let cancel j =
  let start=ok (E.compile (field j "source")) and rules=rules j in
  let cs=constraints j in
  let scan v=ok (S.integrity ~rules (E.session v) cs) in
  let before=scan start in
  let make ()=ok (E.edit start (Add "±pay*−Release")) in
  let pipe f =
    let r,w=Unix.pipe ~cloexec:true () in
    Fun.protect ~finally:(fun () -> Unix.close r;Unix.close w) (fun () -> f r w) in
  pipe (fun r w -> pipe (fun block _ ->
      let cancelled ()=let fds,_,_=Unix.select [r] [] [] 0. in fds<>[] in
      let result=Operation.run ~timeout_ms:5000 ~cancelled (fun () ->
          let v=make () in
          ignore (scan v);
          ignore (Unix.write_substring w "!" 0 1);
          ignore (Unix.read block (Bytes.create 1) 0 1);
          v) in
      require (result=Error Operation.Cancelled) "cancelled publication"));
  let after=ok (Operation.run ~timeout_ms:5000 make) in
  require (scan start=before && scan after=scan (make ()) &&
           E.snapshot start<>E.snapshot after && scan after<>before) "recovery";
  print_endline "cancelled and recovered"

let cost n start target =
  let rules=rules start and cs=constraints start and goal=List.hd (strings start "goals") in
  let src=field start "source" in
  let v=ok (E.compile src) in
  let session v=ok (S.integrity ~rules (E.session v) cs) in
  let compiled p=ok (I.check ~rules p cs) in
  let program=S.runtime (E.session v) in
  let cached=session v in
  let expected=compiled (ok (Runtime.compile (field target "source"))) in
  let change=edit target and invalid=S.Replace (1,"±u0*+") in
  let ask=ok (E.ask ~rules v goal) and proof=ok (E.evidence ~rules v goal) in
  let sample label wanted f =
    let result,metric=bench n label f in
    require (result=wanted) label; metric in
  let fresh=sample "fresh" cached (fun () -> compiled (ok (Runtime.compile src))) in
  let direct=sample "compiled" cached (fun () -> compiled program) in
  let repeat=sample "cached" cached (fun () -> session v) in
  let changed=sample "edit" expected (fun () -> session (ok (E.edit v change))) in
  let diagnostics=Result.get_error (E.edit v invalid) in
  let failed=sample "failed" diagnostics (fun () -> Result.get_error (E.edit v invalid)) in
  let query=sample "ask" ask (fun () -> ok (E.ask ~rules v goal)) in
  let export=sample "evidence" proof (fun () -> ok (E.evidence ~rules v goal)) in
  let replay=sample "replay" ask (fun () -> ok (E.replay ~rules v goal proof)) in
  require (session v=cached) "original lost";
  Gc.full_major ();
  let live=(Gc.stat ()).live_words in
  ignore (Sys.opaque_identity (v,proof));
  print_endline (J.to_string (`Assoc ["metrics",`Assoc [fresh;direct;repeat;changed;failed;query;export;replay];
                    "work",int cached.work;"changed",int expected.work;"ask",int ask.work;
                    "bytes",int (String.length proof.record);"live",int live;"peak",int (peak ())]))

let heap () =
  let versions=Array.make 2 None and original=Array.make 2 "" in
  let update i =
    let j=J.from_string (read_line ()) in
    let slot=member "client" j |> to_int in
    let v=advance versions.(slot) j in
    let rules=rules j and cs=constraints j in
    let scan=ok (S.integrity ~rules (E.session v) cs) in
    let fresh=ok (Runtime.compile (field j "source")) in
    require (I.check ~rules fresh cs=Ok scan) "long edit drift";
    if i<=0 then original.(slot)<-E.snapshot v;
    versions.(slot)<-Some v in
  for i=(-1) to 1024 do
    update i;
    if i mod 64=0 then (
      Gc.full_major ();
      let live=(Gc.stat ()).live_words in
      print_endline (J.to_string (list int [i;live;peak ()])))
  done;
  Array.iteri (fun i v -> require (E.snapshot (Option.get v)=original.(i)) "failed reversal") versions

let () =
  let input ()=J.from_string (read_line ()) in
  match Sys.argv.(1) with
  | "trace" | "check" -> history (input () |> to_list)
  | "cancel" -> cancel (input ())
  | "heap" -> heap ()
  | "cross" ->
      (try while true do cross (input ()) done with End_of_file -> ());
      print_endline "ok"
  | "cost" ->
      (match to_list (input ()) with
       | [a;b] -> cost (int_of_string Sys.argv.(2)) a b
       | _ -> failwith "missing target")
  | _ -> failwith "mode"
