(* A branch owns persistent facts, pending tests and universal obligations.
   A new point must meet every old universal, including inverse edges. *)
open Binary_form
open Answer_policy
type body = Predicate of term | Object of int * verb list
type binder = { guard:term; body:body; want:bool }
type task =
  | Bind of bool * binder
  | Demand of int * term * bool
  | Literal of fact * bool
  | Instance of binder * int
  | Matrix of int * int * verb list * bool
module Demands = Map.Make(struct type t=int * term let compare=compare end)
type state = {
  seen:bool Demands.t;
  n:int;
  owners:int Atomic.Atoms.t;
  unassigned:Atomic.atom list option;
  facts:bool Facts.t;
  all:binder list;
  todo:task list;
  witnesses:binder list;
}
type rule = Name of Atomic.atom | Witness | Universal of int | Complement of int
type conflict = Literal_clash of fact | Opposed of int * term
type proof = Clash of conflict | Split of rule * proof list
type step =
  | Fail of conflict | Done of model
  | Branch of rule * int * (int -> state)
let depth_limit = 2048

let body req j =
  match req.body with
  | Predicate t -> Demand (j,t,req.want)
  | Object (i,[v]) -> Literal (Edge (edge v i j),req.want)
  | Object (i,vs) -> Matrix (i,j,vs,req.want)

let add_binder s every req =
  match req.guard with
  | Member key when fixed key ->
      {s with todo=body req (Atomic.Atoms.find key s.owners)::s.todo}
  | _ when every=req.want ->
      {s with all=req::s.all;todo=List.init s.n (fun i -> Instance (req,i)) @ s.todo}
  | _ -> {s with witnesses=req::s.witnesses}

let start claims =
  (* Bind only after assigning names. A singleton picks one point for
     both quantities, with no branch over irrelevant individuals. *)
  let singleton c = match c.subject with Member a -> fixed a | _ -> false in
  let named,others=List.partition singleton claims in
  let todo=List.map (fun c ->
      Bind (c.every,{guard=c.subject;body=Predicate c.predicate;want=true})) (named@others) in
  {seen=Demands.empty;n=0;owners=Atomic.Atoms.empty;unassigned=None;
   facts=Facts.empty;all=[];todo;witnesses=[]}

