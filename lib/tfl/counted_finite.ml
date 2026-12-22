open Counted
open Answer_policy
module F=Finite_structure
let ( let* )=Result.bind
let pay=Derive.consume_work
let profile="counted-universe-0.1"
type evaluation = {
  profile:string; structure:F.t; argument:argument;
  premises_hold:bool list; goal_holds:bool; work:int;
}
type report = {
  profile:string; size:int; argument:argument; count:int;
  answer:(Finite.witness,Finite.proof) Answer_policy.answer; work:int;
}

(* Scan points, never successful tuples. A point contributes at most
   once even if its inner block has several different witnesses. *)
let quantify b m member (slot,guard) body =
  let q=slot.quantity in
  let rec scan i tally =
    pay b 1;
    match q with
    | At_least n when tally>=n -> true
    | (Exactly n | All_but n) when tally>n -> false
    | _ when i=m.F.n ->
        (match q with At_least _->false | All_but _->true | Exactly n->tally=n)
    | _ ->
        let hit=member i guard && (match q with All_but _->not (body i) | _->body i) in
        scan (i+1) (if hit then tally+1 else tally) in
  scan 0 0

type tail = Unary of Binary_form.term
          | Block of Ground_terms.relation * (slot * Binary_form.term) list

let compile s =
  let slot s=s,Binary_form.compile_term s.restriction in
  let tail=match s.claim.predicate with
    | Class t -> Unary (Binary_form.compile_term t)
    | Relation (name,xs) -> Block ((name,1+List.length xs),List.map slot xs) in
  slot s.claim.subject,s.claim.positive,tail

let holds b m (first,positive,tail) =
  let _,member=F.interpretation b m in
  let count=quantify b m member in
  match tail with
  | Unary t -> count first (fun i -> member i t=positive)
  | Block ((name,arity as key),rest) ->
      pay b arity;
      let tuple=Array.make arity 0 in
      let rec objects = function
        | [] ->
            pay b (arity+String.length name);
            F.Tuples.mem (key,Array.to_list tuple) m.edges
        | ((s,_) as x)::xs ->
            count x (fun j -> tuple.(s.role-1)<-j;objects xs) in
      count first (fun i -> tuple.((fst first).role-1)<-i;objects rest=positive)

let run ~max_work ~size ~premises ~goal f =
  let* b=F.budget max_work size in
  let* a=Counted.prepare b ~premises ~goal in
  let ps=List.map compile a.premises and q=compile a.goal in
  let* names,classes,relations=F.collect_symbols b (fun visit add ->
      List.iter (fun ((_,t),_,tail) ->
          visit t;
          match tail with
          | Unary u -> visit u
          | Block (r,rest) -> add r; List.iter (fun (_,u)->visit u) rest) (q::ps)) in
  Finite.guard (fun () -> f b a ps q ~names ~classes ~relations)

let evaluate ?(max_work=Derive.default_max_work) ~structure ~premises ~goal () =
  run ~max_work ~size:structure.F.size ~premises ~goal
    (fun b argument ps q ~names ~classes ~relations ->
       let m=F.index_symbols b ~names ~classes ~relations structure in
       let premises_hold=List.map (holds b m) ps in
       let goal_holds=holds b m q in
       {profile="counted-structure-0.1";structure;argument;premises_hold;goal_holds;
        work=b.limit-b.remaining})

(* Only for structures constructed by Finite.unrank, including an
   exact rank match on replay. Supplied structures need full validation. *)
let generated b (s:F.t) =
  let owner=List.fold_left (fun seen ((name,_ as a),i) ->
      pay b (4+String.length name); Atomic.Atoms.add a i seen) Atomic.Atoms.empty s.owners in
  let unary=List.fold_left (fun seen (((name,_),_) as v) ->
      pay b (4+String.length name); F.Members.add v seen) F.Members.empty s.members in
  let edges=List.fold_left (fun seen (((name,n),_) as v) ->
      pay b (4+n+String.length name); F.Tuples.add v seen) F.Tuples.empty s.tuples in
  F.{n=s.size;owner;unary;edges}

let decide ~max_work ~size ~premises ~goal f =
  run ~max_work ~size ~premises ~goal (fun b a ps q ~names ~classes ~relations ->
      let space=Finite.space_for b size ~names ~classes ~relations in
      let accepts side structure =
        let m=generated b structure in
        List.for_all (holds b m) ps &&
        match side with
        | Base -> true | With_query -> holds b m q | With_denial -> not (holds b m q) in
      f b a space accepts)

let ask ?(max_work=Derive.default_max_work) ~size ~premises ~goal () =
  decide ~max_work ~size ~premises ~goal (fun b argument space accepts ->
      let answer=Answer_policy.decide (fun side ->
          Ok (Finite.search_with b space accepts side)) |> Result.get_ok in
      if not (Finite.valid_with b space accepts answer) then
        failwith "Counted universe failed replay";
      {profile;size;argument;count=space.count;answer;work=b.limit-b.remaining})

let verify ?(max_work=Derive.default_max_work) ~size ~premises ~goal report =
  decide ~max_work ~size ~premises ~goal (fun b argument space accepts ->
      report.profile=profile && report.size=size && report.count=space.count &&
      report.argument=argument && Finite.valid_with b space accepts report.answer)
