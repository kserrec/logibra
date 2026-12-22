(** A supplied finite interpretation of the indexed profile. Each entry
    is a class name, world and individual. Missing entries are false.
    The actual world is zero. Both index ranges start at zero. *)
type t = {worlds:int; size:int; members:(string * int * int) list}
type evaluation = {
  profile:string; argument:Modal.argument; model:t;
  premises_hold:bool list; goal_holds:bool; work:int;
}

val evaluate : ?max_work:int -> model:t -> premises:string list -> goal:string ->
  unit -> (evaluation,Safe.failure) result

(** Used by tableau replay on a freshly compiled argument. Invalid
    structures fail the check. Work exhaustion propagates to the caller. *)
val refutes_in : Derive.work_budget -> Modal.argument -> t -> bool
