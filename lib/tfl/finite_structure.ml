(* Direct interpretation on a supplied carrier. All facts are positive
   coordinates of a total structure. Missing coordinates here are false. *)
open Ast
open Binary_form
module Keys = Ground_terms.Relations
module Tuples = Set.Make(struct type t=Ground_terms.relation * int list let compare=compare end)
module Members = Set.Make(struct type t=Atomic.atom * int let compare=compare end)
module Names = Map.Make(String)

type t = {
  size:int;
  owners:(Atomic.atom * int) list;
  members:(Atomic.atom * int) list;
  tuples:(Ground_terms.relation * int list) list;
}
type slot = { role:int; all:bool; test:Binary_form.term }
type formula = Dyad of claim | Block of Ground_terms.relation * bool * slot list
type source = { written:Scoped.t; spans:(string * Source.span) list; formula:formula }
type problem = {
  premises:source list;
  goal:source;
  names:Atomic.atom list;
  classes:Atomic.atom list;
  relations:Keys.t;
}
type evaluation = {
  profile:string; structure:t; argument:problem;
  premises_hold:bool list; goal_holds:bool;
}
let profile="finite-structure-0.1"
let ( let* )=Result.bind
let pay=Derive.consume_work
let budget limit size =
  if size<0 || size>point_limit then Error (Safe.resource_failure "Universe size must be 0 through 32")
  else if limit<=0 then Error (Safe.resource_failure "No finite evaluation work available")
  else Ok (Derive.create_work_budget ~limit:(min limit Derive.default_max_work) ())

let parse ~where written =
  let scoped () =
    let* s=Scoped.parse ~where written in
    Ok {written;spans=s.spans;formula=Dyad s.claim} in
  match written with
  | Scoped.Plain text ->
      let* {Source.value=p;range}=Safe.parse_located ~where text in
      (match p.predicate.term with
       | Rel {objects=_::_::_;_} ->
           Safe.guard ~where (fun () ->
               let t=Polyadic.analyze p in
               let slots=List.map (fun (s:Polyadic.slot) ->
                   let c=compile {subject=s.participant;predicate=Infer.st Plus s.participant.term} in
                   {role=s.role;all=c.every;test=c.subject}) t.slots in
               {written;spans=["body",Source.span_of_range text range];
                formula=Block (Polyadic.key t,t.quality=Plus,slots)})
           |> Result.map_error (Safe.locate text range)
       | _ -> scoped ())
  | _ -> scoped ()

let collect_symbols b each =
  Safe.guard (fun () ->
      let symbols=ref Names.empty and atoms=ref Atomic.Atoms.empty and count=ref 0 in
      let add (v,n) =
        pay b (String.length v + 16);
        (match Names.find_opt v !symbols with
         | Some k when k<>n -> Infer.engine_error "One relation base has two arities"
         | _ -> symbols:=Names.add v n !symbols) in
      let rec visit t =
        count_term b count;
        match t with
        | Member ((name,_) as a) ->
            pay b (String.length name);atoms:=Atomic.Atoms.add a () !atoms
        | Not t -> visit t
        | All ts -> List.iter visit ts
        | Diagonal v -> add (v.base,2)
        | Related (vs,_,t) -> List.iter (fun v -> add (v.base,2)) vs;visit t in
      each visit add;
      let names,classes=List.partition fixed (List.map fst (Atomic.Atoms.bindings !atoms)) in
      let relations=Keys.of_list (Names.bindings !symbols) in
      names,classes,relations)

let symbols b sources =
  collect_symbols b (fun visit add ->
      List.iter (fun s -> match s.formula with
          | Dyad c -> visit c.subject;visit c.predicate
          | Block (r,_,slots) -> add r;List.iter (fun s -> visit s.test) slots) sources)

let prepare b ~premises ~goal =
  let* ps,q=Scoped.inputs_with parse premises goal in
  let* names,classes,relations=symbols b (q::ps) in
  Ok {premises=ps;goal=q;names;classes;relations}

