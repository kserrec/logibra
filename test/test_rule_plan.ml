open Harness
open Tfl
open Answer_policy
module R = Rule_engine
module D = Evidence_data

let ok = function Ok value -> value | Error (e:Safe.failure) -> failwith e.message
let rules = Rule_syntax.[
  {body=["±?x+(Edge±?y)"]; head="±?x+(Path±?y)"};
  {body=["±?x+(Path±?m)";"±?m+(Edge±?y)"]; head="±?x+(Path±?y)"}
]
let graph = "@relation Edge 2\n@relation Path 2\n@object a*\n@object b*"
let goal = "±a*+(Path±b*)"
let counts = ref 0
let completions = ref 0
let refusals = ref 0

let compare_request mode source rules goal expected =
  let indexed = R.ask ~mode ~source ~rules ~goal in
  let direct = R.ask_reference ~mode ~source ~rules ~goal in
  let full = ok (indexed ()) in
  let plan = ok (R.plan ~mode ~source ~rules ~goal ()) in
  let other = ok (R.plan ~mode ~indexed:false ~source ~rules ~goal ()) in
  check (plan.replay_strategy=Indexed_atoms && other={plan with replay_strategy=Source_terms})
    "a different replay strategy changed the schedule";
  check (verdict full.evidence.answer=expected) ("wrong independent verdict for "^source);
  let request = D.Rules (mode,{source;rules;goal}) in
  let bytes proof =
    let checked = Result.get_ok (Evidence.check request (D.Rule_rounds proof)) in
    Result.get_ok (Evidence.export checked) in
  let reference = ok (direct ()) in
  check (full.work=reference.work && bytes full.evidence=bytes reference.evidence)
    "changed work or canonical proof";
  check (ok (R.verify_reference ~mode ~source ~rules ~goal full.evidence))
    "the direct checker rejected indexed evidence";
  incr counts;
  incr completions;
  List.iter (fun max_work ->
      let actual = indexed ~max_work () in
      check (actual=direct ~max_work ()) "different result or diagnostic at identical work";
      match actual with
      | Ok r when max_work=full.work && r=full -> incr completions
      | Error {kind=Resource_limit;_} when max_work<full.work -> incr refusals
      | _ -> failwith ("unexpected cutoff at "^string_of_int max_work))
    [1;full.work/2;full.work-1;full.work];
  full.evidence

(* Compare the public checkers, including their work limits. Search the
   verification boundary independently of the cost of producing a proof. *)
let review_proof mode source rules goal =
  let query = D.Rules (mode,{source;rules;goal}) in
  let proof = (ok (R.ask ~mode ~source ~rules ~goal ())).evidence in
  let indexed = R.verify ~mode ~source ~rules ~goal in
  let direct = R.verify_reference ~mode ~source ~rules ~goal in
  let accepted max_work =
    let actual = indexed ~max_work proof in
    check (actual=direct ~max_work proof) "different verification allowance or diagnostic";
    match actual with
    | Ok true -> true
    | Error {kind=Resource_limit;_} -> false
    | _ -> failwith "valid proof rejected during verification" in
  let rec search lo hi =
    if hi-lo=1 then hi else
    let mid=lo+(hi-lo)/2 in
    if accepted mid then search lo mid else search mid hi in
  let limit=search 0 Derive.default_max_work in
  check (limit>1 && not (accepted (limit-1)) && accepted limit) "verification cutoff";
  let reject label candidate =
    check (candidate<>proof) ("ineffective change to "^label);
    check (indexed candidate=Ok false) ("indexed verifier accepted "^label);
    check (direct candidate=Ok false) ("source verifier accepted "^label);
    check (Evidence.check query (D.Rule_rounds candidate)=Error Evidence.Invalid)
      ("saved evidence accepted "^label) in
  let first=List.hd proof.rounds in
  reject "trailing round" {proof with rounds=proof.rounds @ [first]};
  let replace i x = List.mapi (fun j orig -> if i=j then x else orig) in
  let invalid = Ground_terms.Classes (Signed_terms.Impossible (-1,Fails 0)) in
  let corrupt submit (answer:Ground_terms.answer) = match answer with
    | Inconsistent _ -> submit "false conflict" (Inconsistent invalid)
    | Compared c ->
        (* Each direction must fail on its own. A two-way swap alone
           could stop on the first error and hide an unchecked side. *)
        submit "wrong denial evidence" (Compared {c with positive=c.negative});
        submit "wrong query evidence" (Compared {c with negative=c.positive});
        submit "false positive proof" (Compared {c with positive=Closed invalid});
        submit "false negative proof" (Compared {c with negative=Closed invalid});
        submit "reversed evidence" (Compared {c with positive=c.negative;negative=c.positive});
        submit "missing owners" (Compared {c with base={c.base with rows=[]}}) in
  corrupt (fun label answer -> reject label {proof with answer}) proof.answer;
  List.iteri (fun i (round:R.round) ->
      let submit label r = reject label {proof with rounds=replace i r proof.rounds} in
      if round.alternatives<>[] then
        submit "missing alternative" {round with alternatives=[]};
      (match round.consistency with
       | Model m when m.tuples<>[] ->
           submit "missing tuples" {round with consistency=Model {m with tuples=[]}}
       | _ -> ());
      List.iteri (fun j (key,a) ->
          corrupt (fun label altered ->
              submit label {round with answers=replace j (key,altered) round.answers}) a)
        round.answers)
    proof.rounds;
  check (accepted limit) "altered proof changed later verification"