let step_with ~oldest_first b vocab state =
  let pay = Derive.consume_work b in
  let rec next s =
    pay 16;
    let choose rule use =
      let count = if s.n<vocab.bound then s.n+1 else s.n in
      Branch (rule,count,fun i ->
          if i<s.n then use i s
          else (
            if i>=point_limit then
              Safe.refuse_limit (Printf.sprintf "Binary search would exceed %d points" point_limit);
            pay (8 * List.length s.all);
            use i {s with n=i+1;todo=List.map (fun r -> Instance (r,i)) s.all @ s.todo}))
    in
    (* Each branch shares the remaining suffix. Once assigned, no job
       needs to scan the vocabulary to rediscover that fact. *)
    match Option.value s.unassigned ~default:vocab.names with
    | key::rest -> choose (Name key) (fun i s ->
        {s with owners=Atomic.Atoms.add key i s.owners;unassigned=Some rest})
    | [] ->
        match s.todo,s.witnesses with
        | [],[] ->
            let facts = Facts.fold (fun f present acc -> if present then f::acc else acc)
                          s.facts [] in
            (* Both vocabulary and owner map use the structural atom order. *)
            Done {size=s.n;owners=Atomic.Atoms.bindings s.owners;facts}
        | [],req::rest ->
            (* A fresh witness can generate further existential jobs on
               its own. Serve older requests first when checking Moss
               clauses so that a pending contradiction gets its turn. *)
            let req,rest =
              if not oldest_first || rest=[] then req,rest
              else (
                pay (2 * List.length s.witnesses);
                match List.rev s.witnesses with
                | x::xs -> x,List.rev xs
                | [] -> assert false) in
            choose Witness (fun j s ->
                {s with witnesses=rest;todo=Demand (j,req.guard,true)::body req j::s.todo})
        | job::todo,_ ->
            let s={s with todo} in
            let expand s =
              let put x = {s with todo=x::todo} in
              match job with
              | Bind (every,req) -> pay s.n;next (add_binder s every req)
              | Instance (req,j) ->
                  (* Disjoint cases prevent a positive consequence from
                     generating witnesses outside its restriction. *)
                  Branch (Universal j,2,fun k ->
                      if k=0 then put (Demand (j,req.guard,false))
                      else {s with todo=Demand (j,req.guard,true)::body req j::todo})
              | Demand (i,Member a,want) when fixed a ->
                  if (Atomic.Atoms.find a s.owners=i)=want then next s else Fail (Literal_clash (Class (a,i)))
              | Demand (i,Member a,want) -> next (put (Literal (Class (a,i),want)))
              | Demand (i,Not t,want) -> next (put (Demand (i,t,not want)))
              | Demand (i,All ts,true) ->
                  pay (List.length ts);
                  next {s with todo=List.fold_left (fun xs t -> Demand (i,t,true)::xs) todo ts}
              | Demand (i,All ts,false) ->
                  let n=List.length ts in
                  Branch (Complement i,n,fun k ->
                      pay (k+1); put (Demand (i,List.nth ts k,false)))
              | Demand (i,Diagonal v,want) ->
                  next (put (Literal (Edge (v.base,i,i),want)))
              | Demand (i,Related (v,every,t),want) ->
                  pay s.n;
                  next (add_binder s every {guard=t;body=Object (i,v);want})
              | Matrix (i,j,vs,true) ->
                  pay (List.length vs);
                  next {s with todo=List.fold_left (fun rest v ->
                      Literal (Edge (edge v i j),true)::rest) todo vs}
              | Matrix (i,j,vs,false) ->
                  Branch (Complement i,List.length vs,fun k ->
                      pay (k+1); put (Literal (Edge (edge (List.nth vs k) i j),false)))
              | Literal (f,want) ->
                  match Facts.find_opt f s.facts with
                  | Some value -> if value=want then next s else Fail (Literal_clash f)
                  | None -> next {s with facts=Facts.add f want s.facts}
            in
            (* The denotation at a point is persistent. A registered
               universal is still applied to all later witnesses. *)
            match job with
            | Demand (i,((Related _ | All _) as t),want) ->
                pay 8;
                (match Demands.find_opt (i,t) s.seen with
                 | Some value -> if value=want then next s else Fail (Opposed (i,t))
                 | None -> expand {s with seen=Demands.add (i,t) want s.seen})
            | _ -> expand s
  in next state

let step = step_with ~oldest_first:false

let solve_with ~oldest_first b vocab claims =
  let rec search depth s =
    if depth>=depth_limit then
      Safe.refuse_limit (Printf.sprintf "Binary search reached branch depth %d" depth_limit);
    match step_with ~oldest_first b vocab s with
    | Fail f -> Closed (Clash f)
    | Done m -> Model m
    | Branch (rule,n,child) ->
        let rec cover i proofs =
          if i=n then Closed (Split (rule,List.rev proofs))
          else match search (depth+1) (child i) with
            | Model _ as hit -> hit
            | Closed p -> Derive.consume_work b 8;cover (i+1) (p::proofs)
        in cover 0 []
  in search 0 (start claims)

let solve = solve_with ~oldest_first:false

let verify_with ~oldest_first b vocab claims = function
  | Model m -> satisfies b vocab claims m
  | Closed proof ->
      let rec check depth s p =
        depth<depth_limit &&
        match step_with ~oldest_first b vocab s,p with
        | Fail f,Clash g -> f=g
        | Branch (rule,n,child),Split (given,proofs) ->
            let rec cover i = function
              | [] -> i=n
              | q::qs -> i<n && check (depth+1) (child i) q && cover (i+1) qs
            in rule=given && cover 0 proofs
        | _ -> false
      in check 0 (start claims) proof

let verify = verify_with ~oldest_first:false
