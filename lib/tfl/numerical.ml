(* Lines derived by the dictum de omni and the dictum de aliquo. The search
   keeps the strongest bound found for each intersection. It ends when
   no rule improves one, so finding nothing is a fact about the rules. *)
include Numerical_syntax

type rule =
  | Source of int
  | Identity
  | Simplify  (* an intersection has no members outside its parts *)
  | Universal of int * int
  | Particular of int * int
  | Remainder of int * int
type line = { number:int; claim:claim; rule:rule }

type outcome =
  | Derived of int list  (* one line for each claim of the question *)
  | Denied of int
  | Conflict of int * int
  | Not_derived
type certificate = { argument:argument; lines:line list; outcome:outcome }
type report = { certificate:certificate; work:int }

(* A line settles a claim about the same intersection when its bound is
   at least as strong. *)
let entails a c =
  a.side=c.side && a.left=c.left && a.right=c.right &&
  (match a.side with At_least -> a.value>=c.value | At_most -> a.value<=c.value)

(* A stated part must fit in the same intersection, or in the maximum
   membership of either class. *)
let conflicting a c =
  a.side=At_least && c.side=At_most && a.value>c.value &&
  (a.left=c.left && a.right=c.right ||
   c.left=c.right && (c.left=a.left || c.left=a.right))

(* Each rule is a sum of signed values. Return every reading of the two
   lines as premises, since either class can be the middle term. *)
let sides c = if c.left=c.right then [c.left,c.right] else [c.left,c.right;c.right,c.left]
let universal x y =
  if x.side<>At_most || y.side<>At_most || x.value+y.value>max_bound then []
  else List.concat_map (fun (m,p) ->
      List.filter_map (fun (s,n) ->
          if n=complement m then Some (claim At_most (x.value+y.value) s p) else None)
        (sides y)) (sides x)
let particular x y =
  if x.side<>At_most || y.side<>At_least || y.value<=x.value then []
  else List.concat_map (fun (m,p) ->
      List.filter_map (fun (s,n) ->
          if n=m then Some (claim At_least (y.value-x.value) s (complement p)) else None)
        (sides y)) (sides x)

(* What some of the class has, all but the rest of it has. The rest is
   known only from a maximum membership. *)
let remainder x y =
  if x.side<>At_most || x.left<>x.right || y.side<>At_least || y.value>x.value then []
  else List.filter_map (fun (m,p) ->
      if m=x.left then Some (claim At_most (x.value-y.value) m (complement p)) else None)
      (sides y)

module Partners = Map.Make(Int)
module Literals = Map.Make(struct type t=cls let compare=compare end)

(* Classes are numbered in order of appearance. A complement differs in
   the last bit, so the search never compares a spelling again. *)
let number b a =
  let rec add map l =
    pay b (32 + 8 * weight l);
    if Literals.mem l.cls map then map
    else
      let map=Literals.add l.cls (2 * Literals.cardinal map) map in
      match l.cls with Class _ -> map | Both parts -> List.fold_left add map parts in
  let map=List.fold_left add Literals.empty (mentioned a) in
  let names=Array.of_list (List.rev (Literals.fold (fun cls i xs -> (i,cls)::xs) map [])) in
  Array.sort compare names;
  let code l=pay b (8 * weight l); Literals.find l.cls map + if l.positive then 0 else 1 in
  let literal i={cls=snd names.(i/2);positive=i land 1=0} in
  2 * Array.length names,code,literal

type entry = { id:int; least:bool; amount:int; a:int; b:int; why:rule }

exception Closed of int * int

