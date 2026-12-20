(** Direct derivations in signed-terms-0.1. Premise and derived line
    numbers are one-based. Addresses refer to the stated syntax, before
    canonicalization. Compound member indices start at zero. *)
type parent = Premise of int | Line of int
type position = Infer.side * Infer.occ_step list
type rule =
  | Add of parent * parent
  | Simp of parent * position * int
  | IN of parent
  | Identity of parent * parent * position

(** The second parent of Add must be reusable. The first parent of
    Identity supplies two co-denoting fixed names, the second the host.
    Every derived line must contribute to the final conclusion.
    This low-level check assumes validated, bounded signed syntax.
    Use Runtime.Signed.verify_derivation for source input. *)
val verify :
  Derive.work_budget -> Ast.prop list -> Ast.prop -> (rule * Ast.prop) list -> bool