type index = {
  n:int;
  owner:int Atomic.Atoms.t;
  unary:Members.t;
  edges:Tuples.t;
}

(* Supplied keys can repeat the entire spelling at each coordinate.
   Pay for the key before the ordered lookup, even on a miss. *)
let index_symbols b ~names ~classes ~relations (m:t) =
  let bad ()=Infer.engine_error "Invalid or duplicate structure coordinate" in
  let inside i=0<=i && i<m.size in
  let keys xs=List.fold_left (fun map x -> Atomic.Atoms.add x () map) Atomic.Atoms.empty xs in
  let names=keys names and classes=keys classes in
  let owner=List.fold_left (fun map (a,i) ->
      pay b (16 + String.length (fst a));
      if not (inside i && Atomic.Atoms.mem a names) || Atomic.Atoms.mem a map then bad ();
      Atomic.Atoms.add a i map) Atomic.Atoms.empty m.owners in
  if Atomic.Atoms.cardinal owner<>Atomic.Atoms.cardinal names then
    Infer.engine_error "Every name needs an owner";
  let unary=List.fold_left (fun map ((a,i) as k) ->
      pay b (16 + String.length (fst a));
      if not (inside i && Atomic.Atoms.mem a classes) || Members.mem k map then bad ();
      Members.add k map) Members.empty m.members in
  let rec coordinates n = function
    | [] -> n=0
    | i::rest -> n>0 && inside i && coordinates (n-1) rest in
  let edges=List.fold_left (fun map (((name,arity) as r,coords) as k) ->
      pay b (32 + String.length name);
      if not (Keys.mem r relations && coordinates arity coords) || Tuples.mem k map
      then bad ();
      Tuples.add k map) Tuples.empty m.tuples in
  {n=m.size;owner;unary;edges}

let index b problem =
  index_symbols b ~names:problem.names ~classes:problem.classes ~relations:problem.relations

let interpretation b m =
  let quantify every guard body =
    let rec scan i =
      pay b 1;
      if i=m.n then every
      else if guard i && body i<>every then not every else scan (i+1)
    in scan 0 in
  let pair v x y =
    pay b (2 + String.length v.base);
    let args=if v.reverse then [y;x] else [x;y] in
    Tuples.mem ((v.base,2),args) m.edges in
  let rec member i t =
    pay b 1;
    match t with
    | Member a ->
        pay b (String.length (fst a));
        if fixed a then Atomic.Atoms.find a m.owner=i else Members.mem (a,i) m.unary
    | Not t -> not (member i t)
    | All ts -> List.for_all (member i) ts
    | Diagonal v -> pair v i i
    | Related (verbs,every,t) ->
        quantify every (fun j -> member j t) (fun j -> List.for_all (fun v -> pair v i j) verbs) in
  quantify,member

let holds b m formula =
  let quantify,member=interpretation b m in
  match formula with
  | Dyad c -> quantify c.every (fun i -> member i c.subject) (fun i -> member i c.predicate)
  | Block ((name,arity as r),positive,first::rest) ->
      let tuple=Array.make arity 0 in
      let rec objects = function
        | [] -> pay b (arity + String.length name);Tuples.mem (r,Array.to_list tuple) m.edges
        | s::ss -> quantify s.all (fun j -> member j s.test)
            (fun j -> tuple.(s.role-1)<-j;objects ss) in
      quantify first.all (fun i -> member i first.test)
        (fun i -> tuple.(first.role-1)<-i;objects rest=positive)
  | Block (_,_,[]) -> assert false

let evaluate ?(limit=Derive.default_max_work) ~structure ~premises ~goal () =
  let* b=budget limit structure.size in
  let* argument=prepare b ~premises ~goal in
  Safe.guard (fun () ->
      let m=index b argument structure in
      let truth s=holds b m s.formula in
      {profile;structure;argument;premises_hold=List.map truth argument.premises;
       goal_holds=truth argument.goal})
