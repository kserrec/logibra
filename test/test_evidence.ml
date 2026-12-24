open Tfl
open Harness
open Evidence_data
let ok = function Ok x -> x | Error e -> failwith e.Safe.message
let checked = function
  | Ok v -> v
  | Error (Evidence.Failure e) -> failwith e.message
  | Error Invalid -> failwith "invalid evidence"
  | Error Limit -> failwith "limit"
  | Error Incompatible -> failwith "incompatible"
  | Error Different_request -> failwith "wrong request"
let reject = function
  | Error Evidence.Invalid -> ()
  | _ -> failwith "expected invalid evidence"
let limit = function Error Evidence.Limit -> () | _ -> failwith "expected limit"
let diagnostic message = function
  | Error (Evidence.Failure {kind=Resource_limit;message=actual;_}) -> check_eq actual message
  | _ -> failwith ("expected the specific resource failure: " ^ message)
let replace text old replacement =
  let n=String.length old in
  let rec find i =
    if i+n>String.length text then failwith ("missing token " ^ old)
    else if String.sub text i n=old then
      String.sub text 0 i ^ replacement ^ String.sub text (i+n) (String.length text-i-n)
    else find (i+1) in
  find 0
let corrupt text old replacement =
  reject (Evidence.replay (replace text old replacement))
let compile s=Result.get_ok (Runtime.compile s)
let save q e =
  let v=checked (Evidence.check q e) in
  let text=checked (Evidence.export v) in
  let summary=Evidence.summary v in
  let bytes=String.length text in
  check (summary.bytes=bytes && summary.operation<>"" && summary.outcome<>"") "summary";
  limit (Evidence.export ~max_bytes:(bytes-1) v);
  limit (Evidence.replay ~max_bytes:(bytes-1) text);
  check_eq text (checked (Evidence.export ~max_bytes:bytes v));
  let fields=Yojson.Basic.Util.to_assoc (Yojson.Basic.from_string text) in
  check (List.assoc "schema" fields=`String "logibra-evidence-1") "version";
  check (List.assoc "source_id" fields=`String (Evidence.source_id v)) "source identity";
  check_eq text (checked (Evidence.export v));
  let replayed=checked (Evidence.replay ~expected:q ~max_bytes:bytes text) in
  check_eq text (checked (Evidence.export replayed));
  text

