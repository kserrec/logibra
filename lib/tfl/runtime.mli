(** Total production runtime for complete TFL programs. *)

type program
type proposition = { tfl : string; canonical : string; english : string }
type term = { tfl : string; canonical : string; english : string }

type statement = {
  line : int;
  source : string;
  source_line : string;
  span : Source.span;
  proposition : proposition;
}

type operation_method =
  | PZ
  | Derivation
  | Indirect
  | Numerical
  | Bounded_saturation
  | Refutation_search
  | DNF
  | Rewrite

type incompleteness =
  | Singleton_choices
  | Bounded_search
  | Numerical_rule_set
  | Bounded_term_saturation
  | Bounded_refutation
  | Numerical_consistency_unavailable
  | Bounded_rewrite

type completeness = { complete : bool; reason : incompleteness option }

type proof_line = {
  number : int;
  tfl : string;
  english : string;
  rule : string;
  parents : int list;
}

type proof = { lines : proof_line list; explanation : string option }

type cancellation = {
  particular : proposition;
  universals : (proposition * int) list;
}

type certificate = {
  point : string list;
  clash : (string * string) option;
  cancellation : cancellation option;
}

type numerical_decision = {
  valid : bool;
  sum : bool;
  particular : bool;
  level : bool;
  carried_level : int;
  conclusion_level : int;
  particular_premises : int;
  particular_conclusions : int;
}

type singleton_refutation =
  | Closed of int
  | Split of int * (int * singleton_refutation) list

type evidence =
  | Proof of proof
  | Closure_certificate of certificate
  | Singleton_refutation of singleton_refutation
  | Numerical_decision of numerical_decision
  | Rewrite_path of string list
  | Truth_table of { atoms : string list; rows : string list }

type query_verdict = Yes | No | Unknown
type query_support = { proposition : proposition; evidence : evidence list }

type query_result = {
  query : proposition;
  verdict : query_verdict;
  method_ : operation_method;
  completeness : completeness;
  support : query_support option;
}

(** IDs start at one in statement order. Zero is the question, whose
    span is relative to its own input. Identical lines have distinct IDs. *)
type occurrence = { id : int; text : string; span : Source.span }

type ask_result = {
  premises : occurrence list;
  goal : occurrence;
  vocabulary : Atomic.atom list;
  question : proposition;
  denial : proposition;
  answer : (Atomic.model, singleton_refutation) Answer_policy.answer;
  work : int;
}

type term_answer = { proposition : proposition; support : proof }

type term_result = {
  term : term;
  answers : term_answer list;
  method_ : operation_method;
  completeness : completeness;
}

type consistency_status = Consistent | Inconsistent | Undetermined

type consistency_result = {
  status : consistency_status;
  method_ : operation_method;
  completeness : completeness;
  evidence : evidence list;
}

type equivalence_result = {
  left : proposition;
  right : proposition;
  equivalent : bool;
  method_ : operation_method;
  completeness : completeness;
  evidence : evidence list;
}

val method_name : operation_method -> string
val incompleteness_name : incompleteness -> string
val query_verdict_name : query_verdict -> string
val consistency_status_name : consistency_status -> string
val compile : string -> (program, Safe.failure list) result
val statements : program -> statement list

(** Validated premise trees paired with their original occurrences. *)
val premises : program -> (occurrence * Ast.prop) list

(** Fixed names written in individual term positions, in first mention
    order. Aliases stay distinct. Queries cannot extend this list. *)
val named_objects : program -> Object_catalog.entry list

(** Explicit declarations in file order, including relations that have
    no corresponding logical premise. *)
val declarations : program -> Declarations.declaration list

val query : program -> string -> (query_result, Safe.failure) result
val answer_schema : string
val answer_profile : string
val answer_verdict_name : Answer_policy.verdict -> string

(** Check consistency before both polarities. Each model row lists the
    one-based vocabulary positions true of a single individual. The caller
    can lower the shared work limit. Failure carries no partial answer. *)
val ask : ?max_work:int -> program -> string -> (ask_result, Safe.failure) result

(** Replay evidence against the supplied program and question without
    running inference search. [Ok false] rejects the supplied evidence.
    Budget exhaustion and unsupported inputs are classified failures. *)
val verify_answer :
  ?max_work:int -> program -> string -> ask_result -> (bool, Safe.failure) result

val describe : program -> string -> (term_result, Safe.failure) result
val check_consistency : program -> (consistency_result, Safe.failure) result

val equivalent :
  left:string -> right:string -> (equivalence_result, Safe.failure) result

(** Explicit signed-terms-0.1 class operations. A report contains all
    premise occurrences, or for equivalence the two compared inputs.
    Production checks the evidence before returning a report. Replay
    takes its own allowance and runs no search. *)
