(* Exact, synchronous named rules. The verifier repeats grounding, but
   supplies checked models and refutations in place of inference search. *)
open Rule_syntax
open Answer_policy
module G = Ground_terms
type application = {
  rule_id : int; assignment : int; binding : (string * Atomic.atom) list;
  parents : key list; conclusion : key;
}
type round = {
  consistency : G.check;
  answers : (key * G.answer) list;
  additions : application list;
  alternatives : application list;
}
type certificate = {
  profile : string; source : string; rules : source list; goal : string;
  rounds : round list; answer : G.answer;
}
type report = { evidence : certificate; work : int }
type mode = Acyclic | Recursive | Incremental
let profile = function
  | Acyclic -> "acyclic-rules-0.1"
  | Recursive -> "positive-rules-0.1"
  | Incremental -> "incremental-rules-0.1"
exception Invalid
let require p = if not p then raise Invalid

let query budget ctx text =
  get (Runtime.Ground.checked_claim budget ctx.program ctx.problem text)

let snapshot budget source heads =
  let left = ref (Safe.max_program_bytes - String.length source) in
  let lines = List.map (fun h ->
      let text = render budget h in
      left := !left - 1 - String.length text;
      if !left<0 then Safe.refuse_limit "Rule output exceeds program byte limit";
      text) heads in
  let s = String.concat "\n" (source::lines) in
  context budget (program budget s)

let each budget plan groups poll visit =
  let rec scan = function
    | [] -> ()
    | (group::rest as pending) ->
      poll pending;
      List.iter (fun rule ->
          let total,at = get (Binding_space.product ~where:rule.output.where
              plan.context.catalog rule.variables) in
          let price = 128 + 32 * List.length rule.variables in
          for index = 0 to total-1 do
            pay budget price;
            poll pending;
            visit rule index (at index)
          done) group;
      scan rest in
  scan groups

(* Planning, evaluation and verification must agree about admission, the
   order of components and which predicates may change across rounds. *)
let prepare_evaluation mode budget ~source ~rules ~goal =
  let initial = context budget (program budget source) in
  let plan = prepare budget initial rules in
  (match mode with Acyclic -> check_order initial plan.rules | Recursive | Incremental -> ());
  let schedule = Rule_schedule.create budget ~incremental:(mode=Incremental)
      initial plan.rules in
  let question = query budget initial goal in
  plan, schedule, question

type replay_strategy = Indexed_atoms | Source_terms
type planned_rule = {
  definition : Rule_syntax.rule;
  assignments : int;
  stable_conditions : int list;
}
type execution_plan = {
  rule_profile : string;
  replay_strategy : replay_strategy;
  isolated_outputs : bool;
  catalog_size : int;
  total_assignments : int;
  components : planned_rule list list;
  planning_work : int;
}

(* Return data only. Neither the scheduling closure nor a caller-supplied
   plan can enter evaluation. Materialize no individual assignments. *)
let plan ?(mode=Acyclic) ?(indexed=true) ?max_work ~source ~rules ~goal () =
  run ?max_work (fun budget ->
      let prepared,schedule,_ = prepare_evaluation mode budget ~source ~rules ~goal in
      let catalog = prepared.context.catalog in
      let catalog_size = List.length catalog in
      let describe definition =
        pay budget (64 + catalog_size + List.length definition.variables
                    + List.length definition.conditions);
        let assignments,_ = get (Binding_space.product ~where:definition.output.where
            catalog definition.variables) in
        let stable_conditions = List.filter_map Fun.id
            (List.mapi (fun i p ->
                 if schedule.stable p.predicate then Some (i+1) else None)
               definition.conditions) in
        {definition; assignments; stable_conditions}
      in
      let components = List.map (List.map describe) schedule.groups in
      {rule_profile=profile mode;
       replay_strategy=(if indexed then Indexed_atoms else Source_terms);
       isolated_outputs=schedule.isolated; catalog_size;
       total_assignments=prepared.instances; components;
       planning_work=budget.limit-budget.remaining})

