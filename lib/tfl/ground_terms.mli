(** Checked fixed-participant fragment. Callers supply source
    validation, symbol resolution, diagnostics and a total boundary. *)
val profile : string
val unsupported : string
type relation = string * int
module Relations : Set.S with type elt = relation
type participant = { key : Atomic.atom; role : int }
type literal = {
  relation : relation;
  participants : participant list;
  converted : bool;
  present : bool;
}
type claim = private Unary of Ast.prop | Tuple of literal
val classify : Ast.prop -> claim
val classify_many : Ast.prop -> claim
val plain_base : string -> bool
val head_roles : string -> int -> string * int list
val deny : claim -> claim

type problem
val compile : ?declared:Relations.t -> Derive.work_budget -> claim list -> problem
val vocabulary : problem -> Atomic.vocabulary
val relations : problem -> Relations.t
val known : problem -> claim -> bool

type model = { rows : Atomic.model; tuples : (relation * int list) list }
type proof =
  | Classes of Signed_terms.proof
  | Separate of int * int * (int * proof) list
type check = (model,proof) Answer_policy.check
type answer = (model,proof) Answer_policy.answer

val consistency : Derive.work_budget -> problem -> check
val verify_consistency : Derive.work_budget -> problem -> check -> bool
val ask : Derive.work_budget -> problem -> claim -> answer
val replay : Derive.work_budget -> problem -> claim -> answer -> bool

(** Verify consistency and return an answer checker for the same immutable
    problem and budget. The index resolves atomic model operands once. *)
val round_replay :
  indexed:bool -> Derive.work_budget -> problem -> check -> (claim -> answer -> bool) option
