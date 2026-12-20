open Ast
open Answer_policy
module Ids = Set.Make (Int)

let profile = "signed-terms-0.1"
let unsupported = profile ^ " requires level-zero unary terms, complements and signed intersections"
let pay = Derive.consume_work

type local = Fails of int | Cases of int * local * local
type proof =
  | Impossible of int * local
  | Join of int * local * (int * proof) list

type check = (Atomic.model, proof) Answer_policy.check
type answer = (Atomic.model, proof) Answer_policy.answer

exception Outside

(* Check the original syntax, including terms under a minus and names
   occurring only inside an empty class. *)
let fold_term f =
  let rec term acc = function
    | Atom { name; singular } -> f acc (name, singular)
    | Neg t -> term acc t
    | Compound (_ :: _ :: _ as parts) ->
        List.fold_left
          (fun acc part ->
            if part.sign = Wild || part.level <> 0 then raise Outside;
            term acc part.term)
          acc parts
    | Compound _ | Rel _ | PropTerm _ -> raise Outside
  in
  term

let fold_atoms f acc p =
  let term = fold_term f in
  if p.subject.level <> 0 || p.predicate.level <> 0 || p.predicate.sign = Wild
     || (p.subject.sign = Wild && not (Infer.is_fixed_ref p.subject.term))
  then raise Outside;
  term (term acc p.subject.term) p.predicate.term

(* Compile one occurrence per subterm, without distributing a complement
   over any of its children. A universal is false exactly when its subject
   holds and its signed predicate fails. Wild subjects are singletons. *)
type test = Bit of int | Not of test | All of test list
type requirement = int * test
type point = { id : int; owners : Ids.t; needs : requirement list }
type program = {
  vocabulary : Atomic.vocabulary;
  width : int;
  names : Ids.t;
  universals : requirement list;
  witnesses : point list;
}

let vocabulary program = program.vocabulary

let validate p =
  try fold_atoms (fun () _ -> ()) () p with Outside -> Infer.engine_error unsupported

let validate_predicate s =
  if s.level <> 0 || s.sign = Wild then Infer.engine_error unsupported;
  try fold_term (fun () _ -> ()) () s.term with Outside -> Infer.engine_error unsupported

let unknown program p =
  let note missing key =
    match missing with
    | Some _ -> missing
    | None -> if Atomic.Atoms.mem key program.vocabulary.indices then None else Some key
  in
  try fold_atoms note None p with Outside -> Infer.engine_error unsupported

let require ?(denied = false) budget program number p =
  let rec term t =
    pay budget 1;
    match t with
    | Atom { name; singular } ->
        Bit (Atomic.Atoms.find (name, singular) program.vocabulary.indices)
    | Neg t -> Not (term t)
    | Compound parts -> All (List.map signed parts)
    | Rel _ | PropTerm _ -> assert false
  and signed part =
    let t = term part.term in
    if part.sign = Minus then Not t else t
  in
  (* Preserve both term trees. Denial changes just the outer signs. *)
  let s = term p.subject.term and predicate = signed p.predicate in
  let t = if denied then Not predicate else predicate in
  let quantity = if denied then Infer.flip_sign p.subject.sign else p.subject.sign in
  if quantity = Plus then
    let id = program.width + 1 + number in
    let point = { id; owners = Ids.empty; needs = [ (number, All [ s; t ]) ] } in
    { program with witnesses = point :: program.witnesses }
  else
    let condition = Not (All [ s; Not t ]) in
    { program with universals = (number, condition) :: program.universals }

let dictionary budget props =
  let enter keys ((name, _) as key) =
    pay budget (1 + String.length name);
    if Atomic.Atoms.mem key keys then keys
    else (
      pay budget 128;
      Atomic.Atoms.add key () keys)
  in
  let rec collect keys i = function
    | [] ->
        let atoms = Atomic.Atoms.bindings keys |> List.map fst in
        let indices =
          List.mapi (fun i key -> (key, i + 1)) atoms |> List.to_seq |> Atomic.Atoms.of_seq
        in
        Ok { Atomic.atoms; indices }
    | p :: rest ->
        match fold_atoms enter keys p with
        | keys -> collect keys (i + 1) rest
        | exception Outside -> Error i
  in
  collect Atomic.Atoms.empty 0 props

let empty (vocabulary : Atomic.vocabulary) =
  let names =
    Atomic.Atoms.fold
      (fun (name, singular) id names ->
        if Infer.is_fixed_ref (Atom { name; singular }) then Ids.add id names else names)
      vocabulary.indices Ids.empty
  in
  { vocabulary; width = List.length vocabulary.atoms; names;
    universals = []; witnesses = [] }

let compile budget props =
  match dictionary budget props with
  | Error i -> Error i
  | Ok vocabulary ->
      let rec add program i = function
        | [] -> Ok program
        | p :: rest -> add (require budget program i p) (i + 1) rest
      in
      add (empty vocabulary) 1 props