let evaluate_using ~indexed mode cancelled budget supplied ~source ~rules ~goal =
  let profile = profile mode in
  let plan,schedule,question = prepare_evaluation mode budget ~source ~rules ~goal in
  let initial = plan.context in
  let pending = ref [] in
  Option.iter (fun proof ->
      require (proof.profile=profile && proof.source=source && proof.rules=rules &&
               proof.goal=goal);
      pending := proof.rounds) supplied;
  let seen = Hashtbl.create 32 and blocked = Hashtbl.create 32 in
  let rec loop ctx heads added history changed number =
    let groups = Rule_schedule.pending schedule changed in
    let poll = Rule_schedule.poll cancelled number in
    poll groups;
    let prior = match supplied,!pending with
      | None,_ -> None
      | Some _,[] -> raise Invalid
      | Some _,r::rs -> pending:=rs; Some r in
    let consistency = match prior with
      | Some r -> r.consistency | None -> G.consistency budget ctx.problem in
    let replay = match G.round_replay ~indexed budget ctx.problem consistency with
      | Some check -> check
      | None -> raise Invalid in
    let available = ref (match prior with None -> [] | Some r -> r.answers) in
    let tested = ref Keys.empty and answers = ref [] in
    let check pattern key = within pattern (fun () ->
      pay budget (weight key);
      match Keys.find_opt key !tested with
      | Some result -> result
      | None ->
          let claim = query budget ctx (render budget key) in
          let answer = match prior,!available with
            | None,_ -> G.ask budget ctx.problem claim
            | Some _,(k,a)::rest -> require (k=key); available:=rest; a
            | _ -> raise Invalid in
          require (replay claim answer);
          let v = verdict answer in
          require (v<>Conflict);
          answers := (key,answer) :: !answers;
          tested := Keys.add key v !tested;
          v) in
    let enabled = Array.make (List.length plan.rules+1) [] in
    let visit rule index assignment =
      let pair = rule.id,index in
      let skip = Hashtbl.mem seen pair || Hashtbl.mem blocked pair in
      if mode=Incremental && skip then () else
      let parents = List.map (fun p -> within p (fun () ->
          pay budget (64 + String.length p.text);
          ground p assignment)) rule.conditions in
      let statuses = List.map2 check rule.conditions parents in
      let conclusion = ground rule.output assignment in
      within rule.output (fun () -> ignore (render budget conclusion));
      if List.for_all ((=) Yes) statuses && not (Hashtbl.mem seen pair) then (
        Hashtbl.add seen pair ();
        let binding = binding budget assignment in
        let step = {rule_id=rule.id;assignment=index;binding;parents;conclusion} in
        enabled.(rule.id) <- step :: enabled.(rule.id))
      else if List.exists2 (fun p status -> status<>Yes && schedule.stable p.predicate)
          rule.conditions statuses then Hashtbl.replace blocked pair ()
    in
    (match consistency with Model _ -> each budget plan groups poll visit | Closed _ -> ());
    require (!available=[]);
    (* Component traversal cannot change which witness is first. *)
    let next = ref added and fresh = ref [] and alternatives = ref [] in
    Array.iter (fun steps -> List.iter (fun step ->
        let conclusion = step.conclusion in
        if Keys.mem conclusion !next then alternatives := step :: !alternatives
        else (next := Keys.add conclusion () !next; fresh := step :: !fresh))
        (List.rev steps)) enabled;
    let additions = List.rev !fresh in
    let round = {consistency;answers=List.rev !answers;additions;
                 alternatives=List.rev !alternatives} in
    Option.iter (fun r -> require (r.additions=additions && r.alternatives=round.alternatives))
      prior;
    let history = round::history in
    if additions=[] then (
      require (!pending=[]);
      let answer = match supplied,consistency with
        | _,Closed proof -> Inconsistent proof
        | Some report,_ -> report.answer
        | None,Model _ -> G.ask budget ctx.problem question in
      require (replay question answer);
      Option.iter (fun proof -> require (proof.answer=answer)) supplied;
      poll [];
      {profile;source;rules;goal;rounds=List.rev history;answer})
    else
      let changed = List.fold_left (fun acc a -> Symbols.add a.conclusion.symbol acc)
          Symbols.empty additions in
      let heads = heads @ List.map (fun a -> a.conclusion) additions in
      Rule_schedule.poll cancelled (number+1) (Rule_schedule.pending schedule (Some changed));
      loop (snapshot budget source heads) heads !next history (Some changed) (number+1)
  in
  loop initial [] Keys.empty [] None 1

let evaluate = evaluate_using ~indexed:true

let ask_using ~indexed ?(mode=Acyclic) ?(cancelled=fun () -> false) ?max_work ~source ~rules ~goal () =
  run ?max_work (fun budget ->
      let evidence = evaluate_using ~indexed mode cancelled budget None ~source ~rules ~goal in
      {evidence; work=budget.limit-budget.remaining})

let ask = ask_using ~indexed:true
let ask_reference = ask_using ~indexed:false

let verify_using ~indexed ?(mode=Acyclic) ?(cancelled=fun () -> false) ?max_work ~source ~rules ~goal proof =
  run ?max_work (fun budget ->
      try ignore (evaluate_using ~indexed mode cancelled budget (Some proof) ~source ~rules ~goal); true
      with Invalid -> false)

let verify = verify_using ~indexed:true
let verify_reference = verify_using ~indexed:false
