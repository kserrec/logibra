(* Shares of one class inside another, for the fractions of Szabolcsi
   and Peterson and for Peterson's five quantities. The systems differ in
   whether every term has an instance and in which words are defined. *)
open Ast
open Class_terms

type fraction = int * int
type system =
  | Szabolcsi
  | Peterson of { many:fraction option }
type quantity =
  | At_least of fraction | More_than of fraction
  | At_most of fraction | Fewer_than of fraction
  | Every | Almost_all | Most | Many | Few | Some_of
type statement = { quantity:quantity; body:string }

(* At least, or more than, this share of the subject is in the predicate.
   Upper bounds are stored as lower bounds for the complement. *)
type share = { subject:literal; predicate:literal; numerator:int; denominator:int; strict:bool }
type source = { id:int; written:statement; span:Source.span; claim:share }
type argument = { profile:string; system:system; premises:source list; goal:source }
type evaluation = { argument:argument; premises_hold:bool list; goal_holds:bool }

let max_denominator = 1_000_000_000
let profile = function
  | Szabolcsi -> "szabolcsi-fractions-0.1"
  | Peterson _ -> "peterson-quantities-0.1"

(* Compare a/b with c/d without multiplying. Region totals and
   denominators are together too large for a product in 63 bits. *)
let rec compare_ratio (a,b) (c,d) =
  match compare (a/b) (c/d) with
  | 0 ->
      let r=a mod b and s=c mod d in
      if r=0 || s=0 then compare (min r 1) (min s 1) else compare_ratio (d,s) (b,r)
  | order -> order

let rec gcd a b = if b=0 then a else gcd b (a mod b)
let share strict (n,d) subject predicate =
  let g=gcd n d in
  {subject;predicate;numerator=n/g;denominator=d/g;strict}
let rest (n,d) = d-n,d
let ratio c = c.numerator,c.denominator
let full c = not c.strict && c.numerator=c.denominator

(* Fewer than r are P exactly when more than 1 - r are not P. This also
   holds of an empty subject, where both are false. *)
let deny c =
  share (not c.strict) (rest (ratio c)) c.subject (complement c.predicate)

let checked (n,d) =
  if d<=0 || n<0 || n>d then Infer.engine_error "A fraction must lie between 0 and 1";
  if d>max_denominator then
    Safe.refuse_limit (Printf.sprintf "A denominator cannot exceed %d" max_denominator);
  n,d

let context system word =
  match system with
  | Szabolcsi -> Infer.engine_error (word ^ " has no definition in the source for this system")
  | Peterson {many=None} -> Infer.engine_error (word ^ " needs an explicit share for “many”")
  | Peterson {many=Some q} -> q

(* The threshold must leave the five quantities distinct. *)
let check_system = function
  | Szabolcsi | Peterson {many=None} -> ()
  | Peterson {many=Some q} ->
      let q=checked q in
      if fst q=0 || compare_ratio q (1,2)>=0 then
        Infer.engine_error "The share for “many” must be above 0 and below 1/2"

let trivial text = Infer.engine_error (text ^ " holds of every class")
let impossible text = Infer.engine_error (text ^ " holds of no class")

let read system quantity subject predicate =
  let least q p = share false q subject p and more q p = share true q subject p in
  let other=complement predicate in
  match quantity with
  | At_least q ->
      let q=checked q in
      if fst q=0 then trivial "At least 0" else least q predicate
  | More_than q ->
      let q=checked q in
      if fst q=snd q then impossible "More than all" else more q predicate
  | At_most q ->
      let q=checked q in
      if fst q=snd q then trivial "At most all" else least (rest q) other
  | Fewer_than q ->
      let q=checked q in
      if fst q=0 then impossible "Fewer than 0" else more (rest q) other
  | Every -> least (1,1) predicate
  | Some_of -> more (0,1) predicate
  | Most ->
      (match system with
       | Peterson _ -> more (1,2) predicate
       | Szabolcsi -> Infer.engine_error "Most has no clear definition in the source for this system")
  | Almost_all -> more (rest (context system "Almost all")) predicate
  | Few -> more (rest (context system "Few")) other
  | Many -> least (context system "Many") predicate

let interpret b system written (p:prop) =
  Infer.validate_prop p;
  if p.subject.level<>0 || p.predicate.level<>0 then
    Infer.engine_error "A quantity level is not a fraction";
  if p.subject.sign<>Plus then
    Infer.engine_error "Write the dyad with a + subject. The quantity is given separately";
  let s=literal b p.subject.term and t=literal b p.predicate.term in
  let t=if p.predicate.sign=Plus then t else complement t in
  if system<>Szabolcsi && not s.positive then
    Infer.engine_error "Peterson's subjects are terms, not complements";
  read system written.quantity s t

