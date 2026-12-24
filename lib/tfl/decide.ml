(* The categorical decision (PLAN 1.5) and the TFL⁺ numerical decision
   (PLAN 1.8), ported from engine/tfl.js: the P/Z inconsistency closure for
   the atomic-categorical fragment, the classic cancellation
   display, numericalDecision with the term-matched condition (iii), and the
   argument checker (port-spec §§11–12). *)

open Ast

(* ── Literals ───────────────────────────────────────────────────────────── *)

type lit = { l_name : string; l_singular : bool; pol : bool }

(* Reduce a term to its literal core: an atom under negations, polarity from
   the negation parity; None outside the atomic fragment. *)
let rec core_lit ?(negations = 0) (t : term) : lit option =
  match t with
  | Neg inner -> core_lit ~negations:(negations + 1) inner
  | Atom { name; singular } ->
      Some { l_name = name; l_singular = singular; pol = negations mod 2 = 0 }
  | _ -> None

let atom_key l = (l.l_name, l.l_singular)
let neg_lit l = { l with pol = not l.pol }

(* Certificates expose literals as canonical notation, but inference identity
   stays structural. Concatenating [name ^ "*"] made the legal general name
   ["A*"] indistinguishable from the singular [A*]. *)
let lit_key l =
  (if l.pol then "+" else "-")
  ^ Notation.print_term (Atom { name = l.l_name; singular = l.l_singular })

let is_atomic_prop (p : prop) =
  core_lit (Infer.canon_term p.subject.term) <> None
  && core_lit (Infer.canon_term p.predicate.term) <> None

let is_atomic_categorical props = List.for_all is_atomic_prop props

(* Term-keyed signed counters: both decision procedures accumulate occurrence
   counts and then ask whether everything cancelled. *)
let add_count counts key delta =
  Hashtbl.replace counts key
    ((match Hashtbl.find_opt counts key with Some v -> v | None -> 0) + delta)

let all_zero counts = Hashtbl.fold (fun _ v acc -> acc && v = 0) counts true

(* ── The P/Z cancellation display ───────────────────────────────────────── *)

type cancellation = { particular : prop; universals : (prop * int) list }

(* Flatten a proposition's two sides through negations with sign
   multiplication: each core term with its algebraic sign. *)
let z_occurrences (p : prop) : (string * int) list =
  let out = ref [] in
  let rec flat t sign =
    match t with
    | Neg inner -> flat inner (-sign)
    | t -> out := (Notation.print_term t, sign) :: !out
  in
  flat p.subject.term (if p.subject.sign = Minus then -1 else 1);
  flat p.predicate.term (if p.predicate.sign = Minus then -1 else 1);
  List.rev !out

(* Best-effort certificate decoration: one particular plus re-used universals
   (each 0–3 times) summing to zero per term key. Wild subjects try both
   readings, + first; over 256 combinations, fall back to the all-+ reading.
   The closure verdict stands whether or not a cancellation exists. *)
exception Budget_exhausted

(* PLAN 1.14(d) — a node budget on the re-use search, the one deliberate
   behavioural deviation from the frozen JS reference (uncapped there, where it
   is dev-only and never exposed). The DFS explores 4^u re-use combinations;
   the 2026-07-30 audit measured exact ×4 growth per universal on a *valid*
   14-line input — 26ms at 7, 105ms at 9, 1.9s at 11, ~days at 20. The closure
   decides the verdict before this runs and the cancellation only decorates the
   certificate, so giving up and reporting none is verdict-safe by
   construction. The budget is shared across the whole call (every wild reading
   and every particular). One traversal for nine universals fits, but
   multiple attempts can exhaust the budget even at that size. *)
let cancellation_node_budget = Limits.cancellation_nodes

