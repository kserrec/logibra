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

type cls = Class of string | Both of literal list
and literal = { cls:cls; positive:bool }
type side = At_least | At_most

(** A bound on how many things are in both classes. *)
type claim = { side:side; value:int; left:literal; right:literal }
type source = { id:int; written:statement; span:Source.span; claims:claim list }
type argument = { profile:string; premises:source list; goal:source }

(** The number of things with exactly these classes. Unlisted regions
    are empty. *)
type region = { classes:string list; size:int }
val region_limit : int
type evaluation = { argument:argument; premises_hold:bool list; goal_holds:bool }

val complement : literal -> literal
val claim : side -> int -> literal -> literal -> claim
val deny : claim -> claim

(** The two numbers cite earlier lines, the one with the maximum first
    except in [Universal], where both are maxima. *)
type rule =
  | Source of int
  | Identity
  | Simplify  (** An intersection has no members outside its parts. *)
  | Universal of int * int
  | Particular of int * int
  | Remainder of int * int
type line = { number:int; claim:claim; rule:rule }

type outcome =
  | Derived of int list  (** One line for each claim of the question. *)
  | Denied of int
  | Conflict of int * int  (** A minimum above a maximum. *)
  | Not_derived  (** The rules are exhausted. No countermodel is claimed. *)
type certificate = { argument:argument; lines:line list; outcome:outcome }
type report = { certificate:certificate; work:int }

val profile : string
val compile : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
  (argument,Safe.failure) result

(** Count the supplied model only. *)
val evaluate : ?max_work:int -> model:region list -> premises:statement list ->
  goal:statement -> unit -> (evaluation,Safe.failure) result

(** Derive by the rules. Exhausted work is an error, never [Not_derived]. *)
val ask : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
  (report,Safe.failure) result

(** Recompute each line. For [Not_derived] run the rules again. *)
val verify : ?max_work:int -> premises:statement list -> goal:statement ->
  certificate -> (bool,Safe.failure) result
