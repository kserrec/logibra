open Ast
open Answer_policy
module Ids = Set.Make (Int)
let pay = Derive.consume_work

(* Interpret the original terms directly. Unknown membership in a partial
   valuation cannot justify a failed requirement. *)
let rec member budget (vocabulary : Atomic.vocabulary) value = function
  | Atom { name; singular } ->
      pay budget (1 + String.length name);
      value (Atomic.Atoms.find (name, singular) vocabulary.indices)
  | Neg term ->
      pay budget 1;
      Option.map not (member budget vocabulary value term)
  | Compound parts ->
      let rec intersection known = function
        | [] -> if known then Some true else None
        | part :: rest ->
            pay budget 1;
            match member budget vocabulary value part.term with
            | None -> intersection false rest
            | Some b when b = (part.sign = Plus) -> intersection known rest
            | Some _ -> Some false
      in
      intersection true parts
  | Rel _ | PropTerm _ -> assert false

type requirement = { prop : prop; truth : bool; witness : bool }

let requirement prop truth =
  let witness =
    match prop.subject.sign with
    | Plus -> truth
    | Minus -> not truth
    | Wild -> false
  in
  { prop; truth; witness }

(* A witness fails if either part is known to fail. A universal fails
   only at a member of its subject that violates its predicate. *)
let violates budget vocabulary value r =
  let subject = member budget vocabulary value r.prop.subject.term in
  let predicate = r.prop.predicate in
  let wrong =
    member budget vocabulary value predicate.term
    = Some ((predicate.sign = Plus) <> r.truth)
  in
  if r.witness then subject = Some false || wrong else subject = Some true && wrong

let check_points budget fixed count rows check =
  let width = Array.length fixed - 1 in
  let named = Array.make (width + 1) false in
  let rec row last yes = function
    | [] -> Some yes
    | id :: rest ->
        pay budget 1;
        if id <= last || id > width || named.(id) then None
        else (
          named.(id) <- fixed.(id);
          row id (Ids.add id yes) rest)
  in
  let rec read left acc = function
    | [] -> Some acc
    | _ when left = 0 -> None
    | ids :: rest ->
        pay budget 1;
        match row 0 Ids.empty ids with
        | None -> None
        | Some yes -> read (left - 1) (yes :: acc) rest
  in
  match read (width + count) [] rows with
  | None -> false
  | Some points -> named = fixed && check points

let holds budget vocabulary points r =
  let at yes = not (violates budget vocabulary (fun id -> Some (Ids.mem id yes)) r) in
  if r.witness then List.exists at points else List.for_all at points

let model budget vocabulary fixed requirements rows =
  check_points budget fixed (Array.length requirements) rows (fun points ->
      Array.for_all (function None -> true | Some r -> holds budget vocabulary points r)
        requirements)

let fixed_names (vocabulary : Atomic.vocabulary) width =
  let fixed = Array.make (width + 1) false in
  List.iteri (fun i (name, singular) ->
      fixed.(i + 1) <- Infer.is_fixed_ref (Atom { name; singular })) vocabulary.atoms;
  fixed

(* Both replay paths reserve one requirement slot for the optional
   assumption. Reusing an index still incurs the full preparation cost. *)
let preparation_cost width premise_count = 3 * width + premise_count + 1

(* A rule round can check many different models of exactly the same
   premises. Resolve atomic operands once, retaining source order, polarity
   and the cost of visiting both terms. Compound terms use the tree checker. *)
type indexed_requirement =
  | Pair of { subject:int; predicate:int; positive:bool; witness:bool; cost:int }
  | Tree of requirement
type model_index = {
  vocabulary : Atomic.vocabulary;
  fixed : bool array;
  tests : indexed_requirement array;
  preparation : int;
}

let indexed_points budget index rows =
  check_points budget index.fixed (Array.length index.tests + 1) rows (fun points ->
      Array.for_all (function
          | Tree r -> holds budget index.vocabulary points r
          | Pair p ->
              let at yes =
                pay budget p.cost;
                let subject = Ids.mem p.subject yes in
                let predicate = Ids.mem p.predicate yes = p.positive in
                if p.witness then subject && predicate else not subject || predicate
              in
              if p.witness then List.exists at points else List.for_all at points)
        index.tests)

