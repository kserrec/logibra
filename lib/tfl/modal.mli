(** Alethic dyads. See docs/modal-tfl.md. In a normalized de re
    claim, [positive] signs the predicate inside the operator. *)
type power = Necessary | Possible
type scope = Plain | De_dicto of power | De_re of power
type claim = {
  every : bool;
  subject : string;
  scope : scope;
  positive : bool;
  predicate : string;
}
type source = {
  id : int;
  written : string;
  span : Source.span;
  operator : Source.span option;
  claim : claim;
  canonical : string;
  reading : string;
}
type argument = {profile:string; premises:source list; goal:source}

val profile : string
val deny : claim -> claim
val print : claim -> string
val read : claim -> string
val parse : ?max_work:int -> string -> (source,Safe.failure) result
val compile : ?max_work:int -> premises:string list -> goal:string -> unit ->
  (argument,Safe.failure) result

(** Public operations share one bounded allowance across all stages. *)
val budget : int -> (Derive.work_budget,Safe.failure) result
val prepare : Derive.work_budget -> premises:string list -> goal:string ->
  (argument,Safe.failure) result
