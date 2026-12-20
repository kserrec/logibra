(* Written order determines scope. Roles determine tuple coordinates. *)
open Ast
let profile = "polyadic-0.1"
let max_arity = 9
type slot = { role:int; participant:signed_term }
type t = { base:string; slots:slot list; quality:sign }
type source = { text:string; span:Source.span; term:t }

let outside () = Infer.engine_error "Expected a level-zero relation of arity 2 to 9"
let analyze p =
  match p.predicate with
  | {term=Rel {head=Atom {name;singular=false};objects=(_::_ as objects)};
     level=0;sign=(Plus|Minus as quality)} ->
      let arity=1+List.length objects in
      if arity>max_arity then outside ();
      let base,roles=Ground_terms.head_roles name arity in
      let slots=List.map2 (fun role participant ->
          Signed_terms.validate {subject=participant;predicate=Infer.st Plus participant.term};
          {role;participant}) roles (p.subject::objects) in
      {base;slots;quality}
  | _ -> outside ()

let key t = t.base,List.length t.slots
let prop t =
  let name=Infer.make_head_name t.base (List.map (fun s -> s.role) t.slots) in
  let head=Atom {name;singular=false} in
  let subject=(List.hd t.slots).participant in
  let objects=List.map (fun s -> s.participant) (List.tl t.slots) in
  {subject;predicate=Infer.st t.quality (Rel {head;objects})}
let print t = Notation.print_proposition (prop t)

(* Normalizing minus signs, adding a role suffix, or moving a term
   inside a relation can exhaust a bound the original source met. *)
let ( let* ) = Result.bind
let round_trip ?where text span p result =
  let* written=Safe.guard ?where (fun () -> Notation.print_proposition p) in
  match Safe.parse ?where written with
  | Ok q when Ast.prop_eq p q -> Ok result
  | Error {kind=(Resource_limit|Syntactic);_} ->
      Error {(Safe.resource_failure ?where "Generated expression exceeds core byte or depth limits")
             with span=Some span;source_line=Some text}
  | Error e -> Error e
  | Ok _ -> Error (Safe.unexpected ?where (Failure "Expression changed on printing"))

let parse ?where text =
  let* {Source.value;range}=Safe.parse_located ?where text in
  let* term=Safe.guard ?where (fun () -> analyze value)
            |> Result.map_error (Safe.locate text range) in
  let span=Source.span_of_range text range in
  round_trip ?where text span (prop term) {text;span;term}

let nested t =
  let slot s = Printf.sprintf "%s{%d}" (Notation.print_signed_term s.participant) s.role in
  let head=Notation.print_term (Atom {name=t.base;singular=false}) in
  let suffix=List.fold_right (fun s inner -> "(" ^ slot s ^ "+" ^ inner ^ ")")
      (List.tl t.slots) head in
  slot (List.hd t.slots) ^ Notation.print_sign t.quality ^ suffix

(* Association through the indicated role of the verb. It is never
   legitimate to pair the two independent participants with each other. *)
type shift = { original:prop; shifted:prop; paired:int; span:Source.span }
let associate ~paired text =
  let* {Source.value=p;range}=Safe.parse_located text in
  let* shift=Safe.guard (fun () ->
          let reject () = Infer.engine_error "Association requires a matching positive binary pair" in
          let inverse,normal = match p.subject.term,p.predicate.term with
            | Rel _,_ -> true,{subject=p.predicate;predicate=p.subject}
            | _,Rel _ -> false,p
            | _ -> reject () in
          let t=analyze normal in
          let paired_slot=if inverse then List.nth t.slots 1 else List.hd t.slots in
          if paired_slot.role<>paired || List.length t.slots<>2 || t.quality<>Plus ||
             not (List.for_all (fun s -> s.participant.sign=Plus) t.slots) then reject ();
          let exchanged=prop {t with slots=List.rev t.slots} in
          let shifted=if inverse then exchanged
            else {subject=exchanged.predicate;predicate=exchanged.subject} in
          {original=p;shifted;paired;span=Source.span_of_range text range})
      |> Result.map_error (Safe.locate text range) in
  round_trip text shift.span shift.shifted shift

type projection = {
  premise:source;
  hidden:int list;
  visible:slot list;
  conclusion:prop;
}

let project ~hide text =
  Result.bind (parse text) (fun premise ->
      let t=premise.term in
      let rec positions rev = function
        | [] -> Some (List.rev rev)
        | i::is when i>=1 && i<=List.length t.slots && not (List.mem i rev) ->
            positions (i::rev) is
        | _ -> None in
      match positions [] hide with
      | Some (_::_ as hidden) when List.length hidden<List.length t.slots &&
          t.quality=Plus && List.for_all (fun s ->
              s.participant.sign=Plus || Infer.is_fixed_ref s.participant.term) t.slots ->
          let kept s = not (List.mem s.role hidden) in
          let visible=List.filter kept t.slots in
          (* A projected slot ranges over the whole domain, using the
             complement of an empty class. The relation stays r-ary. *)
          let u=Atom {name="U";singular=false} in
          let any=Infer.st Plus (Neg (Compound [Infer.st Plus u;Infer.st Minus u])) in
          let slots=List.map (fun s -> if kept s then s else {s with participant=any}) t.slots in
          let conclusion=prop {t with slots} in
          round_trip text premise.span conclusion {premise;hidden;visible;conclusion}
      | _ ->
          Error {(Safe.resource_failure "Expected distinct existing roles in a positive existential dyad")
                 with kind=Outside_fragment;span=Some premise.span;source_line=Some text})

let licenses ~hide text conclusion =
  Result.bind (project ~hide text) (fun p ->
      Result.map (Ast.prop_eq p.conclusion) (Safe.parse conclusion))
