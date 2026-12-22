(* Feasibility of A x <= b in nonnegative integers, one column per
   membership mask. Only the bounds change as we read low bits. *)
open Answer_policy
let pay = Derive.consume_work
let overflow () = Safe.refuse_limit "Exact region arithmetic exceeds the integer range"

(* The checked matrix has at most one column per work unit, coefficients
   of magnitude at most 10^9 and initial bounds at most 10^12 + 1.
   Thus even twice a row's absolute sum fits in 63 bits. Reconstructed
   population sizes need separate overflow checks. *)
let reduce b rhs columns =
  let m=Array.length rhs in
  let forced=Array.map ((=) 0) rhs in
  Array.iter (fun col ->
      pay b m;
      Array.iteri (fun i a -> if a<0 then forced.(i)<-false) col) columns;
  let le x y = pay b m; Array.for_all2 (<=) x y in
  let kept=ref [] in
  Array.iteri (fun mask col ->
      pay b (4*m);
      let forbidden=Array.exists2 (fun z x -> z && x>0) forced col in
      (* A smaller column can take every individual of a larger one.
         Keeping the earlier equal column makes reconstruction stable. *)
      if not forbidden && Array.exists ((>) 0) col &&
         not (List.exists (fun (_,v) -> le v col) !kept) then
        kept:=(mask,col)::List.filter (fun (_,v) -> not (le col v)) !kept)
    columns;
  List.rev !kept

(* A local ordered set charges every comparison, including failed lookups. *)
let index b =
  let module V = Set.Make(struct
    type t = int array
    let compare x y = pay b (Array.length x); Stdlib.compare x y
  end) in
  let s=ref V.empty in
  let insert v =
    pay b (8+Array.length v);
    let old= !s in s:=V.add v old; old != !s in
  insert, (fun v -> V.mem v !s), (fun f acc -> V.fold f !s acc)

exception Found of (int * int) list

(* Keep one realization per distinct sum, in insertion order. The bits
   are a shared list of just those masks whose low bit is one. *)
let digits b rhs kept ~search =
  let m=Array.length rhs in
  let insert,_,_=index b in
  let zero=Array.make m 0 in
  ignore (insert zero);
  let sums=ref [zero,[]] and count=ref 1 in
  List.iter (fun (mask,col) ->
      pay b !count;
      List.iter (fun (sum,bits) ->
          pay b (4+3*m);
          let next=Array.map2 (+) col sum in
          if insert next then (
            let bits=mask::bits in
            if search && Array.for_all2 (<=) next rhs then (
              pay b (List.length kept);
              raise (Found (List.rev_map (fun i -> i,1) bits)));
            incr count;
            sums:=(next,bits):: !sums))
        (List.rev !sums)) kept;
  pay b !count;
  List.rev !sums

(* Arithmetic right shift rounds negative odd bounds down. *)
let successor b state sum =
  pay b (4+3*Array.length state);
  Array.map2 (fun c d -> (c-d) asr 1) state sum

let accepting state = Array.for_all (fun x -> x>=0) state

let reconstruct b columns path =
  let n=Array.length columns in
  pay b (2*n);
  let sizes=Array.make n 0 in
  List.iter (fun bits ->
      pay b (3*n);
      Array.iteri (fun j x ->
          if x>max_int/2 then overflow ();
          sizes.(j)<-2*x) sizes;
      List.iter (fun j -> sizes.(j)<-sizes.(j)+1) bits) path;
  let result=ref [] in
  Array.iteri (fun j x -> if x>0 then result:=(j,x):: !result) sizes;
  List.rev !result

let search b rhs columns =
  let kept=reduce b rhs columns in
  let sums=digits b rhs kept ~search:true in
  let insert,_,fold=index b and todo=Queue.create () in
  ignore (insert rhs);
  Queue.add (rhs,[]) todo;
  while not (Queue.is_empty todo) do
    let state,path=Queue.take todo in
    List.iter (fun (sum,bits) ->
        let next=successor b state sum in
        if insert next then (
          let path=bits::path in
          if accepting next then raise (Found (reconstruct b columns path));
          Queue.add (next,path) todo)) sums
  done;
  let states=fold (fun v acc ->
      pay b (4+3*Array.length v);
      Array.to_list v::acc) [] in
  Closed (List.rev states)

(* Intersect the permitted positive sizes for a single occupied region.
   Numerators here are initial bounds, so negation cannot overflow. *)
let single b rhs mask col =
  pay b (4*Array.length rhs);
  let lo=ref 1 and hi=ref max_int in
  Array.iteri (fun i a ->
      let c=rhs.(i) in
      if a>0 then hi:=min !hi (if c<0 then 0 else c/a)
      else if c<0 then (
        if a=0 then hi:=0 else lo:=max !lo (1+(-c-1)/(-a)))) col;
  if !lo <= !hi then raise (Found [mask,!lo])

let solve b rhs columns =
  if accepting rhs then Model []
  else
    try
      Array.iteri (single b rhs) columns;
      search b rhs columns
    with Found sparse -> Model sparse

(* A refutation is an inductive invariant. Rebuild the possible digits
   and check membership of every successor without running the search. *)
let verify b rhs columns proof =
  let m=Array.length rhs in
  let kept=reduce b rhs columns in
  let limits=Array.make m 0 in
  List.iter (fun (_,v) ->
      pay b (2*m);
      Array.iteri (fun i x -> limits.(i)<-limits.(i)+abs x) v) kept;
  Array.iteri (fun i c -> limits.(i)<-max (abs c) limits.(i)) rhs;
  let insert,mem,fold=index b in
  let rec read prev = function
    | [] -> mem rhs
    | xs::rest ->
        pay b (8+6*m);
        List.compare_length_with xs m=0 &&
        let v=Array.of_list xs in
        not (accepting v) &&
        Array.for_all2 (fun c lim -> -lim<=c && c<=lim) v limits &&
        (match prev with None -> true | Some p -> compare p v<0) &&
        insert v && read (Some v) rest in
  read None proof &&
  let sums=digits b rhs kept ~search:false in
  fold (fun v valid ->
      valid && List.for_all (fun (sum,_) -> mem (successor b v sum)) sums) true
