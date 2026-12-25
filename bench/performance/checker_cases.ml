  (* Step 41.5 cases inserted before finish in disposable test_evidence.ml. *)
  test "a later signed binding cannot replace an earlier certificate" (fun () ->
      let module S=Runtime.Signed in
      let source="±Ada*+Reader\n±Ben*−Reader" and query="±?who+Reader" in
      let p=compile source in
      let r=ok (S.find p query) in
      let request=Signed_find {source;query;limit=r.limit} in
      let valid=save request (Signed_rows r) in
      let first=List.hd r.rows and second=List.nth r.rows 1 in
      let invalid rows=reject (Evidence.check request (Signed_rows {r with rows})) in
      invalid [{first with candidate=second.candidate};{second with candidate=first.candidate}];
      invalid [first;{second with evidence=first.evidence}];
      let change answer =
        let result={first.evidence.result with answer} in
        invalid [{first with evidence={first.evidence with result}};second] in
      (match first.evidence.result.answer with
       | Compared a ->
           change (Compared {a with positive=a.negative});
           change (Compared {a with positive=a.negative;negative=a.positive});
           change (Compared {a with base=List.rev a.base})
       | _ -> failwith "consistent base");
      reject (Evidence.check request (Signed_rows {r with spent=r.spent-1}));
      reject (Evidence.check request (Signed_rows {r with base={r.base with work=1}}));
      invalid [first;{second with evidence={second.evidence with work=1}}];
      let opposite=Signed_find {source;query="±?who−Reader";limit=r.limit} in
      reject (Evidence.check opposite (Signed_rows r));
      check (Evidence.replay ~expected:opposite valid=Error Different_request) "opposed query";
      limit (Evidence.replay ~max_work:(r.limit-1) valid);
      check_eq (checked (Evidence.export (checked (Evidence.replay ~expected:request valid)))) valid);
  test "valid repeated base refutations still require the right branch" (fun () ->
      let source="±Ada*+Reader\n±Ada*−Reader\n±Ben*+Reader" and query="±?x+Reader" in
      let r=ok (Runtime.Signed.find (compile source) query) in
      let request=Signed_find {source;query;limit=r.limit} in
      let valid=save request (Signed_rows r) in
      let row=List.nth r.rows 1 in
      let result={row.evidence.result with answer=Inconsistent (Impossible (1,Fails 0))} in
      let forged={row with evidence={row.evidence with result}} in
      reject (Evidence.check request (Signed_rows {r with rows=[List.hd r.rows;forged]}));
      check_eq valid (save request (Signed_rows r)));
  test "a supported conclusion cannot cite itself or a different binding" (fun () ->
      let source="±a*+A\n±b*+A\n@term B" and goal="±a*+B" in
      let rules=[{Rule_syntax.body=["±?x+A"];head="±?x+B"}] in
      let request=Support {source;rules;goal} in
      let report=ok (Support.ask ~rules (compile source) goal) in
      let valid=save request (Support_report report) in
      let edit f =
        let steps=List.map (fun (s:Support.step) -> match s.reason with
            | Applied a -> {s with reason=Applied (f s.id a)}
            | _ -> s) report.evidence.steps in
        check (steps<>report.evidence.steps) "no changed parent";
        let evidence={report.evidence with steps} in
        reject (Evidence.check request (Support_report {report with evidence})) in
      edit (fun id a -> {a with parents=List.map (fun (k,_) -> k,id) a.parents});
      edit (fun _ a -> {a with parents=[]});
      edit (fun _ a -> {a with binding=["?x",("b",true)]});
      check_eq valid (save request (Support_report report)));
