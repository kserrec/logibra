open Harness
open Tfl.Support
let ok = function Ok v -> v | Error e -> failwith e.Tfl.Safe.message
let compile facts = Tfl.Runtime.compile (String.concat "\n" facts) |> Result.get_ok
let query k rules goal =
  let r=ok (ask ~rules k goal) in
  check (ok (verify ~rules k goal r)) "support replay"; r

let () =
  test "all sixteen input pairs under two positive links and one negative link" (fun () ->
      let rules=Tfl.Rule_syntax.[{body=["±?x+A"];head="±?x+B"};
        {body=["±?x+B"];head="±?x+A"}; {body=["±?x−A"];head="±?x−B"}] in
      for mask=0 to 15 do
        let bit i = mask land (1 lsl i) <> 0 in
        let facts=List.filteri (fun i _ -> bit i) ["±a*+A";"±a*−A";"±a*+B";"±a*−B"] in
        let k=compile (["@term A";"@term B";"@object a*"] @ facts) in
        let present = bit 0 || bit 2 in
        List.iter (fun (goal,opposed) ->
            let r=query k rules goal in
            check ((r.result.support<>[])=present && (r.result.opposition<>[])=opposed)
              (Printf.sprintf "%s mask %d" goal mask);
            check (List.length r.evidence.steps<=8) "duplicate cycle grew";
            List.iter (fun (s:step) -> match s.reason with
                | Applied a -> List.iter (fun (_,id) -> check (id<s.id) "circular proof") a.parents
                | _ -> ()) r.evidence.steps)
          ["±a*+A",bit 1; "±a*+B",bit 1 || bit 3]
      done);
  test "a chain needs every round even when a cycle closes it" (fun () ->
      let k=compile ["±a*+A";"@term B";"@term C";"±a*−D"] in
      let edge x y=Tfl.Rule_syntax.{body=["±?x+"^x];head="±?x+"^y} in
      let rules=[edge "C" "D";edge "B" "C";edge "A" "B";edge "D" "A"] in
      let r=query k rules "±a*+D" in
      let rounds=List.filter_map (fun s -> match s.reason with
          | Applied a -> Some (a.rule_id,a.round) | _ -> None) r.evidence.steps in
      check (r.result.state=Both && rounds=[3,1;2,2;1,3;4,4]) "truncated closure");
  test "rule-created dispute preserves unrelated facts and both witnesses" (fun () ->
      let k=compile ["±a*+Reader";"±b*+Book";"±a*−Flag";"±a*+Reader"] in
      let rule=Tfl.Rule_syntax.{body=["±?x+Reader"];head="±?x+Flag"} in
      let rules=[rule;rule] in
      let r=query k rules "±a*+Flag" in
      check (r.result.state=Both && List.length r.result.support=2 &&
             List.length r.result.opposition=1) "lost proof";
      check ((query k rules "±b*+Book").result.state=Supported_only &&
             (query k rules "±a*+Book").result.state=Neither) "explosion";
      check (not (ok (verify ~rules:[rule] k r.query r))) "wrong rules";
      let steps=List.map (fun (s:step) -> match s.reason with
          | Applied a -> {s with reason=Applied {a with parents=[]}} | _ -> s)
          r.evidence.steps in
      check (not (ok (verify ~rules k r.query {r with evidence={r.evidence with steps}})))
        "missing parent");
  test "a disputed condition and disputed equality can supply a parent" (fun () ->
      let k=compile ["±a*+P";"±b*−P";"±a*+b*";"±a*−b*";"@term Q"] in
      let rules=Tfl.Rule_syntax.[{body=["±?x+P";"±?x−b*"];head="±?x+Q"}] in
      let r=query k rules "±b*+Q" in
      check (r.result.state=Supported_only && List.length r.result.support=2) "aliases";
      match ask ~max_work:(r.work-1) ~rules k r.query with
      | Error {kind=Resource_limit;_} -> () | _ -> failwith "premature only");
  test "repeated variable names count against the output budget" (fun () ->
      let k=compile ("@term Q"::List.init 100 (fun i -> Printf.sprintf "±n%d*+P" i)) in
      let goal="±n0*+Q" in
      let rules width=Tfl.Rule_syntax.[{body=["±?"^String.make width 'x'^"+P"];head=goal}] in
      let small=query k (rules 10) goal in
      check (List.length small.result.support=100) "missing applications";
      List.iter (fun n -> match ask ~rules:(rules n) k goal with
          | Error {kind=Resource_limit;_} -> ()
          | _ -> failwith "unbounded binding expansion") [20000;30000;60000]);
  test "newest eligible parent wins even when an older proof also works" (fun () ->
      let source="±a*+P\n@term Q\n@term R" and goal="±a*+R" in
      let program=Result.get_ok (Tfl.Runtime.compile source) in
      let edge x y=Tfl.Rule_syntax.{body=["±?x+"^x];head="±?x+"^y} in
      let rules=[edge "P" "Q";edge "P" "Q";edge "Q" "R"] in
      let result=query program rules goal in
      let applied=List.filter_map (fun (s:step) -> match s.reason with
          | Applied a -> Some (s.id,a.round,a.rule_id,List.map snd a.parents)
          | _ -> None) result.evidence.steps in
      check (applied=[3,1,1,[1]; 4,1,2,[1]; 5,2,3,[4]]) "snapshot or parent order";
      let steps=List.map (fun (s:step) -> match s.reason with
          | Applied ({parents=[k,4];_} as a) ->
              {s with reason=Applied {a with parents=[k,3]}}
          | _ -> s) result.evidence.steps in
      let other={result with evidence={result.evidence with steps}} in
      check (not (ok (verify ~rules program goal other))) "accepted older parent";
      let request=Tfl.Evidence_data.Support {source;rules;goal} in
      let check_record r=Tfl.Evidence.check request (Tfl.Evidence_data.Support_report r) in
      check (Result.is_ok (check_record result)) "original proof must check";
      check (check_record other=Error Tfl.Evidence.Invalid) "exportable stale parent");
  test "missing first premise still reads the second and pays for the head" (fun () ->
      let program=compile ["@term P";"±a*+Q";"@term R"] in
      let rules=Tfl.Rule_syntax.[{body=["±?x+P";"±?x+Q"];head="±?x+R"}] in
      let setup=Tfl.Derive.create_work_budget () in
      let db=index setup program in
      let plan=Tfl.Rule_syntax.prepare setup db.ctx rules in
      let attempt limit =
        let reads=ref [] in
        let result=Tfl.Rule_syntax.run ~max_work:limit (fun b ->
            saturate b db plan (fun _ fire -> fire (fun key parent ->
                reads := (key.symbol,parent,limit-b.remaining)::!reads));
            b.remaining) in
        List.rev !reads,result in
      (* One assignment costs 160. Each class costs 264 to instantiate
         and 132 to look up. The disabled head still costs 264. *)
      let first=[Tfl.Rule_syntax.Class "P",None,556] in
      let both=first @ [Tfl.Rule_syntax.Class "Q",Some 1,952] in
      let stop limit expected where =
        let reads,result=attempt limit in
        check (reads=expected) "wrong observation prefix";
        let source_line=match where with
          | "rules" -> None
          | "rule 1 condition 1" -> Some "±?x+P"
          | "rule 1 condition 2" -> Some "±?x+Q"
          | "rule 1 head" -> Some "±?x+R"
          | _ -> assert false in
        let located value=Option.map (fun _ -> value) source_line in
        let span=located Tfl.Source.{
            start_pos={codepoint_offset=4;line=1;column=5};
            end_pos={codepoint_offset=5;line=1;column=6}} in
        let message=Printf.sprintf "Inference search exceeded the %d-term-node work limit" limit in
        let expected=Tfl.Safe.{kind=Resource_limit;message;where=Some where;
                               source_line;span;pos=located 4;end_pos=located 5} in
        check (result=Error expected) "wrong work refusal or source location" in
      stop 159 [] "rules";
      stop 160 [] "rule 1 condition 1";
      stop 555 [] "rules";
      stop 556 first "rule 1 condition 2";
      stop 951 first "rules";
      stop 952 both "rule 1 head";
      stop 1215 both "rule 1 head";
      check (attempt 1216=(both,Ok 0) && attempt 1217=(both,Ok 1)) "wrong recovery work");
  test "ground validation preserves rendering limits, first errors and exact cost" (fun () ->
      let open Tfl.Rule_syntax in
      let text = "±?x−(R±?y)" in
      let position = Tfl.Source.span_of_range text (Tfl.Source.range ~start_offset:0 ~end_offset:3) in
      let fixed name = {value=Tfl.Relation_query.Fixed (name,true);span=position} in
      let compare_case predicate names =
        let p = {text;position;where="rule 2 head";sign=false;reverse=true;predicate;
                 slots=List.map fixed names} in
        let key = ground p [] in
        let direct budget = within p (fun () -> ignore (render budget key); key) in
        let observe f limit =
          let b = Tfl.Derive.create_work_budget ~limit () in
          let outcome = try Ok (f b) with
            | (Reject _ | Tfl.Notation.Parse_error _ | Invalid_argument _) as e -> Error e in
          outcome,b.remaining in
        let cost = 4 * weight key in
        List.iter (fun limit ->
            check (observe direct limit = observe (fun b -> instantiate b p []) limit)
              "ground key or work changed") [cost-1;cost;cost+1] in
      compare_case Identity ["a b";"名"];
      compare_case (Class "A") ["🙂"];
      compare_case (Edge "R") ["Ada";"Bea"];
      compare_case (Edge "R") ["Ada"];
      compare_case (Edge "x\xff") ["a\xff";"bbb\xff"];
      compare_case Identity ["a";"b\xff"];
      compare_case (Class "\xff") ["a"];
      let single n = String.make n 'A' in
      let limit = Tfl.Safe.max_source_bytes in
      let overhead = String.length (print_key {positive=false;symbol=Class "B";names=["A",true]}) - 1 in
      List.iter (fun delta ->
          compare_case (Class "B") [single (limit - overhead + delta)];
          compare_case (Class "B") [single (limit - 65 + delta)]) [-1;0;1]);
  finish "support rules"
