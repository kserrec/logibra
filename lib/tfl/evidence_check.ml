(* Dispatch only on the caller's explicit operation. Prefer native
   certificate replay. Where an operation produces an enumeration, a
   supplied-model evaluation or a legacy trace, check its entire result
   by repeating that deterministic operation. *)
open Evidence_data
module R = Runtime
module S = R.Signed
module G = R.Ground

let same proposed = Result.map ((=) proposed)
let program source f =
  match R.compile source with
  | Ok p -> f p
  | Error (failure::_) -> Error failure
  | Error [] -> failwith "No compiler diagnostic"

let check ~max_work request proof =
  let limit = max_work in
  let capped n f =
    if n > max_work then Error (Safe.resource_failure "Insufficient work for saved request")
    else if n < 1 then Ok false else f () in
  let scan {source;query;limit} f =
    capped limit (fun () -> program source (fun p -> f limit p query)) in
  let legacy f = capped Derive.default_max_work f in
  match request,proof with
  | Ask {source;query},Atomic_answer r ->
      program source (fun p -> R.verify_answer ~max_work p query r)
  | Signed_ask {source;query},Signed_answer r ->
      program source (fun p -> S.verify_answer ~max_work p query r)
  | Signed_derivation {source;query},Derivation (r,lines) ->
      program source (fun p -> S.verify_derivation ~max_work p query r lines)
  | Signed_consistency source,Signed_check r ->
      program source (fun p -> S.verify_consistency ~max_work p r)
  | Signed_equivalence (left,right),Comparison r ->
      S.verify_equivalence ~max_work ~left ~right r
  | Signed_find q,Signed_rows r ->
      scan q (fun max_work p text -> same r (S.find ~max_work p text))
  | Ground_ask {source;query},Ground_answer r ->
      program source (fun p -> G.verify_answer ~max_work p query r)
  | Ground_consistency source,Ground_check r ->
      program source (fun p -> G.verify_consistency ~max_work p r)
  | Ground_find q,Ground_rows r ->
      scan q (fun max_work p text -> same r (G.find ~max_work p text))
  | Ground_join q,Join r ->
      scan q (fun max_work p conditions -> same r (G.join ~max_work p conditions))
  | Ground_select (q,columns),Projection r ->
      scan q (fun max_work p conditions -> same r (G.select ~max_work p conditions ~columns))
  | Statements {premises;goal},Statement_table r -> Statements.verify ~limit ~premises ~goal r
  | Binary {premises;goal},Binary_answer r -> Binary.verify ~limit ~premises ~goal r
  | Binary_statements {premises;goal},Binary_table r ->
      Binary.Statements.verify ~limit ~premises ~goal r
  | Binary_find (premises,query),Binary_rows r ->
      same r (Binary_query.find ~limit ~premises ~query ())
  | Scoped {premises;goal},Scoped_answer r -> Scoped.verify ~limit ~premises ~goal r
  | Scoped_projection (premises,pattern),Scoped_rows r ->
      same r (Scoped.project ~limit ~premises ~pattern ())
  | Polyadic {premises;goal},Tuple_answer r -> Poly_ground.verify ~limit ~premises ~goal r
  | Polyadic_find (premises,query),Tuple_rows r ->
      same r (Poly_ground.find ~limit ~premises ~query ())
  | Finite (size,{premises;goal}),Finite_answer r ->
      Finite.verify ~limit ~size ~premises ~goal r
  | Finite_find (size,premises,query,select),Finite_rows r ->
      same r (Finite.find ~limit ~size ~premises ~query ~select ())
  | Finite_evaluate (structure,{premises;goal}),Finite_values r ->
      same r (Finite_structure.evaluate ~limit ~structure ~premises ~goal ())
  | Existence (policy,{premises;goal}),Existence_answer r ->
      Existence.verify ~max_work ~policy ~premises ~goal r
  | Existence_evaluate (policy,structure,{premises;goal}),Existence_values r ->
      Existence.evaluate ~max_work ~policy ~structure ~premises ~goal ()
      |> Result.map (fun (v:Existence.evaluation) ->
          Existence.same_argument r.argument v.argument && r={v with argument=r.argument})
  | Numerical {premises;goal},Numerical_lines r ->
      Numerical.verify ~max_work ~premises ~goal r
  | Numerical_exact {premises;goal},Numerical_decision r ->
      Numerical.Exact.verify ~max_work ~premises ~goal r
  | Numerical_evaluate (model,{premises;goal}),Numerical_values r ->
      same r (Numerical.evaluate ~max_work ~model ~premises ~goal ())
  | Szabolcsi {premises;goal},Szabolcsi_lines r ->
      Szabolcsi.verify ~max_work ~premises ~goal r
  | Szabolcsi_exact (domain,{premises;goal}),Szabolcsi_decision r ->
      Szabolcsi.Exact.verify ~max_work ~domain ~premises ~goal r
  | Szabolcsi_evaluate (model,{premises;goal}),Szabolcsi_values r ->
      same r (Szabolcsi.evaluate ~max_work ~model ~premises ~goal ())
  | Proportions (system,{premises;goal}),Proportion_lines r ->
      Proportions.verify ~max_work ~system ~premises ~goal r
  | Proportions_exact (system,domain,{premises;goal}),Proportion_decision r ->
      Proportions.Exact.verify ~max_work ~system ~domain ~premises ~goal r
  | Proportions_evaluate (system,model,{premises;goal}),Proportion_values r ->
      same r (Proportions.evaluate ~max_work ~system ~model ~premises ~goal ())
  | Counted_rules {premises;goal},Counted_lines r ->
      Counted_rules.verify ~max_work ~premises ~goal r
  | Counted_general {premises;goal},Counted_decision r ->
      Counted_general.verify ~max_work ~premises ~goal r
  | Counted_finite (size,{premises;goal}),Counted_carrier r ->
      if r.work < 1 || r.work > Derive.default_max_work then Ok false
      else Counted_finite.verify ~max_work ~size ~premises ~goal r
  | Counted_evaluate (structure,{premises;goal}),Counted_values r ->
      same r (Counted_finite.evaluate ~max_work ~structure ~premises ~goal ())
  | Modal {premises;goal},Modal_tableau r ->
      Modal_tableau.verify ~max_work ~premises ~goal r
  | Modal_evaluate (model,{premises;goal}),Modal_values r ->
      same r (Modal_model.evaluate ~max_work ~model ~premises ~goal ())
  | Relevance (max_proofs,{premises;goal}),Relevance_report r ->
      if max_proofs <> r.max_proofs then Ok false else Relevance.verify ~max_work ~premises ~goal r
  | Synthetic (profile,{premises;goal}),Synthetic_report r ->
      Synthetic.verify ~max_work ~profile ~premises ~goal r
  | Moss (fragment,domain,transitive,{premises;goal}),Translation r ->
      Moss.verify ~max_work ~fragment ~domain ~transitive ~premises ~goal r
  | Rules (mode,{source;rules;goal}),Rule_rounds r ->
      Rule_engine.verify ~max_work ~mode ~source ~rules ~goal r
  | Modules {entry;files;goal},Linked_rounds r ->
      (match Modules.verify_sources ~max_work ~entry ~files goal r with
       | Ok x -> Ok x
       | Error {kind=Resource_limit;message;_} -> Error (Safe.resource_failure message)
       | Error {kind=Internal;message;_} -> Error {(Safe.resource_failure message) with kind=Internal}
       | Error _ -> Ok false)
  | Support {source;rules;goal},Support_report r ->
      program source (fun p -> Support.verify ~max_work ~rules p goal r)
  | Selection (source,rules,conditions,columns),Groups r ->
      program source (fun p -> Support_query.verify ~max_work ~rules p conditions ~columns r)
  | Integrity (rules,q),Violations r ->
      scan q (fun max_work p constraints -> Integrity.verify ~max_work ~rules p constraints r)
  | Legacy_argument {premises;goal},Argument_result r ->
      legacy (fun () -> same r (Safe.check ~premises ~conclusion:goal))
  | Legacy_query {source;query},Query_result r ->
      legacy (fun () -> program source (fun p -> same r (R.query p query)))
  | Legacy_describe {source;query},Description r ->
      legacy (fun () -> program source (fun p -> same r (R.describe p query)))
  | Legacy_consistency source,Consistency r ->
      legacy (fun () -> program source (fun p -> same r (R.check_consistency p)))
  | Legacy_equivalence (left,right),Equivalence r ->
      legacy (fun () -> same r (R.equivalent ~left ~right))
  | _ -> Ok false