let () =
  test "both verifiers reject changed evidence and recover at the same work limit" (fun () ->
      let source="@term B\n@term C\n±a*+A\n±a*−D\n±a*+b*" in
      let steps=Rule_syntax.[{body=["±?x+A"];head="±?x+B"};
                             {body=["±?x+B"];head="±?x+C"};
                             {body=["±?x+A";"±?x−D"];head="±?x+B"}] in
      List.iter (fun mode ->
          review_proof mode source steps "±b*+C";
          review_proof mode (source^"\n±b*−A") steps "±b*+C";
          review_proof mode (graph^"\n±a*+(Edge±b*)\n±b*−a*\n±b*+(+A−B)")
            [List.hd rules] "±b*+(Path±a*)";
          review_proof mode "@term A\n@object a*" [] "±a*+A")
        R.[Acyclic;Recursive;Incremental]);
  test "ordered dependencies, roles, stable positions and assignment counts" (fun () ->
      let reversed = Rule_syntax.{body=["±?y+(Edge₂₁±?x)"];head="±?x+(Path±?y)"} in
      let source = graph^"\n±a*+(Edge±b*)" in
      let rules = [List.nth rules 1;reversed] in
      let plan = R.plan ~mode:Incremental ~source ~rules ~goal in
      let p = ok (plan ()) in
      check (p.rule_profile="incremental-rules-0.1" && p.catalog_size=2 &&
             p.total_assignments=12 && p.isolated_outputs) "wrong plan sizes";
      (match p.components with
       | [[seed];[extend]] ->
           check (seed.definition.id=2 && seed.assignments=4 && seed.stable_conditions=[1] &&
                  seed.definition.variables=["?y";"?x"] &&
                  (List.hd seed.definition.conditions).reverse &&
                  extend.definition.id=1 && extend.assignments=8 && extend.stable_conditions=[2] &&
                  extend.definition.variables=["?x";"?m";"?y"]) "reversed role or order lost"
       | _ -> failwith "reader ran before its producer");
      let r = ok (R.ask ~mode:Incremental ~source ~rules ~goal ()) in
      check (verdict r.evidence.answer=Yes && ok (plan ())=p) "plan depends on earlier runs";
      check (ok (plan ~max_work:p.planning_work ())=p) "plan exact allowance";
      (match plan ~max_work:(p.planning_work-1) () with
       | Error {kind=Resource_limit;_} -> ()
       | _ -> failwith "short allowance published a plan"));
  test "empty, fixed and large assignment spaces keep counts and input order" (fun () ->
      let source="@term A\n@term B" and goal="−A+A" in
      let plan source rules = ok (R.plan ~mode:Incremental ~source ~rules ~goal ()) in
      let single p = match p.R.components with
        | [[r]] -> r | _ -> failwith "expected a single planned rule" in
      let copy=Rule_syntax.{body=["±?x+A"];head="±?x+B"} in
      let empty=plan source [copy] in
      check (empty.catalog_size=0 && empty.total_assignments=0 && (single empty).assignments=0)
        "an empty catalog cannot supply a variable";
      let source=source^"\n±a*+A\n±a*−b*" in
      let fixed=Rule_syntax.{body=["±a*+A";"±a*−b*"];head="±a*+B"} in
      let p=plan source [fixed] in
      check (p.total_assignments=1 && (single p).assignments=1 &&
             (single p).stable_conditions=[1;2]) "fixed assignment or stable input order";
      let n=Sys.int_size-2 in
      let body=List.init n (fun i -> Printf.sprintf "±?x%d+A" i) in
      let wide=Rule_syntax.{body;head="±a*+B"} in
      let p=plan source [wide] in
      check (p.total_assignments=1 lsl n && (single p).assignments=p.total_assignments)
        "planning truncated a representable product";
      match R.plan ~mode:Incremental ~source ~rules:[wide;wide] ~goal () with
      | Error {kind=Resource_limit;_} -> ()
      | _ -> failwith "overflowing sum of products");
  test "planning validates the same request and conservatively groups feedback" (fun () ->
      let refusal mode goal =
        match R.plan ~mode ~source:graph ~rules ~goal (), R.ask ~mode ~source:graph ~rules ~goal () with
        | Error a,Error b -> check (a=b && a.kind<>Internal) "different admission failure"; a.kind
        | _ -> failwith "accepted invalid request" in
      check (refusal Acyclic goal=Outside_fragment) "cycle admitted";
      check (refusal Incremental "±z*+(Path±b*)"=Name_resolution) "goal not checked";
      (match R.plan ~mode:Incremental ~source:graph ~rules ~goal ~max_work:0 () with
       | Error {kind=Resource_limit;where=None;span=None;_} -> ()
       | _ -> failwith "zero allowance must stop before parsing");
      let source=graph^"\n±a*+(Path±b*)" in
      let p=ok (R.plan ~mode:Incremental ~source ~rules ~goal ()) in
      check (not p.isolated_outputs && List.length p.components=1 &&
             List.for_all (fun (r:R.planned_rule) -> r.stable_conditions=[])
               (List.hd p.components)) "feedback marked stable");
  test "all two-node graphs preserve ordered endpoints and identical proofs" (fun () ->
      let pairs=["a","a";"a","b";"b","a";"b","b"] in
      for mask=0 to 15 do
        let edges=List.filteri (fun i _ -> mask land (1 lsl i)<>0) pairs in
        let source=String.concat "\n" (graph::List.map (fun (a,b) -> "±"^a^"*+(Edge±"^b^"*)") edges) in
        let edge a b=List.mem (a,b) edges in
        List.iter (fun mode ->
            let reaches a b = edge a b || (mode<>R.Acyclic &&
                List.exists (fun m -> edge a m && edge m b) ["a";"b"]) in
            let expected=if reaches "a" "b" then Yes else Open in
            let active=if mode=R.Acyclic then [List.hd rules] else rules in
            let proof=compare_request mode source active goal expected in
            let outputs=List.concat_map (fun (r:R.round) ->
                List.map (fun (a:R.application) -> a.conclusion.names) r.additions) proof.rounds in
            let expected=List.filter_map (fun (a,b) ->
                if reaches a b then Some [a,true;b,true] else None) pairs in
            check (List.sort compare outputs=expected) "missing or reversed endpoint")
          R.[Acyclic;Recursive;Incremental]
      done);
  test "all two-name sign combinations preserve conflicts and work cutoffs" (fun () ->
      let facts=["±a*+A";"±a*−A";"±b*+A";"±b*−A"] in
      let rules=Rule_syntax.[{body=["±?x+A"];head="±?x+Seen"}] in
      for mask=0 to 15 do
        let source=String.concat "\n" ("@object a*\n@object b*\n@term A\n@term Seen"::
            List.filteri (fun i _ -> mask land (1 lsl i)<>0) facts) in
        let expected=if mask land 3=3 || mask land 12=12 then Conflict
          else if mask land 1<>0 then Yes else Open in
        List.iter (fun mode -> ignore (compare_request mode source rules "±a*+Seen" expected))
          R.[Acyclic;Recursive;Incremental]
      done);
  Printf.printf "%d generated requests, %d completed pairs, %d refused pairs\n"
    !counts !completions !refusals;
  finish "rule plans"