let index_model budget (vocabulary : Atomic.vocabulary) premises rows =
  let width = List.length vocabulary.atoms in
  let preparation = preparation_cost width (List.length premises) in
  pay budget preparation;
  let fixed = fixed_names vocabulary width in
  let resolve key = Atomic.Atoms.find key vocabulary.indices in
  let index prop =
    let r = requirement prop true in
    match prop.subject.term, prop.predicate.term with
    | Atom a, Atom b ->
        Pair {subject=resolve (a.name,a.singular); predicate=resolve (b.name,b.singular);
              positive=prop.predicate.sign=Plus; witness=r.witness;
              cost=2 + String.length a.name + String.length b.name}
    | _ -> Tree r
  in
  let tests = Array.map index (Array.of_list premises) in
  let indexed = {vocabulary; fixed; tests; preparation} in
  if indexed_points budget indexed rows then Some indexed else None

let check_model budget index rows =
  pay budget index.preparation;
  indexed_points budget index rows

type point = { id : int; names : Ids.t; witnesses : Ids.t }

let refutation budget vocabulary fixed requirements proof =
  let width = Array.length fixed - 1 in
  let points = ref [] in
  for id = width downto 1 do
    if fixed.(id) then
      points := { id; names = Ids.singleton id; witnesses = Ids.empty } :: !points
  done;
  let witness index =
    match requirements.(index) with
    | Some { witness = true; _ } ->
        let id = width + 1 + index in
        points := { id; names = Ids.empty; witnesses = Ids.singleton index } :: !points
    | _ -> ()
  in
  (* The extra assumption comes after all premise occurrences. *)
  witness 0;
  for i = Array.length requirements - 1 downto 1 do witness i done;
  let local point ~separate reason =
    let rec prove yes no reason =
      pay budget 1;
      let value id =
        if Ids.mem id yes then Some true
        else if Ids.mem id no || (separate && fixed.(id)) then Some false
        else None
      in
      match reason with
      | Signed_terms.Fails i ->
          i >= 0 && i < Array.length requirements &&
          (match requirements.(i) with
           | None -> false
           | Some r ->
               (not r.witness || Ids.mem i point.witnesses)
               && violates budget vocabulary value r)
      | Signed_terms.Cases (id, left, right) ->
          id > 0 && id <= width && value id = None
          && prove yes (Ids.add id no) left
          && prove (Ids.add id yes) no right
    in
    prove point.names Ids.empty reason
  in
  let rec follow rows proof =
    pay budget (1 + List.length rows);
    let id = match proof with Signed_terms.Impossible (i, _) | Join (i, _, _) -> i in
    match List.find_opt (fun p -> p.id = id) rows with
    | None -> false
    | Some point ->
        match proof with
        | Impossible (_, reason) -> local point ~separate:false reason
        | Join (_, reason, cases) ->
            let others = List.filter (fun p -> p.id <> id) rows in
            let targets = List.filter (fun p -> not (Ids.is_empty p.names)) others in
            let rec cover targets cases =
              match targets, cases with
              | [], [] -> true
              | target :: rest, (j, child) :: tail when target.id = j ->
                  pay budget (List.length others + Ids.cardinal point.names
                              + Ids.cardinal target.names + Ids.cardinal point.witnesses
                              + Ids.cardinal target.witnesses);
                  let joined =
                    { id = j; names = Ids.union point.names target.names;
                      witnesses = Ids.union point.witnesses target.witnesses }
                  in
                  let next = List.map (fun p -> if p.id = j then joined else p) others in
                  follow next child && cover rest tail
              | _ -> false
            in
            targets <> [] && local point ~separate:true reason && cover targets cases
  in
  follow !points proof

let check budget (vocabulary : Atomic.vocabulary) premises assumption evidence =
  let width = List.length vocabulary.atoms and premise_count = List.length premises in
  pay budget (preparation_cost width premise_count);
  let fixed = fixed_names vocabulary width in
  let requirements = Array.make (premise_count + 1) None in
  requirements.(0) <- Option.map (fun (p, truth) -> requirement p truth) assumption;
  List.iteri (fun i p -> requirements.(i + 1) <- Some (requirement p true)) premises;
  match evidence with
  | Model rows -> model budget vocabulary fixed requirements rows
  | Closed proof -> refutation budget vocabulary fixed requirements proof

let answer budget vocabulary premises query =
  let verify = check budget vocabulary premises in
  function
  | Inconsistent proof -> verify None (Closed proof)
  | Compared { base; positive; negative } ->
      verify None (Model base)
      && verify (Some (query, false)) positive
      && verify (Some (query, true)) negative
