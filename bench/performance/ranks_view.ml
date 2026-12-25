(* Compiled only in disposable candidates. The space has already passed
   the same carrier and capacity checks as the materializing evaluator. *)
open Binary_form
open Finite_structure
open Answer_policy

type position = Class of Atomic.atom * int | Relation of Ground_terms.relation * int list
type layout = {
  size:int; count:int; owners:int; divisor:int Atomic.Atoms.t;
  classes:int Atomic.Atoms.t; relations:(Ground_terms.relation * int) list;
  names:Atomic.atom list; positions:position array;
  decoding:int; owner_costs:int array; bit_costs:int array
}
type view = {n:int; layout:layout; rank:int; mask:int}

let prepare ~counted ~count ~size ~names positions =
  let divisor=ref Atomic.Atoms.empty and product=ref 1 in
  let cost key=(if counted then 4 else 16)+String.length key in
  let owner_costs=Array.of_list (List.map (fun ((key,_) as a) ->
      divisor:=Atomic.Atoms.add a !product !divisor;
      product:= !product*size;
      cost key) names) in
  let classes=ref Atomic.Atoms.empty and relations=ref [] in
  let bit_costs=Array.mapi (fun k -> function
      | Class (((key,_) as a),i) ->
          if i=0 then classes:=Atomic.Atoms.add a k !classes;
          cost key
      | Relation (((key,arity) as r),args) ->
          if List.for_all ((=) 0) args then relations:=(r,k):: !relations;
          (if counted then 4+arity else 32)+String.length key) positions in
  {size;count;names;positions;owners= !product;divisor= !divisor;
   classes= !classes;relations= !relations;owner_costs;bit_costs;
   decoding=1+Array.length owner_costs+Array.length positions}

let present mask bit = mask land (1 lsl bit) <> 0

(* No division on an empty space. Owner digits are least significant.
   Visit active bits in the order used by the two original indexers. *)
let decode b layout rank =
  pay b layout.decoding;
  let mask=rank/layout.owners in
  for i=0 to Array.length layout.owner_costs-1 do pay b layout.owner_costs.(i) done;
  for i=0 to Array.length layout.bit_costs-1 do
    if present mask i then pay b layout.bit_costs.(i)
  done;
  {n=layout.size;layout;rank;mask}

let owner m a = (m.rank / Atomic.Atoms.find a m.layout.divisor) mod m.n
let unary m a i = present m.mask (Atomic.Atoms.find a m.layout.classes+i)
let edge m r offset = present m.mask (List.assoc r m.layout.relations+offset)
let has_tuple m r xs = edge m r (Array.fold_left (fun k i -> k*m.n+i) 0 xs)

let materialize m : Finite_structure.t =
  let owners=List.map (fun a -> a,owner m a) m.layout.names in
  let members=ref [] and tuples=ref [] in
  for i=Array.length m.layout.positions-1 downto 0 do
    if present m.mask i then match m.layout.positions.(i) with
      | Class (a,x) -> members:=(a,x):: !members
      | Relation (r,t) -> tuples:=(r,t):: !tuples
  done;
  {size=m.n;owners;members= !members;tuples= !tuples}

let search b layout accepts witness closed side =
  let rec loop rank =
    if rank=layout.count then Closed (closed rank)
    else
      let m=decode b layout rank in
      if accepts side m then Model (witness rank (materialize m))
      else loop (rank+1)
  in loop 0

(* A supplied model still takes the original unrank, equality and
   indexing path. A closed side must pass a new scan of the entire space. *)
let replay b make accepts original exhausted side = function
  | Model _ as model -> original side model
  | Closed proof ->
      let layout=make () in
      let rec all rank =
        rank=layout.count ||
        (not (accepts side (decode b layout rank)) && all (rank+1)) in
      exhausted proof=layout.count && all 0

let valid test = function
  | Inconsistent p -> test Base (Closed p)
  | Compared {base;positive;negative} ->
      test Base (Model base) && test With_denial positive && test With_query negative

(* The build script appends the existing interpreter with just its
   coordinate reads redirected. Quantifiers and work charges stay in place. *)
