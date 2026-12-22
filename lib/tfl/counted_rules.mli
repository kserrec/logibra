(** Limited positive transformations, never a consistency decision.
    See docs/numerical-relations.md. *)
type rule = Population of int | Transfer of int | Weaken
type step = { number:int; parent:int; role:int; rule:rule; conclusion:string }
type outcome = Derived of { first:int; steps:step list } | Not_derived
type certificate = { profile:string; argument:Counted.argument; outcome:outcome }
type report = { certificate:certificate; work:int }
val derive : ?max_work:int -> premises:string list -> goal:string ->
  unit -> (report,Safe.failure) result
val verify : ?max_work:int -> premises:string list -> goal:string ->
  certificate -> (bool,Safe.failure) result
