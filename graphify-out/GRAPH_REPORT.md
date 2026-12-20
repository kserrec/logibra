# Graph Report - logibra  (2026-12-20)

## Corpus Check
- 208 files · ~369,896 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 28 file(s) not represented in the graph (top: (none) 15, .jsonl 8, .tfl 2)

## Summary
- 6312 nodes · 11808 edges · 702 communities (243 shown, 459 thin omitted)
- Extraction: 47% EXTRACTED · 53% INFERRED · 0% AMBIGUOUS · INFERRED: 6219 edges (avg confidence: 0.56)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0d9a2567`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_semantics.ml
- repl_input.ml
- Fidelity dataset checks
- runtime.ml
- test_real_text_audit.ml
- prop_to_json
- Proof search and refutation
- Guarded parsing and inference
- tfl_cli.ml
- test_cli.ml
- test_schema.ml
- Differential test corpus
- verify
- Term Logibra decisions and surprises
- llm_client.ml
- Notation round trips
- Translation review batches
- Regulatory sentence sampling
- English proof rendering
- Prompt example checks
- Definition sampling
- test_signed_derivation.ml
- Term logic expressiveness
- Reference proof search
- Coverage statistics
- call
- test_backcheck.ml
- JavaScript finite models
- notation.ml
- find
- count
- JavaScript term syntax
- Randomized soundness checks
- polyadic.ml
- check_eq
- Public runtime operations
- Environment variable loading
- test_program.ml
- parse_repl_command
- test_program.ml
- tfl_command.ml
- run_fidelity.ml
- test_ground_runtime.ml
- harness.ml
- scoped.ml
- test_replay.ml
- rewrites
- test_poly_ground.ml
- test_joint.ml
- Unicode source positions
- test_llm_client.ml
- Relational inference tests
- result_json.ml
- read_bounded
- tfl_verify.ml
- answer_policy.ml
- binary_form.ml
- test_declarations.ml
- enumerate
- test_tfl_command.ml
- test_schema.ml
- Verification round trips
- signed_terms.mli
- test_infer.ml
- count_prop
- Source file interface
- cfr.ml
- run_editing_reader
- Published argument cases
- finish
- Translation classification tests
- Logibra language roadmap
- test_filters.ml
- test_env.ml
- find
- check_case
- Regulatory text decoding
- st
- run_model
- OCaml inference mechanics
- consistency
- reading_list.ml
- json_equal
- passives
- classify
- Engine failure taxonomy and total API
- Verification case tests
- Regulatory sampling protocols
- Fidelity evaluation history
- Translation prompt assembly
- Translation smoke tests
- Independent annotation evidence
- Evaluation input loading
- binary_tableau.ml
- Anaphora tests
- test_safe.ml
- ground_terms.mli
- validate_utf8
- ground_terms.ml
- Notation token types
- holds
- test_finite.ml
- Core language contract
- Related work in symbolic verification and natural logic
- Ordinary TFL profiles and capabilities
- Term logic literature
- satisfies
- issue
- test_ground_terms.ml
- Missing-premise priority audit
- test_signed_terms.ml
- escape_invalid_utf8
- Terminal input modes
- Interactive command types
- Rules as code
- Reference expression parser
- test_relation_query.ml
- compile
- Public decision methods
- test_source_file.ml
- File failure categories
- Source position interface
- ast.ml
- backcheck.ml
- semantics.ml
- Primary source verification
- return
- parse_signed
- parse_response
- test_conformance.ml
- Research novelty review
- shim.js
- verify_tuples
- Public incompleteness reasons
- rewrites
- check_proof_shape
- finite_structure.ml
- read
- Controlled natural languages
- Legal reasoning formalisms
- step
- str
- consistency
- Public evidence types
- complete
- ground_reference.ml
- search_closure
- test_statements.ml
- test_ask.ml
- add
- coreLit
- t
- Signed
- Build and installation checks
- read_response
- print_proposition
- reader
- runtime_json.ml
- Public consistency results
- Public query verdicts
- declarations.mli
- Graph connection analysis
- object_catalog.mli
- Model budget configuration
- escape_terminal_field
- Prompt overlap checks
- eval_prop
- statements.ml
- Term Logibra checked answers
- parse_program
- Term Logibra architecture
- translator.ml
- locate
- Graphify project workflow
- score.ml
- refutation
- error
- canon_term
- test_numerical.ml
- read_request_line
- find_cancellation
- parse
- parse_with
- product
- parse
- test_atomic_reference.ml
- value
- decide.ml
- named_query.mli
- rendered_excerpt
- failure_kind
- satisfies
- singleton_refutation
- points
- sem_relational_prop
- witness_boundary
- test_signed_runtime.ml
- OCaml differential handover report
- query_plan.ml
- diagnostic_of_safe
- Scope and preregistered predictions
- test_named_query.ml
- protect
- Ground
- rule
- is_fixed_ref
- consistency_request
- run
- named_query.ml
- vocabulary
- signed_replay.mli
- eval_rel
- f
- find
- translate
- columns
- cfr.ml
- database-answers.md
- Tfl_verify.check trace samples
- bare_name
- out
- read_jsonl
- sprintf
- operation_method
- Query variables over named objects
- corpus_gate
- incompleteness
- Quantified relations
- source_file.ml
- program_request
- test_polyadic.ml
- evidence
- parse_in
- Signed unary class decisions
- load
- iter_models
- test_readings.ml
- checked
- read_rows
- inputs_pair
- condition
- error_class
- read_result
- ground
- Scoped proterms
- test_runtime.ml
- gate
- Compound statements
- check_closure
- outside
- t
- request_line
- singleton_refutation
- Combining and projecting named answers
- kind
- meth
- test
- closure
- effect
- exe
- read_file
- Binary facts about named individuals
- Signed pairs and compound terms
- Test audit of checked atomic answers
- gen.ml
- test_binary.ml
- rule
- verdict
- compile
- denotation
- condition
- binary.ml
- outcome
- check_focus_views
- signed_terms.ml

## God Nodes (most connected - your core abstractions)
1. `finish` - 60 edges
2. `print_proposition` - 56 edges
3. `TFL expressiveness literature survey` - 49 edges
4. `Term Logibra active language roadmap` - 46 edges
5. `test` - 45 edges
6. `consume_work` - 44 edges
7. `query_term_detailed` - 41 edges
8. `parse_in` - 39 edges
9. `to_string` - 39 edges
10. `TFL core mechanics appendix` - 38 edges

## Surprising Connections (you probably didn't know these)
- `Primed constants and Skolemization` --semantically_similar_to--> `Offline one-proposition decision rules`  [INFERRED] [semantically similar]
  docs/expressiveness-literature.md → data/fidelity/real/INDEPENDENT-ANNOTATION.html
- `Independent responses and disagreement` --semantically_similar_to--> `Blinded judgments before parser checks`  [INFERRED] [semantically similar]
  tfl-verify-descr.txt → data/fidelity/real/SECOND-ANNOTATOR-PACKET.md
- `print_key` --calls--> `print_term`  [INFERRED]
  examples/reading_list.ml → lib/tfl/notation.ml
- `witness_boundary` --calls--> `consistency`  [INFERRED]
  test/test_differential.ml → lib/tfl/program.ml
- `read` --calls--> `expected`  [INFERRED]
  lib/tfl/named_query.ml → test/test_bindings.ml

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Shared query flow in the human command and JSON-lines engine** — architecture_tfl_command, architecture_tfl_cli, architecture_runtime, architecture_program, architecture_decide, architecture_derive [EXTRACTED 1.00]
- **Normative language, mechanics appendix and executable examples** — docs_core_language_core_0_1, docs_port_spec_mechanics, docs_core_language_conformance [EXTRACTED 1.00]
- **Planned assertoric, Murphree, modal and relevance profile composition** — plan_phase_7, plan_phase_9, plan_phase_13, plan_phase_14, plan_phase_15 [EXTRACTED 1.00]
- **Evidence on non-expert auditing across three research areas** — docs_lit_sweep_2026_08_01_sweep_1_rules_as_code_vernie_and_grabmair_2026___by_their_fruits_you_will_know_them, docs_lit_sweep_2026_08_01_sweep_2_controlled_natural_language_fuchs_2018___understanding_texts_in_attempto_controlled_english, docs_lit_sweep_2026_08_01_sweep_3_description_logic_argumentation_alrabbaa_et_al__2022___in_the_head_of_the_beholder [EXTRACTED 1.00]
- **Deterministic generation of readable text from formal structures** — docs_lit_sweep_2026_08_01_sweep_2_controlled_natural_language_attempto_parsing_engine, docs_lit_sweep_2026_08_01_sweep_2_controlled_natural_language_peng, docs_lit_sweep_2026_08_01_sweep_2_controlled_natural_language_grammatical_framework, docs_lit_sweep_2026_08_01_sweep_2_controlled_natural_language_kaljurand_and_fuchs_2007___verbalizing_owl_in_attempto_controlled_english [EXTRACTED 1.00]
- **Separate information needs of claimants and independent reviewers** — docs_lit_sweep_2026_08_01_sweep_3_description_logic_argumentation_two_levels_of_explanation_for_contestable_decisions, docs_lit_sweep_2026_08_01_sweep_3_description_logic_argumentation_royal_commission_into_the_robodebt_scheme___recommendation_17_1, docs_lit_sweep_2026_08_01_sweep_3_description_logic_argumentation_cjeu_c_203_22___dun_and_bradstreet_austria [EXTRACTED 1.00]
- **Authored translation study and successive prompt revisions** — data_fidelity_readme_translation_fidelity_gold_set, docs_fidelity_report_2026_08_01_superseded_august_1_translation_study, docs_fidelity_report_2026_08_02_superseded_august_2_corrected_translation_run, docs_fidelity_report_2026_08_02_v2_august_2_translation_study_with_prompt_revision_2 [INFERRED 0.95]
- **Blinded re-audit of the historical accepted set** — docs_regulatory_reaudit_pass_1_2026_08_08_first_project_side_regulatory_re_audit, data_fidelity_real_second_annotator_packet_independent_regulatory_annotation_packet, data_fidelity_real_independent_annotation_offline_independent_regulatory_annotation_form, tfl_verify_descr_independent_annotation_task_description [INFERRED 0.95]
- **Document order correction and historical regulatory evidence** — data_fidelity_real_correction_protocol_2026_08_11_sentence_order_correction_protocol, data_fidelity_real_protocol_normative_regulatory_sampling_protocol, data_fidelity_real_protocol_2_definitional_text_sampling_protocol, data_fidelity_real_erratum_2026_08_11_regulatory_coverage_erratum_of_august_11, docs_coverage_report_2026_08_02_historical_regulatory_coverage_report [INFERRED 0.95]

## Communities (702 total, 459 thin omitted)

### Community 0 - "test_semantics.ml"
Cohesion: 0.10
Nodes (16): anchors, cap, categorical_tally, diff_categorical, diff_relational, entailment_gate, entails, G (+8 more)

### Community 2 - "repl_input.ml"
Cohesion: 0.04
Nodes (50): append_editor_byte, clear_echo, create_echo_state, create_editor_buffer, create_history, create_navigation, create_output_budget, default_editing_reader (+42 more)

### Community 3 - "Fidelity dataset checks"
Cohesion: 0.06
Nodes (10): arguments, declines, eval_ids, must_parse, of_kind, of_split, path, sentences (+2 more)

### Community 4 - "runtime.ml"
Cohesion: 0.04
Nodes (63): cancellation_of_internal, certificate_of_internal, closure_evidence, complete, consistency_evidence, consistency_profile, consistency_status_of_internal, equivalence_profile (+55 more)

### Community 5 - "test_real_text_audit.ml"
Cohesion: 0.08
Nodes (20): add, audit_label, audit_path, contains, count_labelled_in, count_occurrences, definitions_path, find (+12 more)

### Community 6 - "prop_to_json"
Cohesion: 0.14
Nodes (13): parse_proposition, prop_to_json, sign_to_string, st_to_json, term_to_json, query_answers_to_json, core_disagreement, description_boundary (+5 more)

### Community 7 - "Proof search and refutation"
Cohesion: 0.10
Nodes (16): check_argument, default_max_work, derive, entry, extract, indirect_proof, line, mentioned_terms (+8 more)

### Community 8 - "Guarded parsing and inference"
Cohesion: 0.07
Nodes (26): budget, compile, check, depth_failure, failure, kind_name, locate, max_argument_bytes (+18 more)

### Community 9 - "tfl_cli.ml"
Cohesion: 0.18
Nodes (7): cmd_equivalence, cmd_signed_equivalence, commands, equivalence_request, max_request_bytes, usage, with_string_fields

### Community 10 - "test_cli.ml"
Cohesion: 0.06
Nodes (9): check, checks, declarations, evidence_kinds, field, named_bindings, occurrence, S (+1 more)

### Community 11 - "test_schema.ml"
Cohesion: 0.12
Nodes (12): member, abbrev, array_field, bad, confidence_field, object_at, payload, string_field (+4 more)

### Community 12 - "Differential test corpus"
Cohesion: 0.07
Nodes (33): arbitrary_tally, corpus_exempted, corpus_prop_pin, corpus_prop_skips, corpus_term_pin, corpus_term_skips, display_control_boundary, display_control_divergences (+25 more)

### Community 13 - "verify"
Cohesion: 0.15
Nodes (12): term_eq, add, charge, exchange, parent, Line, Premise, position (+4 more)

### Community 14 - "Term Logibra decisions and surprises"
Cohesion: 0.06
Nodes (23): OCaml 4.14.5 package and CI contract, Term Logibra agent guidance, One numbered step with $next, Findings, Repeatability, Test audit · 2026-12-20, What the sample caught, Five changes that escaped detection (+15 more)

### Community 15 - "llm_client.ml"
Cohesion: 0.15
Nodes (10): disposition, Body, Fatal, Retry, max_response_bytes, response, spent, spent_usd (+2 more)

### Community 16 - "Notation round trips"
Cohesion: 0.10
Nodes (13): prop_eq, as_signed, atom, contains, corpus, fails_with, prop, prop_to (+5 more)

### Community 17 - "Translation review batches"
Cohesion: 0.08
Nodes (6): batch, display, judge_model, known_bad, results, row

### Community 18 - "Regulatory sentence sampling"
Cohesion: 0.07
Nodes (8): json_escape, mode, Corrected, Legacy, out_path, per_part, sources, split

### Community 19 - "English proof rendering"
Cohesion: 0.08
Nodes (10): proposition_of_ast, base_name, ends_in_relation, explain_proof, lowercase, read_prop, read_term, rel_tail (+2 more)

### Community 20 - "Prompt example checks"
Cohesion: 0.08
Nodes (12): all_signed, contains, covers, every_signed, every_term, exists_signed, exists_term, form (+4 more)

### Community 21 - "Definition sampling"
Cohesion: 0.07
Nodes (10): candidates, d1, d2, load, mode, Corrected, Legacy, out_path (+2 more)

### Community 22 - "test_signed_derivation.ml"
Cohesion: 0.10
Nodes (17): ada, at, bad, compile, E, first, first_drop, grid (+9 more)

### Community 23 - "Term logic expressiveness"
Cohesion: 0.07
Nodes (42): Bounded completeness and finite saturation, Ciabattoni and Rozplokhas 2023 Streamlining Input Output Logics, Counting and relational fragment complexity map, Dechter Meiri and Pearl 1991 Temporal constraint networks, Endrullis and Moss Syllogistic Logic with Most, Englebretsen 1988 Preliminary notes on a new modal syllogistic, Hampson and Kurucz 2015 Temporal Logics with Counting, Hodkinson Wolter and Zakharyaschev 2000 Decidable fragments of first-order temporal logics (+34 more)

### Community 24 - "Reference proof search"
Cohesion: 0.16
Nodes (30): applyAdd(), applyDON(), applySimp(), canonProp(), canonTerm(), checkArgument(), checkExpression(), checkInconsistent() (+22 more)

### Community 25 - "Coverage statistics"
Cohesion: 0.15
Nodes (9): all_blockers, ceiling, defs, is_ambient, is_strict, normative, pct, report (+1 more)

### Community 26 - "call"
Cohesion: 0.08
Nodes (11): to_string, call, default_path, expect_json, shim_error, start, stop, t (+3 more)

### Community 27 - "test_backcheck.ml"
Cohesion: 0.11
Nodes (4): ok_reply, p, rejects, caught_ids

### Community 28 - "JavaScript finite models"
Cohesion: 0.17
Nodes (30): allTuples(), consistent(), counterModel(), entails(), evalProp(), evalTerm(), FIXED, fuzzCategoricalExactness() (+22 more)

### Community 29 - "notation.ml"
Cohesion: 0.09
Nodes (12): cp_to_string, decode, is_ascii_digit, is_ascii_letter, is_bare_name, is_name_char, is_name_start, is_unsafe_quoted_name_char (+4 more)

### Community 30 - "find"
Cohesion: 0.09
Nodes (14): ask, decide, find, G, Names, parse, prepare, profile (+6 more)

### Community 31 - "count"
Cohesion: 0.16
Nodes (18): proof_to_json, compare_check_argument, count, diff_arbitrary_args, diff_consistency_narration, diff_core, diff_derive, diff_explain (+10 more)

### Community 32 - "JavaScript term syntax"
Cohesion: 0.08
Nodes (45): answer(), Atom(), Compound(), contradictory(), explainProof(), findCancellation(), hasLevel(), isBareName() (+37 more)

### Community 33 - "Randomized soundness checks"
Cohesion: 0.09
Nodes (19): rel, assignment, fail, fuzz_categorical, fuzz_indirect_proofs, fuzz_passive_equivalence, fuzz_relational_derivations, fuzz_statement_model (+11 more)

### Community 34 - "polyadic.ml"
Cohesion: 0.12
Nodes (18): analyze, associate, key, licenses, max_arity, nested, outside, parse (+10 more)

### Community 35 - "check_eq"
Cohesion: 0.26
Nodes (15): check_argument_error, check_argument_evidence, check_consistency, check_equivalence, check_ground_query, check_proof_shape, expected_proof, expected_proof_kind (+7 more)

### Community 36 - "Public runtime operations"
Cohesion: 0.06
Nodes (32): answer_profile, answer_schema, answer_verdict_name, ask_result, cancellation, certificate, check_consistency, compile (+24 more)

### Community 37 - "Environment variable loading"
Cohesion: 0.17
Nodes (4): get, load, parse_line, unquote

### Community 38 - "test_program.ml"
Cohesion: 0.03
Nodes (35): node_count, is_whitespace, any_level, consistency, cps_to_string, decide_equivalence, equivalence_decision, equivalent_entry (+27 more)

### Community 39 - "parse_repl_command"
Cohesion: 0.09
Nodes (18): atomic_refutation, command_and_argument, find_equivalence_delimiter, is_ascii_letter, is_bare_name_continuation, parse_repl_command, refutation_at, request (+10 more)

### Community 41 - "tfl_command.ml"
Cohesion: 0.05
Nodes (50): consistency_presentation, consistency_status, delimiter_scan, Many_delimiters, Missing_delimiter, delimiter_scan_state, Inside_bare_name, Inside_quoted_name (+42 more)

### Community 42 - "run_fidelity.ml"
Cohesion: 0.11
Nodes (16): abort_on_ceiling, argument, attempted, batch_size, call, decline, display, items_path (+8 more)

### Community 43 - "test_ground_runtime.ml"
Cohesion: 0.08
Nodes (11): G, inspect, ok, passive, positions, program, R, refused (+3 more)

### Community 45 - "harness.ml"
Cohesion: 0.08
Nodes (12): arg, check, exit_code, expect_verdict, failed, p, passed, proof_rules (+4 more)

### Community 46 - "scoped.ml"
Cohesion: 0.13
Nodes (13): ask, fields, inputs, inputs_with, profile, projection, report, row (+5 more)

### Community 47 - "test_replay.ml"
Cohesion: 0.08
Nodes (11): all_x, ask, base, compile, cover, goal, R, reject (+3 more)

### Community 48 - "rewrites"
Cohesion: 0.10
Nodes (8): m, formulas, edge, expect, result, domain, parse, reference

### Community 49 - "test_poly_ground.ml"
Cohesion: 0.12
Nodes (3): get, gift, question

### Community 50 - "test_joint.ml"
Cohesion: 0.10
Nodes (5): check_model, compare_set, cover, D, R

### Community 51 - "Unicode source positions"
Cohesion: 0.14
Nodes (11): decoded_width, codepoint_length, line_text, located, position, range, span, span_of_range (+3 more)

### Community 52 - "test_llm_client.ml"
Cohesion: 0.06
Nodes (5): C, is_body, is_fatal, is_retry, Report

### Community 53 - "Relational inference tests"
Cohesion: 0.10
Nodes (3): check_witness_extension, expect_work_limit, semantically_entails

### Community 54 - "result_json.ml"
Cohesion: 0.16
Nodes (14): advisory, cancellation_to_json, certificate_to_json, decision_record_to_json, decision_to_json, equivalents_to_json, line_to_json, occ_to_json (+6 more)

### Community 55 - "read_bounded"
Cohesion: 0.15
Nodes (8): close_noerr, file_failure, diagnostic, open_regular, operation_failure, read_bounded, regular_file_stats, unix_failure

### Community 56 - "tfl_verify.ml"
Cohesion: 0.06
Nodes (27): check, error_info, gloss_of_prop, meth, Derivation, Indirect, meth_name, Numerical (+19 more)

### Community 57 - "answer_policy.ml"
Cohesion: 0.12
Nodes (16): answer, Compared, Inconsistent, check, Closed, Model, decide, obligation (+8 more)

### Community 58 - "binary_form.ml"
Cohesion: 0.09
Nodes (23): claim, compare, compile, deny, edge, fact, Class, Edge (+15 more)

### Community 59 - "test_declarations.ml"
Cohesion: 0.07
Nodes (3): compiled, coordinates, reject

### Community 61 - "enumerate"
Cohesion: 0.07
Nodes (28): add, assign, at_point, atoms, count, coverage, enumerate, fixed (+20 more)

### Community 62 - "test_tfl_command.ml"
Cohesion: 0.04
Nodes (12): bool_field, check_json_fields, contains, count_char, int_field, json, result_or_fail, running_session (+4 more)

### Community 63 - "test_schema.ml"
Cohesion: 0.14
Nodes (5): full, ok, rejects, endpoint, of_string

### Community 65 - "Verification round trips"
Cohesion: 0.12
Nodes (7): of_json, case, check_roundtrip, glossed, nest, prop, run

### Community 66 - "signed_terms.mli"
Cohesion: 0.10
Nodes (20): answer, ask, check, compile, consistency, disagreement, local, Cases (+12 more)

### Community 67 - "test_infer.ml"
Cohesion: 0.08
Nodes (16): canon_prop, contradictory, contrapositive, flip_sign, obverse, occ_step, Occ_at, Occ_neg (+8 more)

### Community 68 - "count_prop"
Cohesion: 0.11
Nodes (9): sign, Minus, Plus, Wild, count_prop, counts, coverage, reflexivity (+1 more)

### Community 69 - "Source file interface"
Cohesion: 0.11
Nodes (18): diagnostic, failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment (+10 more)

### Community 70 - "cfr.ml"
Cohesion: 0.15
Nodes (7): candidates_of, candidates_of_legacy_reversed, candidates_of_with, words, first, second, source

### Community 72 - "run_editing_reader"
Cohesion: 0.10
Nodes (15): event, exec_tfl, input_result_json, json_records, process_exit_code, read_all, read_exact, read_streams (+7 more)

### Community 73 - "Published argument cases"
Cohesion: 0.18
Nodes (8): test, expect_not_valid, indirect, invalid, meth_name, not_valid, unknown, valid

### Community 74 - "finish"
Cohesion: 0.10
Nodes (35): consume_work, budget, ceiling, check_candidate, check_conditions, check_ground, check_prepared, check_program (+27 more)

### Community 75 - "Translation classification tests"
Cohesion: 0.15
Nodes (4): classify_one, expect, outcome_name, payload

### Community 76 - "Logibra language roadmap"
Cohesion: 0.07
Nodes (29): Offline version 1 examples and tests, Name_resolution for an unknown checked atom, Term Logibra delivery archive, Phase 2 total Tfl.Runtime API and JSON-lines process, Phase 3 UTF-8 source loader and installed tfl command, Phases 30–31 planned why, why-not and program assertions, Phase 36 planned offline examples and standard library, Representation, compiler, inference, runtime, interfaces and tooling (+21 more)

### Community 77 - "test_filters.ml"
Cohesion: 0.12
Nodes (8): compile, conditions, expect, G, join, ok, R, verdicts

### Community 79 - "find"
Cohesion: 0.09
Nodes (7): binding, find, report, result, Conflict, Rows, row

### Community 80 - "check_case"
Cohesion: 0.06
Nodes (11): ada, ben, cal, cases, check_bindings, check_case, exact, expected (+3 more)

### Community 81 - "Regulatory text decoding"
Cohesion: 0.17
Nodes (9): decode, decode_numeric, json_escape, replace_all, sections, squeeze, strip_tags, utf8_of_code (+1 more)

### Community 82 - "st"
Cohesion: 0.14
Nodes (14): can_be_plus, occurrences, term_key, add, apply_add, apply_don, apply_simp, direct (+6 more)

### Community 83 - "run_model"
Cohesion: 0.09
Nodes (5): deal, empty_tally, log_row, outcome_of, run_model

### Community 84 - "OCaml inference mechanics"
Cohesion: 0.11
Nodes (29): Infer canonicalization and immediate rules, Relational passives and pronominalization, Rules occurrence substitution, DON, Simp and Add, Add shared-subject conjunction, Atom, Neg, Compound, Rel and PropTerm, Deterministic ordering and search limits, findCancellation optional display search, Castro-Manzano, Lozano-Cobos and Reyes-Cárdenas (2018), BRAIN 9(3) (+21 more)

### Community 85 - "consistency"
Cohesion: 0.24
Nodes (5): evaluate, local, Cases, Fails, prefer

### Community 86 - "reading_list.ml"
Cohesion: 0.12
Nodes (4): conditions, G, print_key, program

### Community 87 - "json_equal"
Cohesion: 0.19
Nodes (7): json_equal, compare_on, compare_with_scope, diff_ast, is_display_control_refusal, print_fn_of, replay_matches

### Community 88 - "passives"
Cohesion: 0.10
Nodes (8): collect_names, orientations, passive, passives, pronominalization, pronominalize, scope_commutes, slot_quantity

### Community 89 - "classify"
Cohesion: 0.21
Nodes (3): classify, index_by_nl, match_key

### Community 90 - "Engine failure taxonomy and total API"
Cohesion: 0.09
Nodes (20): Differential, oracle, conformance, robustness and process tests, Terminal escaping and stdout versus stderr, Safe.check premise and conclusion attribution, test_safe contract checks and 102,000 adversarial inputs, Incomplete_search and result completeness, Lexical tokenizer refusals, Safe.parse_located and Safe.parse_term_located, Safe.parse_program guarded line parsing (+12 more)

### Community 91 - "Verification case tests"
Cohesion: 0.22
Nodes (9): class_name, expect, expect_error, invalid, not_valid, unknown, v_name, valid (+1 more)

### Community 92 - "Regulatory sampling protocols"
Cohesion: 0.13
Nodes (27): Corrected unlabeled regulatory samples, Fixed eCFR sampling choices, Legacy sampler reproduction, Sentence order correction protocol, Regulatory labeling criteria for the frozen samples, Seven regulatory blocker categories, Strict and ambient deontic readings, Changed normative and definitional selections (+19 more)

### Community 93 - "Fidelity evaluation history"
Cohesion: 0.13
Nodes (20): Alternate gold formalizations, Gold set groups A through K, Group K refusal cases, Negative E-form and level 3 evaluation gaps, Translation fidelity gold set, Whole argument verdict check, Disputed compound readings in group E, Four-character name anchoring rule (+12 more)

### Community 95 - "Translation prompt assembly"
Cohesion: 0.23
Nodes (8): few_shots, notation, output_contract, render_declines, render_pairs, system, untranslatable_examples, user

### Community 96 - "Translation smoke tests"
Cohesion: 0.19
Nodes (4): display, report, sentences, show_outcome

### Community 97 - "Independent annotation evidence"
Cohesion: 0.13
Nodes (22): downloadJson, Local JSON draft and export, Nine embedded regulatory sentences, Offline independent regulatory annotation form, Offline one-proposition decision rules, payload, responseFor, validateAll (+14 more)

### Community 98 - "Evaluation input loading"
Cohesion: 0.18
Nodes (3): load, mem, str

### Community 99 - "binary_tableau.ml"
Cohesion: 0.08
Nodes (22): binder, compare, conflict, Literal_clash, Opposed, Demands, proof, Clash (+14 more)

### Community 100 - "Anaphora tests"
Cohesion: 0.18
Nodes (5): check, checks, entails, p, verdict

### Community 101 - "test_safe.ml"
Cohesion: 0.10
Nodes (18): cancellation_probe, cases, deep_nesting, fuzz_bytes, fuzz_check, fuzz_deep, fuzz_pathological, fuzz_tokens (+10 more)

### Community 102 - "ground_terms.mli"
Cohesion: 0.07
Nodes (28): answer, ask, check, claim, Tuple, Unary, classify, classify_many (+20 more)

### Community 104 - "ground_terms.ml"
Cohesion: 0.08
Nodes (26): assumption, compare, answer, ask, check, claim, Tuple, Unary (+18 more)

### Community 105 - "Notation token types"
Cohesion: 0.18
Nodes (11): token_kind, Tok_eof, Tok_lbracket, Tok_level, Tok_lparen, Tok_minus, Tok_name, Tok_plus (+3 more)

### Community 106 - "holds"
Cohesion: 0.10
Nodes (6): evaluate, holds, index, pay, prepare, symbols

### Community 108 - "Core language contract"
Cohesion: 0.10
Nodes (15): Negative and compound terms, Normative TFL core-0.1 reference, Deterministic English display readings, Complete DNF and bounded rewrite equivalence, Term-query limits table, ASCII bare names and quoted Unicode names, Line-oriented programs and quote-aware comments, Proof ancestry and synthetic contradiction line (+7 more)

### Community 109 - "Related work in symbolic verification and natural logic"
Cohesion: 0.13
Nodes (22): Authored policybench items, Neural proposer and symbolic decider, Castro-Manzano and colleagues 2018 Programming with Term Logic, FoVer by Pei et al, Language models and Prolog execution, LINC by Olausson et al, Logic-LM by Pan et al, Mozes Aristotelian databases (+14 more)

### Community 110 - "Ordinary TFL profiles and capabilities"
Cohesion: 0.29
Nodes (7): Construction table, Ordinary TFL profiles and capabilities, Procedures and guarantees, Reader acceptance check, Selecting a profile, Statement semantics must be explicit, What the sources establish

### Community 111 - "Term logic literature"
Cohesion: 0.14
Nodes (20): Literature sweep of 2026-08-01 and synthesis, Missing-premise priority audit of 2026-08-08, GDPR Article 22 safeguards, Castro-Manzano 2019 — Tableaux for Murphree’s numerical term logic, Castro-Manzano 2020 — Modal term logic tableaux, Castro-Manzano 2024 — Syllogistic Relevance and Term Logic, Castro-Manzano, Lozano-Cobos and Reyes-Cárdenas 2018 — Programming with Term Logic, Englebretsen 1988 — Preliminary Notes on a New Modal Syllogistic (+12 more)

### Community 112 - "satisfies"
Cohesion: 0.07
Nodes (12): atom, Atoms, check, compare, encode, keys, model, satisfies (+4 more)

### Community 113 - "issue"
Cohesion: 0.13
Nodes (9): compile_inner, failure_for_program_error, issue, merge_failures, declarations, outside_premise, program_of_entries, validation_failure (+1 more)

### Community 114 - "test_ground_terms.ml"
Cohesion: 0.07
Nodes (11): a, budget, compare_case, distinct, equal, exercised, G, opposite (+3 more)

### Community 115 - "Missing-premise priority audit"
Cohesion: 0.12
Nodes (16): Contract, Evaluating a given model, Exhaustion and cost, Explicit finite universes, Missing-premise priority audit, Signed unknown and algebraic subtraction, Sommers and Englebretsen 2000 An Invitation to Formal Reasoning, Two omitted premises and candidate pairs (+8 more)

### Community 116 - "test_signed_terms.ml"
Cohesion: 0.10
Nodes (16): decide, decide, ada, decide, get, refuse, together, verified (+8 more)

### Community 117 - "escape_invalid_utf8"
Cohesion: 0.15
Nodes (3): add_byte_escape, escape_invalid_utf8, json_with_valid_utf8

### Community 118 - "Terminal input modes"
Cohesion: 0.22
Nodes (5): choose_input_mode, input_mode, Editing_terminal, Piped, Plain_terminal

### Community 119 - "Interactive command types"
Cohesion: 0.22
Nodes (9): repl_command, Repl_consistency, Repl_empty, Repl_equivalence, Repl_help, Repl_quit, Repl_reload, Repl_request (+1 more)

### Community 121 - "Rules as code"
Cohesion: 0.19
Nodes (20): Amrollahi, Lopez and Barrett 2026 — Faithful Autoformalization via Roundtrip Verification and Repair, Catala, DAPRECO knowledge base, DeonticBench, Dragoni et al. 2018 — Rule extraction from legal documents, Horner et al. 2025 — Legal text formalization into defeasible deontic logic, Kennan et al. 2025 — AI-Powered Rules as Code, LegalRuleML Core Specification 1.0 (+12 more)

### Community 122 - "Reference expression parser"
Cohesion: 0.45
Nodes (10): ParseError, Parser(), atEnd(), closeParen(), fail(), parseGroup(), parseSigned(), parseTermInner() (+2 more)

### Community 123 - "test_relation_query.ml"
Cohesion: 0.09
Nodes (12): candidates, check_row, claims, compile, find, G, k, ok (+4 more)

### Community 125 - "Public decision methods"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 126 - "test_source_file.ml"
Cohesion: 0.07
Nodes (10): descriptor_is_closed_on_exec, executable, refuses_special_file_within, with_fifo, with_temp, executable, replace_file, with_non_utf8_temp (+2 more)

### Community 127 - "File failure categories"
Cohesion: 0.22
Nodes (9): failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit (+1 more)

### Community 128 - "Source position interface"
Cohesion: 0.20
Nodes (9): codepoint_length, line_text, located, position, range, span, span_of_range, span_on_line (+1 more)

### Community 129 - "ast.ml"
Cohesion: 0.10
Nodes (17): atom_role, Individual, Other, Relation_head, iter_prop_atoms, iter_term_atoms, prop, propterm_inner (+9 more)

### Community 131 - "backcheck.ml"
Cohesion: 0.10
Nodes (12): check, judgement, max_tokens, outcome, Agrees, Disagrees, outcome_name, outcome_of (+4 more)

### Community 132 - "semantics.ml"
Cohesion: 0.18
Nodes (6): key_of, model, rand, random_model, show_model, vocab

### Community 133 - "Primary source verification"
Cohesion: 0.23
Nodes (12): Antoniou et al. 2001 — Representation Results for Defeasible Logic, Ciabattoni and Rozplokhas 2023 — Streamlining Input/Output Logics with Sequent Calculi, Constrained output and contrary-to-duty reasoning, Dechter, Meiri and Pearl 1991 — Temporal constraint networks, Disjunctive temporal constraint satisfaction, Floyd–Warshall distance matrix, Maher 2001 — Propositional Defeasible Logic has Linear Complexity, Parent and van der Torre 2019 — Input/output logics without weakening (+4 more)

### Community 134 - "return"
Cohesion: 0.20
Nodes (19): arbitrary_argument_gen, atom_gen, atomic_argument_gen, equivalence_pair_gen, level_gen, leveled_argument_gen, program_src_gen, query_term_gen (+11 more)

### Community 135 - "parse_signed"
Cohesion: 0.15
Nodes (27): advance, at_end, fail_at, is_sign, located, make_state, parse_error, parse_group (+19 more)

### Community 137 - "test_conformance.ml"
Cohesion: 0.10
Nodes (11): check_argument, consistency_method_name, consistency_result_name, contract, decision_is_complete, is_ground_query_complete, J, method_name (+3 more)

### Community 138 - "Research novelty review"
Cohesion: 0.24
Nodes (9): Abi Akl 2025 — Investigating Language Model Capabilities to Represent and Process Formal Knowledge, Bisharat et al. 2026 — Can LLMs Write Correct TLA+ Specifications, Ishay, Yang and Lee 2023 — Leveraging Large Language Models to Generate Answer Set Programs, Kartáč et al. 2026 — UFAL-CUNI at SemEval-2026 Task 11, Li and Wang 2023 — Epistemic Syllogistic, Pratt-Hartmann 2005 — Temporal prepositions and their logic, SemEval-2026 Task 11, Sweep 6 — Adversarial novelty check (+1 more)

### Community 139 - "shim.js"
Cohesion: 0.20
Nodes (8): FNS, readline, rl, protect(), readline, replay(), refute(), size()

### Community 140 - "verify_tuples"
Cohesion: 0.10
Nodes (15): alternatives, atom, edge, extension, compile, consistency, plain_base, verify_consistency (+7 more)

### Community 141 - "Public incompleteness reasons"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 142 - "rewrites"
Cohesion: 0.10
Nodes (12): Command audit, Direct derivation audit, Other controls, Test audit of signed evidence, What escaped, agreement, check_countermodel, exact (+4 more)

### Community 144 - "check_proof_shape"
Cohesion: 0.24
Nodes (5): check_term_query, corpus_path, corpus_relative_path, parse_program, proof_rule_names

### Community 145 - "finite_structure.ml"
Cohesion: 0.14
Nodes (14): compare, evaluation, formula, Block, Dyad, Keys, Members, Names (+6 more)

### Community 146 - "read"
Cohesion: 0.11
Nodes (8): library, dir, find, key, mkdir_quietly, path, read, store

### Community 147 - "Controlled natural languages"
Cohesion: 0.25
Nodes (14): Attempto Controlled English, Attempto Parsing Engine, Diproche, Discourse representation structures, Fuchs 2018 — Understanding Texts in Attempto Controlled English, Grammatical Framework, Kaljurand and Fuchs 2007 — Verbalizing OWL in Attempto Controlled English, Kuhn 2010 — Controlled English for Knowledge Representation (+6 more)

### Community 148 - "Legal reasoning formalisms"
Cohesion: 0.15
Nodes (24): Blawx, OpenFisca, Alrabbaa et al. 2020 — Finding Small Proofs for Description Logic Entailments, ASPIC+ structured argumentation, Assumption-based argumentation, Baader, Brandt and Lutz 2005 — Pushing the EL Envelope, Carneades proof standards and burden of proof, CJEU C-203/22 — Dun and Bradstreet Austria (+16 more)

### Community 149 - "step"
Cohesion: 0.09
Nodes (11): add_binder, body, Object, Predicate, solve, start, step, Branch (+3 more)

### Community 150 - "str"
Cohesion: 0.31
Nodes (8): id, mem, nls_of, normalise, str, strings, taught_nl, tfls_of

### Community 151 - "consistency"
Cohesion: 0.15
Nodes (8): dictionary, empty, compile, consistency, disagreement, prepare_disagreement, pay, require

### Community 152 - "Public evidence types"
Cohesion: 0.29
Nodes (7): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Singleton_refutation, Truth_table

### Community 153 - "complete"
Cohesion: 0.18
Nodes (3): call_once, complete, log_usage

### Community 154 - "ground_reference.ml"
Cohesion: 0.21
Nodes (8): claim, Edge, Unary, decode, edge, refuse, report, structure

### Community 155 - "search_closure"
Cohesion: 0.14
Nodes (6): assignment, joint_assignment, neg_lit, pt_add, pt_mem, search_closure

### Community 157 - "test_ask.ml"
Cohesion: 0.09
Nodes (7): accepted, ask, compare_models, compile, R, Ref, refused

### Community 159 - "add"
Cohesion: 0.10
Nodes (10): add, advance, declare, empty, entries, entry, mention, next_id (+2 more)

### Community 161 - "t"
Cohesion: 0.29
Nodes (7): t, Conflict, Incomplete_search, Input_failure, Internal_failure, Non_entailment, Success

### Community 163 - "Signed"
Cohesion: 0.09
Nodes (30): ask, assignment, binding, bindings, combined, comparison, consistency, coverage (+22 more)

### Community 164 - "Build and installation checks"
Cohesion: 0.13
Nodes (18): runs-on, steps, Logibra continuous integration, jobs, build-and-test, normal-install, Locked runtime dependencies, name (+10 more)

### Community 165 - "read_response"
Cohesion: 0.13
Nodes (5): ceiling_stop, disposition_of, read_response, with_retries, with_timeout

### Community 166 - "print_proposition"
Cohesion: 0.25
Nodes (6): print_level, print_proposition, print_sign, print_signed_term, print_term, print

### Community 167 - "reader"
Cohesion: 0.16
Nodes (6): hidden, encode, header, legacy, line, reader

### Community 168 - "runtime_json.ml"
Cohesion: 0.06
Nodes (49): answer_fields, ask_fields, atom_json, cancellation_json, certificate_json, check_json, compile_fields, completeness_json (+41 more)

### Community 169 - "Public consistency results"
Cohesion: 0.50
Nodes (4): consistency_status, Consistent, Inconsistent, Undetermined

### Community 170 - "Public query verdicts"
Cohesion: 0.50
Nodes (4): query_verdict, No, Unknown, Yes

### Community 171 - "declarations.mli"
Cohesion: 0.17
Nodes (11): check_prop, check_term, declaration, entries, extension, kind, Object, Relation (+3 more)

### Community 172 - "Graph connection analysis"
Cohesion: 0.43
Nodes (5): Corrected centrality of Runtime_json serialization, Runtime_json.to_string UTF-8 serialization, Filtered cross-community bridge analysis, run_repl command dispatch, Tokenize reach and betweenness

### Community 173 - "object_catalog.mli"
Cohesion: 0.20
Nodes (9): add, advance, declare, empty, entries, entry, mention, next_id (+1 more)

### Community 175 - "escape_terminal_field"
Cohesion: 0.14
Nodes (5): add_byte_escape, add_code_point_escape, escape_terminal_field, hex, is_terminal_format_control

### Community 176 - "Prompt overlap checks"
Cohesion: 0.18
Nodes (3): items, lines, taught_tfl

### Community 177 - "eval_prop"
Cohesion: 0.18
Nodes (4): counter_model, entails, seed, vocab_of

### Community 178 - "statements.ml"
Cohesion: 0.07
Nodes (23): ask, bit, build, claims, classes, decide_with, domain, eligible (+15 more)

### Community 179 - "Term Logibra checked answers"
Cohesion: 0.25
Nodes (8): Acceptance workload, Cost and limits, Decision table, One vocabulary, Reading the evidence, Replaying an atomic answer, Term Logibra checked answers, Why a branch closes

### Community 180 - "parse_program"
Cohesion: 0.07
Nodes (15): base, check, diagnostic, duplicate, location, mismatch, check_prop, check_term (+7 more)

### Community 181 - "Term Logibra architecture"
Cohesion: 0.23
Nodes (15): Term Logibra architecture, Ast signed terms and propositions, Decide.check_argument, Derive.saturate deterministic proof search, Notation tokenizer, parser and printer, Program queries, consistency and equivalence, Tfl.Runtime production records, Tfl.Safe public failure boundary (+7 more)

### Community 182 - "translator.ml"
Cohesion: 0.20
Nodes (5): item, max_tokens, parse_rate, run, stats

### Community 183 - "locate"
Cohesion: 0.20
Nodes (3): locate, position, t

### Community 186 - "score.ml"
Cohesion: 0.06
Nodes (31): record, bind, common_prefix, counts_as_correct, drops_one_character, empty_env, entails, env (+23 more)

### Community 187 - "refutation"
Cohesion: 0.10
Nodes (12): Ids, member, check, model, pay, point, refutation, requirement (+4 more)

### Community 188 - "error"
Cohesion: 0.18
Nodes (8): cmd_check, cmd_parse, cmd_render, error, handle, request_too_large_json, string_field, string_list_field

### Community 201 - "canon_term"
Cohesion: 0.14
Nodes (5): positive_name, canon_term, head_roles, is_proterm_name, make_head_name

### Community 207 - "find_cancellation"
Cohesion: 0.15
Nodes (5): all_zero, find_cancellation, is_atomic_categorical, numerical_decision, z_occurrences

### Community 209 - "parse_with"
Cohesion: 0.08
Nodes (23): bracket, check_sign, component, Claim, Label, formula, And, If (+15 more)

### Community 214 - "parse"
Cohesion: 0.16
Nodes (3): closed, parse, restriction

### Community 217 - "test_atomic_reference.ml"
Cohesion: 0.09
Nodes (5): exact, first, models, prop, term

### Community 224 - "decide.ml"
Cohesion: 0.19
Nodes (13): atom_key, cancellation, cancellation_node_budget, certificate, core_lit, has_level, is_atomic_prop, lit (+5 more)

### Community 225 - "named_query.mli"
Cohesion: 0.33
Nodes (5): parse, parse_condition, parsed, resolve, t

### Community 227 - "failure_kind"
Cohesion: 0.25
Nodes (8): failure_kind, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 231 - "singleton_refutation"
Cohesion: 0.67
Nodes (3): singleton_refutation, Closed, Split

### Community 232 - "points"
Cohesion: 0.07
Nodes (8): contradiction, model, points, problem, refutation, Units, verify, answer

### Community 233 - "sem_relational_prop"
Cohesion: 0.23
Nodes (9): sem_categorical_argument, sem_categorical_prop, sem_propterm_prop, sem_relational_argument, sem_relational_prop, sem_signed, diff_eval, diff_vocab (+1 more)

### Community 234 - "witness_boundary"
Cohesion: 0.12
Nodes (18): check_program_consistency, query_term, consistency_to_json, argument_record, consistency_record, diff_args, diff_consistency, diff_query_prop (+10 more)

### Community 235 - "test_signed_runtime.ml"
Cohesion: 0.06
Nodes (14): all_a, alter, ask, compile, joint, ok, q, R (+6 more)

### Community 239 - "OCaml differential handover report"
Cohesion: 0.29
Nodes (5): 604 reference strings and 2,382 checks, OCaml differential handover report, QCheck layer-specific generators, Node engine/shim.js JSON-lines comparison, 884,000-input differential handover

### Community 243 - "query_plan.ml"
Cohesion: 0.20
Nodes (7): combine, failure, Names, test, Edge, Identity, Membership

### Community 247 - "diagnostic_of_safe"
Cohesion: 0.20
Nodes (6): source_column, column_at, diagnostic_of_safe, line_at, line_number, safe_kind

### Community 248 - "Scope and preregistered predictions"
Cohesion: 0.26
Nodes (11): Defeasible priorities and tagged derivations, Maher 2001 Propositional defeasible logic has linear complexity, Matched human comparison of TFL and FOL English, Back-check prediction for c02 and c06, Block B real-text and auditability predictions, Defeasible coverage prediction, Matched FOL accuracy and auditability prediction, Non-expert auditability prediction (+3 more)

### Community 250 - "test_named_query.ml"
Cohesion: 0.14
Nodes (5): k, program, range, read, reject

### Community 251 - "protect"
Cohesion: 0.14
Nodes (15): exit_code, name, protect, unexpected_failure, prop_work, term_work, guard_input, missing_atom (+7 more)

### Community 254 - "Ground"
Cohesion: 0.11
Nodes (18): G, locate, assignment, bindings, combined, condition, Class, Different (+10 more)

### Community 265 - "rule"
Cohesion: 0.18
Nodes (10): parent, Line, Premise, position, rule, Add, Identity, IN (+2 more)

### Community 270 - "is_fixed_ref"
Cohesion: 0.17
Nodes (7): classify, classify_many, engine_error, is_fixed_ref, validate_term, sanitize_prop, sanitize_term

### Community 272 - "consistency_request"
Cohesion: 0.19
Nodes (9): runtime_success, cmd_compile, cmd_consistency, cmd_signed_consistency, compile_program, consistency_request, runtime_response, with_compiled_program (+1 more)

### Community 275 - "run"
Cohesion: 0.19
Nodes (3): read_lines, run, run_help

### Community 276 - "named_query.ml"
Cohesion: 0.11
Nodes (10): failure, parse, parse_condition, parsed, resolve, t, parse_with, range (+2 more)

### Community 305 - "eval_rel"
Cohesion: 0.18
Nodes (3): eval_rel, eval_term, lookup

### Community 311 - "f"
Cohesion: 0.18
Nodes (5): attempts_of, check, checks, raises_fatal, raises_retryable

### Community 353 - "find"
Cohesion: 0.06
Nodes (26): ask, binding, compare, decide_in, eligible, find, Groups, guard (+18 more)

### Community 402 - "columns"
Cohesion: 0.09
Nodes (11): collect, columns, compare, group, Index, Keys, reserve, t (+3 more)

### Community 421 - "cfr.ml"
Cohesion: 0.15
Nodes (11): contains, ends_protected, entities, has_lower, is_candidate, paragraphs, protected_abbrevs, split_sentences (+3 more)

### Community 426 - "database-answers.md"
Cohesion: 0.07
Nodes (33): runtime_schema, cli_schema, repl_schema, tfl check whole-file compilation, tfl-cli-0.1 one-shot JSON schema, tfl query ground support, TFL command-line reference, tfl render canonical spelling and English (+25 more)

### Community 428 - "Tfl_verify.check trace samples"
Cohesion: 0.28
Nodes (4): readTerm, readProp and explainProof, P/Z premise and conclusion trace, Tfl_verify.check trace samples, test_readings and pinned differential exemptions

### Community 435 - "read_jsonl"
Cohesion: 0.15
Nodes (4): audit_rows, original_rows, read_file, read_jsonl

### Community 440 - "sprintf"
Cohesion: 0.08
Nodes (24): ask_presentation, completeness_text, consistency_human, describe_human, describe_presentation, describe_status, equivalence_human, equivalence_presentation (+16 more)

### Community 477 - "operation_method"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 488 - "Query variables over named objects"
Cohesion: 0.25
Nodes (8): Acceptance examples, Free participants of a binary fact, Later positions and projection, Limits and coverage, One free subject, Pairs and repeated variables, Query variables over named objects, Substitution and evidence

### Community 489 - "corpus_gate"
Cohesion: 0.14
Nodes (11): comma_boundary, corpus_gate, diff_render, extract_js_strings, has_only_nested_level, level_blocks_fixed_predicate_orientation, level_word_on_relation, naive_strip (+3 more)

### Community 491 - "incompleteness"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 493 - "Quantified relations"
Cohesion: 0.20
Nodes (10): Argument API, Choosing a procedure, Closed statements, Finite bound, Meaning and direction, Nested terms, Quantified relations, Search and checking (+2 more)

### Community 494 - "source_file.ml"
Cohesion: 0.25
Nodes (7): kind_name, loaded, path, runtime, statement, statements, regular_file_message

### Community 503 - "program_request"
Cohesion: 0.22
Nodes (6): cmd_ask, cmd_describe, cmd_query, cmd_signed_ask, cmd_signed_find, program_request

### Community 504 - "test_polyadic.ml"
Cohesion: 0.09
Nodes (9): empty, get, gift, model, p, get, read, ok (+1 more)

### Community 505 - "evidence"
Cohesion: 0.29
Nodes (7): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Singleton_refutation, Truth_table

### Community 506 - "parse_in"
Cohesion: 0.06
Nodes (11): G, ground, map_assignments, parse, parse_in, slot, substitute, t (+3 more)

### Community 507 - "Signed unary class decisions"
Cohesion: 0.29
Nodes (7): Acceptance examples, Building a model, Direct rule replay, Independent replay, Questions, equivalence and evidence, Signed unary class decisions, What a term means

### Community 511 - "iter_models"
Cohesion: 0.25
Nodes (3): exhaustive_upto, iter_models, model_count

### Community 514 - "test_readings.ml"
Cohesion: 0.31
Nodes (4): check_eq, reads, reads_term, t

### Community 517 - "checked"
Cohesion: 0.22
Nodes (3): checked, project, variable

### Community 564 - "condition"
Cohesion: 0.40
Nodes (5): condition, Class, Different, Equal, Relation

### Community 581 - "error_class"
Cohesion: 0.25
Nodes (8): error_class, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 582 - "read_result"
Cohesion: 0.33
Nodes (6): read_result, Display_limit, End_of_input, Interrupted, Line, Line_too_long

### Community 584 - "Scoped proterms"
Cohesion: 0.25
Nodes (8): Distributed subject, Explicit scope, Further references, One shared object, Reader argument, Scoped proterms, Source distinctions, The local diagonal

### Community 585 - "test_runtime.ml"
Cohesion: 0.09
Nodes (4): work_limit_message, catalog_tests, compile_ok, has_evidence

### Community 587 - "Compound statements"
Cohesion: 0.25
Nodes (8): Compound statements, Decision and replay, Discriminating examples, Grammar and precedence, One class lift per path, One world and its individuals, Shared classes, Transcription

### Community 588 - "check_closure"
Cohesion: 0.29
Nodes (4): add_count, check_closure, check_inconsistent, lit_key

### Community 590 - "outside"
Cohesion: 0.53
Nodes (5): local, matrix, object_, outside, sign

### Community 591 - "t"
Cohesion: 0.40
Nodes (5): t, Each, Plain, Self, Shared

### Community 593 - "request_line"
Cohesion: 0.50
Nodes (4): request_line, End_of_input, Request, Request_too_large

### Community 598 - "singleton_refutation"
Cohesion: 0.67
Nodes (3): singleton_refutation, Closed, Split

### Community 599 - "Combining and projecting named answers"
Cohesion: 0.33
Nodes (6): Acceptance workload, Combining and projecting named answers, Coverage and projection, Host operations, Run the example, What a row establishes

### Community 602 - "kind"
Cohesion: 0.50
Nodes (4): kind, Object, Relation, Term

### Community 619 - "meth"
Cohesion: 0.40
Nodes (5): meth, Derivation, Indirect, Numerical, PZ

### Community 622 - "test"
Cohesion: 0.50
Nodes (4): test, All, Bit, Not

### Community 623 - "closure"
Cohesion: 0.67
Nodes (3): closure, Clash, Model

### Community 624 - "effect"
Cohesion: 0.67
Nodes (3): effect, Same, Test

### Community 628 - "Binary facts about named individuals"
Cohesion: 0.33
Nodes (6): Admission and source roles, Binary facts about named individuals, Decision and acceptance checks, Evidence for fixed tuples, Reading a fact, Why the unary bound still works

### Community 629 - "Signed pairs and compound terms"
Cohesion: 0.33
Nodes (6): Comparison with the printed pages, Reading a pair, Signed pairs and compound terms, Source map, Two uses of normal form, What can be flattened

### Community 636 - "Test audit of checked atomic answers"
Cohesion: 0.40
Nodes (5): Findings, Independent review and second round, Other controls, Repeated runs, Test audit of checked atomic answers

### Community 639 - "gen.ml"
Cohesion: 0.20
Nodes (14): compound_sized, G, print_argument, prop_gen, prop_sized, propterm_sized, sem_wild, signed_sized (+6 more)

### Community 641 - "test_binary.ml"
Cohesion: 0.08
Nodes (9): all_tuples, eval_prop, subset, census, compare_all, coverage, decide, get (+1 more)

### Community 652 - "rule"
Cohesion: 0.40
Nodes (5): rule, Add, Identity, IN, Simp

### Community 653 - "verdict"
Cohesion: 0.40
Nodes (5): verdict, Contradicted, Invalid, Unknown, Valid

### Community 658 - "condition"
Cohesion: 0.40
Nodes (5): condition, Class, Different, Equal, Relation

### Community 659 - "binary.ml"
Cohesion: 0.09
Nodes (17): ask, branch, check, Tableau, obligations, parse, profile, replay (+9 more)

### Community 663 - "outcome"
Cohesion: 0.40
Nodes (5): outcome, Absent, Declined, Translated, Unparseable

### Community 667 - "signed_terms.ml"
Cohesion: 0.11
Nodes (19): choice, fold_atoms, fold_term, Ids, answer, ask, check, profile (+11 more)

## Ambiguous Edges - Review These
- `Term-query limits table` → `Proof lines, certificates, numerical decisions, rewrite paths and truth tables`  [AMBIGUOUS]
  docs/core-language.md · relation: conceptually_related_to
- `Wild quantity of singular terms` → `Definite descriptions as singular terms`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-4-tfl-full-scope.md · relation: conceptually_related_to
- `Mozes 1989 — A deductive database based on Aristotelian logic` → `Algebraic recovery of omitted signed premises`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-4-tfl-full-scope.md · relation: conceptually_related_to
- `OCaml 4.14.5, opam and Dune source workflow` → `Compiler floor stated in the security document as OCaml 4.14.4`  [AMBIGUOUS]
  SECURITY.md · relation: conceptually_related_to
- `ASPIC+ structured argumentation` → `Nute-style defeasible logic`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-3-description-logic-argumentation.md · relation: conceptually_related_to
- `OWL 2 EL` → `SNOMED CT`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-3-description-logic-argumentation.md · relation: conceptually_related_to
- `Åqvist dyadic deontic systems` → `Köll 2025 SMT-Based Automated Reasoning for Åqvist’s Deontic Logics`  [AMBIGUOUS]
  docs/expressiveness-literature.md · relation: conceptually_related_to

## Knowledge Gaps
- **539 isolated node(s):** `binding`, `row`, `report`, `profile`, `max_cases` (+534 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 3187 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **459 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `finish` connect `finish` to `test_binary.ml`, `test_readings.ml`, `Fidelity dataset checks`, `test_real_text_audit.ml`, `test_conformance.ml`, `rewrites`, `English proof rendering`, `Prompt example checks`, `test_signed_derivation.ml`, `test_backcheck.ml`, `test_statements.ml`, `test_ask.ml`, `test_program.ml`, `test_ground_runtime.ml`, `harness.ml`, `test_replay.ml`, `rewrites`, `test_poly_ground.ml`, `test_joint.ml`, `Relational inference tests`, `score.ml`, `test_declarations.ml`, `test_tfl_command.ml`, `test_schema.ml`, `Verification round trips`, `test_infer.ml`, `cfr.ml`, `Published argument cases`, `test_runtime.ml`, `test_numerical.ml`, `Translation classification tests`, `test_filters.ml`, `check_case`, `parse`, `test_atomic_reference.ml`, `Verification case tests`, `test_finite.ml`, `test_relation_query.ml`, `test_signed_runtime.ml`, `test_ground_terms.ml`, `test_signed_terms.ml`, `test_polyadic.ml`, `test_named_query.ml`, `protect`, `test_source_file.ml`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Are the 57 inferred relationships involving `finish` (e.g. with `check_prepared` and `compare_inputs`) actually correct?**
  _`finish` has 57 INFERRED edges - model-reasoned connections that need verification._
- **What connects `binding`, `row`, `report` to the rest of the system?**
  _539 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_semantics.ml` be split into smaller, more focused modules?**
  _Cohesion score 0.09655172413793103 - nodes in this community are weakly interconnected._
- **Why does `Missing-premise priority audit` connect `Missing-premise priority audit` to `Scope and preregistered predictions`, `database-answers.md`, `Regulatory sampling protocols`, `Term logic literature`?**
  _High betweenness centrality (0.076) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Term-query limits table` and `Proof lines, certificates, numerical decisions, rewrite paths and truth tables`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Wild quantity of singular terms` and `Definite descriptions as singular terms`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._