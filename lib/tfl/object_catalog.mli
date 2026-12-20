(** Source mentions of explicitly written fixed references. Statement
    IDs are one-based. Spans cover the whole original name token. *)
type mention = { statement_id : int; span : Source.span }
type entry = { key : Atomic.atom; first : mention; later : mention list }

type t
val empty : t
val next_id : t -> int

(** Consume a parsed statement with its original token array. *)
val add :
  ?on_relation:(Atomic.atom -> int -> Source.span -> unit) ->
  t -> Program.program_entry -> Notation.token array -> t

(** An object declaration contributes one mention. A term declaration
    advances the logical statement number without a mention. *)
val declare : t -> Atomic.atom -> Source.span -> t
val advance : t -> t

(** Entries and subsequent mentions are both in source order. *)
val entries : t -> entry list
