(* Compile one branch at a time. Model replay uses direct counts on
   the original classes, independently of the coefficient calculation. *)
open Class_terms
open Answer_policy
open Exact_counting

let procedure = "exact-monadic-0.1"
type row = {
  bound:int;
  coefficient:(literal -> bool) -> int;
  holds:(literal list -> int) -> bool;
}

type 'w problem = {
  reading:string;
  scope:domain;
  context:(int * int) option;
  inputs:'w source list;
  question:'w source;
  vocabulary:Names.t;
  facts:row list;
  query:row list;
}

let vocabulary b literals =
  let rec collect set l = match l.cls with
    | Class name -> pay b (32+String.length name); Names.add name set
    | Both parts -> pay b 2; List.fold_left collect set parts in
  List.fold_left collect Names.empty literals

let count_row (c:Counts.claim) =
  let pair mem=Bool.to_int (mem c.left && mem c.right) in
  let number size=size [c.left;c.right] in
  match c.side with
  | Counts.At_most ->
      {bound=c.value;coefficient=pair;holds=(fun size -> number size<=c.value)}
  | At_least ->
      {bound= -c.value;coefficient=(fun mem -> -pair mem);
       holds=(fun size -> number size>=c.value)}
  | Above (l,r) ->
      (* An individual in both pairs contributes zero. A denied strict
         comparison has already exchanged the pairs and allows a tie. *)
      {bound= -c.value;
       coefficient=(fun mem -> Bool.to_int (mem l && mem r) - pair mem);
       holds=(fun size -> number size - size [l;r] >= c.value)}

let counts ?(second_span=fun _ -> None) ~scope b (a:_ Counts.argument) =
  let source (s:_ Counts.source) =
    {id=s.id;written=s.written;span=s.span;second_span=second_span s.written} in
  let rows (s:_ Counts.source) = pay b 32; List.map count_row s.claims in
  {reading=a.profile;scope;context=None;inputs=List.map source a.premises;
   question=source a.goal;vocabulary=vocabulary b (Counts.mentioned a);
   facts=List.concat_map rows a.premises;query=rows a.goal}

let deny r =
  {bound= -r.bound-1;coefficient=(fun mem -> -(r.coefficient mem));
   holds=(fun size -> not (r.holds size))}

let branches b p side =
  pay b (8+List.length p.facts);
  match side with
  | Base -> [p.facts]
  | With_query -> [p.facts @ p.query]
  | With_denial -> List.map (fun r -> p.facts @ [deny r]) p.query

module Positions = Map.Make(String)

(* Test the cost before the shift or allocation. The global work limit
   also bounds the number of columns used in the integer calculations. *)
let matrix b names rows =
  let k=List.length names and m=Array.length rows in
  let cost=12+4*m in
  if k>=Sys.int_size-1 || 1 lsl k > b.Derive.remaining / cost then
    Safe.refuse_limit "Too many membership regions for the remaining work";
  let n=1 lsl k in
  pay b (n*cost);
  let positions=List.fold_left (fun map name ->
      Positions.add name (Positions.cardinal map) map) Positions.empty names in
  Array.init n (fun mask ->
      let rec mem l =
        let inside=match l.cls with
          | Class name ->
              pay b (4+String.length name);
              mask land (1 lsl Positions.find name positions)<>0
          | Both parts -> pay b 2; List.for_all mem parts in
        inside=l.positive in
      Array.map (fun r -> r.coefficient mem) rows)

let solve_branch b names rows =
  pay b (8+4*List.length rows);
  let rows=Array.of_list rows in
  let rhs=Array.map (fun r -> r.bound) rows in
  if Region_automaton.accepting rhs then Model []
  else match Region_automaton.solve b rhs (matrix b names rows) with
    | Closed states -> Closed states
    | Model sparse ->
        let region (mask,size) =
          pay b (8+4*List.length names);
          let _,classes=List.fold_left (fun (bit,acc) name ->
              bit*2,if mask land bit=0 then acc else name::acc) (1,[]) names in
          {classes=List.rev classes;size} in
        Model (List.rev_map region sparse)

let solve b names p side =
  let rec loop proofs = function
    | [] -> Ok (Closed (List.rev proofs))
    | rows::rest ->
        match solve_branch b names rows with
        | Model model -> Ok (Model model)
        | Closed states -> loop (states::proofs) rest in
  loop [] (branches b p side)

(* Generated models can exceed the per-region size of a user-supplied
   model. Check the total first so every later subset sum is exact. *)
exception Invalid_model

let model_holds b p side model =
  let rec read seen total acc = function
    | [] -> acc
    | r::rest ->
        pay b 32;
        if r.size<=0 then raise Invalid_model;
        if r.size>max_int-total then Region_automaton.overflow ();
        let names=List.fold_left (fun set name ->
            pay b (32+String.length name);
            if not (Names.mem name p.vocabulary) || Names.mem name set then
              raise Invalid_model;
            Names.add name set) Names.empty r.classes in
        if Regions.mem names seen then raise Invalid_model;
        read (Regions.add names seen) (total+r.size) ((names,r.size)::acc) rest in
  try
    let regions=read Regions.empty 0 [] model in
    let holds r = pay b 8; r.holds (count_regions b regions) in
    List.for_all holds p.facts &&
    match side with
    | Base -> true
    | With_query -> List.for_all holds p.query
    | With_denial -> not (List.for_all holds p.query)
  with Invalid_model -> false

let verify b p (cert:_ certificate) =
  let check side = function
    | Model model -> model_holds b p side model
    | Closed proofs ->
        let names=Names.elements p.vocabulary in
        let rec loop branches proofs = match branches,proofs with
          | [],[] -> true
          | rows::rest,states::tail ->
              pay b (8+4*List.length rows);
              let rows=Array.of_list rows in
              let rhs=Array.map (fun r -> r.bound) rows in
              not (Region_automaton.accepting rhs) &&
              Region_automaton.verify b rhs (matrix b names rows) states &&
              loop rest tail
          | _ -> false in
        loop (branches b p side) proofs in
  (* Sources contain only the bounded original statement fields and
     spans. Proofs and models are checked under budget, never compared. *)
  pay b (32+16*List.length p.inputs);
  cert.procedure=procedure && cert.profile=p.reading && cert.domain=p.scope &&
  cert.many=p.context && cert.premises=p.inputs && cert.goal=p.question &&
  match cert.answer with
  | Inconsistent proof -> check Base (Closed proof)
  | Compared {positive=Closed _;negative=Closed _;_} -> false
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let ask b p =
  let names=Names.elements p.vocabulary in
  match decide (solve b names p) with
  | Error _ -> failwith "Unexpected error deciding exact counts"
  | Ok answer ->
      let certificate={procedure;profile=p.reading;domain=p.scope;many=p.context;
                       premises=p.inputs;goal=p.question;answer} in
      if not (verify b p certificate) then failwith "Exact counting evidence failed replay";
      {certificate;work=b.limit-b.remaining}
