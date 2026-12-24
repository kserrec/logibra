(* Ground relations over named individuals. See docs/named-relations.md.
   Keep source order and role order separate, even after conversion. *)
open Ast
open Answer_policy

let profile = "named-relations-0.1"
let unsupported = profile ^ " requires signed unary claims or fixed binary tuples"
let pay = Derive.consume_work
type relation = string * int
module Relations = Set.Make (struct type t = relation let compare = compare end)
type participant = { key : Atomic.atom; role : int }
type literal = {
  relation : relation;
  participants : participant list;  (* token order *)
  converted : bool;
  present : bool;
}
type claim = Unary of prop | Tuple of literal
let atom (name, singular) = Atom {name; singular}

let plain_base name =
  let cps = Notation.decode name in
  let n = Array.length cps in
  n > 0 && not (Notation.is_subscript_digit cps.(n-1)) && not (Infer.is_proterm_name name)

let head_roles name arity =
  let base, roles = Infer.head_roles name arity in
  if not (plain_base base) then Infer.engine_error unsupported;
  base, roles

let classify p =
  let fail () = Infer.engine_error unsupported in
  if p.subject.level <> 0 || p.predicate.level <> 0 || p.predicate.sign = Wild then fail ();
  let fixed role = function
    | Atom {name; singular} as a when Infer.is_fixed_ref a -> {key = name, singular; role}
    | _ -> fail ()
  in
  let tuple converted subject head objects =
    match head, objects with
    | Atom {name; singular=false}, [{term;level=0;_}] ->
        let base, roles = head_roles name 2 in
        let first = fixed (List.hd roles) subject and second = fixed (List.nth roles 1) term in
        let participants = if converted then [second;first] else [first;second] in
        Tuple {relation = base,2; participants; converted; present = p.predicate.sign = Plus}
    | _ -> fail ()
  in
  match p.subject.term, p.predicate.term with
  | a, Rel {head; objects} -> tuple false a head objects
  | Rel {head; objects}, a when p.subject.sign = p.predicate.sign ->
      tuple true a head objects
  | _ -> Signed_terms.validate p; Unary p

(* The binary profile keeps its original admission test. In a larger
   direct tuple every coordinate is still a fixed atomic participant. *)
let classify_many p =
  match p.predicate.term with
  | Rel {head=Atom {name;singular=false};objects=(_::_::_ as objects)} ->
      let fail () = Infer.engine_error "Expected fixed participants in a tuple of arity 2 to 9" in
      let arity=1+List.length objects in
      if arity>9 || p.predicate.level<>0 || p.predicate.sign=Wild then fail ();
      let base,roles=head_roles name arity in
      let participants=List.map2 (fun role s ->
          match s.term with
          | Atom {name;singular} when s.level=0 && Infer.is_fixed_ref s.term ->
              {key=name,singular;role}
          | _ -> fail ()) roles (p.subject::objects) in
      Tuple {relation=base,arity;participants;converted=false;present=p.predicate.sign=Plus}
  | _ -> classify p

let deny = function
  | Tuple t -> Tuple {t with present = not t.present}
  | Unary p -> Unary {subject = {p.subject with sign = Infer.flip_sign p.subject.sign};
                      predicate = {p.predicate with sign = Infer.flip_sign p.predicate.sign}}

let self key =
  let a = atom key in
  {subject = Infer.st Wild a; predicate = Infer.st Plus a}

(* Preserve premise indices in the unary proof. Each tuple contributes
   a reflexive anchor at its own line, then additional anchors at the end
   for its other participants. A separation is appended after all anchors. *)
type edge = { id : int; literal : literal; keys : Atomic.atom list }
type problem = {
  unary : prop list;
  edges : edge list;
  relations : Relations.t;
  signed : Signed_terms.program;
  vocabulary : Atomic.vocabulary;
}

let edge id literal =
  let keys = List.sort (fun a b -> compare a.role b.role) literal.participants
             |> List.map (fun p -> p.key) in
  {id; literal; keys}