let find_cancellation (canon_props : prop list) : cancellation option =
  let budget = ref cancellation_node_budget in
  let try_resolved (resolved : prop list) : cancellation option =
    let particulars = List.filter (fun p -> p.subject.sign = Plus) resolved in
    let universals = List.filter (fun p -> p.subject.sign = Minus) resolved in
    let u_occs = Array.of_list (List.map z_occurrences universals) in
    let n_u = Array.length u_occs in
    let rec try_particular = function
      | [] -> None
      | particular :: rest -> (
          let total : (string, int) Hashtbl.t = Hashtbl.create 16 in
          let bump occs k =
            List.iter (fun (key, sign) -> add_count total key (sign * k)) occs
          in
          bump (z_occurrences particular) 1;
          let used = Array.make n_u 0 in
          let rec dfs i =
            decr budget;
            if !budget <= 0 then raise Budget_exhausted;
            if i = n_u then all_zero total
            else
              let found = ref false in
              (try
                 for k = 0 to 3 do
                   if k > 0 then bump u_occs.(i) 1;
                   used.(i) <- k;
                   if dfs (i + 1) then (
                     found := true;
                     raise Exit)
                 done
               with Exit -> ());
              if !found then true
              else (
                bump u_occs.(i) (-3);
                used.(i) <- 0;
                false)
          in
          match dfs 0 with
          | true ->
              Some
                {
                  particular;
                  universals =
                    List.mapi (fun i u -> (u, used.(i))) universals
                    |> List.filter (fun (_, times) -> times > 0);
                }
          | false -> try_particular rest)
    in
    try_particular particulars
  in
  let readings =
    List.map
      (fun p ->
        if p.subject.sign = Wild then
          [
            { p with subject = Infer.st Plus p.subject.term };
            { p with subject = Infer.st Minus p.subject.term };
          ]
        else [ p ])
      canon_props
  in
  let combos = List.fold_left (fun n r -> n * List.length r) 1 readings in
  try
    if combos > 256 then try_resolved (List.map List.hd readings)
    else
      let rec walk rs acc =
        match rs with
        | [] -> try_resolved (List.rev acc)
        | r :: rest ->
            List.fold_left
              (fun found reading ->
                match found with
                | Some _ -> found
                | None -> walk rest (reading :: acc))
              None r
      in
      walk readings []
  with Budget_exhausted -> None

(* ── The inconsistency closure ──────────────────────────────────────────── *)

(* Each ID denotes one point after the forced merges, numbered from one.
   Joining a witness to an owner drops the former ID and retains the latter.
   A closed leaf names a point whose units alone contradict the implications. *)
type singleton_refutation =
  | Closed of int
  | Split of int * (int * singleton_refutation) list

type certificate = {
  point : string list;
  clash : (string * string) option;
  cancellation : cancellation option;
  branches : singleton_refutation option;
}

(* An individual with known literals. Preserve insertion order for local
   certificates, which the differential harness compares literally. *)
type pt = { mutable lits : lit list }

let pt_mem budget pt k =
  List.exists
    (fun l ->
      Derive.consume_work budget 1;
      k = l)
    pt.lits

let pt_add budget pt k =
  if not (pt_mem budget pt k) then pt.lits <- pt.lits @ [ k ]

let positive_name k =
  k.pol && (k.l_singular || Infer.is_proterm_name k.l_name)

(* Unit propagation and complete case splits for one individual. For
   example, B is forced by {¬B→¬A, ¬A→B} without any initial units.
   Both orientations are in the implication list. At a satisfying leaf,
   any unmentioned predicate can be interpreted as false. *)
let assignment budget implications =
  let width = List.length implications in
  let rec solve units =
    Derive.consume_work budget 1;
    let assigned = Hashtbl.create ~random:false 16 in
    let pending = ref units and ok = ref true in
    while !ok && !pending <> [] do
      Derive.consume_work budget 1;
      match !pending with
      | [] -> assert false
      | k :: rest -> (
          pending := rest;
          match Hashtbl.find_opt assigned (atom_key k) with
          | Some pol -> if pol <> k.pol then ok := false
          | None ->
              Hashtbl.add assigned (atom_key k) k.pol;
              Derive.consume_work budget width;
              List.iter
                (fun (from_, to_) ->
                  if from_ = k then pending := to_ :: !pending)
                implications)
    done;
    if not !ok then None
    else (
      Derive.consume_work budget (width + Hashtbl.length assigned);
      let known =
        Hashtbl.fold
          (fun (l_name, l_singular) pol acc -> { l_name; l_singular; pol } :: acc)
          assigned []
      in
      match List.find_opt
              (fun (k, _) -> not (Hashtbl.mem assigned (atom_key k)))
              implications with
      | None -> Some known
      | Some (k, _) -> (
          match solve (k :: known) with
          | Some _ as model -> model
          | None -> solve (neg_lit k :: known)))
  in
  solve

type closure = Clash of certificate | Model of lit list list

(* Every positive name belongs to exactly one current point. A point
   that cannot deny all other names must coincide with some other owner.
   Try each such owner, including when the point itself owns a name.
   Joining strictly reduces the number of points. Never mutate siblings. *)
