(** The request is supplied independently of the proposed evidence. The
    spelling, order, selected profile and domain are part of its identity.
    Limits appear where stopping early can change the reported prefix. *)
type 'a argument = { premises : 'a list; goal : 'a }
type question = { source : string; query : string }
type 'a scan = { source : string; query : 'a; limit : int }
type rules = { source : string; rules : Rule_syntax.source list; goal : string }
type modules = { entry : string; files : (string * string) list; goal : string }

type request =
  | Ask of question
  | Signed_ask of question
  | Signed_derivation of question
  | Signed_consistency of string
  | Signed_equivalence of string * string
  | Signed_find of string scan
  | Ground_ask of question
  | Ground_consistency of string
  | Ground_find of string scan
  | Ground_join of Query_plan.condition list scan
  | Ground_select of Query_plan.condition list scan * string list
  | Statements of string argument
  | Binary of string argument
  | Binary_statements of string argument
  | Binary_find of string list * string
  | Scoped of Scoped.t argument
  | Scoped_projection of Scoped.t list * Scoped.shared
  | Polyadic of string argument
  | Polyadic_find of string list * string
  | Finite of int * Scoped.t argument
  | Finite_find of int * Scoped.t list * string * string list
  | Finite_evaluate of Finite_structure.t * Scoped.t argument
  | Existence of Existence.policy * Existence.statement argument
  | Existence_evaluate of Existence.policy * Finite_structure.t * Existence.statement argument
  | Numerical of Numerical.statement argument
  | Numerical_exact of Numerical.statement argument
  | Numerical_evaluate of Class_terms.region list * Numerical.statement argument
  | Szabolcsi of Szabolcsi.statement argument
  | Szabolcsi_exact of Exact_counting.domain * Szabolcsi.statement argument
  | Szabolcsi_evaluate of Class_terms.region list * Szabolcsi.statement argument
  | Proportions of Proportions.system * Proportions.statement argument
  | Proportions_exact of Proportions.system * Exact_counting.domain * Proportions.statement argument
  | Proportions_evaluate of Proportions.system * Class_terms.region list * Proportions.statement argument
  | Counted_rules of string argument
  | Counted_general of string argument
  | Counted_finite of int * string argument
  | Counted_evaluate of Finite_structure.t * string argument
  | Modal of string argument
  | Modal_evaluate of Modal_model.t * string argument
  | Relevance of int * string argument
  | Synthetic of Synthetic.profile * string argument
  | Moss of Moss.fragment * Moss.domain * string list * string argument
  | Rules of Rule_engine.mode * rules
  | Modules of modules
  | Support of rules
  | Selection of string * Rule_syntax.source list * string list * string list
  | Integrity of Rule_syntax.source list * string list list scan
  | Legacy_argument of string argument
  | Legacy_query of question
  | Legacy_describe of question
  | Legacy_consistency of string
  | Legacy_equivalence of string * string

(** Each constructor preserves the native evidence, including the
    original branch order and the distinction between checks and misses. *)
type evidence =
  | Atomic_answer of Runtime.ask_result
  | Signed_answer of Runtime.Signed.question Runtime.Signed.report
  | Derivation of Runtime.Signed.question Runtime.Signed.report * (Signed_derivation.rule * string) list
  | Signed_check of Signed_terms.check Runtime.Signed.report
  | Comparison of Runtime.Signed.comparison Runtime.Signed.report
  | Signed_rows of Runtime.Signed.bindings
  | Ground_answer of Runtime.Ground.question Runtime.Ground.report
  | Ground_check of Ground_terms.check Runtime.Ground.report
  | Ground_rows of Runtime.Ground.bindings
  | Join of Runtime.Ground.joined
  | Projection of Runtime.Ground.selection
  | Statement_table of (Statements.domain,Signed_terms.proof) Statements.report
  | Binary_answer of Binary.report
  | Binary_table of (Binary_form.model,Binary_tableau.proof) Statements.report
  | Binary_rows of Binary_query.report
  | Scoped_answer of Scoped.report
  | Scoped_rows of Scoped.projection
  | Tuple_answer of Poly_ground.report
  | Tuple_rows of Poly_ground.search
  | Finite_answer of Finite.report
  | Finite_rows of Finite.projection
  | Finite_values of Finite_structure.evaluation
  | Existence_answer of Existence.certificate
  | Existence_values of Existence.evaluation
  | Numerical_lines of Numerical.statement Counts.certificate
  | Numerical_decision of Numerical.statement Exact_counting.certificate
  | Numerical_values of Numerical.statement Counts.evaluation
  | Szabolcsi_lines of Szabolcsi.statement Counts.certificate
  | Szabolcsi_decision of Szabolcsi.statement Exact_counting.certificate
  | Szabolcsi_values of Szabolcsi.statement Counts.evaluation
  | Proportion_lines of Proportions.certificate
  | Proportion_decision of Proportions.statement Exact_counting.certificate
  | Proportion_values of Proportions.evaluation
  | Counted_lines of Counted_rules.certificate
  | Counted_decision of Counted_general.certificate
  | Counted_carrier of Counted_finite.report
  | Counted_values of Counted_finite.evaluation
  | Modal_tableau of Modal_tableau.certificate
  | Modal_values of Modal_model.evaluation
  | Relevance_report of Relevance.report
  | Synthetic_report of Synthetic.report
  | Translation of Moss.report
  | Rule_rounds of Rule_engine.certificate
  | Linked_rounds of Modules.evidence
  | Support_report of Support.report
  | Groups of Support_query.selection
  | Violations of Integrity.report
  | Argument_result of Decide.result
  | Query_result of Runtime.query_result
  | Description of Runtime.term_result
  | Consistency of Runtime.consistency_result
  | Equivalence of Runtime.equivalence_result