(* Prefer a required literal over a choice between alternatives. For a
   true intersection every child is required. To make it false, only a
   last remaining child is required. Both truth values still get checked
   when producing a refutation. *)
type choice = { atom : int; required : bool }
type value = Known of bool | Need of choice

let prefer pending choice =
  match pending with
  | None -> Some choice
  | Some old when choice.required && not old.required -> Some choice
  | _ -> pending

let rec evaluate budget bit wanted test =
  pay budget 1;
  match test with
  | Bit id -> bit id
  | Not t ->
      (match evaluate budget bit (not wanted) t with
       | Known b -> Known (not b)
       | Need _ as v -> v)
  | All parts ->
      let rec each pending = function
        | [] -> (match pending with None -> Known true | Some choice -> Need choice)
        | t :: rest ->
            match evaluate budget bit wanted t with
            | Known false -> Known false
            | Known true -> each pending rest
            | Need choice ->
                let next =
                  match pending with
                  | Some old when not wanted -> Some { old with required = false }
                  | _ -> prefer pending choice
                in
                each next rest
      in
      each None parts

let local budget program point ~separate =
  pay budget (1 + List.length point.needs);
  let requirements = point.needs @ program.universals in
  let rec solve yes no =
    pay budget 64;
    let bit id =
      if Ids.mem id yes then Known true
      else if Ids.mem id no || (separate && Ids.mem id program.names) then Known false
      else Need { atom = id; required = true }
    in
    let rec scan pending = function
      | [] -> (
          match pending with
          | None -> Ok yes
          | Some { atom = id; _ } ->
              match solve yes (Ids.add id no) with
              | Ok _ as model -> model
              | Error left ->
                  match solve (Ids.add id yes) no with
                  | Ok _ as model -> model
                  | Error right -> Error (Cases (id, left, right)))
      | (number, test) :: rest ->
          pay budget 1;
          match evaluate budget bit true test with
          | Known false -> Error (Fails number)
          | Known true -> scan pending rest
          | Need choice -> scan (prefer pending choice) rest
    in
    scan None requirements
  in
  solve point.owners Ids.empty

(* If separate models exist, their disjoint union works. Otherwise the
   failing point must share some other name. Keep that owner's ID when
   joining. A point with no possible assignment even when all other names
   are free has no viable join, so its local proof suffices. *)
let consistency budget program =
  pay budget (Ids.cardinal program.names + List.length program.witnesses);
  let owners =
    Ids.elements program.names
    |> List.map (fun id -> { id; owners = Ids.singleton id; needs = [] })
  in
  let rec search rows =
    pay budget (64 + List.length rows);
    let rec separate model = function
      | [] -> Model (List.rev model)
      | point :: rest -> (
          match local budget program point ~separate:true with
          | Ok yes ->
              pay budget (4 + (16 * Ids.cardinal yes));
              separate (Ids.elements yes :: model) rest
          | Error reason ->
              let others = List.filter (fun r -> r.id <> point.id) rows in
              let targets = List.filter (fun r -> not (Ids.is_empty r.owners)) others in
              match targets with
              | [] -> Closed (Impossible (point.id, reason))
              | _ ->
                  match local budget program point ~separate:false with
                  | Error proof -> Closed (Impossible (point.id, proof))
                  | Ok _ -> join point reason others [] targets)
    and join point reason others failed = function
      | [] -> Closed (Join (point.id, reason, List.rev failed))
      | target :: rest ->
          pay budget (64 + List.length others + List.length point.needs
                      + Ids.cardinal point.owners + Ids.cardinal target.owners);
          let combined =
            { id = target.id; owners = Ids.union point.owners target.owners;
              needs = point.needs @ target.needs }
          in
          let rows = List.map (fun r -> if r.id = target.id then combined else r) others in
          match search rows with
          | Model _ as model -> model
          | Closed proof -> join point reason others ((target.id, proof) :: failed) rest
    in
    separate [] rows
  in
  search (List.rev_append program.witnesses owners)

let ask budget program query =
  if unknown program query <> None then Infer.engine_error "Unknown signed query atom";
  let check = function
    | Base -> program
    | With_query -> require budget program 0 query
    | With_denial -> require ~denied:true budget program 0 query
  in
  Answer_policy.decide (fun side -> Ok (consistency budget (check side))) |> Result.get_ok

let prepare_disagreement budget left right =
  match dictionary budget [ left; right ] with
  | Error _ -> Infer.engine_error unsupported
  | Ok vocabulary ->
      let base = empty vocabulary in
      let direction a b =
        let program = require budget base 1 a in
        consistency budget (require ~denied:true budget program 0 b)
      in
      let both () =
        let forward = direction left right in
        (forward, direction right left)
      in
      (vocabulary, both)

let disagreement budget left right =
  let vocabulary, both = prepare_disagreement budget left right in
  let forward, reverse = both () in
  (vocabulary, forward, reverse)
