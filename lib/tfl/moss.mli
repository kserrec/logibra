(** Opt-in source translation. See docs/moss.md for the supported
    readings, assumptions and limits. [transitive] lists the exact
    decoded names of the comparative verbs. Other verbs are arbitrary. All inputs are source formulas. *)
type fragment = A | S | S_dagger | R | R_dagger | RC | RC_dagger | RC_tr | RC_tr_dagger
  | RC_tr_opp | RC_tr_opp_dagger
type domain = Allow_empty | Nonempty
type source = { written:string; span:Source.span; tfl:string }
type argument = {
  fragment:fragment; domain:domain; transitive:string list;
  premises:source list; goal:source;
}
type report = {
  argument:argument;
  answer:(Binary_form.model,Binary_tableau.proof) Answer_policy.answer;
}

(** Compile without proof search. Each generated proposition has been
    read back through the ordinary TFL parser. *)
val compile : ?max_work:int -> ?transitive:string list ->
  fragment:fragment -> domain:domain ->
  premises:string list -> goal:string -> unit -> (argument, Safe.failure) result

(** Return checked proofs or directly evaluated structures. *)
val ask : ?max_work:int -> ?transitive:string list ->
  fragment:fragment -> domain:domain ->
  premises:string list -> goal:string -> unit -> (report, Safe.failure) result

(** Bind the report to these exact inputs and replay every obligation. *)
val verify : ?max_work:int -> ?transitive:string list ->
  fragment:fragment -> domain:domain ->
  premises:string list -> goal:string -> report -> (bool, Safe.failure) result