let source="-- 🦉\n±a*+A\n-A+B\n-A+B"
let query="±a*+B"
let atom=Ask {source;query}
let r=ok (Runtime.ask (compile source) query)
let () =
  test "source identity binds the entire input, including terminal comments" (fun () ->
      let v=save atom (Atomic_answer r) in
      let w=save (Ask {source=source^" -- again";query}) (Atomic_answer r) in
      let id text=Yojson.Basic.Util.member "source_id" (Yojson.Basic.from_string text) in
      check (id v<>id w) "lost comment";
      reject (Evidence.check (Ask {source=source^"\n-A+B";query}) (Atomic_answer r));
      reject (Evidence.check atom (Atomic_answer {r with premises=List.rev r.premises}));
      reject (Evidence.check (Signed_ask {source;query}) (Atomic_answer r)));
  test "wrong closure or model cannot be exported" (fun () ->
      match r.answer with
      | Compared a ->
          let invalid answer=reject (Evidence.check atom (Atomic_answer {r with answer})) in
          invalid (Compared {a with positive=Closed (Closed 0)});
          invalid (Compared {a with base=[]});
          invalid (Compared {a with negative=a.positive})
      | _ -> failwith "base inconsistent");
  test "resource refusal and cycles precede traversal by semantic checkers" (fun () ->
      limit (Evidence.check ~max_work:1 atom (Atomic_answer r));
      diagnostic (Derive.work_limit_message 1)
        (Evidence.check_detailed ~max_work:1 atom (Atomic_answer r));
      let rec tree=Runtime.Split (1,[1,tree]) in
      limit (Evidence.check atom (Atomic_answer {r with answer=Inconsistent tree}));
      diagnostic "Evidence nesting limit exceeded"
        (Evidence.check_detailed atom (Atomic_answer {r with answer=Inconsistent tree}));
      let v=checked (Evidence.check_detailed atom (Atomic_answer r)) in
      let text=checked (Evidence.export_detailed v) in
      let max_bytes=String.length text-1 in
      diagnostic "Evidence byte limit exceeded" (Evidence.export_detailed ~max_bytes v);
      diagnostic "Evidence byte limit exceeded" (Evidence.replay_detailed ~max_bytes text);
      diagnostic (Derive.work_limit_message 1) (Evidence.replay_detailed ~max_work:1 text);
      ignore (save atom (Atomic_answer r)));
  test "typed reader depth and node quotas distinguish malformed from over-limit proofs" (fun () ->
      let text=checked (Evidence.export (checked (Evidence.check atom (Atomic_answer r)))) in
      (* Five named types are active at the leaf. A split adds one.
         The rest of this record visits 42 nodes outside the first row's
         elements. Both edits deliberately leave an incorrect proof. *)
      let tree n =
        let leaf={|["Closed",1]|} in
        let prefix=String.concat "" (List.init n (fun _ -> {|["Split",1,[[1,|})) in
        replace text leaf (prefix ^ leaf ^ String.make (4*n) ']') in
      let row n =
        let values=String.init (2*n-1) (fun i -> if i mod 2=0 then '1' else ',') in
        replace text "[[1,2,3]]" ("[[" ^ values ^ "]]") in
      let boundary build n message =
        reject (Evidence.replay (build n));
        limit (Evidence.replay (build (n+1)));
        diagnostic message (Evidence.replay_detailed (build (n+1))) in
      boundary tree (4096-5) "Evidence nesting limit exceeded";
      (* A stale identity must be caught before reading that same
         over-depth proof, even when semantic work is plentiful. *)
      reject (Evidence.replay (replace (tree (4096-4)) "🦉" "🐈"));
      boundary row (1_000_000-42) "Evidence node limit exceeded");
  test "offline module source order, location, text and grounding" (fun () ->
      let request,proof=Module_fixture.fixture (fun root put _ ->
          let open Module_fixture in
          put "lib/lib.tfl" (dep ^ "@export term P\n");
          put "main.tfl" (main ^ import ^ "@object a*\n±a*+Lib.P");
          let t=ok (simple root) and goal="±a*+Lib.P" in
          let entry,files=M.sources t in
          {entry;files;goal},(ok (M.ask t goal)).evidence) in
      let claim=Linked_rounds proof in
      ignore (save (Modules request) claim);
      let bad files=reject (Evidence.check (Modules {request with files}) claim) in
      bad (List.rev request.files); bad []; bad (request.files @ request.files);
      bad (List.map (fun (p,s)->p,s^" -- extra") request.files));
  let round q e=ignore (save q e) in
  let limit_work=Derive.default_max_work in
  test "signed consistency, equivalence, binding coverage and derivations" (fun () ->
      let source="±Ada*+(+Reader−Staff)" and query="±Ada*+Reader" in
      let p=compile source in
      let module S=Runtime.Signed in
      let a=ok (S.ask p query) in
      round (Signed_ask {source;query}) (Signed_answer a);
      round (Signed_consistency source) (Signed_check (ok (S.consistency p)));
      round (Signed_equivalence (query,query))
        (Comparison (ok (S.equivalent ~left:query ~right:query ())));
      let template="±?who+Reader" in
      round (Signed_find {source;query=template;limit=limit_work}) (Signed_rows (ok (S.find p template)));
      let rule=Signed_derivation.Simp (Premise 1,(Infer.On_predicate,[]),1) in
      round (Signed_derivation {source;query}) (Derivation (a,[rule,query])));
  let edge="±a*+(R±b*)" and pattern="±?x+(R±b*)" in
  test "ground evidence for queries, joins and projection" (fun () ->
      let module G=Runtime.Ground in
      let p=compile edge and columns=["?x"] and conditions=[Query_plan.Relation pattern] in
      let scan query={source=edge;query;limit=limit_work} in
      round (Ground_ask {source=edge;query=edge}) (Ground_answer (ok (G.ask p edge)));
      round (Ground_consistency edge) (Ground_check (ok (G.consistency p)));
      round (Ground_find (scan pattern)) (Ground_rows (ok (G.find p pattern)));
      round (Ground_join (scan conditions)) (Join (ok (G.join p conditions)));
      round (Ground_select (scan conditions,columns)) (Projection (ok (G.select p conditions ~columns))));
  test "a ground scan stopped before the last assignment stays partial" (fun () ->
      let module G=Runtime.Ground in
      let p=compile edge in
      let full=ok (G.find p pattern) in
      let limit=full.spent-1 in
      let rows=ok (G.find ~max_work:limit p pattern) in
      check (rows.coverage<>Complete && List.length rows.rows<List.length full.rows)
        "expected an unfinished scan";
      let request=Ground_find {source=edge;query=pattern;limit} in
      let saved=checked (Evidence.replay (save request (Ground_rows rows))) in
      check (String.ends_with ~suffix:", partial" (Evidence.summary saved).outcome)
        "false completeness";
      reject (Evidence.check request (Ground_rows {rows with coverage=Complete})));
  test "statements, quantified relations, binary assignments and tuples" (fun () ->
      let premises=["-[p]+[q]";"+[p]"] and goal="+[q]" in
      round (Statements {premises;goal}) (Statement_table (ok (Statements.ask ~premises ~goal ())));
      let goal="-[±a*+(R±b*)]+[±b*+(R₂₁±a*)]" and premises=[] in
      round (Binary_statements {premises;goal})
        (Binary_table (ok (Binary.Statements.ask ~premises ~goal ())));
      let premises=[edge] and goal=edge in
      round (Binary {premises;goal}) (Binary_answer (ok (Binary.ask ~premises ~goal ())));
      round (Binary_find (premises,pattern)) (Binary_rows (ok (Binary_query.find ~premises ~query:pattern ())));
      let goal="±Ada*+(Gives±Bea*±Book*)" and query="±?x+(Gives±Bea*±Book*)" in
      let premises=[goal;"±b*+(R₂₁±a*)";"±a*+A"] in
      round (Polyadic {premises;goal}) (Tuple_answer (ok (Poly_ground.ask ~premises ~goal ())));
      round (Polyadic_find (premises,query)) (Tuple_rows (ok (Poly_ground.find ~premises ~query ()))));
  let shared:Scoped.shared={binder="b";target="+Book";body="±Ada*+(+(Chose±b')+(Kept±b'))"} in
  let structure:Finite_structure.t={size=1;owners=[];members=[];tuples=[]} in
  test "scoped projections, fixed carrier and supplied structures" (fun () ->
      let goal=Scoped.Shared shared and premises=[Scoped.Plain "±Ada*+(Chose+Book)"] in
      round (Scoped {premises;goal}) (Scoped_answer (ok (Scoped.ask ~premises ~goal ())));
      round (Scoped_projection (premises,shared)) (Scoped_rows (ok (Scoped.project ~premises ~pattern:shared ())));
      let goal=Scoped.Plain "-A+B" and premises=[] and size=1 in
      round (Finite (size,{premises;goal})) (Finite_answer (ok (Finite.ask ~size ~premises ~goal ())));
      round (Finite_evaluate (structure,{premises;goal}))
        (Finite_values (ok (Finite_structure.evaluate ~structure ~premises ~goal ())));
      let premises=[Scoped.Plain edge] and select=["?x"] and query=pattern in
      round (Finite_find (size,premises,query,select))
        (Finite_rows (ok (Finite.find ~size ~premises ~query ~select ()))));
  test "existence imports, typed relations and policy assumptions" (fun () ->
      let policy=Existence.Language_adaptive and premises=[] and goal=Existence.Plain "-A+B" in
      round (Existence_evaluate (policy,structure,{premises;goal}))
        (Existence_values (ok (Existence.evaluate ~policy ~structure ~premises ~goal ())));
      let policy=Existence.Free and goal=Existence.Plain edge in
      let premises=[Existence.Plain "±a*+(Z±b*)";goal] in
      let request=Existence (policy,{premises;goal}) in
      let c=(ok (Existence.ask ~policy ~premises ~goal ())).certificate in
      round request (Existence_answer c);
      let relations=Ground_terms.Relations.singleton ("R",2) in
      reject (Evidence.check request (Existence_answer {c with argument={c.argument with relations}}));
      let structure={structure with owners=[("a",true),0;("b",true),0]} in
      round (Existence_evaluate (policy,structure,{premises;goal}))
        (Existence_values (ok (Existence.evaluate ~policy ~structure ~premises ~goal ()))));
  test "numerical lines, exact region proofs and evaluations" (fun () ->
      let model=[{Class_terms.classes=["S";"P"];size=2}] in
      let premises=[Numerical.count 2 "+S+P"] and goal=Numerical.count 1 "+S+P" in
      let q={premises;goal} in
      round (Numerical q) (Numerical_lines (ok (Numerical.ask ~premises ~goal ())).certificate);
      round (Numerical_exact q) (Numerical_decision (ok (Numerical.Exact.ask ~premises ~goal ())).certificate);
      round (Numerical_evaluate (model,q)) (Numerical_values (ok (Numerical.evaluate ~model ~premises ~goal ())));
      let premises=[Szabolcsi.quantified 1 "+S+P"] and goal=Szabolcsi.quantified 0 "+S+P" in
      let q={premises;goal} and domain=Exact_counting.Finite in
      round (Szabolcsi q) (Szabolcsi_lines (ok (Szabolcsi.ask ~premises ~goal ())).certificate);
      round (Szabolcsi_exact (domain,q)) (Szabolcsi_decision (ok (Szabolcsi.Exact.ask ~domain ~premises ~goal ())).certificate);
      round (Szabolcsi_evaluate (model,q)) (Szabolcsi_values (ok (Szabolcsi.evaluate ~model ~premises ~goal ())));
      let system=Proportions.Peterson {many=Some (1,4)} in
      let goal:Proportions.statement={quantity=Many;body="+S+P"} in
      let premises=[{goal with quantity=Most}] in
      let q={premises;goal} in
      round (Proportions (system,q)) (Proportion_lines (ok (Proportions.ask ~system ~premises ~goal ())).certificate);
      round (Proportions_exact (system,domain,q))
        (Proportion_decision (ok (Proportions.Exact.ask ~domain ~system ~premises ~goal ())).certificate);
      round (Proportions_evaluate (system,model,q))
        (Proportion_values (ok (Proportions.evaluate ~system ~model ~premises ~goal ()))));
  test "counted relations, finite ranks and saturation layers" (fun () ->
      let premises=["+1T+(G+2B)"] and goal="+1T+(G+1B)" in
      let q={premises;goal} and size=1 in
      round (Counted_rules q) (Counted_lines (ok (Counted_rules.derive ~premises ~goal ())).certificate);
      round (Counted_general q) (Counted_decision (ok (Counted_general.ask ~premises ~goal ())).certificate);
      round (Counted_finite (size,q)) (Counted_carrier (ok (Counted_finite.ask ~size ~premises ~goal ())));
      round (Counted_evaluate (structure,q))
        (Counted_values (ok (Counted_finite.evaluate ~structure ~premises ~goal ()))));
  test "world indices, flags, synthetic tips and translated premises" (fun () ->
      let premises=["[](-M+P)";"<>(-S+M)"] and goal="<>(-S+P)" in
      let q={premises;goal} and model:Modal_model.t={size=1;worlds=2;members=[]} in
      round (Modal q) (Modal_tableau (ok (Modal_tableau.derive ~premises ~goal ())).certificate);
      round (Modal_evaluate (model,q)) (Modal_values (ok (Modal_model.evaluate ~model ~premises ~goal ())));
      let premises=["-M+P";"-S+M"] and goal="-S+P" in
      let q={premises;goal} and profile=Synthetic.Alpha in
      round (Relevance (256,q)) (Relevance_report (ok (Relevance.analyze ~premises ~goal ())));
      round (Synthetic (profile,q)) (Synthetic_report (ok (Synthetic.derive ~profile ~premises ~goal ())));
      let premises=["all(A,B)"] and goal="all(B,A)" and fragment=Moss.A and domain=Moss.Allow_empty in
      round (Moss (fragment,domain,[],{premises;goal}))
        (Translation (ok (Moss.ask ~fragment ~domain ~premises ~goal ()))));
  test "rule substitutions, support, projections and integrity" (fun () ->
      let source="±a*+A\n@term B" and goal="±a*+B" in
      let rules=[{Rule_syntax.body=["±?x+A"];head="±?x+B"}] and mode=Rule_engine.Recursive in
      let p=compile source and conditions=["±?x+B"] and columns=["?x"] in
      round (Rules (mode,{source;rules;goal})) (Rule_rounds (ok (Rule_engine.ask ~mode ~source ~rules ~goal ())).evidence);
      round (Support {source;rules;goal}) (Support_report (ok (Support.ask ~rules p goal)));
      round (Selection (source,rules,conditions,columns)) (Groups (ok (Support_query.select ~rules p conditions ~columns)));
      let query=[conditions] in
      round (Integrity (rules,{source;query;limit=limit_work})) (Violations (ok (Integrity.check ~rules p query))));
  test "legacy operations retain their original method and completeness" (fun () ->
      let premises=["-M+P";"-S+M"] and goal="-S+P" in
      round (Legacy_argument {premises;goal}) (Argument_result (ok (Safe.check ~premises ~conclusion:goal)));
      let p=compile source in
      round (Legacy_query {source;query}) (Query_result (ok (Runtime.query p query)));
      round (Legacy_describe {source;query="A"}) (Description (ok (Runtime.describe p "A")));
      round (Legacy_consistency source) (Consistency (ok (Runtime.check_consistency p)));
      round (Legacy_equivalence (query,query)) (Equivalence (ok (Runtime.equivalent ~left:query ~right:query))));
  test "exact external request, source digest, schema and proof family" (fun () ->
      let text=save atom (Atomic_answer r) in
      let next=Ask {source=source^" -- elsewhere";query} in
      check (Evidence.replay ~expected:next text=Error Different_request) "different premises";
      check (Evidence.replay (replace text "logibra-evidence-1" "logibra-evidence-2")=Error Incompatible) "version";
      corrupt text "sha256:" "sha257:";
      corrupt text "🦉" "🐈";
      corrupt text "Atomic_answer" "Signed_answer";
      limit (Evidence.replay ~max_work:1 text);
      let changed=save next (Atomic_answer r) in
      check (Evidence.replay ~expected:atom changed=Error Different_request) "valid unrelated proof");
  test "reject mismatched identities before spending semantic work" (fun () ->
      let text=save atom (Atomic_answer r) in
      let stale=replace text "🦉" "🐈" in
      limit (Evidence.replay ~max_work:1 text);
      reject (Evidence.replay ~max_work:1 stale));
  test "truncation, duplicate fields, noncanonical JSON, invalid strings and oversized numbers" (fun () ->
      let text=save atom (Atomic_answer r) in
      for n=0 to String.length text-1 do reject (Evidence.replay (String.sub text 0 n)) done;
      List.iter (fun bad -> reject (Evidence.replay bad))
        [text^" ";text^"{}";"{}";"null";String.make 100000 '[';
         replace text "{\"schema\"" "{\"schema\":\"logibra-evidence-1\",\"schema\"";
         replace text "🦉" "\255";replace text "🦉" "\\udc00";replace text "🦉" "\\uD800";
         replace text "\"id\":1" "\"id\":01";replace text "\"id\":1" "\"id\":1.0";
         replace text "\"id\":1" "\"id\":9223372036854775807"]);
  test "reject cyclic references, a substituted rule assignment and a forged world" (fun () ->
      let source="±Ada*+(+Reader−Staff)" and query="±Ada*−Staff" in
      let a=ok (Runtime.Signed.ask (compile source) query) in
      let lines=Signed_derivation.[Simp (Premise 1,(Infer.On_predicate,[]),0),"±Ada*+(−Staff)";
                                   IN (Line 1),query] in
      let text=save (Signed_derivation {source;query}) (Derivation (a,lines)) in
      corrupt text "[\"Line\",1]" "[\"Line\",2]";
      let source="±a*+A\n@term B" and goal="±a*+B" in
      let rules=[{Rule_syntax.body=["±?x+A"];head="±?x+B"}] and mode=Rule_engine.Recursive in
      let rounds=(ok (Rule_engine.ask ~mode ~source ~rules ~goal ())).evidence in
      let text=save (Rules (mode,{source;rules;goal})) (Rule_rounds rounds) in
      corrupt text "\"assignment\":0" "\"assignment\":1";
      let premises=["[](-M+P)";"<>(-S+M)"] and goal="<>(-S+P)" in
      let c=(ok (Modal_tableau.derive ~premises ~goal ())).certificate in
      let text=save (Modal {premises;goal}) (Modal_tableau c) in
      corrupt text "\"world\":0" "\"world\":1";
      corrupt text "\"parent\":" "\"parent\":9");
  test "an anonymous witness cannot escape or move to another binder" (fun () ->
      let goal=Scoped.Shared shared in
      let premises=[Scoped.Plain "±Ada*+(Chose+Book)";Scoped.Plain "±Ada*+(Kept+Book)"] in
      let report=ok (Scoped.ask ~premises ~goal ()) in
      let text=save (Scoped {premises;goal}) (Scoped_answer report) in
      corrupt text "\"owners\":[[[\"Ada\",true],0]]"
        "\"owners\":[[[\"Ada\",true],0],[[\"b'\",false],0]]";
      let swapped=replace text "\"binder\":\"b\"" "\"binder\":\"a\"" in
      check (Evidence.replay ~expected:(Scoped {premises;goal}) swapped=Error Different_request) "changed binder";
      let section="[\"Scoped_answer\"," in
      let pieces=String.split_on_char '\000' (replace text section "\000") in
      match pieces with
      | [header;result] -> reject (Evidence.replay (header ^ section ^
            replace result "\"binder\":\"b\"" "\"binder\":\"a\""))
      | _ -> failwith "wrong number of sections");
  test "frozen record replays with no session, file or regenerated proof" (fun () ->
      let path="evidence-v1.record" in
      let path=if Sys.file_exists path then path else Filename.concat "test" path in
      let bytes=In_channel.with_open_bin path In_channel.input_all in
      let v=checked (Evidence.replay bytes) in
      check_eq bytes (checked (Evidence.export v));
      let s=Evidence.summary v in
      check (s.operation="signed-ask" && s.outcome="yes" && s.bytes=1573) "summary";
      check_eq s.source_id "sha256:8c9dee94414d902a35436f770f531d0c8c832a11da4cea1e4ad289e1062f6503";
      reject (Evidence.replay s.outcome);
      limit (Evidence.replay (String.make (Evidence.max_bytes+1) ' ')));
  test "partial scans, open questions and misses keep their meaning" (fun () ->
      let source="±a*+A\n±b*+B" and query="±a*+B" in
      let p=compile source in
      let display q e =
        let v=checked (Evidence.replay (save q e)) in
        (Evidence.summary v).outcome in
      check_eq (display (Ask {source;query}) (Atomic_answer (ok (Runtime.ask p query)))) "open";
      let query="±?x+A" in
      let full=ok (Runtime.Signed.find p query) in
      let limit=full.spent-1 in
      let partial=ok (Runtime.Signed.find ~max_work:limit p query) in
      check (partial.coverage<>Complete) "fixture unexpectedly complete";
      let q=Signed_find {source;query;limit} in
      let txt=save q (Signed_rows partial) in
      check (String.ends_with ~suffix:", partial" (display q (Signed_rows partial))) "false completeness";
      reject (Evidence.check q (Signed_rows {partial with coverage=Complete}));
      check (Evidence.replay ~max_work:(limit-1) txt=Error Limit) "silently shortened";
      let premises=["-A+B"] and goal="-B+A" and profile=Synthetic.Alpha in
      check_eq (display (Synthetic (profile,{premises;goal}))
         (Synthetic_report (ok (Synthetic.derive ~profile ~premises ~goal ())))) "not derived");
  test "projection distinguishes groups, assignments, conflicts and a closed base" (fun () ->
      let conditions=[Query_plan.Relation pattern] and columns=["?x"] in
      let summary source =
        let q=Ground_select ({source;query=conditions;limit=limit_work},columns) in
        let r=ok (Runtime.Ground.select (compile source) conditions ~columns) in
        let t=checked (Evidence.replay (save q (Projection r))) in
        (Evidence.summary t).outcome in
      check_eq (summary edge) "1 group, 0 conflicts, consistent, 2 assignments checked, complete";
      let conflict=summary (edge ^ "\n±a*−(R±b*)") in
      check (String.starts_with ~prefix:"0 groups, 2 conflicts, inconsistent," conflict) conflict);
  test "a relevant proof need not exhaust all alternatives" (fun () ->
      let premises=["+[A]";"-[A]-[B]"] and goal="-[B]+[A]" in
      let display max_proofs =
        let q=Relevance (max_proofs,{premises;goal}) in
        let r=ok (Relevance.analyze ~max_proofs ~premises ~goal ()) in
        let t=checked (Evidence.replay (save q (Relevance_report r))) in
        (Evidence.summary t).outcome in
      check_eq (display 1) "unresolved, partial";
      check_eq (display 2) "relevant, partial";
      check_eq (display 256) "relevant, complete");
  test "finite projection distinguishes supported groups with the same assignment count" (fun () ->
      let query="±?giver+(G±?who±?what)" and select=["?giver"] in
      let premises=[Scoped.Plain "±a*+(G±b*±a*)"] in
      let display size =
        let request=Finite_find (size,premises,query,select) in
        let result=ok (Finite.find ~size ~premises ~query ~select ()) in
        let v=checked (Evidence.replay (save request (Finite_rows result))) in
        (Evidence.summary v).outcome in
      check_eq (display 1) "2 groups, consistent, 8 assignments checked";
      check_eq (display 2) "1 group, consistent, 8 assignments checked");
  Evidence_fixtures.run ~replace ~checked;
  finish "Evidence"
