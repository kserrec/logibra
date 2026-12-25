(* Private implementation of the existing two operations. Only an
   explicit, completed consistency search can publish an entry. The
   generated assumption records have no such slot. *)
let consistency (budget : Derive.work_budget) compiled =
  let start = budget.remaining in
  let answer = search_premises budget compiled.facts in
  let entry = Some (answer, start - budget.remaining) in
  ignore (Stdlib.Atomic.compare_and_set compiled.saved None entry);
  answer

let ask (budget : Derive.work_budget) compiled query =
  if unknown compiled query <> None then Infer.engine_error "Unknown signed query atom";
  let program = compiled.facts in
  let base () =
    match Stdlib.Atomic.get compiled.saved with
    | Some (result, cost) when cost <= budget.remaining ->
        pay budget cost;
        result
    | _ -> search_premises budget program
  in
  let check = function
    | Base -> base ()
    | With_denial -> search_premises budget (require ~denied:true budget program 0 query)
    | With_query -> search_premises budget (require budget program 0 query)
  in
  Answer_policy.decide (fun side -> Ok (check side)) |> Result.get_ok
