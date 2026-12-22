(** Murphree's Numerical Term Logic. See docs/numerical-terms.md. Counts
    are separate from the quantity levels of ordinary propositions. *)
type statement =
  | Count of { value:int; body:string; denied:bool }
      (** [−nS+P] all but n, [−nS−P] at most n, [+nS±P] at least n.
          [denied] negates the whole statement. *)
  | Exactly of { value:int; body:string }  (** Requires a + subject. *)

val count : ?denied:bool -> int -> string -> statement
val exactly : int -> string -> statement
val max_value : int  (** The largest value in a statement. *)

type cls = Class_terms.cls = Class of string | Both of literal list
and literal = Class_terms.literal = { cls:cls; positive:bool }
type side = Counts.side = At_least | At_most | Above of literal * literal

(** A bound on how many things are in both classes. [Above] bounds the
    difference from a second pair and never occurs in this system. *)
type claim = Counts.claim = { side:side; value:int; left:literal; right:literal }
type 'w source = 'w Counts.source =
  { id:int; written:'w; span:Source.span; claims:claim list }
type 'w argument = 'w Counts.argument =
  { profile:string; premises:'w source list; goal:'w source }

(** The number of things with exactly these classes. Unlisted regions
    are empty. *)
type region = Class_terms.region = { classes:string list; size:int }
val region_limit : int
type 'w evaluation = 'w Counts.evaluation =
  { argument:'w argument; premises_hold:bool list; goal_holds:bool }

val complement : literal -> literal
val claim : side -> int -> literal -> literal -> claim
val deny : claim -> claim

(** The numbers cite earlier lines, the one with the maximum first
    except in [Universal], where both are maxima. The rules from
    [Include] concern differences and are used by [Tfl.Szabolcsi]. *)
type rule = Counts.rule =
  | Source of int
  | Identity
  | Simplify  (** An intersection has no members outside some of its parts. *)
  | Universal of int * int
  | Particular of int * int
  | Remainder of int * int
  | Members of int  (** Things in both classes are members of either. *)
  | Within of int  (** A maximum membership also limits every part. *)
  | Include of int option * int option
  | Raise of int * int option
  | Lower of int * int
  | Compose of int * int
  | Separate of int option * int
type line = Counts.line = { number:int; claim:claim; rule:rule }

type outcome = Counts.outcome =
  | Derived of int list  (** One line for each claim of the question. *)
  | Denied of int
  | Conflict of int * int  (** A minimum above a maximum. *)
  | Not_derived  (** The rules are exhausted. No countermodel is claimed. *)
type 'w certificate = 'w Counts.certificate =
  { argument:'w argument; lines:line list; outcome:outcome }
type 'w report = 'w Counts.report = { certificate:'w certificate; work:int }

val profile : string
val compile : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
  (statement argument,Safe.failure) result

(** Count the supplied model only. *)
val evaluate : ?max_work:int -> model:region list -> premises:statement list ->
  goal:statement -> unit -> (statement evaluation,Safe.failure) result

(** Derive by the rules. Exhausted work is an error, never [Not_derived]. *)
val ask : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
  (statement report,Safe.failure) result

(** Recompute each line. For [Not_derived] run the rules again. *)
val verify : ?max_work:int -> premises:statement list -> goal:statement ->
  statement certificate -> (bool,Safe.failure) result

(** Decide over all models, including infinite ones, using the finite
    witness bound. A resource failure gives no verdict. *)
module Exact : sig
  val ask : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
    (statement Exact_counting.report,Safe.failure) result
  val verify : ?max_work:int -> premises:statement list -> goal:statement ->
    statement Exact_counting.certificate -> (bool,Safe.failure) result
end
