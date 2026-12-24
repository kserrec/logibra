(** Explicit existence policies. See docs/existence.md. Input fields
    are propositions, parsed and validated in the selected policy. *)
type policy =
  | Free  (** X contains existing items in a nonempty outer domain. *)
  | Model_adaptive of string list  (** Each listed class must be inhabited. *)
  | Language_adaptive  (** Allow import on individual formulas. *)

type commitment = Unspecified | Inhabited | Empty | Complement_inhabited | Complement_empty
type statement =
  | Plain of string
  | Imported of {
      body:string; subject_import:commitment; predicate_import:commitment; denied:bool
    }  (** [denied] negates the conjunction of the body and all commitments. *)

type source = { id:int; written:statement; span:Source.span; prop:Ast.prop }
type restriction = { number:int; field:string; location:Source.span; term:Ast.term }
type argument = {
  profile:string; policy:policy; premises:source list; goal:source;
  restrictions:restriction list; names:Atomic.atom list; classes:Atomic.atom list;
  relations:Ground_terms.Relations.t
}
type evaluation = {
  argument:argument; structure:Finite_structure.t;
  premises_hold:bool list; goal_holds:bool
}

type origin =
  | Vocabulary of Atomic.atom | Carrier | Required of int | Source of int
  | Subject_import of int | Predicate_import of int
type line = { origin:origin; claim:Ground_terms.claim }
type 'a branch = { lines:line list; evidence:'a }
type certificate = {
  argument:argument; atoms:Atomic.atom list;
  answer:(Ground_terms.model branch,Ground_terms.proof branch list) Answer_policy.answer
}
type report = { certificate:certificate; work:int }

val profile : policy -> string

(** Compare source occurrences exactly and relation sets by membership. *)
val same_argument : argument -> argument -> bool

val compile : ?max_work:int -> policy:policy -> premises:statement list ->
  goal:statement -> unit -> (argument,Safe.failure) result

(** Evaluate only the supplied structure, with at most 32 outer points. *)
val evaluate : ?max_work:int -> policy:policy -> structure:Finite_structure.t ->
  premises:statement list -> goal:statement -> unit -> (evaluation,Safe.failure) result

(** Decide over all admissible structures. Exhaustion withholds the answer. *)
val ask : ?max_work:int -> policy:policy -> premises:statement list ->
  goal:statement -> unit -> (report,Safe.failure) result

(** Check the certificate against the selected policy and original fields. *)
val verify : ?max_work:int -> policy:policy -> premises:statement list ->
  goal:statement -> certificate -> (bool,Safe.failure) result
