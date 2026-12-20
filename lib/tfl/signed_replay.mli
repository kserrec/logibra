(** Check supplied evidence on source trees without invoking search.
    An extra assumption pairs the original proposition with the truth
    value required of it. *)
val check :
  Derive.work_budget -> Atomic.vocabulary -> Ast.prop list ->
  (Ast.prop * bool) option -> Signed_terms.check -> bool

val answer :
  Derive.work_budget -> Atomic.vocabulary -> Ast.prop list ->
  Ast.prop -> Signed_terms.answer -> bool
