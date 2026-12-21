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
  finish "support rules"
