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

let () =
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
