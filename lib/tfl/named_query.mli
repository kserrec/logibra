(** Query-only syntax for a single fixed subject slot. Positions belong
    to the original query. The variable includes its question mark. *)
type t = private {
  source : string;
  span : Source.span;
  variable : string;
  variable_span : Source.span;
  predicate : Ast.signed_term;
}

type parsed
val parse : string -> (parsed, Safe.failure) result
val resolve : Atomic.vocabulary -> parsed -> (t, Safe.failure) result

val parse_condition : string -> (parsed, Safe.failure) result