let search b argument =
  let size,code,literal=number b argument in
  let entries=ref [] and next=ref 1 and queue=Queue.create () in
  (* Both directions of a pair are indexed, and hold the same entry. *)
  let lower=Array.make (max 1 size) Partners.empty in
  let upper=Array.make (max 1 size) Partners.empty in
  let find table i j=Partners.find_opt j table.(i) in
  let add least amount i j why =
    pay b 24;
    if amount>max_bound then Safe.refuse_limit "A derived bound exceeds the exact range";
    let table=if least then lower else upper in
    let stronger=match find table i j with
      | None -> true
      | Some e -> if least then amount>e.amount else amount<e.amount in
    if stronger then (
      pay b 64;
      let e={id= !next;least;amount;a=min i j;b=max i j;why} in
      incr next; entries:=e:: !entries;
      table.(i) <- Partners.add j e table.(i);
      table.(j) <- Partners.add i e table.(j);
      Queue.add e queue;
      match find lower i j,find upper i j with
      | Some l,Some u when l.amount>u.amount -> raise (Closed (l.id,u.id))
      | _ -> ()) in
  let current e=
    match find (if e.least then lower else upper) e.a e.b with
    | Some e' -> e'.id=e.id | None -> false in
  let joins e i j =
    (* Read e as a statement about i whose other side is j. *)
    let rest i j maximum part =
      if part.amount>maximum.amount then raise (Closed (part.id,maximum.id))
      else add false (maximum.amount-part.amount) i (j lxor 1) (Remainder (maximum.id,part.id)) in
    if e.least then (
      Option.iter (fun u -> rest i j u e) (find upper i i);
      (* At least e.amount things are i and j. All but some of j are not k. *)
      Partners.iter (fun k u ->
          pay b 4;
          if e.amount>u.amount then
            add true (e.amount-u.amount) i (k lxor 1) (Particular (u.id,e.id))) upper.(j))
    else (
      if i=j then Partners.iter (fun k l -> pay b 4; rest i k e l) lower.(i);
      (* At most e.amount things are i outside m, where j is non-m. *)
      let m=j lxor 1 in
      Partners.iter (fun k u ->
          pay b 4;
          add false (e.amount+u.amount) i k (Universal (u.id,e.id))) upper.(m);
      (* And at least l.amount things are both k and j. *)
      Partners.iter (fun k l ->
          pay b 4;
          if l.amount>e.amount then
            add true (l.amount-e.amount) k (i lxor 1) (Particular (e.id,l.id))) lower.(j)) in
  let closed =
    try
      for i=0 to size/2-1 do add false 0 (2*i) (2*i+1) Identity done;
      for i=0 to size/2-1 do
        match (literal (2*i)).cls with
        | Class _ -> ()
        | Both parts -> List.iter (fun p -> add false 0 (2*i) (code p lxor 1) Simplify) parts
      done;
      List.iter (fun (s:source) ->
          List.iter (fun c ->
              add (c.side=At_least) c.value (code c.left) (code c.right) (Source s.id)) s.claims)
        argument.premises;
      while not (Queue.is_empty queue) do
        let e=Queue.pop queue in
        if current e then (joins e e.a e.b; if e.a<>e.b then joins e e.b e.a)
      done;
      None
    with Closed (l,u) -> Some (l,u) in
  let bound side c =
    find (if side=At_least then lower else upper) (code c.left) (code c.right) in
  let line e =
    {number=e.id;rule=e.why;
     claim=claim (if e.least then At_least else At_most) e.amount (literal e.a) (literal e.b)} in
  closed,bound,List.rev_map line !entries

let parents = function
  | Source _ | Identity | Simplify -> []
  | Universal (x,y) | Particular (x,y) | Remainder (x,y) -> [x;y]

