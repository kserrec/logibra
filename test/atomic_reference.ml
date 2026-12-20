(* Exhaustive reference for Step 6.3. Only the syntax tree is shared with
   the engine. In particular, evaluate the goal itself and require it to be
   false. Never call the engine's normalization or contradictory operation. *)

open Tfl.Ast

type policy = Allow_empty | Nonempty
type refusal = Unmodeled | Cap_exceeded | Overflow

(* The key is the complete Atom, including its singular flag. Positions of
   names are independent choices. A predicate is a subset of the domain. *)
type model = {
  size : int;
  names : (term * int) list;
  predicates : (term * int) list;
}

type report = {
  policy : policy;
  name_count : int;
  requirements : int;
  bound : int;
  examined : int;
  satisfying : int;
  first : model option;
}

exception Refuse of refusal

let rec atom = function
  | Atom _ as a -> a
  | Neg inner -> atom inner
  | Compound _ | Rel _ | PropTerm _ -> raise (Refuse Unmodeled)

let fixed = function
  | Atom { name; singular } -> singular || String.ends_with ~suffix:"'" name
  | _ -> false

let symbols p =
  if p.subject.level <> 0 || p.predicate.level <> 0
     || p.predicate.sign = Wild
     || (p.subject.sign = Wild && not (fixed p.subject.term))
  then raise (Refuse Unmodeled);
  [ atom p.subject.term; atom p.predicate.term ]

let holds m p =
  let rec member x = function
    | Neg t -> not (member x t)
    | Atom _ as t when fixed t -> List.assoc t m.names = x
    | Atom _ as t -> List.assoc t m.predicates land (1 lsl x) <> 0
    | _ -> raise (Refuse Unmodeled)
  in
  (* A wild subject is a denoting singleton, so the universal and
     existential readings agree. Use the universal one here. *)
  let universal = p.subject.sign <> Plus in
  let rec scan x =
    if x = m.size then universal
    else if not (member x p.subject.term) then scan (x + 1)
    else
      let hit = member x p.predicate.term = (p.predicate.sign = Plus) in
      if hit = universal then scan (x + 1) else hit
  in
  scan 0

let add a b =
  if a > max_int - b then raise (Refuse Overflow);
  a + b

let multiply a b =
  if b <> 0 && a > max_int / b then raise (Refuse Overflow);
  a * b

let subsets n =
  if n >= Sys.int_size - 1 then raise (Refuse Overflow);
  1 lsl n

(* Count n^k times (2^n)^p without floating point, including 0^0 = 1.
   Refuse before the first model, even if an early witness would suffice. *)
let count ~cap names predicates lo hi =
  let total = ref 0 in
  for n = lo to hi do
    let assignments = List.fold_left (fun acc _ -> multiply acc n) 1 names in
    let all =
      List.fold_left (fun acc _ -> multiply acc (subsets n)) assignments predicates
    in
    total := add !total all;
    if !total > cap then raise (Refuse Cap_exceeded)
  done;
  !total

let rec assign keys choices acc visit =
  match keys with
  | [] -> visit acc
  | key :: rest ->
      for value = 0 to choices - 1 do
        assign rest choices ((key, value) :: acc) visit
      done

(* A model needs at most one representative per name, one witness per
   positive particular and one for a false universal goal. See the proof
   in docs/core-language.md. Extra vocabulary is explicit for comparisons
   that must keep the same denoting names on both sides. *)
let enumerate ?(policy = Allow_empty) ?(vocabulary = []) ?goal ~cap premises =
  try
    let formulas = premises @ Option.to_list goal in
    let names, predicates =
      List.map atom vocabulary @ List.concat_map symbols formulas
      |> List.sort_uniq compare |> List.partition fixed
    in
    let name_count = List.length names in
    let requirements =
      List.fold_left
        (fun acc p -> if p.subject.sign = Plus then add acc 1 else acc)
        (match goal with Some p when p.subject.sign = Minus -> 1 | _ -> 0)
        premises
    in
    let lo = match policy with Allow_empty -> 0 | Nonempty -> 1 in
    let bound = max lo (add name_count requirements) in
    let total = count ~cap names predicates lo bound in
    let examined = ref 0 and satisfying = ref 0 and first = ref None in
    for size = lo to bound do
      let masks = if predicates = [] then 1 else subsets size in
      assign names size [] (fun names ->
          assign predicates masks [] (fun predicates ->
              incr examined;
              let m = { size; names; predicates } in
              if List.for_all (holds m) premises
                 && not (Option.fold ~none:false ~some:(holds m) goal)
              then (
                incr satisfying;
                if !first = None then first := Some m)))
    done;
    assert (!examined = total);
    Ok { policy; name_count; requirements; bound; examined = !examined;
         satisfying = !satisfying; first = !first }
  with Refuse reason -> Error reason