let joint_assignment budget solve names points =
  (* Reserve space for a split or a closed case before expanding it.
     With at most 1,025 propositions and two names per proposition,
     point IDs occupy at most four digits on the guarded interfaces.
     Each node and each enclosing owner field fits in 64 JSON bytes. *)
  let branch_cost = 64 in
  let rec search points =
    Derive.consume_work budget branch_cost;
    let rec separate model = function
      | [] -> Ok (List.rev model)
      | (id, point) :: rest -> (
          let absent =
            List.filter_map
              (fun name ->
                if pt_mem budget point name then None else Some (neg_lit name))
              names
          in
          match solve (absent @ point.lits) with
          | Some values -> separate (values :: model) rest
          | None ->
              if absent = [] || Option.is_none (solve point.lits) then
                Error (Closed id)
              else try_owners id point [] points)
    and try_owners id point failed = function
      | [] ->
          assert (failed <> []);
          Error (Split (id, List.rev failed))
      | (owner, target) :: rest ->
          Derive.consume_work budget (1 + List.length target.lits);
          if owner = id || not (List.exists positive_name target.lits) then
            try_owners id point failed rest
          else (
            Derive.consume_work budget
              (branch_cost + List.length points + List.length point.lits);
            let joined = { lits = point.lits @ target.lits } in
            if Option.is_none (solve joined.lits) then
              try_owners id point ((owner, Closed owner) :: failed) rest
            else
              let next =
                List.filter_map
                  (fun (i, p) ->
                    if i = id then None
                    else Some (i, if i = owner then joined else p))
                  points
              in
              match search next with
              | Ok _ as model -> model
              | Error reason -> try_owners id point ((owner, reason) :: failed) rest)
    in
    separate [] points
  in
  search (List.mapi (fun i point -> (i + 1, point)) points)

(* Keep the point number available for replay. The legacy display builds
   literal strings and optional cancellation only after the search. *)
let search_closure budget (props : prop list) =
  let add = pt_add budget and mem = pt_mem budget in
  List.iter Infer.validate_prop props;
  if not (is_atomic_categorical props)
     || List.exists (fun p -> p.subject.level <> 0) props
  then
    Infer.engine_error
      "the inconsistency check requires a level-zero atomic-categorical set";
  List.iter (fun p -> Derive.consume_work budget (Derive.prop_work p)) props;
  let canon = List.map Infer.canon_prop props in

  (* The order of both points and literals is observable in a certificate.
     Collect in reverse, then put all name points after the particulars. *)
  let collect () =
    let implications = ref [] and witnesses = ref [] and names = { lits = [] } in
    let literal t =
      match core_lit t with
      | Some l -> l
      | None -> assert false (* atomic by the check above *)
    in
    let remember l =
      let name = { l with pol = true } in
      if positive_name name then add names name
    in
    List.iter
      (fun p ->
        let s = literal p.subject.term and q = literal p.predicate.term in
        let q = if p.predicate.sign = Minus then neg_lit q else q in
        if p.subject.sign <> Plus then
          implications := (neg_lit q, neg_lit s) :: (s, q) :: !implications;
        if p.subject.sign <> Minus then (
          let witness = { lits = [] } in
          add witness s;
          add witness q;
          witnesses := witness :: !witnesses);
        remember s;
        remember q)
      canon;
    let owners = List.map (fun name -> { lits = [ name ] }) names.lits in
    (List.rev !implications, List.rev_append !witnesses owners, names.lits)
  in
  let implications, points, names = collect () in
  let solve = assignment budget implications in
  let impossible units = Option.is_none (solve units) in

  (* Merge only the first sharing pair on each pass. Newly combined
     requirements can force another name before the next pair is chosen. *)
  let merge_first points =
    let rec find_pair i = function
      | [] -> None
      | point :: rest ->
          let rec partner j = function
            | [] -> find_pair (i + 1) rest
            | other :: tail ->
                Derive.consume_work budget (1 + List.length point.lits);
                if List.exists (fun k -> positive_name k && mem other k) point.lits
                then (
                  List.iter (add point) other.lits;
                  Some (List.filteri (fun index _ -> index <> j) points))
                else partner (j + 1) tail
          in
          partner (i + 1) rest
    in
    find_pair 0 points
  in
  let rec force_names points =
    let changed = ref false in
    List.iter
      (fun point ->
        List.iter
          (fun name ->
            if not (mem point name) && impossible (neg_lit name :: point.lits)
            then (
              add point name;
              changed := true))
          names)
      points;
    match merge_first points with
    | Some merged -> force_names merged
    | None -> if !changed then force_names points else points
  in
  let points = force_names points in
  let rec first_clash id = function
    | [] -> Result.map_error (fun tree -> `Joint tree)
              (joint_assignment budget solve names points)
    | point :: rest ->
        if impossible point.lits then Error (`Local (id, point, canon))
        else first_clash (id + 1) rest
  in
  first_clash 1 points