let parse b system ~where written =
  let s=written.body in
  Result.bind (Safe.parse_located ~where s) (fun {Source.value=prop;range} ->
      Safe.guard ~where (fun () ->
          pay b (128 + 4 * String.length s);
          written,Source.span_of_range s range,interpret b system written prop)
      |> Result.map_error (Safe.locate s range))

let run ?(max_work=Derive.default_max_work) ~system ~premises ~goal f =
  if max_work<=0 then Error (Safe.resource_failure "No numerical work available")
  else Safe.guard ~where:"proportions" (fun () ->
      check_system system;
      let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
      let parse=parse b system in
      let* ps,q=Statements.read_inputs ~bytes:(fun s -> String.length s.body)
          ~overflow:"Proportional argument exceeds one MiB" parse parse premises goal in
      let source id (written,span,claim)={id;written;span;claim} in
      Ok (f b {profile=profile system;system;goal=source 0 q;
               premises=List.mapi (fun i p -> source (i+1) p) ps})) |> Result.join

let compile ?max_work ~system ~premises ~goal () =
  run ?max_work ~system ~premises ~goal (fun _ a -> a)

let mentioned a =
  List.concat_map (fun (s:source) -> [s.claim.subject;s.claim.predicate]) (a.premises @ [a.goal])

(* Peterson presupposes an instance of each term, read without its sign. *)
let terms a = match a.system with
  | Szabolcsi -> []
  | Peterson _ -> List.map (fun l -> {l with positive=true}) (mentioned a)

let evaluate ?max_work ~system ~model ~premises ~goal () =
  run ?max_work ~system ~premises ~goal (fun b argument ->
      let regions=index b (mentioned argument) model in
      let size ls=count_regions b regions ls in
      if List.exists (fun t -> size [t]=0) (terms argument) then
        Infer.engine_error "Peterson's system presupposes an instance of every term";
      let holds (s:source) =
        let c=s.claim in
        let whole=size [c.subject] and part=size [c.subject;c.predicate] in
        if whole=0 then not c.strict
        else
          let order=compare_ratio (part,whole) (ratio c) in
          if c.strict then order>0 else order>=0 in
      {argument;premises_hold=List.map holds argument.premises;goal_holds=holds argument.goal})

type rule =
  | Source of int
  | Identity
  | Simplify
  | Import
  | Chain of int * int
  | Contrapose of int
  | Overlap of int * int * int
type line = { number:int; claim:share; rule:rule }

(* A strict question can need a line that shows its subject is inhabited. *)
type support = { line:int; witness:int option }
type outcome = Derived of support | Denied of support | Conflict of int | Not_derived
type certificate = { argument:argument; lines:line list; outcome:outcome }
type report = { certificate:certificate; work:int }

let some subject predicate = share true (0,1) subject predicate

let chain x y =
  if full y && x.predicate=y.subject then Some {x with predicate=y.predicate} else None
let contrapose x =
  if full x then Some (share false (1,1) (complement x.predicate) (complement x.subject)) else None
let overlap x y witness =
  let order=compare_ratio (ratio x) (rest (ratio y)) in
  if x.subject=y.subject && witness.strict && witness.subject=x.subject &&
     (order>0 || order=0 && (x.strict || y.strict)) then Some (some x.predicate y.predicate)
  else None

let settles known i witness goal =
  match Hashtbl.find_opt known i with
  | None -> false
  | Some (c,_) ->
      let order=compare_ratio (ratio c) (ratio goal) in
      c.subject=goal.subject && c.predicate=goal.predicate &&
      (if not goal.strict then order>=0
       else c.strict && order>=0 ||
            order>0 && (match Option.bind witness (Hashtbl.find_opt known) with
                | Some (w,_) -> w.strict && w.subject=goal.subject | None -> false))

module Shares = Map.Make(Int)
type entry = { id:int; s:int; p:int; share:fraction; more:bool; why:rule }

exception Closed of int

(* The best strict and the best other share are kept separately, since
   “at least 2/3” does not give “more than 1/2” of an empty class. *)
