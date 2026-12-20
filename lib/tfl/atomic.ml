(* The atomic-0.1 profile. Admission looks at the original syntax, before
   any normalization could erase levels. A key includes the singular flag. *)
open Ast

type atom = string * bool
module Atoms = Map.Make (struct
  type t = atom
  let compare = compare
end)

type vocabulary = { atoms : atom list; indices : int Atoms.t }

let keys (p : prop) =
  if p.subject.level <> 0 || p.predicate.level <> 0 then None
  else
    match (Decide.core_lit p.subject.term, Decide.core_lit p.predicate.term) with
    | Some s, Some t -> Some (Decide.atom_key s, Decide.atom_key t)
    | _ -> None

(* An ineligible program still compiles for the other operations. Remember
   its first offending statement for the diagnostic on a checked request. *)
let vocabulary props =
  let rec collect index set = function
    | [] ->
        let atoms = List.map fst (Atoms.bindings set) in
        let indices =
          List.mapi (fun i key -> (key, i + 1)) atoms |> List.to_seq |> Atoms.of_seq
        in
        Ok { atoms; indices }
    | p :: rest -> (
        match keys p with
        | None -> Error index
        | Some (a, b) ->
            collect (index + 1) (Atoms.add a () (Atoms.add b () set)) rest)
  in
  collect 0 Atoms.empty props

let unsupported = "atomic-0.1 requires level-zero unary atoms or their complements"

let unknown vocabulary p =
  Infer.validate_prop p;
  match keys p with
  | None -> Infer.engine_error unsupported
  | Some (a, b) ->
      List.find_opt (fun key -> not (Atoms.mem key vocabulary.indices)) [ a; b ]

(* Each individual is a row of strictly increasing, one-based atom IDs.
   An empty row denotes an individual even if no atom is true there. *)
type model = int list list

let encode budget vocabulary rows =
  List.map
    (fun row ->
      (* At most 2,048 IDs per row. Reserve the mapping, sort and output
         before copying any values. Never repeat a name in the matrix. *)
      Derive.consume_work budget (4 + (32 * List.length row));
      List.filter_map
        (fun (l : Decide.lit) ->
          if l.pol then Some (Atoms.find (Decide.atom_key l) vocabulary.indices)
          else None)
        row
      |> List.sort Int.compare)
    rows

(* Check the original propositions, without canonicalization, contraposition
   or the engine's contradictory operation. A countermodel for the positive
   claim must actually falsify the user's question. *)
let satisfies budget vocabulary rows premises question =
  let width = List.length vocabulary.atoms in
  let size = List.length rows in
  Derive.consume_work budget
    (width + (size * (width + 1 + List.length premises)));
  let counts = Array.make (width + 1) 0 in
  let valid = ref true in
  let table =
    List.map
      (fun row ->
        let bits = Bytes.make (width + 1) '\000' in
        let previous = ref 0 in
        List.iter
          (fun id ->
            if id <= !previous || id > width then valid := false
            else (
              previous := id;
              counts.(id) <- counts.(id) + 1;
              Bytes.set bits id '\001'))
          row;
        bits)
      rows
  in
  List.iteri
    (fun i (name, singular) ->
      if Infer.is_fixed_ref (Atom { name; singular }) && counts.(i + 1) <> 1
      then valid := false)
    vocabulary.atoms;
  let rec literal polarity = function
    | Neg t -> literal (not polarity) t
    | Atom { name; singular } ->
        let id = Atoms.find (name, singular) vocabulary.indices in
        fun row -> (Bytes.get row id = '\001') = polarity
    | _ -> assert false
  in
  let holds p =
    let subject = literal true p.subject.term in
    let predicate = literal (p.predicate.sign = Plus) p.predicate.term in
    match p.subject.sign with
    | Plus -> List.exists (fun row -> subject row && predicate row) table
    | Minus | Wild ->
        List.for_all (fun row -> not (subject row) || predicate row) table
  in
  !valid && List.for_all holds premises
  && match question with None -> true | Some (p, truth) -> holds p = truth

let check budget vocabulary premises query denial obligation =
  let open Answer_policy in
  let props, question =
    match obligation with
    | Base -> (premises, None)
    | With_denial -> (premises @ [ denial ], Some (query, false))
    | With_query -> (premises @ [ query ], Some (query, true))
  in
  match Decide.search_closure budget props with
  | Error (`Joint tree) -> Closed tree
  | Error (`Local (id, _, _)) -> Closed (Decide.Closed id)
  | Ok rows ->
      let model = encode budget vocabulary rows in
      if not (satisfies budget vocabulary model premises question) then
        failwith "Invalid atomic model";
      Model model
