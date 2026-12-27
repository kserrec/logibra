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

type application = {
  round:int; rule_id:int; assignment:int; binding:(string * Atomic.atom) list;
  parents:(key * int) list
}
type reason = Written of Runtime.occurrence | Reflexive of Atomic.atom | Applied of application
type step = { id:int; conclusion:key; reason:reason }
type evidence = {
  profile:string; inputs:Runtime.occurrence list; declarations:Declarations.declaration list;
  rules:source list; steps:step list; identities:(Atomic.atom * Support_identity.link) list
}
type answer = { question:key; support:int list; opposition:int list; state:state }
type report = { evidence:evidence; query:string; result:answer; work:int }
type index = {
  ctx:context; links:Support_identity.link Atomic.Atoms.t; mutable by_key:int list Keys.t; mutable reversed:step list;
  mutable count:int
}

let literal program (o:Runtime.occurrence) (p:Ast.prop) =
  let outside () =
    let s = List.nth (Runtime.statements program) (o.id-1) in
    raise (Reject {kind=Outside_fragment;where=Some (Printf.sprintf "line %d" s.line);
      message="Support requires explicitly signed ground facts";span=Some s.span;
      source_line=Some s.source_line;pos=None;end_pos=None}) in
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
      | Atom {name;singular} when singular || Infer.is_proterm_name name ->
          {symbol=Identity;positive;names=[left;name,singular]}
      | Atom {name;singular=false} ->
          {symbol=Class name;positive;names=[left]}
      | _ -> outside ()

let ids db canonical =
  match Keys.find_opt canonical db.by_key with Some ids -> ids | None -> []

let lookup budget db k =
  let canonical = Support_identity.canonical db.links k in
  pay budget (weight k + weight canonical);
  ids db canonical

let record budget db conclusion reason =
  let prior = lookup budget db conclusion in
  db.count <- db.count+1;
  let step = {id=db.count;conclusion;reason} in
  db.reversed <- step :: db.reversed;
  db.by_key <- Keys.add (Support_identity.canonical db.links conclusion) (step.id::prior) db.by_key

let index budget program =
  let ctx = context budget program in
  let declared = List.filter_map (fun (d:Declarations.declaration) -> d.statement_id)
      (Runtime.declarations program) in
  let facts = List.filter_map (fun ((o:Runtime.occurrence),p) ->
      if List.mem o.id declared then None else Some (o,literal program o p))
      (Runtime.premises program) in
  let links = Support_identity.forest budget ctx.catalog facts in
  let db = {ctx;links;by_key=Keys.empty;reversed=[];count=0} in
  List.iter (fun (o,key) -> record budget db key (Written o)) facts;
  Atomic.Atoms.iter (fun x (link:Support_identity.link) ->
      if link.via=None then
        record budget db {symbol=Identity;positive=true;names=[x;x]} (Reflexive x)) links;
  db

let instantiate budget p assignment =
  (* Rendering here only validates the source limit. For these shapes
     the names are copied verbatim and the 64 extra bytes in weight
     cover signs (7), parentheses (2), quotes (6) and stars (2).
     Preserve the original charge even when no string is allocated.
     Fall back for uncertain lengths, errors and their exact ordering. *)
  let check k a b c =
    let size = weight k in
    if size <= Safe.max_source_bytes && 4 * size <= budget.Derive.remaining
       && String.is_valid_utf_8 a && String.is_valid_utf_8 b && String.is_valid_utf_8 c
    then pay budget (4 * size)
    else ignore (render budget k)
  in
  within p (fun () ->
      let k = ground p assignment in
      (match k.symbol, k.names with
       | Class n, [(a,_)] -> check k a n ""
       | Identity, [(a,_); (b,_)] -> check k a b ""
       | Edge n, [(a,_); (b,_)] -> check k a n b
       | _ -> ignore (render budget k));
      k)

(* An instance reads only the newest parent for each signed key. Observe
   misses too, since adding the first parent can enable a dormant rule. *)
let fire budget db plan fired round rule observe =
  let batch = ref [] in
  let visit (rule:rule) assignment values =
    if not (Hashtbl.mem fired (rule.id,assignment)) then (
      let parents = List.map (fun p ->
          let key = instantiate budget p values in
          let parent = match lookup budget db key with [] -> None | id::_ -> Some id in
          observe key parent;
          Option.map (fun id -> key,id) parent) rule.conditions in
      let conclusion = instantiate budget rule.output values in
      if List.for_all Option.is_some parents then (
        let binding = binding budget values in
        let proof = {round;rule_id=rule.id;assignment;binding;
                     parents=List.map Option.get parents} in
        batch := (conclusion,proof) :: !batch))
  in
  Rule_engine.each budget plan [[rule]] (fun _ -> ()) visit;
  List.rev !batch

(* Read one snapshot for a whole round, then commit in rule and
   assignment order. Each instance occurs only once in that traversal. *)
let saturate budget db plan evaluate =
  let fired = Hashtbl.create 32 in
  let rec loop round =
    let batches = List.map (fun rule ->
        evaluate rule (fire budget db plan fired round rule)) plan.rules in
    let changed = ref false in
    List.iter (List.iter (fun (key,proof) ->
        Hashtbl.add fired (proof.rule_id,proof.assignment) ();
        if lookup budget db key=[] then changed := true;
        record budget db key (Applied proof))) batches;
    if !changed then loop (round+1)
  in
  loop 1

let close budget db rules =
  let plan = prepare budget db.ctx rules in
  saturate budget db plan (fun _ run -> run (fun _ _ -> ()))

let evidence db rules = {
  profile;rules;inputs=List.map fst (Runtime.premises db.ctx.program);
  declarations=Runtime.declarations db.ctx.program;steps=List.rev db.reversed;
  identities=Atomic.Atoms.bindings db.links
}

let inspect budget db question =
  let ids key =
    let ids = lookup budget db key in
    pay budget (32 * List.length ids);
    List.rev ids in
  let support = ids question and opposition = ids (opposite question) in
  {question;support;opposition;state=state (support<>[]) (opposition<>[])}

let ask ?max_work ?(rules=[]) program text =
  run ?max_work (fun budget ->
      let db = index budget program in
      let p = parse budget db.ctx ~where:"query" text in
      bind (ref []) ~introduce:false p;
      close budget db rules;
      let result = inspect budget db (ground p []) in
      {evidence=evidence db rules;query=text;result;work=budget.limit-budget.remaining})

let verify ?max_work ?rules program text report =
  Result.map (fun checked -> checked=report) (ask ?max_work ?rules program text)
