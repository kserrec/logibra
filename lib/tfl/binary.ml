(* An explicit, self-contained argument over the union vocabulary. *)
open Binary_form
open Answer_policy
module Tableau = Binary_tableau
type source = { text:string; span:Source.span; prop:Ast.prop; claim:claim }
type report = {
  profile:string; premises:source list; goal:source;
  answer:(model,Tableau.proof) answer;
}
let ( let* ) = Result.bind
let parse ~where text =
  let* {Source.value=prop;range} = Safe.parse_located ~where text in
  Safe.guard ~where (fun () ->
      {text;span=Source.span_of_range text range;prop;claim=compile prop})
  |> Result.map_error (Safe.locate text range)

let assertions claims q = function
  | Base -> claims | With_query -> q::claims | With_denial -> deny q::claims

let obligations b claims q =
  vocabulary b (q::claims),assertions claims q

let run ?(limit=Derive.default_max_work) ~premises ~goal f =
  let* ps,q = Statements.inputs parse premises goal in
  if limit<=0 then Error (Safe.resource_failure "No binary work available")
  else Safe.guard (fun () ->
      let b = Derive.create_work_budget ~limit:(min limit Derive.default_max_work) () in
      let claims=List.map (fun p -> p.claim) ps in
      let vocab,facts=obligations b claims q.claim in
      f b ps q vocab facts)

let replay_with verify b vocab facts answer =
  let check side = verify b vocab (facts side) in
  match answer with
  | Inconsistent proof -> check Base (Closed proof)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let replay = replay_with Tableau.verify

let checked_with solve verify b vocab facts =
  let answer = decide (fun side -> Ok (solve b vocab (facts side))) |> Result.get_ok in
  if not (replay_with verify b vocab facts answer) then failwith "Binary evidence failed replay";
  answer

let checked = checked_with Tableau.solve Tableau.verify

let ask ?limit ~premises ~goal () =
  run ?limit ~premises ~goal (fun b premises goal vocab facts ->
      {profile;premises;goal;answer=checked b vocab facts})

let verify ?limit ~premises ~goal report =
  run ?limit ~premises ~goal (fun b ps q vocab facts ->
      report.profile=profile && report.premises=ps && report.goal=q &&
      replay b vocab facts report.answer)

module Statements = struct
  module Table = Statements
  let profile = "binary-statements-0.1"
  let parse ~where s =
    Statement.parse_with ~where ~validate:(fun p -> ignore (compile p))
      ~read_claim:Notation.print_proposition s

  let branch b table mask =
    let claims = List.mapi (fun i -> function
        | Statement.Label _ -> None
        | Claim p ->
            Derive.consume_work b (1 + Infer.prop_nodes p);
            let c=compile p in
            Some (if Table.bit mask i then c else deny c))
        table.Table.alphabet |> List.filter_map Fun.id in
    vocabulary b claims,claims

  let solve b table mask =
    let vocab,claims=branch b table mask in Tableau.solve b vocab claims
  let check b table mask =
    let vocab,claims=branch b table mask in Tableau.verify b vocab claims
  let ask ?limit ~premises ~goal () =
    Table.with_table parse ?limit ~premises ~goal (Table.decide_with profile solve check)
  let verify ?limit ~premises ~goal report =
    Table.with_table parse ?limit ~premises ~goal (Table.verify_with profile check report)
end