module Signed : sig
  type 'a report = {
    profile : string;
    inputs : occurrence list;
    vocabulary : Atomic.atom list;
    result : 'a;
    work : int;
  }

  type question = {
    goal : occurrence;
    question : proposition;
    denial : proposition;
    answer : Signed_terms.answer;
  }

  type comparison = { forward : Signed_terms.check; reverse : Signed_terms.check }

  (** Validate the query-only subject slot and resolve its signed predicate
      against the complete program, even when the catalog is empty. *)
  val parse_find : program -> string -> (Named_query.t, Safe.failure) result

  val ask : ?max_work:int -> program -> string -> (question report, Safe.failure) result
  val verify_answer :
    ?max_work:int -> program -> string -> question report -> (bool, Safe.failure) result

  type binding = { candidate : Object_catalog.entry; evidence : question report }
  type stop = Work_limit | Ground_size
  type coverage =
    | Complete
    | Partial of { reason : stop; unchecked : Object_catalog.entry list }
  type bindings = {
    template : Named_query.t;
    base : Signed_terms.check report;
    rows : binding list;
    coverage : coverage;
    limit : int;
    spent : int;
  }

  (** Check the entire base and then each named subject in first-mention
      order. A partial result identifies the unexamined suffix, including
      the first candidate whose check could not be finished. *)
  val find : ?max_work:int -> program -> string -> (bindings, Safe.failure) result

  (** Replay a positive answer and check the supplied derivation of
      that question under one allowance. Steps cite one-based inputs
      or earlier steps. Each string states the conclusion of its rule.
      A wrong rule, unused step or non-positive report gives [Ok false]. *)
  val verify_derivation :
    ?max_work:int -> program -> string -> question report ->
    (Signed_derivation.rule * string) list -> (bool, Safe.failure) result

  val consistency :
    ?max_work:int -> program -> (Signed_terms.check report, Safe.failure) result
  val verify_consistency :
    ?max_work:int -> program -> Signed_terms.check report -> (bool, Safe.failure) result
  val equivalent :
    ?max_work:int -> left:string -> right:string -> unit ->
    (comparison report, Safe.failure) result
  val is_equivalent : comparison -> bool
  val verify_equivalence :
    ?max_work:int -> left:string -> right:string -> comparison report ->
    (bool, Safe.failure) result
end

(** Explicit profile for signed unary claims and named binary facts.
    Tuples in the evidence use source roles and zero-based model rows. *)
module Ground : sig
  (** Prepare all ground claims under the caller's shared work allowance. *)
  val prepare : Derive.work_budget -> program ->
    (Ground_terms.problem * Ground_source.t list, Safe.failure) result
  val checked_claim : Derive.work_budget -> program -> Ground_terms.problem ->
    string -> (Ground_terms.claim, Safe.failure) result

  type 'a report = {
    profile : string;
    inputs : occurrence list;
    declarations : Declarations.declaration list;
    vocabulary : Atomic.atom list;
    relations : Ground_terms.relation list;
    occurrences : Ground_source.t list;
    result : 'a;
    work : int;
  }

  type question = {
    goal : occurrence;
    question : string;
    denial : string;
    answer : Ground_terms.answer;
  }

  val ask : ?max_work:int -> program -> string -> (question report, Safe.failure) result
  val verify_answer :
    ?max_work:int -> program -> string -> question report -> (bool, Safe.failure) result
  val consistency :
    ?max_work:int -> program -> (Ground_terms.check report, Safe.failure) result
  val verify_consistency :
    ?max_work:int -> program -> Ground_terms.check report -> (bool, Safe.failure) result

  type assignment = (string * Object_catalog.entry) list
  type row = { binding : assignment; evidence : question report }
  type coverage = Complete | Partial of { next : int; reason : Signed.stop }
  type bindings = {
    template : Relation_query.t;
    catalog : Object_catalog.entry list;
    base : Ground_terms.check report;
    rows : row list;
    total : int;
    coverage : coverage;
    limit : int;
    spent : int;
  }
  val find : ?max_work:int -> program -> string -> (bindings, Safe.failure) result

  type condition = Query_plan.condition =
    | Class of string
    | Relation of string
    | Equal of string * string
    | Different of string * string
  type combined = {
    assignment : assignment;
    verdict : Answer_policy.verdict;
    checks : question report list;
  }
  type joined = {
    conditions : condition list;
    variables : string list;
    catalog : Object_catalog.entry list;
    base : Ground_terms.check report;
    rows : combined list;
    total : int;
    coverage : coverage;
    limit : int;
    spent : int;
  }
  val join : ?max_work:int -> program -> condition list -> (joined, Safe.failure) result

  type selection = {
    columns : string list;
    checked : joined;
    groups : Projection.group list;
    conflicts : int list;
    inconsistent : bool;
  }
  val select :
    ?max_work:int -> program -> condition list -> columns:string list ->
    (selection, Safe.failure) result
end
