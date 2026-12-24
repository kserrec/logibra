(* Exhaustive decisions over an explicitly supplied carrier. The rank
   order uses owner digits first and then a bit per class or edge. *)
open Finite_structure
open Answer_policy

let profile="finite-universe-0.1"
let max_cases=Limits.finite_cases
type position = Member of Atomic.atom * int | Edge of Ground_terms.relation * int list
type space = { size:int; names:Atomic.atom list; bits:position list; count:int }
type witness = { rank:int; structure:t }
type proof = { exhausted:int }
type report = {
  profile:string; size:int; argument:problem; count:int;
  answer:(witness,proof) Answer_policy.answer;
}

exception Capacity
let guard f =
  let* result=Safe.guard (fun () ->
      try Ok (f ()) with Capacity ->
        Error (Safe.resource_failure "More than 131072 finite interpretations")) in
  result

let space_for b size ~names ~classes ~relations =
  (* A named vocabulary over the empty domain has no owner assignment. *)
  if size=0 && names<>[] then {size;names;bits=[];count=0}
  else
    let multiply n k = if k>0 && n>max_cases/k then raise Capacity else n*k in
    let rec pow n = if n=0 then 1 else multiply size (pow (n-1)) in
    let owners=List.fold_left (fun n _ -> multiply n size) 1 names in
    let slots=Keys.fold (fun (_,arity) total ->
        let total=total+pow arity in
        if total>Limits.finite_slots then raise Capacity else total)
        relations (multiply size (List.length classes)) in
    if slots>Limits.finite_slots then raise Capacity;
    let count=multiply owners (1 lsl slots) in
    pay b (1+slots*16);
    let bits=ref [] in
    let emit f=bits:=f:: !bits in
    List.iter (fun a -> for i=0 to size-1 do emit (Member (a,i)) done) classes;
    Keys.iter (fun ((_,arity) as r) ->
        let rec coordinates rev n =
          if n=0 then emit (Edge (r,List.rev rev))
          else for i=0 to size-1 do coordinates (i::rev) (n-1) done
        in coordinates [] arity) relations;
    {size;names;bits=List.rev !bits;count}

let space b size (argument:problem) =
  space_for b size ~names:argument.names ~classes:argument.classes ~relations:argument.relations

let unrank b (space:space) rank =
  pay b (1+List.length space.names + List.length space.bits);
  let code=ref rank in
  let digit n = let x= !code mod n in code:= !code / n;x in
  let owners=List.map (fun a -> a,digit space.size) space.names in
  let members=ref [] and tuples=ref [] in
  List.iter (fun bit ->
      if digit 2=1 then match bit with
        | Member (a,i) -> members:=(a,i):: !members
        | Edge (r,t) -> tuples:=(r,t):: !tuples) space.bits;
  {size=space.size;owners;members=List.rev !members;tuples=List.rev !tuples}

let eligible b argument side structure =
  let m=index b argument structure in
  let truth s=holds b m s.formula in
  List.for_all truth argument.premises &&
  match side with
  | Base -> true
  | With_query -> truth argument.goal
  | With_denial -> not (truth argument.goal)

let search_with b (space:space) accepts side =
  let rec loop rank =
    if rank=space.count then Closed {exhausted=rank}
    else
      let structure=unrank b space rank in
      if accepts side structure then Model {rank;structure}
      else loop (rank+1)
  in loop 0

let search b space argument = search_with b space (eligible b argument)

let replay_with b (space:space) accepts side = function
  | Model {rank;structure} ->
      rank>=0 && rank<space.count && unrank b space rank=structure &&
      accepts side structure
  | Closed {exhausted} ->
      let rec all i =
        i=exhausted ||
        (not (accepts side (unrank b space i)) && all (i+1)) in
      exhausted=space.count && all 0

let replay b space argument = replay_with b space (eligible b argument)

