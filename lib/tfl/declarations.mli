(** Optional whole-line declarations, interpreted only by the file compiler. *)
type kind = Object | Term | Relation of int
type declaration = {
  kind : kind;
  key : Atomic.atom;
  text : string;
  span : Source.span;
  name_span : Source.span;
  arity_span : Source.span option;
  statement_id : int option;
}

type t
val extension : string
val entries : t -> declaration list

(** Check one local declaration before qualifying its name. *)
val parse : code:string -> raw:string -> span:Source.span -> next_id:int ->
  (declaration, int * Safe.failure) result

(** Parse the complete program, keeping ordinary parse errors separate from
    declaration diagnostics for ordered merging with fragment validation. *)
val parse_program :
  string ->
  (Program.parsed_program * Object_catalog.t * t * (int * Safe.failure) list,
   Safe.failure) result

(** Check every nested atomic relation against the file's constraints. *)
val check_term : t -> Ast.term -> string option
val check_prop : t -> Ast.prop -> string option
