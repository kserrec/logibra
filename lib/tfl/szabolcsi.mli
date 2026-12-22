(** Szabolcsi's counts over finite classes. See docs/quantities.md. The
    evidence types are those of [Tfl.Numerical], under another profile. *)
type statement =
  | Quantified of { value:int; starred:bool; body:string; denied:bool }
      (** [+nS±P] more than n, [−nS+P] at most n are not P, [−nS−P] at
          most n are P. A star reads n as n - 1. *)
  | Exactly of { value:int; body:string }  (** Requires a + subject. *)
  | More of { left:string; right:string; denied:bool }
      (** Each side is a dyad with a + subject. More things are in both
          classes of [left] than in both classes of [right]. *)

val quantified : ?starred:bool -> ?denied:bool -> int -> string -> statement
val exactly : int -> string -> statement
val more : ?denied:bool -> string -> string -> statement

val profile : string
val compile : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
  (statement Numerical.argument,Safe.failure) result
val evaluate : ?max_work:int -> model:Numerical.region list -> premises:statement list ->
  goal:statement -> unit -> (statement Numerical.evaluation,Safe.failure) result
val ask : ?max_work:int -> premises:statement list -> goal:statement -> unit ->
  (statement Numerical.report,Safe.failure) result
val verify : ?max_work:int -> premises:statement list -> goal:statement ->
  statement Numerical.certificate -> (bool,Safe.failure) result

(** Decide over all finite sizes. An unrestricted request is refused. *)
module Exact : sig
  val ask : ?max_work:int -> ?domain:Exact_counting.domain -> premises:statement list ->
    goal:statement -> unit -> (statement Exact_counting.report,Safe.failure) result
  val verify : ?max_work:int -> ?domain:Exact_counting.domain -> premises:statement list ->
    goal:statement -> statement Exact_counting.certificate -> (bool,Safe.failure) result
end
