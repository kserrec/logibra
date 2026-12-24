(* Checked membership trees. An edge always carries its direction. *)
open Ast
type verb = { base : string; reverse : bool }
type term =
  | Member of Atomic.atom
  | Not of term
  | All of term list
  | Diagonal of verb
  | Related of verb list * bool * term
type claim = { every : bool; subject : term; predicate : term }
let profile = "binary-0.1"
let fixed (name,singular) = Infer.is_fixed_ref (Atom {name;singular})
let outside () = Infer.engine_error "Expected a level-zero binary term with a signed object"
let negative sign t = if sign = Minus then Not t else t
let quantity s =
  if s.level <> 0 || (s.sign=Wild && not (Infer.is_fixed_ref s.term)) then outside ();
  s.sign=Minus

let verb = function
  | Atom {name;singular=false} ->
      let base,roles = Ground_terms.head_roles name 2 in
      {base;reverse=roles=[2;1]}
  | _ -> outside ()

let compile_term,compile_part =
  let rec term = function
    | Atom {name;singular} -> Member (name,singular)
    | Neg t -> Not (term t)
    | Compound (_::_::_ as parts) -> All (List.map part parts)
    | Rel {head;objects=[s]} ->
        Related ([verb head],quantity s,term s.term)
    | _ -> outside ()
  and part s =
    if s.level<>0 || s.sign=Wild then outside ();
    negative s.sign (term s.term)
  in
  term,part

let compile (p:prop) =
  {every=quantity p.subject; subject=compile_term p.subject.term;
   predicate=compile_part p.predicate}

let deny c = {c with every=not c.every;predicate=Not c.predicate}
let edge v i j = if v.reverse then v.base,j,i else v.base,i,j

type vocabulary = {
  atoms : Atomic.atom list;
  verbs : string list;
  names : Atomic.atom list;
  bound : int;
}
let point_limit = Limits.binary_points
let term_limit = Limits.binary_terms
let count_term b count =
  incr count;
  if !count > term_limit then
    Safe.refuse_limit (Printf.sprintf "Argument exceeds the %d-term limit" term_limit);
  Derive.consume_work b 8

let vocabulary b claims =
  let atoms=ref [] and verbs=ref [] and terms=ref 0 and objects=ref 0 in
  let rec visit t =
    count_term b terms;
    match t with
    | Member ((name,_) as a) ->
        Derive.consume_work b (String.length name); atoms:=a:: !atoms
    | Not t -> visit t
    | All ts -> List.iter visit ts
    | Diagonal v -> verbs:=v.base:: !verbs
    | Related (matrix,_,t) ->
        incr objects;
        List.iter (fun v -> Derive.consume_work b (String.length v.base);
            verbs:=v.base:: !verbs) matrix;
        visit t
  in
  List.iter (fun c -> visit c.subject;visit c.predicate) claims;
  let atoms=List.sort_uniq compare !atoms and verbs=List.sort_uniq compare !verbs in
  let names=List.filter fixed atoms in
  let k=List.length names and r=List.length verbs in
  (* Above the point limit only the strict inequality matters. *)
  let exponent= !terms + r + 2*r*k in
  let bound = if exponent>5 then point_limit+1
    else min (point_limit+1) (k + 3 * max 1 !objects * (1 lsl exponent)) in
  {atoms;verbs;names;bound}

type fact = Class of Atomic.atom * int | Edge of (string * int * int)
module Facts = Map.Make(struct type t=fact let compare=compare end)
type model = { size:int; owners:(Atomic.atom * int) list; facts:fact list }

(* A structure is checked by ordinary evaluation, without tableau steps. *)
let satisfies b vocab claims m =
  let pay = Derive.consume_work b in
  let point i = 0<=i && i<m.size in
  let rec names required supplied =
    match required,supplied with
    | [],[] -> true
    | a::aa,(c,i)::cs -> pay 4; a=c && point i && names aa cs
    | _ -> false in
  let rec read facts = function
    | [] -> Some facts
    | f::fs ->
        pay (8 + List.length vocab.atoms + List.length vocab.verbs);
        let valid = match f with
          | Class (a,i) -> point i && not (fixed a) && List.mem a vocab.atoms
          | Edge (v,i,j) -> point i && point j && List.mem v vocab.verbs in
        if valid && not (Facts.mem f facts) then read (Facts.add f true facts) fs
        else None in
  m.size>=0 && m.size<=point_limit && m.size<=vocab.bound && names vocab.names m.owners &&
  match read Facts.empty m.facts with
  | None -> false
  | Some facts ->
      (* Index only after validating the exact ordered owner list. *)
      let owners=Atomic.Atoms.of_seq (List.to_seq m.owners) in
      let quantify every guard body =
        let rec loop j =
          pay 1;
          if j=m.size then every
          else if guard j && body j<>every then not every else loop (j+1)
        in loop 0 in
      let rec holds i t =
        pay 4;
        match t with
        | Member a when fixed a -> Atomic.Atoms.find a owners=i
        | Member a -> Facts.mem (Class (a,i)) facts
        | Not t -> not (holds i t)
        | All ts -> List.for_all (holds i) ts
        | Diagonal v -> Facts.mem (Edge (v.base,i,i)) facts
        | Related (matrix,every,t) ->
            quantify every (fun j -> holds j t) (fun j ->
                List.for_all (fun v -> pay 4; Facts.mem (Edge (edge v i j)) facts) matrix)
      in List.for_all (fun c ->
          quantify c.every (fun i -> holds i c.subject) (fun i -> holds i c.predicate)) claims