let search b argument =
  let size,code,literal=number b (mentioned argument) in
  let entries=ref [] and next=ref 1 and queue=Queue.create () in
  let table ()=Array.make (max 1 size) Shares.empty in
  let strict=table () and other=table () and into=table () in
  let inhabited=Array.make (max 1 size) None in
  let find more s p=Shares.find_opt p (if more then strict else other).(s) in
  let current e=match find e.more e.s e.p with Some x -> x.id=e.id | None -> false in
  let iter_from f s=Shares.iter (fun _ e -> pay b 8; f e) strict.(s);
    Shares.iter (fun _ e -> pay b 8; f e) other.(s) in
  let is_full e=not e.more && fst e.share=snd e.share in
  let add more share s p why =
    pay b 24;
    let better=match find more s p with
      | None -> true | Some e -> compare_ratio share e.share>0 in
    if better then (
      pay b 64;
      let e={id= !next;s;p;share;more;why} in
      incr next; entries:=e:: !entries;
      let t=if more then strict else other in
      t.(s) <- Shares.add p e t.(s);
      into.(p) <- Shares.add (2*s+Bool.to_int more) e into.(p);
      Queue.add e queue;
      if more && p=s lxor 1 then raise (Closed e.id);
      if more && inhabited.(s)=None then (
        inhabited.(s) <- Some e.id;
        (* Earlier lines about s can overlap now. *)
        iter_from (fun e -> Queue.add e queue) s)) in
  let joins e =
    iter_from (fun a -> if is_full a then add e.more e.share e.s a.p (Chain (e.id,a.id))) e.p;
    if is_full e then (
      add false (1,1) (e.p lxor 1) (e.s lxor 1) (Contrapose e.id);
      Shares.iter (fun _ x -> pay b 8; add x.more x.share x.s e.p (Chain (x.id,e.id))) into.(e.s));
    match inhabited.(e.s) with
    | None -> ()
    | Some w ->
        iter_from (fun a ->
            let order=compare_ratio e.share (rest a.share) in
            if order>0 || order=0 && (e.more || a.more) then (
              add true (0,1) e.p a.p (Overlap (e.id,a.id,w));
              add true (0,1) a.p e.p (Overlap (a.id,e.id,w)))) e.s in
  let source c why=add c.strict (ratio c) (code c.subject) (code c.predicate) why in
  let closed =
    try
      for i=0 to size-1 do add false (1,1) i i Identity done;
      List.iter (fun (i,p) -> add false (1,1) i p Simplify) (inclusions b size code literal);
      List.iter (fun t -> source (some t t) Import) (terms argument);
      List.iter (fun (s:source) -> source s.claim (Source s.id)) argument.premises;
      while not (Queue.is_empty queue) do
        let e=Queue.pop queue in
        if current e then joins e
      done;
      None
    with Closed i -> Some i in
  let line e={number=e.id;rule=e.why;claim=share e.more e.share (literal e.s) (literal e.p)} in
  let support goal =
    let s=code goal.subject and p=code goal.predicate in
    let reaches more above=match find more s p with
      | Some e when compare_ratio e.share (ratio goal)>=(if above then 1 else 0) -> Some e.id
      | _ -> None in
    let plain i={line=i;witness=None} in
    match reaches true false with
    | Some i -> Some (plain i)
    | None ->
        match reaches false goal.strict with
        | Some i when not goal.strict -> Some (plain i)
        | Some i -> Option.map (fun w -> {line=i;witness=Some w}) inhabited.(s)
        | None -> None in
  closed,support,List.rev_map line !entries

let parents = function
  | Source _ | Identity | Simplify | Import -> []
  | Contrapose x -> [x]
  | Chain (x,y) -> [x;y]
  | Overlap (x,y,w) -> [x;y;w]
let renumber f = function
  | (Source _ | Identity | Simplify | Import) as r -> r
  | Contrapose x -> Contrapose (f x)
  | Chain (x,y) -> Chain (f x,f y)
  | Overlap (x,y,w) -> Overlap (f x,f y,f w)

let decide b argument =
  let closed,support,lines=search b argument in
  let proof roots make =
    let kept,rename=trim b ~number:(fun l -> l.number) ~parents:(fun l -> parents l.rule)
        ~renumber:(fun f l -> {l with number=f l.number;rule=renumber f l.rule}) lines roots in
    {argument;lines=kept;outcome=make rename} in
  let supported s make =
    proof (s.line :: Option.to_list s.witness)
      (fun f -> make {line=f s.line;witness=Option.map f s.witness}) in
  match closed with
  | Some i -> proof [i] (fun f -> Conflict (f i))
  | None ->
      match support argument.goal.claim,support (deny argument.goal.claim) with
      | Some s,_ -> supported s (fun s -> Derived s)
      | None,Some s -> supported s (fun s -> Denied s)
      | None,None -> {argument;lines=[];outcome=Not_derived}

