(* Bounds on the number of things two classes share, and on the difference
   between two such numbers. The published systems supply the reading of
   a written statement. The lines and rules below are common to them. *)
include Class_terms

(* A proof can use a line any number of times, so the number of premises
   does not bound a sum. The sum of two values up to this one still fits
   in 63 bits. *)
let max_bound = 1_000_000_000_000_000_000

type side = At_least | At_most | Above of literal * literal

(* Conversion and obversion leave an intersection unchanged, so each pair
   is stored in sorted order. [Above (l,r)] with value n says that left
   and right share at least n more things than l and r share. *)
type claim = { side:side; value:int; left:literal; right:literal }
type 'w source = { id:int; written:'w; span:Source.span; claims:claim list }
type 'w argument = { profile:string; premises:'w source list; goal:'w source }
type 'w evaluation = { argument:'w argument; premises_hold:bool list; goal_holds:bool }

let pair a b = if compare a b<=0 then a,b else b,a
let claim side value a b = let left,right=pair a b in {side;value;left;right}
let above value (a,b) (c,d) =
  let c,d=pair c d in claim (Above (c,d)) value a b

(* Differences are only denied at zero or one, which exchange the pairs. *)
let deny c = match c.side with
  | At_most -> {c with side=At_least;value=c.value+1}
  | At_least -> {c with side=At_most;value=c.value-1}
  | Above (l,r) -> above (1-c.value) (l,r) (c.left,c.right)

let check_value value =
  if value<0 then Infer.engine_error "A count cannot be negative";
  if value>max_value then
    Safe.refuse_limit (Printf.sprintf "A count cannot exceed %d" max_value)

(* Parse one dyad of a statement. [interpret] receives its two classes with
   the sign of the predicate already applied. *)
let parse_dyad b ~where s interpret =
  let* {Source.value=(p:Ast.prop);range}=Safe.parse_located ~where s in
  Safe.guard ~where (fun () ->
      pay b (128 + 4 * String.length s);
      Infer.validate_prop p;
      if p.subject.level<>0 || p.predicate.level<>0 then
        Infer.engine_error "A quantity level is not a count";
      let s'=literal b p.subject.term and t=literal b p.predicate.term in
      let t=if p.predicate.sign=Plus then t else complement t in
      if p.subject.sign=Wild then Infer.engine_error "A counted subject needs + or −";
      interpret p.subject.sign s' t,Source.span_of_range s range)
  |> Result.map_error (Safe.locate s range)

let run ?(max_work=Derive.default_max_work) ~profile ~bytes ~parse ~premises ~goal f =
  if max_work<=0 then Error (Safe.resource_failure "No numerical work available")
  else Safe.guard ~where:"numerical" (fun () ->
      let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
      let read ~where written =
        let* claims,span=parse b ~where written in Ok (written,span,claims) in
      let* ps,q=Statements.read_inputs ~bytes
          ~overflow:"Numerical argument exceeds one MiB" read read premises goal in
      let source id (written,span,claims)={id;written;span;claims} in
      Ok (f b {profile;premises=List.mapi (fun i p -> source (i+1) p) ps;goal=source 0 q}))
    |> Result.join

let mentioned a =
  List.concat_map (fun s ->
      List.concat_map (fun c -> c.left :: c.right ::
          (match c.side with Above (l,r) -> [l;r] | At_least | At_most -> [])) s.claims)
    (a.premises @ [a.goal])

(* Count the supplied regions. No rule of the proof system is used. *)
let evaluate b argument model =
  let regions=index b (mentioned argument) model in
  let holds s=List.for_all (fun c ->
      let total=count_regions b regions [c.left;c.right] in
      match c.side with
      | At_least -> total>=c.value
      | At_most -> total<=c.value
      | Above (l,r) -> total-count_regions b regions [l;r]>=c.value) s.claims in
  {argument;premises_hold=List.map holds argument.premises;goal_holds=holds argument.goal}

type rule =
  | Source of int
  | Identity
  | Simplify
  | Universal of int * int
  | Particular of int * int
  | Remainder of int * int
  | Members of int
  | Within of int
  | Include of int option * int option
  | Raise of int * int option
  | Lower of int * int
  | Compose of int * int
  | Separate of int option * int
type line = { number:int; claim:claim; rule:rule }
type outcome =
  | Derived of int list
  | Denied of int
  | Conflict of int * int
  | Not_derived
type 'w certificate = { argument:'w argument; lines:line list; outcome:outcome }
type 'w report = { certificate:'w certificate; work:int }

