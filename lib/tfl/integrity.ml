(* A denial forbids a supported conjunction at any named assignment.
   Scan only after all constraints are valid and the evidence is closed.
   One unfinished assignment and the entire suffix stay unchecked. *)
open Rule_syntax
module Q = Support_query

type stop = { constraint_id:int; assignment:int; reason:Safe.failure }
type coverage = Complete | Incomplete of stop
type violation = { constraint_id:int; row:Q.row }
type report = {
  constraints:string list list; evidence:Support.evidence;
  violations:violation list; checked:int; total:int; coverage:coverage; work:int
}

let prepare budget db constraints =
  if constraints=[] then reject ~kind:Syntactic "constraints" "" "Expected a denial constraint";
  validate_fields (fun field ->
      List.iter (function
          | [] -> reject ~kind:Syntactic "constraints" "" "Empty denial constraint"
          | body -> List.iter field body) constraints);
  let plans = List.mapi (fun i body ->
      let id = i+1 in
      id,Q.product budget db ~where:(Printf.sprintf "constraint %d" id) body)
      constraints in
  let total = List.fold_left (fun n (_,(plan:Q.product)) ->
      if plan.total > max_int-n then Safe.refuse_limit "Too many constraint assignments";
      n+plan.total) 0 plans in
  plans,total

let scan budget db plans =
  let rec visit checked violations i = function
    | [] -> Complete,checked,List.rev violations
    | (_, (p:Q.product))::rest when i=p.total -> visit checked violations 0 rest
    | (constraint_id,p)::_ as plans ->
        let stop reason =
          Incomplete {constraint_id;assignment=i;reason},checked,List.rev violations in
        match Q.row budget db p i with
        | row ->
            let violations = if Q.supports row.state then {constraint_id;row}::violations
              else violations in
            visit (checked+1) violations (i+1) plans
        | exception Derive.Work_limit_exceeded n ->
            stop (Safe.resource_failure (Derive.work_limit_message n))
        | exception Reject ({kind=Resource_limit;_} as reason) -> stop reason
  in
  visit 0 [] 0 plans

let evaluate budget db ~close rules constraints =
  let plans,total = prepare budget db constraints in
  close budget db rules;
  let coverage,checked,violations = scan budget db plans in
  {constraints;evidence=Support.evidence db rules;violations;checked;total;coverage;
   work=budget.limit-budget.remaining}

let check ?max_work ?(rules=[]) program constraints =
  run ?max_work (fun budget ->
      evaluate budget (Support.index budget program) ~close:Support.close rules constraints)

let verify ?max_work ?rules program constraints report =
  Result.map (fun r -> r=report) (check ?max_work ?rules program constraints)