let check_closure ?(max_work = Derive.default_max_work) ?work_budget
    (props : prop list) : closure =
  let budget =
    match work_budget with
    | Some budget -> budget
    | None -> Derive.create_work_budget ~limit:max_work ()
  in
  match search_closure budget props with
  | Ok model -> Model model
  | Error (`Joint branches) ->
      Clash { point = []; clash = None; cancellation = None; branches = Some branches }
  | Error (`Local (_, point, canon)) ->
      let mem = pt_mem budget in
      let clash =
        List.find_opt (fun k -> mem point (neg_lit k)) point.lits
        |> Option.map (fun k -> (lit_key k, lit_key (neg_lit k)))
      in
      Clash
        {
          point = List.map lit_key point.lits;
          clash;
          cancellation = find_cancellation canon;
          branches = None;
        }

let check_inconsistent ?max_work props =
  match check_closure ?max_work props with
  | Clash certificate -> Some certificate
  | Model _ -> None

(* ── The numerical decision (TFL⁺, PLAN 1.8) ────────────────────────────── *)

let rec term_has_level = function
  | Atom _ -> false
  | Neg t -> term_has_level t
  | Compound elements -> List.exists signed_term_has_level elements
  | Rel { head; objects } ->
      term_has_level head || List.exists signed_term_has_level objects
  | PropTerm (Inner_prop p) -> has_level p
  | PropTerm (Inner_term t) -> term_has_level t

and signed_term_has_level (st : signed_term) =
  st.level <> 0 || term_has_level st.term

and has_level (p : prop) =
  signed_term_has_level p.subject || signed_term_has_level p.predicate

type numerical_decision = {
  n_valid : bool;
  sum : bool; (* condition (i): premises sum algebraically to the conclusion *)
  n_particular : bool; (* condition (ii): particular counts match *)
  level_ok : bool; (* condition (iii): term-matched level licensing *)
  carried_level : int;
  conclusion_level : int;
  particular_premises : int;
  particular_conclusions : int;
}

