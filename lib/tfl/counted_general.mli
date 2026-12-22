(** Unrestricted entailment for aligned counted blocks. Each role
    has its own atomic class name, common to every source. See
    docs/numerical-relations.md for the saturation argument. *)
type model = Edge of bool | Members of model list
(** Each layer lists distinct sets of simultaneous truth masks for
    one common choice of suffix class sizes. Innermost layer first. *)
type proof = { layers:int list list list }
type certificate = {
  profile:string; argument:Counted.argument;
  answer:(model,proof) Answer_policy.answer;
}
type report = { certificate:certificate; work:int }
val ask : ?max_work:int -> premises:string list -> goal:string -> unit ->
  (report,Safe.failure) result
val verify : ?max_work:int -> premises:string list -> goal:string ->
  certificate -> (bool,Safe.failure) result
