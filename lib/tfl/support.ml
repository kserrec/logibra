(* Explicit, independent evidence for each sign. Never ask a classical
   solver to discharge a condition in this operation. *)
open Rule_syntax

type state = Supported_only | Opposed_only | Both | Neither
let state positive negative = match positive,negative with
  | true,false -> Supported_only | false,true -> Opposed_only
  | true,true -> Both | false,false -> Neither
let name = function
  | Supported_only -> "supported-only" | Opposed_only -> "opposed-only"
  | Both -> "both" | Neither -> "neither"
let profile = "named-support-0.1"
let opposite k = {k with positive=not k.positive}

type reason = Written of Runtime.occurrence
type step = { id:int; conclusion:key; reason:reason }
type evidence = {
  profile:string; inputs:Runtime.occurrence list; declarations:Declarations.declaration list;
  steps:step list
}
type answer = { question:key; support:int list; opposition:int list; state:state }
type report = { evidence:evidence; query:string; result:answer; work:int }
type index = {
  ctx:context; mutable by_key:int list Keys.t; mutable reversed:step list;
  mutable count:int
}

let literal (o:Runtime.occurrence) (p:Ast.prop) =
  let outside () = reject ~span:o.span (Printf.sprintf "line %d" o.span.start_pos.line)
      o.text "Support requires explicitly signed ground facts" in
  let left = match p.subject with
    | {sign=Wild;term=Atom {name;singular};_} -> name,singular
    | _ -> outside () in
  let positive = p.predicate.sign=Plus in
  match Ground_terms.classify p with
  | Tuple t ->
      let participants = List.sort (fun (a:Ground_terms.participant) b ->
          Int.compare a.role b.role) t.participants in
      {symbol=Edge (fst t.relation);positive;
       names=List.map (fun (a:Ground_terms.participant) -> a.key) participants}
  | Unary _ ->
      match p.predicate.term with
      | Atom {name;singular=false} when not (Infer.is_proterm_name name) ->
          {symbol=Class name;positive;names=[left]}
      | _ -> outside ()

let lookup budget db k =
  pay budget (weight k);
  match Keys.find_opt k db.by_key with Some ids -> ids | None -> []

let record budget db conclusion reason =
  let prior = lookup budget db conclusion in
  db.count <- db.count+1;
  let step = {id=db.count;conclusion;reason} in
  db.reversed <- step :: db.reversed;
  db.by_key <- Keys.add conclusion (step.id::prior) db.by_key

let index budget program =
  let ctx = context budget program in
  let db = {ctx;by_key=Keys.empty;reversed=[];count=0} in
  let declared = List.filter_map (fun (d:Declarations.declaration) -> d.statement_id)
      (Runtime.declarations program) in
  List.iter (fun ((o:Runtime.occurrence),p) ->
      if not (List.mem o.id declared) then record budget db (literal o p) (Written o))
    (Runtime.premises program);
  db

let evidence db = {
  profile;inputs=List.map fst (Runtime.premises db.ctx.program);
  declarations=Runtime.declarations db.ctx.program;steps=List.rev db.reversed
}

let inspect budget db question =
  let ids key =
    let ids = lookup budget db key in
    pay budget (32 * List.length ids);
    List.rev ids in
  let support = ids question and opposition = ids (opposite question) in
  {question;support;opposition;state=state (support<>[]) (opposition<>[])}

let ask ?max_work program text =
  run ?max_work (fun budget ->
      let db = index budget program in
      let p = parse budget db.ctx ~where:"query" text in
      if p.predicate=Identity then error p "Identity requires the identity operation";
      bind (ref []) ~introduce:false p;
      let result = inspect budget db (ground p []) in
      {evidence=evidence db;query=text;result;work=budget.limit-budget.remaining})

let verify ?max_work program text report =
  Result.map (fun checked -> checked=report) (ask ?max_work program text)
