(** Counted relations on a specified finite carrier. See docs/numerical-relations.md. *)
type evaluation = {
  profile:string; structure:Finite_structure.t; argument:Counted.argument;
  premises_hold:bool list; goal_holds:bool; work:int;
}
type report = {
  profile:string; size:int; argument:Counted.argument; count:int;
  answer:(Finite.witness,Finite.proof) Answer_policy.answer; work:int;
}
val evaluate : ?max_work:int -> structure:Finite_structure.t -> premises:string list ->
  goal:string -> unit -> (evaluation,Safe.failure) result
val ask : ?max_work:int -> size:int -> premises:string list -> goal:string ->
  unit -> (report,Safe.failure) result

(** Rebuild the vocabulary and check every required rank. Work is a
    measurement of the original request, not part of the evidence. *)
val verify : ?max_work:int -> size:int -> premises:string list -> goal:string ->
  report -> (bool,Safe.failure) result
