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
type mode = Acyclic | Recursive
let profile = function
  | Acyclic -> "acyclic-rules-0.1"
  | Recursive -> "positive-rules-0.1"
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

let each budget plan visit =
  List.iter (fun rule ->
      let total,at = get (Binding_space.product ~where:rule.output.where
          plan.context.catalog rule.variables) in
      let price = 128 + 32 * List.length rule.variables in
      for index = 0 to total-1 do
        pay budget price;
        let assignment = at index in
        visit rule index assignment
      done) plan.rules

let evaluate mode budget supplied ~source ~rules ~goal =
  let profile = profile mode in
  let initial = context budget (program budget source) in
  let plan = prepare budget initial rules in
  (match mode with Acyclic -> check_order initial plan.rules | Recursive -> ());
  let question = query budget initial goal in
  let pending = ref [] in
  Option.iter (fun proof ->
      require (proof.profile=profile && proof.source=source && proof.rules=rules &&
               proof.goal=goal);
      pending := proof.rounds) supplied;
  let seen = Hashtbl.create 32 in
  let rec loop ctx heads added history =
    let prior = match supplied,!pending with
      | None,_ -> None
      | Some _,[] -> raise Invalid
      | Some _,r::rs -> pending:=rs; Some r in
    let consistency = match prior with
      | Some r -> r.consistency | None -> G.consistency budget ctx.problem in
    require (G.verify_consistency budget ctx.problem consistency);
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
          require (G.replay budget ctx.problem claim answer);
          let v = verdict answer in
          require (v<>Conflict);
          answers := (key,answer) :: !answers;
          tested := Keys.add key v !tested;
          v) in
    let next = ref added and fresh = ref [] and alternatives = ref [] in
    let visit rule index assignment =
      let parents = List.map (fun p -> within p (fun () ->
          pay budget (64 + String.length p.text);
          ground p assignment)) rule.conditions in
      let statuses = List.map2 check rule.conditions parents in
      let conclusion = ground rule.output assignment in
      within rule.output (fun () -> ignore (render budget conclusion));
      if List.for_all ((=) Yes) statuses && not (Hashtbl.mem seen (rule.id,index)) then (
        Hashtbl.add seen (rule.id,index) ();
        let binding = List.map (fun (x,e) -> x,e.Object_catalog.key) assignment in
        let step = {rule_id=rule.id;assignment=index;binding;parents;conclusion} in
        if Keys.mem conclusion !next then alternatives := step :: !alternatives
        else (next := Keys.add conclusion () !next; fresh := step :: !fresh))
    in
    (match consistency with Model _ -> each budget plan visit | Closed _ -> ());
    require (!available=[]);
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
      require (G.replay budget ctx.problem question answer);
      Option.iter (fun proof -> require (proof.answer=answer)) supplied;
      {profile;source;rules;goal;rounds=List.rev history;answer})
    else
      let heads = heads @ List.map (fun a -> a.conclusion) additions in
      loop (snapshot budget source heads) heads !next history
  in
  loop initial [] Keys.empty []

let ask ?(mode=Acyclic) ?max_work ~source ~rules ~goal () =
  run ?max_work (fun budget ->
      let evidence = evaluate mode budget None ~source ~rules ~goal in
      {evidence; work=budget.limit-budget.remaining})

let verify ?(mode=Acyclic) ?max_work ~source ~rules ~goal proof =
  run ?max_work (fun budget ->
      try ignore (evaluate mode budget (Some proof) ~source ~rules ~goal); true
      with Invalid -> false)
