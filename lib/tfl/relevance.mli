(** Occurrence-sensitive relevance for flat categorical or labelled
    statements. See docs/relevance.md for the focused proof family.
    Premise numbers and proof numbers start at one. The denial of the
    conclusion retains its flag. A unit uses the left position.
    A non-final tip closes one arm of a split. Its second origin
    identifies that arm and its sibling continues at the next tip.
    The final tip closes against a fact or an earlier live literal.

    A valid result contains proof 1 followed by [alternatives].
    [Used_in n] gives the first proof using a flag. [Unused] requires
    complete coverage. A countermodel lists the true class names per
    individual or one row of true statement labels. *)
type language = Classes | Statements
type flag = Premise of int | Conclusion
type literal = { name:string; positive:bool }
type claim = Unit of literal | Pair of literal * literal
type source = {
  flag:flag; written:string; span:Source.span; canonical:string; claim:claim;
}
type argument = {
  profile:string; language:language; premises:source list; goal:source; denial:claim;
}

type point = Witness of flag | Valuation
type side = Left | Right
type origin = flag * side
type tip = origin * origin
type defect =
  | Petition of int list
  | Too_few_premises
  | Explosion
  | Verum_ad
  | Missing of int list
  | Same_origin
  | Unbalanced_terms
  | Particular_count

type proof = { point:point; tips:tip list; flags:flag list; defects:defect list }
type validity = Valid of proof | Countermodel of string list list
type coverage = Complete | Partial
type use = Used_in of int | Unused | Unknown
type judgment = Relevant of int | Irrelevant | Unresolved | Non_sequitur
type report = {
  argument:argument;
  validity:validity;
  alternatives:proof list;
  coverage:coverage;
  usage:(flag * use) list;
  relevance:judgment;
  max_proofs:int;
  work:int;
}

val profile : string

(** [max_proofs] defaults to 256 and may range from 1 to 1024.
    A proof prefix can establish relevance but cannot rule it out.
    Exceeding [max_work] is a resource refusal. *)
val analyze : ?max_work:int -> ?max_proofs:int -> premises:string list ->
  goal:string -> unit -> (report,Safe.failure) result

(** Check a single proof from its sources without searching for alternatives. *)
val verify_proof : ?max_work:int -> premises:string list -> goal:string ->
  argument -> proof -> (bool,Safe.failure) result

(** Check the complete report, including the extent of the search. *)
val verify : ?max_work:int -> premises:string list -> goal:string ->
  report -> (bool,Safe.failure) result