(* The pairs of classes whose counts a statement compares. Inclusions are
   admitted between these only. Without that condition a proof could pass
   through any other pair, and finishing the search would mean trying
   them all. *)
let compared_pairs a =
  List.concat_map (fun (s:_ source) ->
      List.concat_map (fun c -> match c.side with
          | Above (l,r) -> [c.left,c.right;l,r] | At_least | At_most -> []) s.claims)
    (a.goal :: a.premises)

let same_pair a c = a.left=c.left && a.right=c.right

(* A line settles a claim about the same intersections when its bound is
   at least as strong. *)
let entails a c =
  a.side=c.side && same_pair a c &&
  (match a.side with At_most -> a.value<=c.value | At_least | Above _ -> a.value>=c.value)

(* A part must fit in the same intersection, or in the maximum membership
   of either class. Nothing outnumbers itself. *)
let conflicting a c = match a.side,c.side with
  | At_least,At_most ->
      a.value>c.value &&
      (same_pair a c || c.left=c.right && (c.left=a.left || c.left=a.right))
  | Above (l,r),_ -> a=c && a.value>0 && (l,r)=(a.left,a.right)
  | _ -> false

(* Each rule adds signed values. Return every reading of the two lines as
   premises, since either class can be the middle term. *)
let sides c = if c.left=c.right then [c.left,c.right] else [c.left,c.right;c.right,c.left]
let bounded value make = if abs value>max_bound then [] else [make value]

