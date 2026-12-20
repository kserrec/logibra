(** Source mentions of explicitly written fixed references. Statement
    IDs are one-based. Spans cover the whole original name token. *)
type mention = { statement_id : int; span : Source.span }
type entry = { key : Atomic.atom; first : mention; later : mention list }

type t
val empty : t

(** Consume a parsed statement with its original token array. *)
val add : t -> Program.program_entry -> Notation.token array -> t

(** Entries and subsequent mentions are both in source order. *)
val entries : t -> entry list