(* A categorical side's algebraic coefficient: the occurrence sign times the
   term's own negation parity (so +(−P) counts as −P). Atomic by contract. *)
let side_coeff (st : signed_term) : (string * bool) * int =
  match core_lit st.term with
  | Some lit ->
      let occ = if st.sign = Minus then -1 else 1 in
      (atom_key lit, occ * if lit.pol then 1 else -1)
  | None -> Infer.engine_error "numerical sides must be atomic"

(* Castro-Manzano et al. 2018 §5, with the term-matched condition (iii): a
   conclusion's nonzero level must be licensed by a premise whose own subject
   IS the conclusion's subject term — an intermediate quantity is carried by
   the term it quantifies, so a level riding the middle term licenses
   nothing (port-spec §12; verified against the paper's Tables 9–13). *)
let numerical_decision (premises : prop list) (conclusion : prop) :
    numerical_decision =
  let all = premises @ [ conclusion ] in
  List.iter Infer.validate_prop all;
  if not (is_atomic_categorical all) then
    Infer.engine_error
      "quantity levels are supported only in categorical (atomic) syllogisms";
  List.iter
    (fun p ->
      if p.subject.sign = Wild then
        Infer.engine_error
          "a wild ± subject has no quantity-level reading; use + (particular) \
           or − (universal)")
    all;
  (* (i) the algebraic sum of the premises equals the conclusion. *)
  let coeff : (string * bool, int) Hashtbl.t = Hashtbl.create 16 in
  let bump st factor =
    let key, c = side_coeff st in
    add_count coeff key (factor * c)
  in
  List.iter
    (fun p ->
      bump p.subject 1;
      bump p.predicate 1)
    premises;
  bump conclusion.subject (-1);
  bump conclusion.predicate (-1);
  let sum = all_zero coeff in
  (* (ii) the particular counts match. *)
  let particular_premises =
    List.length (List.filter (fun p -> p.subject.sign = Plus) premises)
  in
  let particular_conclusions =
    if conclusion.subject.sign = Plus then 1 else 0
  in
  let n_particular = particular_premises = particular_conclusions in
  (* (iii) the term-matched level condition. *)
  let c_sub_key = Infer.term_key conclusion.subject.term in
  let carried_level =
    List.fold_left
      (fun acc p ->
        if p.subject.sign = Plus && Infer.term_key p.subject.term = c_sub_key
        then max acc p.subject.level
        else acc)
      0 premises
  in
  let conclusion_level = conclusion.subject.level in
  let level_ok = conclusion_level <= carried_level in
  {
    n_valid = sum && n_particular && level_ok;
    sum;
    n_particular;
    level_ok;
    carried_level;
    conclusion_level;
    particular_premises;
    particular_conclusions;
  }

(* ── The argument checker ───────────────────────────────────────────────── *)

type verdict = Valid | Invalid | Contradicted | Unknown
type meth = PZ | Derivation | Indirect | Numerical

type result = {
  verdict : verdict;
  meth : meth;
  certificate : certificate option;
  proof : Derive.proof option;
  decision : numerical_decision option;
}

let check_argument ?max_lines ?(max_work = Derive.default_max_work) ?work_budget ?slack
    (premises : prop list) (conclusion : prop) : result =
  List.iter Infer.validate_prop premises;
  Infer.validate_prop conclusion;
  if List.exists has_level (premises @ [ conclusion ]) then
    (* Numerical fragment: any nonzero level routes to the decision method. *)
    let d = numerical_decision premises conclusion in
    (* PLAN 5.3, Kyle's decision 2026-08-02: a failed numerical decision is
       `Unknown`, never `Invalid`.

       The three conditions are a *sound but incomplete* rule set, and
       Pratt-Hartmann (2009, 2013) proves no finite syllogistic rule set can be
       complete for the numerically definite syllogistic — so inferences this
       cannot derive necessarily exist. Asserting `Invalid` for them is a wrong
       verdict, not a missing one. Witness: `+S^2+P ; +S^2+Q ⊢ +P+Q` — two
       strict majorities of one set must intersect, so it is valid, and
       condition (ii) rejects it for having two particular premises against one
       particular conclusion.

       This is the same boundary the rest of the engine already respects, and
       `Unknown ≠ Invalid` is documented in the 3.1 interface for exactly this
       reason. The cost is real and deliberate: **this layer can now certify
       validity and can never assert invalidity**, so genuinely invalid
       leveled arguments (most does not convert; many does not license most)
       come back `Unknown` too. Recovering that needs an actual decision
       procedure — `Sat(Syl+Num)` is NP-complete, so integer reasoning would
       give real verdicts — rather than more rules, which provably cannot
       suffice. Documented deviation from the frozen JS reference, normalized
       in the differential harness. *)
    {
      verdict = (if d.n_valid then Valid else Unknown);
      meth = Numerical;
      certificate = None;
      proof = None;
      decision = Some d;
    }
  else
    let counterclaim = premises @ [ Infer.contradictory conclusion ] in
    if is_atomic_categorical counterclaim then
      match check_closure ~max_work ?work_budget counterclaim with
      | Clash certificate ->
          {
            verdict = Valid;
            meth = PZ;
            certificate = Some certificate;
            proof = None;
            decision = None;
          }
      | Model _ ->
          {
            verdict = Invalid;
            meth = PZ;
            certificate = None;
            proof = None;
            decision = None;
          }
    else
      let work_budget =
        match work_budget with
        | Some budget -> budget
        | None -> Derive.create_work_budget ~limit:max_work ()
      in
      let proof =
        Derive.derive ?max_lines ~work_budget ?slack premises conclusion
      in
      if proof.found then
        {
          verdict = Valid;
          meth = Derivation;
          certificate = None;
          proof = Some proof;
          decision = None;
        }
      else
        let indirect =
          Derive.indirect_proof ?max_lines ~work_budget ?slack premises
            conclusion
        in
        if indirect.found then
          {
            verdict = Valid;
            meth = Indirect;
            certificate = None;
            proof = Some indirect;
            decision = None;
          }
        else
          let refutation =
            Derive.derive ?max_lines ~work_budget ?slack premises
              (Infer.contradictory conclusion)
          in
          if refutation.found then
            {
              verdict = Contradicted;
              meth = Derivation;
              certificate = None;
              proof = Some refutation;
              decision = None;
            }
          else
            let indirect_ref =
              Derive.indirect_proof ?max_lines ~work_budget ?slack premises
                (Infer.contradictory conclusion)
            in
            if indirect_ref.found then
              {
                verdict = Contradicted;
                meth = Indirect;
                certificate = None;
                proof = Some indirect_ref;
                decision = None;
              }
            else
              {
                verdict = Unknown;
                meth = Derivation;
                certificate = None;
                proof = None;
                decision = None;
              }
