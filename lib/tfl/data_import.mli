(** Typed host input. Labels are never opened. All names are canonical
    spellings of explicit declarations in the supplied base session. *)
type polarity = Positive | Negative
type target = Flag of string | Link of string * polarity
type mapping = { key:string; columns:(string * target) list }
type cell = { field:string; line:int option; column:int option }
type origin = {
  premise:int; label:string; record:int; key:string; subject:cell; value:cell
}
type error = {
  kind:Safe.failure_kind; message:string; record:int option;
  field:string option; line:int option; column:int option
}
type t

val csv : label:string -> mapping -> Session.t -> string -> (t,error) result
val json : label:string -> mapping -> Session.t -> string -> (t,error) result

(** The fully compiled candidate, with all generated premises appended.
    The base remains usable on every outcome. *)
val session : t -> Session.t
val origins : t -> origin list
val records : t -> int
