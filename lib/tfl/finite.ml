(* Exhaustive decisions over an explicitly supplied carrier. The rank
   order uses owner digits first and then a bit per class or edge. *)
open Finite_structure
open Answer_policy

let profile="finite-universe-0.1"
let max_cases=131072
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

let space b size (argument:problem) =
  (* A named vocabulary over the empty domain has no owner assignment. *)
  let names=argument.names in
  if size=0 && names<>[] then {size;names;bits=[];count=0}
  else
    let multiply n k = if k>0 && n>max_cases/k then raise Capacity else n*k in
    let rec pow n = if n=0 then 1 else multiply size (pow (n-1)) in
    let owners=List.fold_left (fun n _ -> multiply n size) 1 names in
    let slots=Keys.fold (fun (_,arity) total ->
        let total=total+pow arity in
        if total>17 then raise Capacity else total)
        argument.relations (multiply size (List.length argument.classes)) in
    if slots>17 then raise Capacity;
    let count=multiply owners (1 lsl slots) in
    pay b (1+slots*16);
    let bits=ref [] in
    let emit f=bits:=f:: !bits in
    List.iter (fun a -> for i=0 to size-1 do emit (Member (a,i)) done) argument.classes;
    Keys.iter (fun ((_,arity) as r) ->
        let rec coordinates rev n =
          if n=0 then emit (Edge (r,List.rev rev))
          else for i=0 to size-1 do coordinates (i::rev) (n-1) done
        in coordinates [] arity) argument.relations;
    {size;names;bits=List.rev !bits;count}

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

let search b (space:space) argument side =
  let rec loop rank =
    if rank=space.count then Closed {exhausted=rank}
    else
      let structure=unrank b space rank in
      if eligible b argument side structure then Model {rank;structure}
      else loop (rank+1)
  in loop 0

let replay b (space:space) argument side = function
  | Model {rank;structure} ->
      rank>=0 && rank<space.count && unrank b space rank=structure &&
      eligible b argument side structure
  | Closed {exhausted} ->
      let rec all i =
        i=exhausted ||
        (not (eligible b argument side (unrank b space i)) && all (i+1)) in
      exhausted=space.count && all 0

let valid b space argument answer =
  let test=replay b space argument in
  match answer with
  | Inconsistent p -> test Base (Closed p)
  | Compared {base;positive;negative} ->
      test Base (Model base) && test With_denial positive && test With_query negative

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