let compile ?(declared=Relations.empty) b claims =
  let edges = ref [] and anchors = ref [] and relations = ref declared in
  let unary = List.mapi (fun i claim ->
      pay b 64;
      match claim with
      | Unary p -> p
      | Tuple t ->
          let base, arity = t.relation in
          pay b (String.length base + 64 * arity);
          let e = edge (i+1) t in
          relations := Relations.add t.relation !relations;
          edges := e :: !edges;
          List.iter (fun key -> anchors := self key :: !anchors) (List.tl e.keys);
          self (List.hd e.keys)) claims in
  let unary = unary @ List.rev !anchors in
  let signed = Signed_terms.compile b unary |> Result.get_ok in
  {unary; signed; vocabulary = Signed_terms.vocabulary signed;
   edges = List.rev !edges; relations = !relations}

let known problem = function
  | Unary p -> Signed_terms.unknown problem.signed p = None
  | Tuple t -> Relations.mem t.relation problem.relations &&
      List.for_all (fun p -> Atomic.Atoms.mem p.key problem.vocabulary.indices) t.participants

type model = { rows : Atomic.model; tuples : (relation * int list) list }
type proof =
  | Classes of Signed_terms.proof
  | Separate of int * int * (int * proof) list

type check = (model,proof) Answer_policy.check
type answer = (model,proof) Answer_policy.answer

(* Coordinates denote zero-based indices into the signed model's rows.
   Store exactly the positive extension, once per distinct tuple. *)
module Tuples = Map.Make (struct type t = relation * int list let compare = compare end)

let extension b vocabulary rows edges =
  let positions = ref Atomic.Atoms.empty in
  let atoms = Array.of_list vocabulary.Atomic.atoms in
  List.iteri (fun i row ->
      List.iter (fun id ->
          pay b 8;
          let key = atoms.(id-1) in
          positions := Atomic.Atoms.add key i !positions) row) rows;
  let rec visit seen = function
    | [] ->
        Ok (Tuples.bindings seen |> List.filter_map (fun (k,e) ->
          if e.literal.present then Some k else None))
    | e::rest ->
        let base, arity = e.literal.relation in
        pay b (64 + String.length base + 32 * arity);
        let tuple = e.literal.relation, List.map (fun k -> Atomic.Atoms.find k !positions) e.keys in
        match Tuples.find_opt tuple seen with
        | Some other when other.literal.present <> e.literal.present ->
            Error (other, e)
        | Some _ -> visit seen rest
        | None -> visit (Tuples.add tuple e seen) rest
  in visit Tuples.empty edges

let alternatives b left right =
  pay b (64 * snd left.literal.relation);
  List.combine left.keys right.keys
  |> List.mapi (fun i (a,c) ->
      if a = c then None
      else Some (i+1, {subject=Infer.st Wild (atom a); predicate=Infer.st Minus (atom c)}))
  |> List.filter_map Fun.id

let with_claim problem claim =
  match claim with
  | None -> problem.unary, problem.edges
  | Some (Unary p) -> problem.unary @ [p], problem.edges
  | Some (Tuple t) -> problem.unary, edge 0 t :: problem.edges

let solve b problem assumption =
  let facts, edges = with_claim problem assumption in
  let rec search facts =
    pay b (64 + List.length facts);
    let signed = if facts == problem.unary then problem.signed
      else Signed_terms.compile b facts |> Result.get_ok in
    match Signed_terms.consistency b signed with
    | Closed proof -> Closed (Classes proof)
    | Model rows ->
        match extension b problem.vocabulary rows edges with
        | Ok tuples -> Model {rows; tuples}
        | Error (left,right) ->
            let rec split failed = function
              | [] -> Closed (Separate (left.id, right.id, List.rev failed))
              | (role,difference)::rest ->
                  pay b (64 + List.length facts);
                  match search (facts @ [difference]) with
                  | Model _ as hit -> hit
                  | Closed proof -> split ((role,proof)::failed) rest
            in split [] (alternatives b left right)
  in search facts

