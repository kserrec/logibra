(** Check supplied evidence on source trees without invoking search.
    An extra assumption pairs the original proposition with the truth
    value required of it. *)
val check :
  Derive.work_budget -> Atomic.vocabulary -> Ast.prop list ->
  (Ast.prop * bool) option -> Signed_terms.check -> bool

val answer :
  Derive.work_budget -> Atomic.vocabulary -> Ast.prop list ->
  Ast.prop -> Signed_terms.answer -> bool

(** Check a model of compiled premises without an extra assumption. The
    returned index is bound to those premises and their exact vocabulary.
    Each subsequent check charges the same work as direct source replay. *)
type model_index
val index_model :
  Derive.work_budget -> Atomic.vocabulary -> Ast.prop list -> Atomic.model -> model_index option
val check_model : Derive.work_budget -> model_index -> Atomic.model -> bool