(* Keep only the ancestors of the cited lines and number them again. *)
let trim b lines roots =
  let table=Array.of_list lines in
  let used=Array.make (Array.length table+1) false in
  List.iter (fun i -> used.(i) <- true) roots;
  for i=Array.length table downto 1 do
    pay b 1;
    if used.(i) then List.iter (fun j -> used.(j) <- true) (parents table.(i-1).rule)
  done;
  let rename=Array.make (Array.length table+1) 0 and next=ref 0 in
  let kept=List.filter_map (fun l ->
      if not used.(l.number) then None
      else (
        pay b 32;
        incr next; rename.(l.number) <- !next;
        let rule=match l.rule with
          | Universal (x,y) -> Universal (rename.(x),rename.(y))
          | Particular (x,y) -> Particular (rename.(x),rename.(y))
          | Remainder (x,y) -> Remainder (rename.(x),rename.(y))
          | (Source _ | Identity | Simplify) as r -> r in
        Some {l with number= !next;rule})) lines in
  kept,fun i -> rename.(i)

let decide b argument =
  let goals=argument.goal.claims in
  let closed,bound,lines=search b argument in
  let proof roots make =
    let lines,rename=trim b lines roots in
    {argument;lines;outcome=make (List.map rename roots)} in
  let establishes c=
    match bound c.side c with
    | Some e when (if e.least then e.amount>=c.value else e.amount<=c.value) -> Some e.id
    | _ -> None in
  match closed with
  | Some (l,u) -> proof [l;u] (function [l;u] -> Conflict (l,u) | _ -> assert false)
  | None ->
      let found=List.filter_map establishes goals in
      if List.compare_lengths found goals=0 then proof found (fun ids -> Derived ids)
      else match List.find_map (fun c -> establishes (deny c)) goals with
        | Some i -> proof [i] (function [i] -> Denied i | _ -> assert false)
        | None -> {argument;lines=[];outcome=Not_derived}

(* Check every line against its stated parents. The search is not used
   for a positive outcome. [Not_derived] is a claim about exhausting the
   rules, so it is accepted only after exhausting them again. *)
let replay b argument c =
  let known=Hashtbl.create 64 in
  let line l =
    pay b (64 + 8 * (weight l.claim.left + weight l.claim.right));
    let get=Hashtbl.find_opt known in
    let from f x y=match get x,get y with
      | Some x,Some y -> List.mem l.claim (f x y) | _ -> false in
    let valid=l.number=Hashtbl.length known+1 && (match l.rule with
        | Source i ->
            (match List.find_opt (fun (s:source) -> pay b 1; s.id=i) argument.premises with
             | Some s -> List.mem l.claim s.claims | None -> false)
        | Identity -> l.claim=claim At_most 0 l.claim.left (complement l.claim.left)
        | Simplify ->
            l.claim.side=At_most && l.claim.value=0 &&
            List.exists (fun (whole,outside) -> match whole with
                | {cls=Both parts;positive=true} -> List.mem (complement outside) parts
                | _ -> false) (sides l.claim)
        | Universal (x,y) -> from universal x y
        | Particular (x,y) -> from particular x y
        | Remainder (x,y) -> from remainder x y) in
    Hashtbl.add known l.number l.claim;
    valid in
  let settles i c=match Hashtbl.find_opt known i with Some x -> entails x c | None -> false in
  c.argument=argument && List.for_all line c.lines &&
  match c.outcome with
  | Derived ids ->
      List.compare_lengths ids argument.goal.claims=0 &&
      List.for_all2 settles ids argument.goal.claims
  | Denied i -> List.exists (fun c -> settles i (deny c)) argument.goal.claims
  | Conflict (l,u) ->
      (match Hashtbl.find_opt known l,Hashtbl.find_opt known u with
       | Some l,Some u -> conflicting l u | _ -> false)
  | Not_derived -> c.lines=[] && (decide b argument).outcome=Not_derived

let ask ?max_work ~premises ~goal () =
  run ?max_work ~premises ~goal (fun b argument ->
      let certificate=decide b argument in
      (match certificate.outcome with
       | Not_derived -> ()
       | _ -> if not (replay b argument certificate) then failwith "Numerical proof failed replay");
      {certificate;work=b.limit-b.remaining})

let verify ?max_work ~premises ~goal certificate =
  run ?max_work ~premises ~goal (fun b argument -> replay b argument certificate)
