(** Limited, indexed proof procedure. See docs/modal-tfl.md.
    Roots are numbered from one in premise order, followed by the
    denied goal. Further numbers are local to the current branch.
    A split gives one conclusion to each child in order. *)
type source_case =
  | Ax1 | Ax2 | Ax3 | Ax4 | Strength_comparison
  | Table5 of int | Table6 of int | Both_tables of int * int
  | Footnote7 | Diagram of int | Barbara_comparison

type fifth = {
  possible_premises:int; possible_conclusion:int;
  englebretsen_1988:bool; castro_manzano_2020:bool;
}
type family = Strength of source_case
            | Barbara of {major:int; minor:int; reference:source_case; fifth:fifth}
            | Assertoric of {major:int; minor:int; diagram:int}

type entry =
  | Dyad of Modal.claim
  | Property of {individual:int; name:string; positive:bool; power:Modal.power option}
type line = {number:int; world:int; entry:entry}
type rule = Universal of int | Particular of int | Box of int | Diamond of int
type step = {parent:int; rule:rule; conclusions:line list}
type proof =
  | Close of int * int
  | Extend of step * proof
  | Split of step * proof * proof
type outcome = Derived of proof | Countermodel of Modal_model.t
type certificate = {
  calculus:string; argument:Modal.argument; family:family;
  roots:line list; outcome:outcome;
}
type report = {certificate:certificate; work:int}

(** Published order, strongest first. A ranking alone licenses no inference. *)
val strength : Modal.scope -> int
val derive : ?max_work:int -> premises:string list -> goal:string -> unit ->
  (report,Safe.failure) result
val verify : ?max_work:int -> premises:string list -> goal:string ->
  certificate -> (bool,Safe.failure) result
