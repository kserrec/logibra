(** Level-zero unary class models. Inputs here are syntax trees from the
    guarded parser. All operations take the caller's shared work budget. *)

type program

(** The error is the zero-based position of the first ineligible premise. *)
val compile : Derive.work_budget -> Ast.prop list -> (program, int) result
val vocabulary : program -> Atomic.vocabulary
val validate : Ast.prop -> unit
val validate_predicate : Ast.signed_term -> unit
val unknown : program -> Ast.prop -> Atomic.atom option
val profile : string
val unsupported : string

(** Each case tests an atom, false branch first. A failed requirement
    cites a source occurrence, zero for the additional assumption. *)
type local = Fails of int | Cases of int * local * local

(** A point is a named individual or a particular witness. Either it
    fails even with all other names free, or it cannot stand alone and
    all ways to join it to another owner fail. *)
type proof =
  | Impossible of int * local
  | Join of int * local * (int * proof) list

type check = (Atomic.model, proof) Answer_policy.check
type answer = (Atomic.model, proof) Answer_policy.answer

val consistency : Derive.work_budget -> program -> check
val ask : Derive.work_budget -> program -> Ast.prop -> answer

(** Both tests use the union vocabulary, including all fixed references.
    The first seeks a model of left and not right, the second the converse. *)
val prepare_disagreement :
  Derive.work_budget -> Ast.prop -> Ast.prop -> Atomic.vocabulary * (unit -> check * check)

val disagreement :
  Derive.work_budget -> Ast.prop -> Ast.prop -> Atomic.vocabulary * check * check