(* Model replay follows source roles directly, independent of the
   solver's sorting and tuple construction. The signed checker has
   already validated all row indices and each name's unique owner. *)
let verify_tuples b vocabulary edges {rows;tuples} =
  let owner = Array.make (List.length vocabulary.Atomic.atoms + 1) (-1) in
  List.iteri (fun i row -> List.iter (fun id -> pay b 1; owner.(id) <- i) row) rows;
  let required = ref Tuples.empty and excluded = ref Tuples.empty in
  List.iter (fun e ->
      let name,arity = e.literal.relation in
      pay b (64 + String.length name + 32 * arity);
      let coords = Array.make arity (-1) in
      List.iter (fun {key;role} ->
          coords.(role-1) <- owner.(Atomic.Atoms.find key vocabulary.indices))
        e.literal.participants;
      let tuple = e.literal.relation, Array.to_list coords in
      let table = if e.literal.present then required else excluded in
      table := Tuples.add tuple () !table) edges;
  Tuples.for_all (fun k () -> not (Tuples.mem k !excluded)) !required
  && List.map fst (Tuples.bindings !required) = tuples

(* Check a supplied tree without solving. Opposite literals of one
   relation justify the split for every model, irrespective of which
   clash a search would have picked. Require each distinct coordinate. *)
let verify ?index b problem assumption evidence =
  let facts, edges = with_claim problem assumption in
  let unary facts result =
    Signed_replay.check b problem.vocabulary facts None result
  in
  let rec closed facts proof =
    pay b (64 + List.length facts + List.length edges);
    match proof with
    | Classes proof -> unary facts (Closed proof)
    | Separate (i,j,branches) ->
        let edge n = List.find_opt (fun e -> e.id = n) edges in
        match edge i, edge j with
        | Some left, Some right when left.literal.relation = right.literal.relation
                                    && left.literal.present <> right.literal.present ->
            let rec cover required supplied =
              match required,supplied with
              | [], [] -> true
              | (role,p)::rest, (r,child)::tail ->
                  role = r && closed (facts @ [p]) child && cover rest tail
              | _ -> false
            in cover (alternatives b left right) branches
        | _ -> false
  in
  match evidence with
  | Closed proof -> closed facts proof
  | Model m ->
      (* A tuple assumption changes only edges. A unary assumption appends
         a premise, so its model needs a fresh source check. *)
      let valid = match index with
        | Some compiled when facts == problem.unary -> Signed_replay.check_model b compiled m.rows
        | _ -> unary facts (Model m.rows)
      in
      valid && verify_tuples b problem.vocabulary edges m

let assumption query = function
  | Base -> None | With_denial -> Some (deny query) | With_query -> Some query

let ask b problem query =
  if not (known problem query) then Infer.engine_error "Unknown ground symbol";
  decide (fun side -> Ok (solve b problem (assumption query side))) |> Result.get_ok

let replay_with index b problem query answer =
  let check side = verify ?index b problem (assumption query side) in
  known problem query &&
  match answer with
  | Inconsistent p -> check Base (Closed p)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let replay b problem = replay_with None b problem

let vocabulary problem = problem.vocabulary
let relations problem = problem.relations
let consistency b problem = solve b problem None
let verify_consistency b problem = verify b problem None

(* Bind the checker and budget to the same round. Never accept an index
   supplied by a proof or reuse it across changed heads. *)
let round_replay ~indexed b problem consistency =
  match indexed,consistency with
  | true,Model m ->
      (match Signed_replay.index_model b problem.vocabulary problem.unary m.rows with
       | Some index when verify_tuples b problem.vocabulary problem.edges m ->
           Some (replay_with (Some index) b problem)
       | _ -> None)
  | _ ->
      if verify_consistency b problem consistency then Some (replay b problem) else None
