(* Check a supplied P/Z refutation by implication reachability. There is
   no search for assignments or for a refutation here. The point numbers
   use the same published canonical syntax and order as the producer. *)
open Ast
module Units = Set.Make (Int)

(* A universal contributes two directed edges, including its contrapositive.
   A literal is a signed, one-based atom number. The graph describes one
   arbitrary individual, so an impossible graph still allows an empty domain. *)
let problem budget (vocabulary : Atomic.vocabulary) props =
  let width = List.length vocabulary.atoms in
  Derive.consume_work budget (4 * width + List.length props);
  let edges = Array.make ((2 * width) + 1) [] in
  let fixed = Array.make (width + 1) false in
  let names = ref [] and witnesses = ref [] in
  let rec literal sign = function
    | Neg t -> literal (-sign) t
    | Atom { name; singular } as atom ->
        let id = Atomic.Atoms.find (name, singular) vocabulary.indices in
        if Infer.is_fixed_ref atom && not fixed.(id) then (
          fixed.(id) <- true;
          names := id :: !names);
        sign * id
    | _ -> assert false
  in
  let edge a b = edges.(width + a) <- b :: edges.(width + a) in
  List.iter
    (fun raw ->
      Derive.consume_work budget (Derive.prop_work raw);
      let p = Infer.canon_prop raw in
      let a = literal 1 p.subject.term in
      let b = literal (if p.predicate.sign = Plus then 1 else -1) p.predicate.term in
      if p.subject.sign <> Plus then (edge a b; edge (-b) (-a));
      if p.subject.sign <> Minus then
        witnesses := Units.of_list [ a; b ] :: !witnesses)
    props;
  let names = List.rev !names in
  let initial = List.rev_append !witnesses (List.map Units.singleton names) in
  (edges, fixed, names, initial)

(* Binary clauses are inconsistent iff some literal and its negation are
   mutually reachable. Assuming that the graph itself is consistent, extra
   units are impossible iff their implications include opposite literals.
   Mark visits per check without allocating another graph. *)
let contradiction budget edges =
  let width = Array.length edges / 2 in
  let seen = Array.make (Array.length edges) 0 and stamp = ref 0 in
  let rec visit l =
    Derive.consume_work budget 1;
    if seen.(width - l) = !stamp then true
    else if seen.(width + l) = !stamp then false
    else (
      seen.(width + l) <- !stamp;
      List.exists visit edges.(width + l))
  in
  let clashes units =
    incr stamp;
    Units.exists visit units
  in
  let rec unconditional i =
    i <= width &&
    ((clashes (Units.singleton i) && clashes (Units.singleton (-i)))
     || unconditional (i + 1))
  in
  let impossible = unconditional 1 in
  fun units -> impossible || clashes units

(* Close each point under forced names. A forced name adds no new logical
   constraint, so only a joined point needs another pass. To reconstruct
   the numbering find the lexicographically first pair sharing a name. *)
let points budget fixed names initial impossible =
  let force units =
    List.fold_left
      (fun acc name ->
        Derive.consume_work budget 1;
        if Units.mem name acc || not (impossible (Units.add (-name) acc))
        then acc else Units.add name acc)
      units names
  in
  let rec merge rows =
    Derive.consume_work budget (Array.length fixed + List.length rows);
    let owners = Array.make (Array.length fixed) (-1) in
    let pair = ref None in
    List.iteri
      (fun j units ->
        Units.iter
          (fun id ->
            Derive.consume_work budget 1;
            if id > 0 && fixed.(id) then
              let i = owners.(id) in
              if i < 0 then owners.(id) <- j
              else pair := Some (min (i, j) (Option.value ~default:(i, j) !pair)))
          units)
      rows;
    match !pair with
    | None -> List.mapi (fun i units -> (i + 1, units)) rows
    | Some (i, j) ->
        let other = List.nth rows j in
        List.filteri (fun k _ -> k <> j)
          (List.mapi
             (fun k units -> if k = i then force (Units.union units other) else units)
             rows)
        |> merge
  in
  merge (List.map force initial)

let refutation budget vocabulary props tree =
  let edges, fixed, names, initial = problem budget vocabulary props in
  let impossible = contradiction budget edges in
  let initial = points budget fixed names initial impossible in
  let owns units =
    Units.exists
      (fun id ->
        Derive.consume_work budget 1;
        id > 0 && fixed.(id))
      units
  in
  let rec replay rows tree =
    Derive.consume_work budget (1 + List.length rows);
    match tree with
    | Decide.Closed id ->
        Option.fold ~none:false ~some:impossible (List.assoc_opt id rows)
    | Decide.Split (id, branches) -> (
        match List.assoc_opt id rows with
        | None -> false
        | Some units ->
            (* A split is justified only when a separate individual is
               impossible. Cover every other owner exactly once in order. *)
            Derive.consume_work budget (List.length names);
            let alone =
              List.fold_left
                (fun set name ->
                  if Units.mem name units then set else Units.add (-name) set)
                units names
            in
            let others = List.remove_assoc id rows in
            let targets = List.filter (fun (_, u) -> owns u) others in
            let rec all targets branches =
              match (targets, branches) with
              | [], [] -> true
              | (owner, target) :: rest, (j, reason) :: tail when owner = j ->
                  Derive.consume_work budget
                    (List.length others + Units.cardinal units + Units.cardinal target);
                  let joined = (j, Units.union units target) in
                  let next = List.map (fun ((k, _) as row) -> if k = j then joined else row) others in
                  replay next reason && all rest tail
              | _ -> false
            in
            not (impossible units) && impossible alone
            && targets <> [] && all targets branches)
  in
  replay initial tree

(* Bound externally supplied rows before measuring or traversing them in
   the model evaluator. A generated model has at most one point per name
   and one per formula, including the optional extra formula. *)
let model budget (vocabulary : Atomic.vocabulary) premises goal rows =
  let rec within limit = function
    | [] -> true
    | _ :: tail ->
        Derive.consume_work budget 1;
        limit > 0 && within (limit - 1) tail
  in
  let width = List.length vocabulary.atoms in
  within (width + List.length premises + 1) rows
  && List.for_all (within width) rows
  && Atomic.satisfies budget vocabulary rows premises goal

let verify budget vocabulary premises query denial answer =
  let open Answer_policy in
  let model = model budget vocabulary premises in
  let side assumption truth = function
    | Model rows -> model (Some (query, truth)) rows
    | Closed tree -> refutation budget vocabulary (premises @ [ assumption ]) tree
  in
  match answer with
  | Inconsistent tree -> refutation budget vocabulary premises tree
  | Compared { base; positive; negative } ->
      model None base && side denial false positive && side query true negative
