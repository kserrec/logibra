(* One line changes exactly one binder. Each earlier binder has to
   preserve implications between its two bodies. *)
open Counted
let profile="counted-rules-0.1"
type rule = Population of int | Transfer of int | Weaken
type step = { number:int; parent:int; role:int; rule:rule; conclusion:string }
type outcome = Derived of { first:int; steps:step list } | Not_derived
type certificate = { profile:string; argument:argument; outcome:outcome }
type report = { certificate:certificate; work:int }
let pay=Derive.consume_work
let ( let* )=Result.bind
let ( let+ )=Option.bind

let block c=match c.predicate with
  | Relation (base,objects) when c.positive -> Some (base,c.subject::objects)
  | _ -> None

(* Side premises give either a minimum population or an upper
   bound on the members of X outside Y. *)
let population x s=match s.claim.subject.quantity,s.claim.predicate with
  | (At_least n | Exactly n),Class y
    when s.claim.positive && x=s.claim.subject.restriction && y=x -> Some n
  | _ -> None

let exceptions x y s=match s.claim.subject.quantity,s.claim.predicate with
  | (All_but n | Exactly n),Class t
    when x=s.claim.subject.restriction && y=t ->
      (match s.claim.subject.quantity,s.claim.positive with
       | All_but _,true | Exactly _,false -> Some n
       | _ -> None)
  | _ -> None

let rewrite current target support rule =
  let x=current.restriction and y=target.restriction in
  let replace quantity=Some {current with restriction=y;quantity} in
  match rule,current.quantity with
  | Population id,All_but k ->
      let+ s=support id in
      let+ n=population x s in
      if n>k then Some {current with quantity=At_least (n-k)} else None
  | Transfer id,At_least n when x<>y ->
      let+ s=support id in
      let+ k=exceptions x y s in
      if n>k then replace (At_least (n-k)) else None
  | Transfer id,All_but n when x<>y ->
      let+ s=support id in
      let+ k=exceptions y x s in
      if n<=Numerical.max_value-k then replace (All_but (n+k)) else None
  | Weaken,Exactly n when n>0 -> Some {current with quantity=At_least n}
  | Weaken,At_least n when x=y ->
      (match target.quantity with At_least k when k<n -> Some target | _ -> None)
  | Weaken,All_but n when x=y ->
      (match target.quantity with All_but k when k>n -> Some target | _ -> None)
  | _ -> None

let update role change slots =
  let rec loop = function
    | [] -> None
    | s::ss when s.role=role ->
        let+ next=change s in Some (next::ss)
    | {quantity=Exactly _;_}::_ -> None
    | s::ss -> let+ rest=loop ss in Some (s::rest) in
  loop slots

(* Rebuild a conclusion from the current line, the original target
   and a cited premise. Never parse or operate on a supplied proof term. *)
let apply b sources goal current role rule =
  let+ base,slots=block current.claim in
  let+ _,targets=block goal.claim in
  let+ target=List.find_opt (fun (s:slot)->s.role=role) targets in
  let support id=
    if id<=0 || id>Array.length sources then None
    else let s=sources.(id-1) in pay b (String.length s.written);Some s in
  pay b (64+String.length current.written+String.length goal.written);
  let+ slots=update role (fun s->rewrite s target support rule) slots in
  let claim={subject=List.hd slots;positive=true;predicate=Relation (base,List.tl slots)} in
  let text=print claim in
  match prepare b ~premises:[] ~goal:text with
  | Ok a when a.goal.claim=claim -> Some a.goal
  | Error {kind=Resource_limit;message;_} -> Safe.refuse_limit ("Generated counted line: " ^ message)
  | _ -> failwith "Generated counted line failed round trip"

let aligned b first goal =
  pay b (32+String.length first.written+String.length goal.written);
  match block first.claim,block goal.claim with
  | Some (base,xs),Some (name,ys) ->
      let roles=List.map (fun (s:slot)->s.role) in
      name=base && roles xs=roles ys
  | _ -> false

(* For each goal role use the largest matching population, then the
   smallest loss, then relax to the requested bound. No saturation. *)
let search b a =
  let sources=Array.of_list a.premises in
  let best max_or_min s f =
    let pick selected p =
      pay b (32+String.length s.written+String.length p.written+String.length a.goal.written);
      match f p,selected with
      | None,_ -> selected
      | Some n,Some (m,_) when not (max_or_min n m) -> selected
      | Some n,_ -> Some (n,p.id) in
    Option.map snd (Array.fold_left pick None sources) in
  let attempt first =
    if not (aligned b first a.goal) then None else
    let+ _,targets=block a.goal.claim in
    let current=ref first and lines=ref [] and parent=ref first.id in
    let perform role rule=match apply b sources a.goal !current role rule with
      | None -> ()
      | Some next ->
          let number=Array.length sources+List.length !lines+1 in
          lines:={number;parent= !parent;role;rule;conclusion=next.written}:: !lines;
          parent:=number;current:=next in
    let visit f =
      List.iteri (fun i target ->
          let _,slots=Option.get (block !current.claim) in
          let x=List.nth slots i in
          pay b (32+String.length !current.written+String.length a.goal.written);
          f x target (perform x.role)) targets in
    visit (fun x target emit -> match x.quantity,target.quantity with
        | Exactly _,At_least _ -> emit Weaken
        | All_but _,At_least _ ->
            Option.iter (fun id->emit (Population id))
              (best (>) !current (population x.restriction))
        | _ -> ());
    visit (fun x target emit ->
        let t=x.restriction and u=target.restriction in
        if t<>u then
          let loss=match x.quantity with
            | At_least _ -> exceptions t u | All_but _ -> exceptions u t
            | Exactly _ -> fun _->None in
          Option.iter (fun id->emit (Transfer id)) (best (<) !current loss));
    visit (fun x target emit -> if x<>target then emit Weaken);
    if !current.claim=a.goal.claim then Some (Derived {first=first.id;steps=List.rev !lines})
    else None in
  Option.value ~default:Not_derived (List.find_map attempt a.premises)

let replay b a c =
  pay b (32+List.length a.premises);
  c.profile=profile && c.argument=a &&
  match c.outcome with
  | Not_derived -> search b a=Not_derived
  | Derived {first;steps} ->
      let sources=Array.of_list a.premises in
      let n=Array.length sources in
      let rec check number parent current = function
        | [] -> current.claim=a.goal.claim
        | line::rest ->
            number<=n+3*Polyadic.max_arity && line.number=number && line.parent=parent &&
            (match apply b sources a.goal current line.role line.rule with
             | Some next when next.written=line.conclusion -> check (number+1) number next rest
             | _ -> false) in
      first>0 && first<=n && aligned b sources.(first-1) a.goal &&
      check (n+1) first sources.(first-1) steps

let run max_work premises goal f =
  let* b=Finite_structure.budget max_work 0 in
  let* a=prepare b ~premises ~goal in
  Safe.guard (fun () -> f b a)

let derive ?(max_work=Derive.default_max_work) ~premises ~goal () =
  run max_work premises goal (fun b argument ->
      let certificate={profile;argument;outcome=search b argument} in
      (match certificate.outcome with
       | Not_derived -> ()
       | Derived _ -> if not (replay b argument certificate) then failwith "Counted proof failed replay");
      {certificate;work=b.limit-b.remaining})

let verify ?(max_work=Derive.default_max_work) ~premises ~goal c =
  run max_work premises goal (fun b a -> replay b a c)