let valid_with b space accepts answer =
  let test=replay_with b space accepts in
  match answer with
  | Inconsistent p -> test Base (Closed p)
  | Compared {base;positive;negative} ->
      test Base (Model base) && test With_denial positive && test With_query negative

let valid b space argument = valid_with b space (eligible b argument)

let decide_in b space argument =
  let answer=decide (fun side -> Ok (search b space argument side)) |> Result.get_ok in
  if not (valid b space argument answer) then failwith "Finite certificate failed replay";
  {profile;size=space.size;argument;count=space.count;answer}

let run ?(limit=Derive.default_max_work) ~size ~premises ~goal f =
  let* b=budget limit size in
  let* argument=prepare b ~premises ~goal in
  guard (fun () -> f b (space b size argument) argument)

let ask ?limit ~size ~premises ~goal () =
  run ?limit ~size ~premises ~goal decide_in

let verify ?limit ~size ~premises ~goal report =
  run ?limit ~size ~premises ~goal (fun b space argument ->
      report.profile=profile && report.size=size && report.count=space.count &&
      report.argument=argument && valid b space argument report.answer)

type binding = (string * Atomic.atom) list
type row = { values:binding; report:report }
type projection = {
  query:Relation_query.t; columns:string list; carrier:int;
  sources:source list; base:(witness,proof) check;
  rows:row list; supported:(binding * row list) list;
}

module Groups = Map.Make(struct type t=binding let compare=compare end)
let find ?(limit=Derive.default_max_work) ~size ~premises ~query ~select () =
  let* b=budget limit size in
  let* ps,()=Scoped.inputs_pair parse (fun ~where:_ _ -> Ok ()) premises (Scoped.Plain query) in
  let* names,classes,relations=symbols b ps in
  let* pattern=Relation_query.parse_in ~max_arity:Polyadic.max_arity
      ~has_relation:(fun key -> Keys.mem key relations)
      ~has_name:(fun a -> List.mem a names) query in
  let rec columns seen = function
    | [] -> seen<>[]
    | v::vs -> List.mem v pattern.variables && not (List.mem v seen) && columns (v::seen) vs in
  if not (columns [] select) then
    Error {(Safe.resource_failure ~where:"query" "Expected distinct variables from the query")
           with kind=Name_resolution;span=Some pattern.head_span}
  else
    let source_bytes=List.fold_left (fun total s -> total+Scoped.bytes s) 0 premises in
    let exception Refuse of Safe.failure in
    let require = function Ok x -> x | Error e -> raise (Refuse e) in
    let* result=guard (fun () ->
      try
        (* A known relation guarantees a premise. Base never reads the goal. *)
        let context={premises=ps;goal=List.hd ps;names;classes;relations} in
        let universe=space b size context in
        let base=search b universe context Base in
        if not (replay b universe context Base base) then failwith "Finite base replay failed";
        let emit values text =
          if source_bytes+String.length text>Safe.max_argument_bytes then
            raise (Refuse (Safe.resource_failure "Expanded argument exceeds the argument byte limit"));
          let goal=require (parse ~where:"query" (Scoped.Plain text)) in
          ignore (require (symbols b (goal::ps)));
          let argument={context with goal} in
          let report=decide_in b universe argument in
          {values;report} in
        let rows=match base with
          | Closed _ -> []
          | Model _ -> Relation_query.map_assignments b ~charge:32 pattern names emit in
        let supported=List.fold_left (fun groups row ->
            if verdict row.report.answer<>Yes then groups
            else (
              pay b 32;
              let key=List.map (fun v -> v,List.assoc v row.values) select in
              Groups.update key (fun old -> Some (row::Option.value ~default:[] old)) groups))
            Groups.empty rows |> Groups.bindings |> List.map (fun (key,xs) -> key,List.rev xs) in
        Ok {query=pattern;columns=select;carrier=size;sources=ps;base;rows;supported}
      with Refuse e -> Error e) in
    result