let replay b argument c =
  let known=Hashtbl.create 64 in
  let presupposed=terms argument in
  let line l =
    let claim=l.claim in
    pay b 64;
    let size=measure b claim.subject + measure b claim.predicate in
    let get i=Option.map (fun (c,n) -> pay b (8*n); c) (Hashtbl.find_opt known i) in
    let is=function Some x -> x=claim | None -> false in
    let valid=l.number=Hashtbl.length known+1 && (match l.rule with
        | Source i ->
            (match List.find_opt (fun (s:source) -> pay b 1; s.id=i) argument.premises with
             | Some s -> s.claim=claim | None -> false)
        | Identity -> claim=share false (1,1) claim.subject claim.subject
        | Simplify ->
            includes claim.subject claim.predicate &&
            claim=share false (1,1) claim.subject claim.predicate
        | Import ->
            pay b (size * List.length presupposed);
            List.mem claim.subject presupposed && claim=some claim.subject claim.subject
        | Chain (x,y) -> (match get x,get y with Some x,Some y -> is (chain x y) | _ -> false)
        | Contrapose x -> (match get x with Some x -> is (contrapose x) | None -> false)
        | Overlap (x,y,w) ->
            (match get x,get y,get w with
             | Some x,Some y,Some w -> is (overlap x y w) | _ -> false)) in
    Hashtbl.add known l.number (claim,size);
    valid in
  c.argument=argument && List.for_all line c.lines &&
  match c.outcome with
  | Derived s -> settles known s.line s.witness argument.goal.claim
  | Denied s -> settles known s.line s.witness (deny argument.goal.claim)
  | Conflict i ->
      (match Hashtbl.find_opt known i with
       | Some (c,_) -> c.strict && c.predicate=complement c.subject | None -> false)
  | Not_derived -> c.lines=[] && (decide b argument).outcome=Not_derived

let ask ?max_work ~system ~premises ~goal () =
  run ?max_work ~system ~premises ~goal (fun b argument ->
      let certificate=decide b argument in
      (match certificate.outcome with
       | Not_derived -> ()
       | _ -> if not (replay b argument certificate) then failwith "Proportional proof failed replay");
      {certificate;work=b.limit-b.remaining})

let verify ?max_work ~system ~premises ~goal certificate =
  run ?max_work ~system ~premises ~goal (fun b argument -> replay b argument certificate)

module Exact = struct
  (* On a member of S the row contributes m, less d if it is in T.
     Model checking compares the two ratios without a large product. *)
  let row b c : Counting_decision.row =
    pay b 32;
    let coefficient mem =
      if not (mem c.subject) then 0
      else if mem c.predicate then c.numerator-c.denominator
      else c.numerator in
    let holds size =
      let whole=size [c.subject] in
      if whole=0 then not c.strict
      else
        let part=size [c.subject;c.predicate] in
        let order=compare_ratio (part,whole) (ratio c) in
        if c.strict then order>0 else order>=0 in
    {bound=(if c.strict then -1 else 0);coefficient;holds}

  (* Keep one existence row per original term, in first occurrence
     order. Even a term introduced by the question constrains the base. *)
  let imports b a =
    let seen=ref Classes.empty in
    List.filter_map (fun t ->
        pay b (32 * weight t);
        if Classes.mem t.cls !seen then None
        else (
          seen:=Classes.add t.cls () !seen;
          Some Counting_decision.{
            bound= -1;
            coefficient=(fun mem -> if mem t then -1 else 0);
            holds=(fun size -> size [t]>0)})) (terms a)

  let problem b domain a : statement Counting_decision.problem =
    if domain<>Exact_counting.Finite then
      Infer.engine_error "Shares require finite models";
    let context=match a.system with Szabolcsi -> None | Peterson {many} -> many in
    let source (s:source) : statement Exact_counting.source =
      {id=s.id;written=s.written;span=s.span;second_span=None} in
    {reading=a.profile;scope=domain;context;
     inputs=List.map source a.premises;question=source a.goal;
     vocabulary=Counting_decision.vocabulary b (mentioned a);
     facts=List.map (fun (s:source) -> row b s.claim) a.premises @ imports b a;
     query=[row b a.goal.claim]}

  let ask ?max_work ?(domain=Exact_counting.Finite) ~system ~premises ~goal () =
    run ?max_work ~system ~premises ~goal (fun b a ->
        Counting_decision.ask b (problem b domain a))

  let verify ?max_work ?(domain=Exact_counting.Finite) ~system ~premises ~goal certificate =
    run ?max_work ~system ~premises ~goal (fun b a ->
        Counting_decision.verify b (problem b domain a) certificate)
end
