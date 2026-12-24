(* Proof obligations are signed unary formulas and fixed binary facts.
   Keep the original occurrence attached even to a generated assumption. *)
include Existence_syntax
open Answer_policy
open Ast

type origin =
  | Vocabulary of Atomic.atom | Carrier | Required of int | Source of int
  | Subject_import of int | Predicate_import of int
type line = { origin:origin; claim:G.claim }
type 'a branch = { lines:line list; evidence:'a }
type certificate = {
  argument:argument; atoms:Atomic.atom list;
  answer:(G.model branch,G.proof branch list) answer
}
type report = { certificate:certificate; work:int }

let line origin p = {origin;claim=G.classify p}
let dyad s subject t predicate = {subject=Infer.st s subject;predicate=Infer.st t predicate}
let conjunction a b = Compound [Infer.st Plus a; Infer.st Plus b]

let header a =
  (* A tautology mentions every symbol even when it occurs only in the
     question. None of these tautologies puts an outer owner into X. *)
  let anchor k = line (Vocabulary k) (dyad Minus (atom k) Plus (atom k)) in
  let anchors=List.map anchor (a.names @ a.classes) in
  match a.policy with
  | Language_adaptive -> anchors
  | Free ->
      let x=atom existence in
      let top=Neg (conjunction x (Neg x)) in
      line Carrier (dyad Plus top Plus top) :: anchors
  | Model_adaptive _ ->
      List.map (fun r -> line (Required r.number) (dyad Plus r.term Plus r.term))
        a.restrictions @ anchors

let free_claim (p:prop) =
  let restrict s = {s with term=conjunction (atom existence) s.term} in
  match p.subject.sign,p.predicate.term with
  | Wild,Atom {singular=true;_} -> {p with predicate=restrict p.predicate}
  | Wild,_ -> p
  | (Plus|Minus),_ -> {p with subject=restrict p.subject}

let commitment origin t condition =
  let positive t = line origin (dyad Plus t Plus t) in
  let negative t = line origin (dyad Minus t Minus t) in
  match condition with
  | Unspecified -> []
  | Inhabited -> [positive (base t)]
  | Empty -> [negative (base t)]
  | Complement_inhabited -> [positive (Neg (base t))]
  | Complement_empty -> [negative (Neg (base t))]

(* Each field contributes either one conjunction or one alternative
   per denied conjunct. Only the question changes sides. *)
let alternatives policy ~deny s =
  let body=if policy=Free then free_claim s.prop else s.prop in
  let assertion=line (Source s.id) body in
  let denied,conjuncts = match s.written with
    | Plain _ -> deny,[assertion]
    | Imported f ->
        let subject=commitment (Subject_import s.id) body.subject.term f.subject_import in
        let predicate=commitment (Predicate_import s.id) body.predicate.term f.predicate_import in
        f.denied<>deny,subject @ predicate @ [assertion] in
  if denied then List.map (fun x -> [{x with claim=G.deny x.claim}]) conjuncts
  else [conjuncts]

let field_choices a side =
  let choices=alternatives a.policy in
  let extra=match side with
    | Base -> []
    | With_query | With_denial -> [choices ~deny:(side=With_denial) a.goal] in
  List.map (choices ~deny:false) a.premises @ extra

(* Only search and refutation replay visit the product. A refutation
   must close every path in the same order, including repeated fields. *)
let branches b a side visit =
  let rec walk acc = function
    | [] ->
        pay b (64 * List.length acc);
        visit (List.rev acc)
    | options::rest ->
        List.find_map (fun lines ->
            pay b 64;
            walk (List.rev_append lines acc) rest) options in
  walk (List.rev (header a)) (field_choices a side)

(* A model supplies its own path. An asserted field has a single block,
   and each alternative of a denial is one line with a distinct origin.
   A matching prefix therefore never needs to be reconsidered. *)
let matches_path b a side lines =
  let rec consume actual = function
    | [] -> Some actual
    | x::xs ->
        match actual with
        | y::ys when x=y -> pay b 64; consume ys xs
        | _ -> None in
  let rec check remaining = function
    | [] -> remaining=[]
    | options::rest ->
        pay b 64;
        match List.find_map (consume remaining) options with
        | None -> false
        | Some suffix -> check suffix rest in
  match consume lines (header a) with
  | None -> false
  | Some remaining -> check remaining (field_choices a side)

let problem b a lines =
  G.compile ~declared:a.relations b (List.map (fun x -> x.claim) lines)

(* Convert row IDs only after Ground_terms has validated the model.
   Interpret the original statements a second time on those coordinates. *)
let satisfies b a atoms side (model:G.model) =
  let keys=Array.of_list atoms in
  let owners=ref [] and members=ref [] in
  List.iteri (fun i row ->
      pay b 8;
      List.iter (fun id ->
          let key=keys.(id-1) in
          pay b (32 + String.length (fst key));
          let acc=if snd key then owners else members in
          acc:=(key,i):: !acc) row) model.rows;
  let m=index b a {size=List.length model.rows;owners= !owners;
                   members= !members;tuples=model.tuples} in
  List.for_all (holds b a.policy m) a.premises &&
  match side with
  | Base -> true
  | With_query -> holds b a.policy m a.goal
  | With_denial -> not (holds b a.policy m a.goal)

let solve b a side =
  let excluded=ref [] in
  let candidate lines =
    match G.consistency b (problem b a lines) with
    | Model evidence -> Some {lines;evidence}
    | Closed evidence ->
        excluded:={lines;evidence}:: !excluded;
        None in
  match branches b a side candidate with
  | Some w -> Ok (Model w)
  | None -> Ok (Closed (List.rev !excluded))

let atoms a = List.sort compare (a.names @ a.classes)

(* A saved set has a canonical order, independent of insertion history. *)
let same_argument a other =
  G.Relations.equal a.relations other.relations &&
  a={other with relations=a.relations}

let replay b a c =
  let check side value =
    let verify lines = G.verify_consistency b (problem b a lines) in
    match value with
    | Model w ->
        matches_path b a side w.lines &&
        verify w.lines (Model w.evidence) && satisfies b a c.atoms side w.evidence
    | Closed proofs ->
        let remaining=ref proofs in
        let failed=branches b a side (fun lines ->
            match !remaining with
            | p::rest when p.lines=lines && verify lines (Closed p.evidence) ->
                remaining:=rest; None
            | _ -> Some ()) in
        failed=None && !remaining=[] in
  same_argument a c.argument && atoms a=c.atoms &&
  match c.answer with
  | Inconsistent p -> check Base (Closed p)
  | Compared {base;positive;negative} ->
      check Base (Model base) && check With_denial positive && check With_query negative

let ask ?max_work ~policy ~premises ~goal () =
  run ?max_work ~policy ~premises ~goal (fun b argument ->
      let answer=Result.get_ok (decide (solve b argument)) in
      let certificate={argument;atoms=atoms argument;answer} in
      if not (replay b argument certificate) then failwith "Existence evidence failed replay";
      {certificate;work=b.limit-b.remaining})

let verify ?max_work ~policy ~premises ~goal certificate =
  run ?max_work ~policy ~premises ~goal (fun b argument -> replay b argument certificate)
