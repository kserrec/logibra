(** The synthetic profiles of Castro-Manzano (2023). *)
type profile = Alpha | Nu | Rho | Nu_rho | Mu | Mu_rho | Nu_mu | Nu_mu_rho
type relation = {
  head:string; minimum:int; first:string; second:string; possible_second:bool;
}
type predicate = Class of string | Relation of relation
type claim = {
  every:bool; count:int; subject:string;
  scope:Modal.scope; positive:bool; predicate:predicate;
}
type source = {
  flag:Relevance.flag; written:string; span:Source.span;
  claim:claim; canonical:string; operators:Source.span list;
}
type argument = {
  profile:profile; premises:source list; goal:source; denial:claim;
}

(** A position refers to the original occurrence or to its denial for
    the goal. A predicate on a relation refers to the relation head. *)
type position = Subject | Predicate | First_object | Second_object
type origin = Relevance.flag * position
type world = Actual | Common of Relevance.flag | For_member of Relevance.flag
type strength = Ordered | Table_3
type indices = {
  subject_world:world; middle_world:world; predicate_world:world;
  strength:strength; possible_premises:int; possible_conclusion:int;
}

(** The two tuple flags supply the subject and the relational block.
    Object positions one and two follow that subject in binder order. *)
type individual =
  | Member of Relevance.flag
  | Object_at of Relevance.flag * int
  | Tuple of Relevance.flag * Relevance.flag
type tip = {
  name:string; individual:individual; world:world; left:origin; right:origin;
}
type charge = {origin:origin; value:int}
type participation =
  | Untracked
  | Relevant
  | Irrelevant of {unused:int list; repeated:int list}
type proof = {
  major:int; minor:int; substitution:int option;
  indices:indices option; tips:tip list; vector:charge list;
  flags:Relevance.flag list; participation:participation;
}
type outcome = Derived of proof | Not_derived
type report = {argument:argument; outcome:outcome; work:int}

(** The eight profiles in Table 7. Joins and meets operate only on
    these choices. A particular argument must still pass its checks. *)
val profiles : profile list
val name : profile -> string
val join : profile -> profile -> profile
val meet : profile -> profile -> profile

(** Select a language explicitly. Counts require a numerical profile.
    Premise flags start at one. The denial shifts a numerical bound
    independently of the arithmetic vector used in the proof. *)
val compile : ?max_work:int -> profile:profile -> premises:string list ->
  goal:string -> unit -> (argument,Safe.failure) result

(** Decide the proof forms in docs/synthetic-tfl.md. [Not_derived]
    leaves general consequence open. *)
val derive : ?max_work:int -> profile:profile -> premises:string list ->
  goal:string -> unit -> (report,Safe.failure) result

(** Replay a particular assignment of premise roles without searching. *)
val verify_proof : ?max_work:int -> profile:profile -> premises:string list ->
  goal:string -> argument -> proof -> (bool,Safe.failure) result

(** Repeat the bounded search, including for [Not_derived]. *)
val verify : ?max_work:int -> profile:profile -> premises:string list ->
  goal:string -> report -> (bool,Safe.failure) result
