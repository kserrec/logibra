(* Structural limits apply to both in-memory certificates and the wire.
   In particular, a cyclic OCaml list must hit a limit before any verifier
   attempts structural equality. *)
let maximum = Limits.evidence_bytes
let max_nodes = Limits.evidence_nodes
let max_depth = Limits.evidence_depth
exception Limit of string
let byte_limit () = raise (Limit "Evidence byte limit exceeded")
let depth_limit () = raise (Limit "Evidence nesting limit exceeded")
exception Invalid
type limits = { mutable depth:int; mutable nodes:int }
let limits () = {depth=0; nodes=max_nodes}
let count l =
  if l.nodes = 0 then raise (Limit "Evidence node limit exceeded");
  l.nodes <- l.nodes - 1

type output = { budget:limits; mutable left:int; sink:string -> unit }
type 'a writer = output -> 'a -> unit
let output left sink = {budget=limits ();left=min maximum left;sink}
let enter s =
  count s.budget;
  if s.budget.depth >= max_depth then depth_limit ();
  s.budget.depth <- s.budget.depth + 1
let leave s = s.budget.depth <- s.budget.depth - 1
let put s text =
  let n=String.length text in
  if n>s.left then byte_limit ();
  s.left <- s.left-n;
  s.sink text
let write_int s n = put s (string_of_int n)
let write_bool s x = put s (string_of_bool x)
let write_string s text =
  if String.length text > s.left-2 then byte_limit ();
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

(* The reader follows the requested type, consuming one literal token
   at a time. Yojson only sees a single, delimited JSON string. A deeply
   nested unknown member can never allocate a general JSON tree. *)
type input = { text:string; mutable pos:int; remaining:limits }
type 'a reader = input -> 'a
let input text =
  if String.length text > maximum then byte_limit ();
  {text;pos=0;remaining=limits ()}
let start s =
  count s.remaining;
  if s.remaining.depth >= max_depth then depth_limit ();
  s.remaining.depth <- s.remaining.depth + 1
let stop s = s.remaining.depth <- s.remaining.depth - 1
let peek s =
  if s.pos = String.length s.text then raise Invalid;
  s.text.[s.pos]
let expect s token =
  String.iter (fun c -> if peek s<>c then raise Invalid; s.pos<-s.pos+1) token
let read_bool s =
  if peek s='t' then (expect s "true";true) else (expect s "false";false)
let read_int s =
  let first=s.pos in
  if peek s='-' then s.pos<-s.pos+1;
  while (match peek s with '0'..'9' -> true | _ -> false) do
    if s.pos-first >= 20 then raise Invalid;
    s.pos<-s.pos+1
  done;
  let token=String.sub s.text first (s.pos-first) in
  match int_of_string_opt token with
  | Some n when string_of_int n=token -> n
  | _ -> raise Invalid
let read_string s =
  let first=s.pos in
  expect s "\"";
  let rec scan () =
    match peek s with
    | '"' -> s.pos<-s.pos+1
    | '\\' -> s.pos<-s.pos+1; ignore (peek s); s.pos<-s.pos+1; scan ()
    | '\000'..'\031' -> raise Invalid
    | _ -> s.pos<-s.pos+1; scan () in
  scan ();
  let token=String.sub s.text first (s.pos-first) in
  match Yojson.Basic.from_string token with
  | `String text when String.is_valid_utf_8 text && Yojson.Basic.to_string (`String text)=token -> text
  | _ | exception Yojson.Json_error _ -> raise Invalid
let read_tuple2 a b s =
  expect s "["; let x=a s in expect s ","; let y=b s in expect s "]"; x,y
let read_tuple3 a b c s =
  expect s "["; let x=a s in expect s ","; let y=b s in expect s ",";
  let z=c s in expect s "]"; x,y,z
let read_option a s =
  expect s "[";
  let value=if peek s=']' then None else Some (a s) in
  expect s "]"; value
let read_list a s =
  expect s "[";
  let rec loop acc =
    if peek s=']' then (s.pos<-s.pos+1;List.rev acc)
    else (
      count s.remaining;
      if acc<>[] then expect s ",";
      let x=a s in loop (x::acc)) in
  loop []
let read_Ground_terms_Relations_t s =
  let values=read_list (read_tuple2 read_string read_int) s in
  let set=Ground_terms.Relations.of_list values in
  if Ground_terms.Relations.elements set<>values then raise Invalid;
  set

(* Re-enter the public constructors for private types. The actual
   compiled vocabulary and all source spans are checked again by replay. *)
let named_query source span variable variable_span (predicate:Ast.signed_term) =
  let indices=ref Atomic.Atoms.empty in
  Ast.iter_term_atoms (fun _ name singular ->
      indices:=Atomic.Atoms.add (name,singular) 1 !indices) predicate.term;
  let vocabulary:Atomic.vocabulary={atoms=List.map fst (Atomic.Atoms.bindings !indices);
                                    indices= !indices} in
  match Result.bind (Named_query.parse source) (Named_query.resolve vocabulary) with
  | Ok q when q.span=span && q.variable=variable && q.variable_span=variable_span &&
              q.predicate=predicate -> q
  | _ -> raise Invalid

let classify p =
  match Safe.guard (fun () -> Ground_terms.classify_many p) with
  | Ok value -> value
  | Error _ -> raise Invalid
let unary p =
  match classify p with Ground_terms.Unary _ as v -> v | _ -> raise Invalid
let tuple (t:Ground_terms.literal) =
  let open Ast in
  let base,arity=t.relation in
  if arity<2 || arity>9 || List.compare_length_with t.participants arity<>0 then
    raise Invalid;
  let ps=if t.converted then List.rev t.participants else t.participants in
  let roles=List.map (fun (p:Ground_terms.participant) -> p.role) ps in
  if List.sort compare roles<>List.init arity succ then raise Invalid;
  let head=Atom {name=Infer.make_head_name base roles;singular=false} in
  let atom (p:Ground_terms.participant) =
    let name,singular=p.key in Atom {name;singular} in
  let first=atom (List.hd ps) in
  let rel=Rel {head;objects=List.map (fun p -> Infer.st Wild (atom p)) (List.tl ps)} in
  let sign=if t.present then Plus else Minus in
  let prop=if t.converted then {subject=Infer.st sign rel;predicate=Infer.st sign first}
    else {subject=Infer.st Wild first;predicate=Infer.st sign rel} in
  match classify prop with Ground_terms.Tuple u as v when u=t -> v | _ -> raise Invalid
