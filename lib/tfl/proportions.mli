(** Shares of a finite class. See docs/quantities.md. *)
type fraction = int * int
type system =
  | Szabolcsi  (** A class can be empty. Only fractions, [Every] and [Some_of]. *)
  | Peterson of { many:fraction option }
      (** Every term has an instance. [many] is the least share called
          “many”, above 0 and below 1/2. [Many], [Almost_all] and [Few]
          require it. *)
type quantity =
  | At_least of fraction | More_than of fraction
  | At_most of fraction | Fewer_than of fraction
  | Every
  | Almost_all  (** More than 1 minus the share for “many”. *)
  | Most  (** More than half. *)
  | Many
  | Few  (** Almost all are not. *)
  | Some_of

(** The body is a dyad with a + subject. *)
type statement = { quantity:quantity; body:string }

(** At least, or more than, this share of the subject is in the predicate. *)
type share = {
  subject:Class_terms.literal; predicate:Class_terms.literal;
  numerator:int; denominator:int; strict:bool
}
type source = { id:int; written:statement; span:Source.span; claim:share }
type argument = { profile:string; system:system; premises:source list; goal:source }
type evaluation = { argument:argument; premises_hold:bool list; goal_holds:bool }

type rule =
  | Source of int
  | Identity
  | Simplify
  | Import  (** Peterson's presupposition for a term of the argument. *)
  | Chain of int * int
  | Contrapose of int
  | Overlap of int * int * int  (** Two shares and a line with a witness. *)
type line = { number:int; claim:share; rule:rule }

(** “At least 2/3” gives “more than 1/2” only with a witness. *)
type support = { line:int; witness:int option }
type outcome = Derived of support | Denied of support | Conflict of int | Not_derived
type certificate = { argument:argument; lines:line list; outcome:outcome }
type report = { certificate:certificate; work:int }

val max_denominator : int
val profile : system -> string
val deny : share -> share
val compile : ?max_work:int -> system:system -> premises:statement list -> goal:statement ->
  unit -> (argument,Safe.failure) result

(** Peterson's system refuses a model in which a term is empty. *)
val evaluate : ?max_work:int -> system:system -> model:Class_terms.region list ->
  premises:statement list -> goal:statement -> unit -> (evaluation,Safe.failure) result
val ask : ?max_work:int -> system:system -> premises:statement list -> goal:statement ->
  unit -> (report,Safe.failure) result
val verify : ?max_work:int -> system:system -> premises:statement list -> goal:statement ->
  certificate -> (bool,Safe.failure) result

(** Decide fractions and Peterson's quantities over all finite sizes.
    Under Peterson, terms from the question also require instances
    when checking consistency. Replay requires the original system
    and share for “many”, if supplied. *)
module Exact : sig
  val ask : ?max_work:int -> ?domain:Exact_counting.domain -> system:system ->
    premises:statement list -> goal:statement -> unit ->
    (statement Exact_counting.report,Safe.failure) result
  val verify : ?max_work:int -> ?domain:Exact_counting.domain -> system:system ->
    premises:statement list -> goal:statement -> statement Exact_counting.certificate ->
    (bool,Safe.failure) result
end
