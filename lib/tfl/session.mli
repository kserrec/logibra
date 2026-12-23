(** Immutable versions of one in-memory UTF-8 source. *)
type t
type edit = Add of string | Replace of int * string | Retract of int

val of_loaded : Source_file.loaded -> t
val compile : ?path:string -> string -> (t, Source_file.diagnostic list) result
val snapshot : t -> Source_file.loaded
val source : t -> string
val runtime : t -> Runtime.program

(** Append one nonempty line, replace one, or remove one including its
    terminating LF if present. Targets are one-based physical lines in
    this version, counting comments and blank lines. An empty source has
    no lines. A final LF does not introduce another editable line.
    The result is a new version only if the entire candidate compiles.
    Earlier versions remain usable, including after failure. *)
val apply : t -> edit -> (t, Source_file.diagnostic list) result

(** Same result as [Runtime.check_consistency (runtime s)]. *)
val check_consistency : t -> (Runtime.consistency_result, Safe.failure) result

(** Equivalent to [Integrity.check] on the current program, including
    work charges, incomplete scans and proof locations. *)
val integrity : ?max_work:int -> ?rules:Rule_syntax.source list ->
  t -> string list list -> (Integrity.report, Safe.failure) result
