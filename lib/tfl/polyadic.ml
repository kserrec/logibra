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

let parse ?where text =
  Result.bind (Safe.parse_located ?where text) (fun {Source.value;range} ->
      Safe.guard ?where (fun () -> {text;span=Source.span_of_range text range;term=analyze value})
      |> Result.map_error (Safe.locate text range))

let key t = t.base,List.length t.slots
let prop t =
  let name=Infer.make_head_name t.base (List.map (fun s -> s.role) t.slots) in
  let head=Atom {name;singular=false} in
  let subject=(List.hd t.slots).participant in
  let objects=List.map (fun s -> s.participant) (List.tl t.slots) in
  {subject;predicate=Infer.st t.quality (Rel {head;objects})}
let print t = Notation.print_proposition (prop t)

let nested t =
  let slot s = Printf.sprintf "%s{%d}" (Notation.print_signed_term s.participant) s.role in
  let head=Notation.print_term (Atom {name=t.base;singular=false}) in
  let suffix=List.fold_right (fun s inner -> "(" ^ slot s ^ "+" ^ inner ^ ")")
      (List.tl t.slots) head in
  slot (List.hd t.slots) ^ Notation.print_sign t.quality ^ suffix
