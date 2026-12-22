(** Explicit counted dyads. See docs/numerical-relations.md. *)
type quantity = At_least of int | All_but of int | Exactly of int
type slot = { role:int; quantity:quantity; restriction:Ast.term }
type predicate = Class of Ast.term | Relation of string * slot list
type claim = { subject:slot; positive:bool; predicate:predicate }
type source = {
  id:int; written:string; span:Source.span;
  binders:Source.span list; claim:claim;
}
type argument = { profile:string; premises:source list; goal:source }
val profile : string

(** Canonical spelling of a parsed claim. *)
val print : claim -> string
val parse : ?max_work:int -> string -> (source,Safe.failure) result
val compile : ?max_work:int -> premises:string list -> goal:string -> unit ->
  (argument,Safe.failure) result

(** Share validation and the same request budget with a selected procedure. *)
val prepare : Derive.work_budget -> premises:string list -> goal:string ->
  (argument,Safe.failure) result
