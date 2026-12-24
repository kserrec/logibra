(* Structural limits apply to both in-memory certificates and the wire.
   In particular, a cyclic OCaml list must hit a limit before any verifier
   attempts structural equality. *)
let maximum = 16 * 1024 * 1024
let max_nodes = 1_000_000
let max_depth = 4096
exception Limit
exception Invalid
type limits = { mutable depth:int; mutable nodes:int }
let limits () = {depth=0; nodes=max_nodes}
let count l =
  if l.nodes = 0 then raise Limit;
  l.nodes <- l.nodes - 1

type output = { budget:limits; mutable left:int; sink:string -> unit }
type 'a writer = output -> 'a -> unit
let output left sink = {budget=limits ();left=min maximum left;sink}
let enter s =
  count s.budget;
  if s.budget.depth >= max_depth then raise Limit;
  s.budget.depth <- s.budget.depth + 1
let leave s = s.budget.depth <- s.budget.depth - 1
let put s text =
  let n=String.length text in
  if n>s.left then raise Limit;
  s.left <- s.left-n;
  s.sink text
let write_int s n = put s (string_of_int n)
let write_bool s x = put s (string_of_bool x)
let write_string s text =
  if String.length text > s.left-2 then raise Limit;
  if not (String.is_valid_utf_8 text) then raise Invalid;
  put s (Yojson.Basic.to_string (`String text))
let write_tuple2 a b s (x,y) =
  put s "["; a s x; put s ","; b s y; put s "]"
let write_tuple3 a b c s (x,y,z) =
  put s "["; a s x; put s ","; b s y; put s ","; c s z; put s "]"
let write_option a s x = put s "["; Option.iter (a s) x; put s "]"
let write_list a s xs =
  put s "[";
  List.iteri (fun i x ->
      count s.budget;
      if i>0 then put s ",";
      a s x) xs;
  put s "]"
let write_Ground_terms_Relations_t s set =
  put s "[";
  let first=ref true in
  Ground_terms.Relations.iter (fun x ->
      count s.budget;
      if not !first then put s ",";
      first:=false;
      write_tuple2 write_string write_int s x) set;
  put s "]"
