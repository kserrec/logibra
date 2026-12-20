(* Exhaustive reference for Steps 6.3 and 7A.2. Only the syntax tree is shared with
   the engine. In particular, evaluate the goal itself and require it to be
   false. Never call the engine's normalization or contradictory operation. *)

open Tfl.Ast

type policy = Allow_empty | Nonempty
type fragment = Literals | Boolean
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
  types_checked : int;
  examined : int;
  satisfying : int;
  first : model option;
}

exception Refuse of refusal

(* Visit even a negative branch or an unreachable conjunct. A hidden name
   still requires an individual and a hidden level still disqualifies the
   whole question. Preserve the literal-only gate for the atomic tests. *)
let rec atoms fragment = function
  | Atom _ as a -> [ a ]
  | Neg inner -> atoms fragment inner
  | Compound (_ :: _ :: _ as members) when fragment = Boolean ->
      List.concat_map
        (fun member ->
          if member.level <> 0 || member.sign = Wild then raise (Refuse Unmodeled);
          atoms fragment member.term)
        members
  | Compound _ | Rel _ | PropTerm _ -> raise (Refuse Unmodeled)

let fixed = function
  | Atom { name; singular } -> singular || String.ends_with ~suffix:"'" name
  | _ -> false

(* Interpret the public sparse rows as subsets in the independent evaluator. *)
let model_of_rows vocabulary rows : model =
  let assignments =
    List.mapi
      (fun i (name, singular) ->
        let key = Tfl.Ast.Atom { name; singular } in
        let points =
          List.mapi (fun j row -> if List.mem (i + 1) row then Some j else None) rows
          |> List.filter_map Fun.id
        in
        (key, points))
      vocabulary
  in
  let names, predicates = List.partition (fun (a, _) -> fixed a) assignments in
  let singleton = function
    | a, [ i ] -> (a, i)
    | _ -> failwith "name does not denote exactly once"
  and bits (a, ps) =
    (a, List.fold_left (fun mask i -> mask lor (1 lsl i)) 0 ps)
  in
  List.iter
    (fun row ->
      Harness.check (row = List.sort_uniq compare row &&
             List.for_all (fun i -> i > 0 && i <= List.length vocabulary) row)
        "malformed model row")
    rows;
  { size = List.length rows; names = List.map singleton names;
    predicates = List.map bits predicates }

let symbols_in fragment p =
  if p.subject.level <> 0 || p.predicate.level <> 0
     || p.predicate.sign = Wild
     || (p.subject.sign = Wild && not (fixed p.subject.term))
  then raise (Refuse Unmodeled);
  atoms fragment p.subject.term @ atoms fragment p.predicate.term

let symbols = symbols_in Literals

let at_point in_atom p =
  let rec member = function
    | Neg t -> not (member t)
    | Atom _ as t -> in_atom t
    | Compound members ->
        List.for_all (fun part -> member part.term = (part.sign = Plus)) members
    | Rel _ | PropTerm _ -> raise (Refuse Unmodeled)
  in
  if member p.subject.term then member p.predicate.term = (p.predicate.sign = Plus)
  else p.subject.sign <> Plus

let holds m p =
  let in_atom x t =
    if fixed t then List.assoc t m.names = x
    else List.assoc t m.predicates land (1 lsl x) <> 0
  in
  (* A wild subject is a denoting singleton, so the universal and
     existential readings agree. Use the universal one here. *)
  let universal = p.subject.sign <> Plus in
  let rec scan x =
    if x = m.size then universal
    else
      let hit = at_point (in_atom x) p in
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

(* At an unnamed point every name is false. If no assignment of the
   predicates there satisfies the universal constraints, all individuals
   are named. A false particular goal contributes one such constraint.
   Wild goals concern a named individual only. *)
let coverage ~cap predicates premises goal =
  let types = subsets (List.length predicates) in
  if types > cap then raise (Refuse Cap_exceeded);
  let universals = List.filter (fun p -> p.subject.sign = Minus) premises in
  let possible = ref false in
  assign predicates 2 [] (fun values ->
      let at = at_point (fun a -> not (fixed a) && List.assoc a values = 1) in
      if List.for_all at universals
         && (match goal with Some p when p.subject.sign = Plus -> not (at p)
                            | _ -> true)
      then possible := true);
  (types, not !possible)

(* A model needs at most one representative per name, one witness per
   positive particular and one for a false universal goal. See the proof
   in docs/core-language.md. Extra vocabulary is explicit for comparisons
   that must keep the same denoting names on both sides. *)
let enumerate ?(fragment = Literals) ?(policy = Allow_empty) ?(vocabulary = []) ?goal
    ?(check_coverage = false) ~cap premises =
  try
    let formulas = premises @ Option.to_list goal in
    let names, predicates =
      List.concat_map (atoms fragment) vocabulary @ List.concat_map (symbols_in fragment) formulas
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
    let types_checked, covered =
      if check_coverage && name_count > 0 && requirements > 0 then
        coverage ~cap predicates premises goal
      else (0, false)
    in
    let bound = if covered then name_count else max lo (add name_count requirements) in
    let total = count ~cap:(cap - types_checked) names predicates lo bound in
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
    Ok { policy; name_count; requirements; bound; types_checked; examined = !examined;
         satisfying = !satisfying; first = !first }
  with Refuse reason -> Error reason
