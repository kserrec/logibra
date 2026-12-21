(* Proof obligations are signed unary formulas and fixed binary facts.
   Keep the original occurrence attached even to a generated assumption. *)
include Existence_syntax
open Answer_policy
open Ast

type origin = Vocabulary of Atomic.atom | Carrier | Required of int | Source of int
type line = { origin:origin; claim:G.claim }
type 'a branch = { lines:line list; evidence:'a }
type certificate = {
  argument:argument; atoms:Atomic.atom list;
  answer:(G.model branch,G.proof branch list) answer
}
type report = { certificate:certificate; work:int }

let line origin p = {origin;claim=G.classify p}
let dyad s subject t predicate = {subject=Infer.st s subject;predicate=Infer.st t predicate}
let conjunction a b = Compound [Infer.st Plus a; Infer.st Plus b]

let header a =
  (* A tautology mentions every symbol even when it occurs only in the
     question. None of these tautologies puts an outer owner into X. *)
  let anchor k = line (Vocabulary k) (dyad Minus (atom k) Plus (atom k)) in
  let anchors=List.map anchor (a.names @ a.classes) in
  match a.policy with
  | Language_adaptive -> Infer.engine_error "Explicit import currently supports direct evaluation only"
  | Free ->
      let x=atom existence in
      let top=Neg (conjunction x (Neg x)) in
      line Carrier (dyad Plus top Plus top) :: anchors
  | Model_adaptive _ ->
      List.map (fun r -> line (Required r.number) (dyad Plus r.term Plus r.term))
        a.restrictions @ anchors

let free_claim (p:prop) =
  let restrict s = {s with term=conjunction (atom existence) s.term} in
  match p.subject.sign,p.predicate.term with
  | Wild,Atom {singular=true;_} -> {p with predicate=restrict p.predicate}
  | Wild,_ -> p
  | (Plus|Minus),_ -> {p with subject=restrict p.subject}

let assumptions a side =
  let source s =
    let p=match a.policy with Free -> free_claim s.prop | Model_adaptive _ | Language_adaptive -> s.prop in
    line (Source s.id) p in
  let extra = match side with
    | Base -> []
    | With_query -> [source a.goal]
    | With_denial ->
        let q=source a.goal in
        [{q with claim=G.deny q.claim}] in
  header a @ List.map source a.premises @ extra

let problem b a lines =
  pay b (64 * List.length lines);
  G.compile ~declared:a.relations b (List.map (fun x -> x.claim) lines)

(* Convert row IDs only after Ground_terms has validated the model.
   Interpret the original statements a second time on those coordinates. *)
let satisfies b a atoms side (model:G.model) =
  let keys=Array.of_list atoms in
  let owners=ref [] and members=ref [] in
  List.iteri (fun i row ->
      pay b 8;
      List.iter (fun id ->
          let key=keys.(id-1) in
          pay b (32 + String.length (fst key));
          let acc=if snd key then owners else members in
          acc:=(key,i):: !acc) row) model.rows;
  let m=index b a {size=List.length model.rows;owners= !owners;
                   members= !members;tuples=model.tuples} in
  List.for_all (holds b a.policy m) a.premises &&
  match side with
  | Base -> true
  | With_query -> holds b a.policy m a.goal
  | With_denial -> not (holds b a.policy m a.goal)

let solve b a side =
  let lines=assumptions a side in
  match G.consistency b (problem b a lines) with
  | Model evidence -> Ok (Model {lines;evidence})
  | Closed evidence -> Ok (Closed [{lines;evidence}])

let atoms a = List.sort compare (a.names @ a.classes)

let replay b a c =
  let check side value =
    let lines=assumptions a side in
    let verify = G.verify_consistency b (problem b a lines) in
    match value with
    | Model w -> w.lines=lines && verify (Model w.evidence) &&
        satisfies b a c.atoms side w.evidence
    | Closed [p] -> p.lines=lines && verify (Closed p.evidence)
    | Closed _ -> false in
  a=c.argument && atoms a=c.atoms &&
  match c.answer with
  | Inconsistent p -> check Base (Closed p)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let ask ?max_work ~policy ~premises ~goal () =
  run ?max_work ~policy ~premises ~goal (fun b argument ->
      let answer=Result.get_ok (decide (solve b argument)) in
      let certificate={argument;atoms=atoms argument;answer} in
      if not (replay b argument certificate) then failwith "Existence evidence failed replay";
      {certificate;work=b.limit-b.remaining})

let verify ?max_work ~policy ~premises ~goal certificate =
  run ?max_work ~policy ~premises ~goal (fun b argument -> replay b argument certificate)