let universal x y =
  if x.side<>At_most || y.side<>At_most then []
  else List.concat_map (fun (m,p) ->
      List.concat_map (fun (s,n) ->
          if n=complement m then bounded (x.value+y.value) (fun v -> claim At_most v s p) else [])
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

(* Things in both classes are members of either. *)
let members c x =
  x.side=At_least && c.side=At_least && c.value=x.value && c.left=c.right &&
  (c.left=x.left || c.left=x.right)

(* At most as many of the class are in any other class. This is the
   case of the last rule in which no part is known. *)
let within c x =
  x.side=At_most && x.left=x.right && c.side=At_most && c.value=x.value &&
  (c.left=x.left || c.right=x.left)

(* What a and b share is in c and d, apart from the members of a or b
   that a line leaves outside c, and those left outside d. A class
   needs no line when it is a or b itself, and c = d is one class. *)
let included c first second =
  match c.side with
  | At_least | At_most -> false
  | Above (a,b) ->
      let loss target = function
        | None -> if target=a || target=b then Some 0 else None
        | Some u ->
            let outside s=same_pair u (claim At_most 0 s (complement target)) in
            if u.side=At_most && (outside a || outside b) then Some u.value else None in
      let total x y = match x,y with
        | Some x,Some y -> x+y<=max_bound && c.value= -(x+y) | _ -> false in
      if c.left=c.right then second=None && total (loss c.left first) (Some 0)
      else total (loss c.left first) (loss c.right second) ||
           total (loss c.left second) (loss c.right first)

(* The larger count is at least the difference above any minimum of the
   smaller, and the smaller at most the difference below any maximum. *)
let raised gap low = match gap.side,low with
  | Above (l,r),Some c when c.side=At_least && c.left=l && c.right=r ->
      if gap.value+c.value<=0 then []
      else bounded (gap.value+c.value) (fun v -> {c with value=v;left=gap.left;right=gap.right})
  | Above _,None when gap.value>0 -> [{gap with side=At_least}]
  | _ -> []
let lowered gap high = match gap.side with
  | Above (l,r) when high.side=At_most && same_pair high gap && high.value>=gap.value ->
      bounded (high.value-gap.value) (fun v -> {high with value=v;left=l;right=r})
  | _ -> []
let composed x y = match x.side,y.side with
  | Above (l,r),Above _ when (l,r)=(y.left,y.right) ->
      bounded (x.value+y.value) (fun v -> {x with side=y.side;value=v})
  | _ -> []
(* Without a minimum the first count can be anything from zero. *)
let separated c low high =
  high.side=At_most &&
  (match low with
   | Some low -> low.side=At_least && low.value>=high.value &&
                 c={low with side=Above (high.left,high.right);value=low.value-high.value}
   | None -> high.value=0 && c.value=0 && c.side=Above (high.left,high.right))

module Partners = Map.Make(Int)
module Gaps = Map.Make(struct type t=(int * int) * (int * int) let compare=compare end)

type kind = Low | High | Gap of (int * int)
type entry = { id:int; kind:kind; amount:int; a:int; b:int; why:rule }

exception Closed of int * int

let search b argument =
  let size,code,literal=number b (mentioned argument) in
  let entries=ref [] and next=ref 1 and queue=Queue.create () in
  (* Both directions of a pair are indexed, and hold the same entry. *)
  let lower=Array.make (max 1 size) Partners.empty in
  let upper=Array.make (max 1 size) Partners.empty in
  let gaps=ref Gaps.empty in
  let find table (i,j)=Partners.find_opt j table.(i) in
  let ordered i j=min i j,max i j in
  let holder kind pair=match kind with
    | Low -> find lower pair | High -> find upper pair
    | Gap other -> Gaps.find_opt (pair,other) !gaps in
  let enter kind amount (a,b') why =
    pay b 64;
    if abs amount>max_bound then Safe.refuse_limit "A derived bound exceeds the exact range";
    let e={id= !next;kind;amount;a;b=b';why} in
    incr next; entries:=e:: !entries; e in
  let add kind amount i j why =
    pay b 24;
    let pair=ordered i j in
    let stronger=(match kind with Gap other -> pair<>other || amount>0 | Low | High -> true) &&
      match holder kind pair with
      | None -> true
      | Some e -> if kind=High then amount<e.amount else amount>e.amount in
    if stronger then (
      let e=enter kind amount pair why in
      Queue.add e queue;
      match kind with
      | Gap other ->
          pay b (8 * Gaps.cardinal !gaps);
          gaps:=Gaps.add (pair,other) e !gaps;
          if pair=other && amount>0 then raise (Closed (e.id,e.id))
      | Low | High ->
          let table=if kind=Low then lower else upper in
          let i,j=pair in
          table.(i) <- Partners.add j e table.(i);
          table.(j) <- Partners.add i e table.(j);
          match find lower pair,find upper pair with
          | Some l,Some u when l.amount>u.amount -> raise (Closed (l.id,u.id))
          | _ -> ()) in
  let current e=match holder e.kind (e.a,e.b) with Some e' -> e'.id=e.id | None -> false in
  let rest i j maximum part =
    if part.amount>maximum.amount then raise (Closed (part.id,maximum.id))
    else add High (maximum.amount-part.amount) i (j lxor 1) (Remainder (maximum.id,part.id)) in
  let compared=List.map (fun (l,r) -> ordered (code l) (code r)) (compared_pairs argument) in
  let compared=List.sort_uniq Stdlib.compare compared in
  let compared_classes=List.sort_uniq Int.compare
      (List.concat_map (fun (x,y) -> [x;x lxor 1;y;y lxor 1]) compared) in
  let holding i=List.filter_map (fun (x,y) ->
      pay b 2; if x=i then Some y else if y=i then Some x else None) compared in
  let include_pairs e i j =
    let m=j lxor 1 in
    if compared<>[] then
      let tops=holding m in
      List.iter (fun k ->
          (* The compared pair is i and k. All but some i are m. *)
          List.iter (fun l ->
              pay b 4;
              let add loss second =
                if ordered i k<>ordered m l then
                  add (Gap (ordered i k)) (-(e.amount+loss)) m l (Include (Some e.id,second)) in
              if l=m then add 0 None
              else List.iter (fun s ->
                  Option.iter (fun u -> add u.amount (Some u.id)) (find upper (s,l lxor 1))) [i;k])
            tops) (holding i) in
  (* A maximum for k bounds k inside every other class. Writing all
     those lines would be quadratic, and most add nothing: a step from
     k to another class only weakens the maximum of k. These are the
     steps that can still improve a bound. *)
  let maxima=ref Partners.empty in
  let within k j z=(enter High z.amount (ordered k j) (Within z.id)).id in
  let least_maximum i j=match find upper (i,i),find upper (j,j) with
    | Some x,Some y -> if x.amount<=y.amount then Some (i,x) else Some (j,y)
    | Some x,None -> Some (i,x)
    | None,Some y -> Some (j,y)
    | None,None -> None in
  let beats kind amount pair=match holder kind pair with
    | None -> true | Some e -> if kind=High then amount<e.amount else amount>e.amount in
  (* At most z things are k and at most u things outside k are l. *)
  let total k z l (u:entry) =
    pay b 4;
    let amount=z.amount+u.amount in
    if beats High amount (l,l) then add High amount l l (Universal (u.id,within k l z)) in
  (* At least l things are both s and j. All but z of them are not k. *)
  let without k z s j (l:entry) =
    pay b 4;
    let amount=l.amount-z.amount in
    if amount>0 && s<>k && j<>k && beats Low amount (ordered s (k lxor 1)) then
      add Low amount s (k lxor 1) (Particular (within k j z,l.id)) in
  let apply_maximum z k =
    maxima:=Partners.add k z !maxima;
    Partners.iter (fun l u -> total k z l u) upper.(k lxor 1);
    (* Maxima for a class and its complement bound everything. *)
    Option.iter (fun z' ->
        for l=0 to size-1 do
          pay b 4;
          if l lxor k>1 && beats High (z.amount+z'.amount) (l,l) then
            let id=within (k lxor 1) l z' in
            add High (z.amount+z'.amount) l l (Universal (id,within k l z))
        done) (Partners.find_opt (k lxor 1) !maxima);
    Array.iteri (fun s row -> Partners.iter (fun j l -> without k z s j l) row) lower;
    List.iter (fun j ->
        if j<>k && beats High z.amount (ordered k j) then add High z.amount k j (Within z.id))
      compared_classes in
  let from_low e i j =
    if i<>j then add Low e.amount i i (Members e.id);
    Option.iter (fun u -> rest i j u e) (find upper (i,i));
    (* At least e.amount things are i and j. All but some of j are not k. *)
    Partners.iter (fun k u ->
        pay b 4;
        if e.amount>u.amount then
          add Low (e.amount-u.amount) i (k lxor 1) (Particular (u.id,e.id))) upper.(j) in
  let from_high e i j =
    if i=j then (
      apply_maximum e i;
      Partners.iter (fun k l -> pay b 4; rest i k e l) lower.(i))
    else Option.iter (fun z -> total (i lxor 1) z j e) (Partners.find_opt (i lxor 1) !maxima);
    include_pairs e i j;
    (* At most e.amount things are i outside m, where j is non-m. *)
    Partners.iter (fun k u ->
        pay b 4;
        add High (e.amount+u.amount) i k (Universal (u.id,e.id))) upper.(j lxor 1);
    (* And at least l.amount things are both k and j. *)
    Partners.iter (fun k l ->
        pay b 4;
        if l.amount>e.amount then
          add Low (l.amount-e.amount) k (i lxor 1) (Particular (e.id,l.id))) lower.(j) in
  let raise_gap g (l:entry option) =
    let amount=g.amount+(match l with Some l -> l.amount | None -> 0) in
    if amount>0 && (l<>None || g.amount>0) then add Low amount g.a g.b (Raise (g.id,Option.map (fun (l:entry) -> l.id) l)) in
  let lower_gap g (c,d) u =
    if u.amount>=g.amount then add High (u.amount-g.amount) c d (Lower (g.id,u.id)) in
  let compose x (y:entry) = match y.kind with
    | Gap other -> add (Gap other) (x.amount+y.amount) x.a x.b (Compose (x.id,y.id))
    | Low | High -> () in
  let joins e =
    let here=(e.a,e.b) in
    let on_gaps f=if not (Gaps.is_empty !gaps) then
        Gaps.iter (fun (top,bottom) g -> pay b 4; f top bottom g) !gaps in
    match e.kind with
    | Low ->
        from_low e e.a e.b; if e.a<>e.b then from_low e e.b e.a;
        on_gaps (fun _ bottom g -> if bottom=here then raise_gap g (Some e))
    | High ->
        from_high e e.a e.b; if e.a<>e.b then from_high e e.b e.a;
        on_gaps (fun top bottom g -> if top=here then lower_gap g bottom e)
    | Gap other ->
        raise_gap e (find lower other);
        Option.iter (lower_gap e other) (find upper here);
        on_gaps (fun top bottom g ->
            if top=other then compose e g;
            if bottom=here then compose g e) in
  let kind c=match c.side with
    | At_least -> Low | At_most -> High | Above (l,r) -> Gap (ordered (code l) (code r)) in
  let closed =
    try
      for i=0 to size/2-1 do add High 0 (2*i) (2*i+1) Identity done;
      List.iter (fun (i,p) -> add High 0 i (p lxor 1) Simplify) (inclusions b size code literal);
      List.iter (fun (s:_ source) ->
          List.iter (fun c -> add (kind c) c.value (code c.left) (code c.right) (Source s.id)) s.claims)
        argument.premises;
      while not (Queue.is_empty queue) do
        let e=Queue.pop queue in
        if current e then joins e
      done;
      None
    with Closed (l,u) -> Some (l,u) in
  (* The line that settles a claim. Two bounds give a difference that was
     not needed before the question named it. *)
  let establish c =
    let here=ordered (code c.left) (code c.right) in
    let enough (e:entry)=if c.side=At_most then e.amount<=c.value else e.amount>=c.value in
    let i,j=here in
    match kind c,holder (kind c) here with
    | _,Some e when enough e -> Some e.id
    | High,_ ->
        (match least_maximum i j with
         | Some (k,z) when enough z -> Some (within k (if k=i then j else i) z)
         | _ -> None)
    | (Gap other as k),_ when other=here && c.value=0 -> Some (enter k 0 here Identity).id
    | (Gap other as k),_ ->
        (match find lower here,find upper other with
         | Some l,Some u when l.amount-u.amount>=c.value ->
             Some (enter k (l.amount-u.amount) here (Separate (Some l.id,u.id))).id
         | _,Some u when u.amount=0 && c.value=0 -> Some (enter k 0 here (Separate (None,u.id))).id
         | _ -> None)
    | _ -> None in
  let line e =
    let side=match e.kind with
      | Low -> At_least | High -> At_most
      | Gap (c,d) -> let c,d=pair (literal c) (literal d) in Above (c,d) in
    {number=e.id;rule=e.why;claim=claim side e.amount (literal e.a) (literal e.b)} in
  closed,establish,fun () -> List.rev_map line !entries

let parents = function
  | Source _ | Identity | Simplify -> []
  | Universal (x,y) | Particular (x,y) | Remainder (x,y) | Lower (x,y) | Compose (x,y)
  | Raise (x,Some y) | Separate (Some x,y) -> [x;y]
  | Members x | Within x | Raise (x,None) | Separate (None,x) -> [x]
  | Include (x,y) -> Option.to_list x @ Option.to_list y
let renumber f = function
  | (Source _ | Identity | Simplify) as r -> r
  | Universal (x,y) -> Universal (f x,f y)
  | Particular (x,y) -> Particular (f x,f y)
  | Remainder (x,y) -> Remainder (f x,f y)
  | Members x -> Members (f x)
  | Within x -> Within (f x)
  | Include (x,y) -> Include (Option.map f x,Option.map f y)
  | Lower (x,y) -> Lower (f x,f y)
  | Compose (x,y) -> Compose (f x,f y)
  | Raise (x,y) -> Raise (f x,Option.map f y)
  | Separate (x,y) -> Separate (Option.map f x,f y)

let decide b argument =
  let goals=argument.goal.claims in
  let closed,establish,lines=search b argument in
  let proof roots make =
    let lines,rename=trim b ~number:(fun l -> l.number) ~parents:(fun l -> parents l.rule)
        ~renumber:(fun f l -> {l with number=f l.number;rule=renumber f l.rule}) (lines ()) roots in
    {argument;lines;outcome=make rename} in
  match closed with
  | Some (l,u) -> proof [l;u] (fun f -> Conflict (f l,f u))
  | None ->
      let found=List.filter_map establish goals in
      if List.compare_lengths found goals=0 then proof found (fun f -> Derived (List.map f found))
      else match List.find_map (fun c -> establish (deny c)) goals with
        | Some i -> proof [i] (fun f -> Denied (f i))
        | None -> {argument;lines=[];outcome=Not_derived}

(* Check every line against its stated parents. The search is not used
   for a positive outcome. [Not_derived] is a claim about exhausting the
   rules, so it is accepted only after exhausting them again. *)
let replay b argument c =
  let known=Hashtbl.create 64 in
  let named=compared_pairs argument in
  let line l =
    let claim=l.claim in
    pay b 64;
    let size=List.fold_left (fun n l -> n+measure b l) 0
        (claim.left :: claim.right ::
         match claim.side with Above (l,r) -> [l;r] | At_least | At_most -> []) in
    (* A rule compares the classes of its parents, which can be larger
       than those of the line itself. *)
    let get i=Option.map (fun (c,n) -> pay b (8*n); c) (Hashtbl.find_opt known i) in
    let from f x y=match get x,get y with
      | Some x,Some y -> List.mem claim (f x y) | _ -> false in
    let optional f=function
      | None -> f None
      | Some i -> (match get i with Some c -> f (Some c) | None -> false) in
    let valid=l.number=Hashtbl.length known+1 && (match l.rule with
        | Source i ->
            (match List.find_opt (fun (s:_ source) -> pay b 1; s.id=i) argument.premises with
             | Some s -> List.mem claim s.claims | None -> false)
        | Identity ->
            claim.value=0 &&
            (match claim.side with
             | At_most -> claim.right=complement claim.left
             | Above (l,r) -> (l,r)=(claim.left,claim.right)
             | At_least -> false)
        | Simplify ->
            claim.side=At_most && claim.value=0 &&
            List.exists (fun (whole,outside) -> includes whole (complement outside)) (sides claim)
        | Universal (x,y) -> from universal x y
        | Particular (x,y) -> from particular x y
        | Remainder (x,y) -> from remainder x y
        | Members x -> (match get x with Some x -> members claim x | None -> false)
        | Within x -> (match get x with Some x -> within claim x | None -> false)
        | Include (x,y) ->
            pay b (size * List.length named);
            (match claim.side with
             | Above (l,r) -> List.mem (l,r) named && List.mem (claim.left,claim.right) named
             | At_least | At_most -> false) &&
            optional (fun x -> optional (included claim x) y) x
        | Lower (x,y) -> from lowered x y
        | Compose (x,y) -> from composed x y
        | Raise (x,y) ->
            (match get x with
             | Some x -> optional (fun low -> List.mem claim (raised x low)) y
             | None -> false)
        | Separate (x,y) ->
            (match get y with
             | Some y -> optional (fun low -> separated claim low y) x
             | None -> false)) in
    Hashtbl.add known l.number (claim,size);
    valid in
  let settles i c=match Hashtbl.find_opt known i with Some (x,_) -> entails x c | None -> false in
  c.argument=argument && List.for_all line c.lines &&
  match c.outcome with
  | Derived ids ->
      List.compare_lengths ids argument.goal.claims=0 &&
      List.for_all2 settles ids argument.goal.claims
  | Denied i -> List.exists (fun c -> settles i (deny c)) argument.goal.claims
  | Conflict (l,u) ->
      (match Hashtbl.find_opt known l,Hashtbl.find_opt known u with
       | Some (l,_),Some (u,_) -> conflicting l u | _ -> false)
  | Not_derived -> c.lines=[] && (decide b argument).outcome=Not_derived

let ask b argument =
  let certificate=decide b argument in
  (match certificate.outcome with
   | Not_derived -> ()
   | _ -> if not (replay b argument certificate) then failwith "Numerical proof failed replay");
  {certificate;work=b.limit-b.remaining}
