(** Opt-in, immutable modules-0.1 snapshots. See docs/modules.md. *)
type t

val load : ?max_work:int -> root:string -> entry:string -> unit ->
  (t, Source_file.diagnostic) result

(** Module identity and normalized root-relative source path, dependencies first. *)
val files : t -> (string * string) list
val profile : t -> string
