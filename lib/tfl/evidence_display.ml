(* Summaries never echo supplied strings, including file names or terms.
   All numbers here come from checked data, not an estimate of proof cost. *)
open Evidence_data
let answer a = Runtime.answer_verdict_name (Answer_policy.verdict a)
let consistency = function
  | Answer_policy.Model _ -> "consistent" | Closed _ -> "inconsistent"
let count plural xs =
  let n=List.length xs in
  let noun=if n=1 then String.sub plural 0 (String.length plural-1) else plural in
  Printf.sprintf "%d %s" n noun
let ground_rows base rows coverage =
  consistency base ^ ", " ^ count "assignments" rows ^ " checked" ^
  (match coverage with Runtime.Ground.Complete -> ", complete" | Partial _ -> ", partial")
let truth premises goal =
  if List.for_all Fun.id premises && not goal then "countermodel"
  else Printf.sprintf "premises %b, goal %b" (List.for_all Fun.id premises) goal
let lines = function
  | Counts.Derived _ -> "derived" | Denied _ -> "denied" | Conflict _ -> "conflict"
  | Not_derived -> "not derived"
let legacy completeness s =
  if completeness.Runtime.complete then s else s ^ ", incomplete"

let describe = function
  | Atomic_answer r -> "ask",answer r.answer
  | Signed_answer r -> "signed-ask",answer r.result.answer
  | Derivation (_,steps) -> "signed-derivation",count "steps" steps
  | Signed_check r -> "signed-consistency",consistency r.result
  | Comparison r -> "signed-equivalence",
      (if Runtime.Signed.is_equivalent r.result then "equivalent" else "different")
  | Signed_rows r -> "signed-find",consistency r.base.result ^ ", " ^ count "rows" r.rows ^
      (match r.coverage with Complete -> ", complete" | Partial _ -> ", partial")
  | Ground_answer r -> "ground-ask",answer r.result.answer
  | Ground_check r -> "ground-consistency",consistency r.result
  | Ground_rows r -> "ground-find",ground_rows r.base.result r.rows r.coverage
  | Join r -> "ground-join",ground_rows r.base.result r.rows r.coverage
  | Projection r -> "ground-select",
      count "groups" r.groups ^ ", " ^ count "conflicts" r.conflicts ^ ", " ^
      ground_rows r.checked.base.result r.checked.rows r.checked.coverage
  | Statement_table r -> "statements",answer r.answer
  | Binary_answer r -> "binary",answer r.answer
  | Binary_table r -> "binary-statements",answer r.answer
  | Binary_rows r -> "binary-find",
      (match r.result with Conflict _ -> "conflict" | Rows (_,rows) -> count "rows" rows)
  | Scoped_answer r -> "scoped",answer r.answer
  | Scoped_rows r -> "scoped-projection",answer r.argument.answer ^ ", " ^ count "rows" r.rows
  | Tuple_answer r -> "polyadic",answer r.answer
  | Tuple_rows r -> "polyadic-find",consistency r.base ^ ", " ^ count "rows" r.rows
  | Finite_answer r -> "finite",answer r.answer
  | Finite_rows r -> "finite-find",count "groups" r.supported ^ ", " ^
      consistency r.base ^ ", " ^ count "assignments" r.rows ^ " checked"
  | Finite_values r -> "finite-evaluate",truth r.premises_hold r.goal_holds
  | Existence_answer r -> "existence",answer r.answer
  | Existence_values r -> "existence-evaluate",truth r.premises_hold r.goal_holds
  | Numerical_lines r -> "numerical",lines r.outcome
  | Numerical_decision r -> "numerical-exact",answer r.answer
  | Numerical_values r -> "numerical-evaluate",truth r.premises_hold r.goal_holds
  | Szabolcsi_lines r -> "szabolcsi",lines r.outcome
  | Szabolcsi_decision r -> "szabolcsi-exact",answer r.answer
  | Szabolcsi_values r -> "szabolcsi-evaluate",truth r.premises_hold r.goal_holds
  | Proportion_lines r -> "proportions",
      (match r.outcome with Derived _ -> "derived" | Denied _ -> "denied"
       | Conflict _ -> "conflict" | Not_derived -> "not derived")
  | Proportion_decision r -> "proportions-exact",answer r.answer
  | Proportion_values r -> "proportions-evaluate",truth r.premises_hold r.goal_holds
  | Counted_lines r -> "counted-rules",
      (match r.outcome with Derived _ -> "derived" | Not_derived -> "not derived")
  | Counted_decision r -> "counted-general",answer r.answer
  | Counted_carrier r -> "counted-finite",answer r.answer
  | Counted_values r -> "counted-evaluate",truth r.premises_hold r.goal_holds
  | Modal_tableau r -> "modal",
      (match r.outcome with Derived _ -> "derived" | Countermodel _ -> "countermodel")
  | Modal_values r -> "modal-evaluate",truth r.premises_hold r.goal_holds
  | Relevance_report r -> "relevance",
      (match r.relevance with Relevant _ -> "relevant" | Irrelevant -> "irrelevant"
       | Non_sequitur -> "countermodel" | Unresolved -> "unresolved") ^
      (match r.coverage with Complete -> ", complete" | Partial -> ", partial")
  | Synthetic_report r -> "synthetic",
      (match r.outcome with Derived _ -> "derived" | Not_derived -> "not derived")
  | Translation r -> "moss",answer r.answer
  | Rule_rounds r -> "rules",answer r.answer
  | Linked_rounds r -> "modules",answer r.proof.answer
  | Support_report r -> "support",Support.name r.result.state
  | Groups r -> "selection",count "groups" r.groups
  | Violations r -> "integrity",count "violations" r.violations ^
      (match r.coverage with Complete -> ", complete" | Incomplete _ -> ", partial")
  | Argument_result r -> "legacy-argument",
      (match r.verdict with Valid -> "valid" | Invalid -> "invalid"
       | Contradicted -> "contradicted" | Unknown -> "unknown")
  | Query_result r -> "legacy-query",legacy r.completeness (Runtime.query_verdict_name r.verdict)
  | Description r -> "legacy-describe",legacy r.completeness (count "answers" r.answers)
  | Consistency r -> "legacy-consistency",legacy r.completeness (Runtime.consistency_status_name r.status)
  | Equivalence r -> "legacy-equivalence",legacy r.completeness
      (if r.equivalent then "equivalent" else if r.completeness.complete then "different" else "unknown")
