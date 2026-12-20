# Graph Report - logibra  (2026-12-20)

## Corpus Check
- 201 files · ~363,196 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 28 file(s) not represented in the graph (top: (none) 15, .jsonl 8, .tfl 2)

## Summary
- 6086 nodes · 11367 edges · 698 communities (241 shown, 457 thin omitted)
- Extraction: 48% EXTRACTED · 52% INFERRED · 0% AMBIGUOUS · INFERRED: 5925 edges (avg confidence: 0.56)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1a9fcacb`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_semantics.ml
- repl_input.ml
- Fidelity dataset checks
- runtime.ml
- test_real_text_audit.ml
- consistency
- Proof search and refutation
- Guarded parsing and inference
- tfl_cli.ml
- test_cli.ml
- test_schema.ml
- Differential test corpus
- read
- Term Logibra agent guidance
- llm_client.ml
- Notation round trips
- Translation review batches
- Regulatory sentence sampling
- English proof rendering
- Prompt example checks
- Definition sampling
- rules.ml
- Term logic expressiveness
- Reference proof search
- Coverage statistics
- call
- named_bindings
- JavaScript finite models
- notation.ml
- canon_term
- prop_to_json
- JavaScript term syntax
- Randomized soundness checks
- associate
- check_eq
- Public runtime operations
- Environment variable loading
- test_program.ml
- parse_repl_command
- verify
- tfl_command.ml
- with_terminal_control_temp
- test_ground_runtime.ml
- test_signed_terms.ml
- parse
- test_replay.ml
- test_statement_scope.ml
- is_fixed_ref
- test_joint.ml
- Unicode source positions
- test_llm_client.ml
- Relational inference tests
- prop_to_json
- read_bounded
- tfl_verify.ml
- answer_policy.ml
- binary_form.ml
- test_declarations.ml
- Term Logibra public runtime API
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
- condition
- check_case
- Regulatory text decoding
- sprintf
- run_model
- OCaml inference mechanics
- test_backcheck.ml
- signed_terms.ml
- witness_boundary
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
- test_numerical.ml
- run_fidelity.ml
- Core language contract
- Related work in symbolic verification and natural logic
- Ordinary TFL profiles and capabilities
- Term logic literature
- satisfies
- issue
- test_ground_terms.ml
- Missing-premise priority audit
- test_signed_derivation.ml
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
- gen.ml
- parse_signed
- parse_response
- test_conformance.ml
- Research novelty review
- shim.js
- test_program.ml
- Public incompleteness reasons
- corpus_gate
- check_proof_shape
- binary_query.ml
- Controlled natural languages
- Legal reasoning formalisms
- step
- str
- compile
- Public evidence types
- complete
- checked
- search_closure
- signed_commands
- test_ask.ml
- add
- coreLit
- harness.ml
- Signed
- Build and installation checks
- eval_rel
- Term Logibra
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
- test_bindings.ml
- statements.ml
- Term Logibra checked answers
- parse_program
- test_score.ml
- of_kind
- locate
- Graphify project workflow
- score.ml
- refutation
- error
- test_decide.ml
- read_jsonl
- read_request_line
- Historical regulatory coverage report
- enumerate
- statement.ml
- vocab_of
- program.ml
- test_atomic_reference.ml
- value
- read_response
- named_query.mli
- failure_kind
- declarations
- with_retries
- singleton_refutation
- points
- error_class
- parse_proposition
- test_signed_runtime.ml
- classify
- OCaml differential handover report
- query_plan.ml
- diagnostic_of_safe
- meth
- test_named_query.ml
- t
- main
- rule
- inputs
- build
- run
- named_query.ml
- refusal
- signed_replay.mli
- verify
- singleton_boundary
- print_proposition
- t
- columns
- cfr.ml
- Signed unary class decisions
- Term Logibra decisions and surprises
- bare_name
- translator.ml
- Signed pairs and compound terms
- sprintf
- operation_method
- Query variables over named objects
- corpus_gate
- incompleteness
- Quantified relations
- source_file.ml
- verify_tuples
- add
- test_polyadic.ml
- evidence
- parse_in
- must_parse
- load
- replay_cost
- test_readings.ml
- test_scoped.ml
- read_rows
- Combining and projecting named answers
- condition
- product
- term
- ground
- task
- test_runtime.ml
- well_formed_utf8
- delimiter_scan_state
- length
- grade
- read_file
- verdict
- test_binary.ml
- vocabulary
- ask
- escape_key
- compile
- Optional single-file declarations
- denotation
- rule
- condition
- binary.ml
- rule
- translate
- outcome
- min
- iter_term_atoms
- test
- failwith
- parent
- out
- request_line
- get_ok
- effect
- fact
- one_world
- rand
- compile

## God Nodes (most connected - your core abstractions)
1. `finish` - 57 edges
2. `print_proposition` - 54 edges
3. `TFL expressiveness literature survey` - 49 edges
4. `Term Logibra active language roadmap` - 46 edges
5. `test` - 45 edges
6. `consume_work` - 44 edges
7. `query_term_detailed` - 41 edges
8. `guard` - 41 edges
9. `to_string` - 39 edges
10. `TFL core mechanics appendix` - 38 edges

## Surprising Connections (you probably didn't know these)
- `Independent responses and disagreement` --semantically_similar_to--> `Blinded judgments before parser checks`  [INFERRED] [semantically similar]
  tfl-verify-descr.txt → data/fidelity/real/SECOND-ANNOTATOR-PACKET.md
- `read` --calls--> `expected`  [INFERRED]
  lib/tfl/named_query.ml → test/test_bindings.ml
- `witness_boundary` --calls--> `consistency`  [INFERRED]
  test/test_differential.ml → lib/tfl/program.ml
- `print_key` --calls--> `print_term`  [INFERRED]
  examples/reading_list.ml → lib/tfl/notation.ml
- `Raw numerical levels` --semantically_similar_to--> `Inference canonical identity`  [INFERRED] [semantically similar]
  LOG.md → docs/core-language.md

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

## Communities (698 total, 457 thin omitted)

### Community 0 - "test_semantics.ml"
Cohesion: 0.08
Nodes (22): sem_categorical_prop, sem_propterm_prop, anchors, cap, categorical_tally, diff_categorical, diff_eval, diff_relational (+14 more)

### Community 2 - "repl_input.ml"
Cohesion: 0.04
Nodes (49): append_editor_byte, clear_echo, create_echo_state, create_editor_buffer, create_history, create_navigation, create_output_budget, default_editing_reader (+41 more)

### Community 4 - "runtime.ml"
Cohesion: 0.04
Nodes (69): cancellation_of_internal, certificate_of_internal, closure_evidence, compile_inner, complete, consistency_evidence, consistency_profile, consistency_status_of_internal (+61 more)

### Community 5 - "test_real_text_audit.ml"
Cohesion: 0.11
Nodes (13): audit_label, audit_path, definitions_path, find, html_packet_path, id, markdown_packet_path, mem (+5 more)

### Community 6 - "consistency"
Cohesion: 0.11
Nodes (12): dictionary, empty, evaluate, compile, consistency, local, Cases, Fails (+4 more)

### Community 7 - "Proof search and refutation"
Cohesion: 0.09
Nodes (15): default_max_work, derive, entry, extract, indirect_proof, line, mentioned_terms, proof (+7 more)

### Community 8 - "Guarded parsing and inference"
Cohesion: 0.07
Nodes (24): check, depth_failure, failure, kind_name, locate, max_argument_bytes, max_argument_premises, max_depth (+16 more)

### Community 9 - "tfl_cli.ml"
Cohesion: 0.10
Nodes (20): runtime_success, cmd_ask, cmd_compile, cmd_consistency, cmd_describe, cmd_equivalence, cmd_query, cmd_signed_ask (+12 more)

### Community 10 - "test_cli.ml"
Cohesion: 0.10
Nodes (7): checks, evidence_kinds, exe, field, occurrence, S, at

### Community 11 - "test_schema.ml"
Cohesion: 0.11
Nodes (14): member, endpoint, abbrev, array_field, bad, confidence_field, object_at, of_string (+6 more)

### Community 12 - "Differential test corpus"
Cohesion: 0.07
Nodes (32): arbitrary_tally, corpus_exempted, corpus_prop_pin, corpus_prop_skips, corpus_term_pin, corpus_term_skips, display_control_divergences, entry_points (+24 more)

### Community 13 - "read"
Cohesion: 0.11
Nodes (8): library, dir, find, key, mkdir_quietly, path, read, store

### Community 14 - "Term Logibra agent guidance"
Cohesion: 0.07
Nodes (23): Term Logibra agent guidance, Offline version 1 examples and tests, Findings, Repeatability, Test audit · 2026-12-20, What the sample caught, Findings, Independent review and second round (+15 more)

### Community 15 - "llm_client.ml"
Cohesion: 0.15
Nodes (10): disposition, Body, Fatal, Retry, max_response_bytes, response, spent, spent_usd (+2 more)

### Community 16 - "Notation round trips"
Cohesion: 0.10
Nodes (14): prop_eq, term_eq, as_signed, atom, contains, corpus, fails_with, prop (+6 more)

### Community 17 - "Translation review batches"
Cohesion: 0.08
Nodes (6): batch, display, judge_model, known_bad, results, row

### Community 18 - "Regulatory sentence sampling"
Cohesion: 0.07
Nodes (8): json_escape, mode, Corrected, Legacy, out_path, per_part, sources, split

### Community 19 - "English proof rendering"
Cohesion: 0.08
Nodes (9): base_name, ends_in_relation, explain_proof, lowercase, read_prop, read_term, rel_tail, proof_line_of_internal (+1 more)

### Community 20 - "Prompt example checks"
Cohesion: 0.08
Nodes (12): all_signed, contains, covers, every_signed, every_term, exists_signed, exists_term, form (+4 more)

### Community 21 - "Definition sampling"
Cohesion: 0.07
Nodes (10): candidates, d1, d2, load, mode, Corrected, Legacy, out_path (+2 more)

### Community 22 - "rules.ml"
Cohesion: 0.14
Nodes (14): can_be_plus, occurrences, term_key, add, apply_add, apply_don, apply_simp, direct (+6 more)

### Community 23 - "Term logic expressiveness"
Cohesion: 0.07
Nodes (43): Bounded completeness and finite saturation, Ciabattoni and Rozplokhas 2023 Streamlining Input Output Logics, Counting and relational fragment complexity map, Dechter Meiri and Pearl 1991 Temporal constraint networks, Defeasible priorities and tagged derivations, Endrullis and Moss Syllogistic Logic with Most, Englebretsen 1988 Preliminary notes on a new modal syllogistic, Hampson and Kurucz 2015 Temporal Logics with Counting (+35 more)

### Community 24 - "Reference proof search"
Cohesion: 0.16
Nodes (30): applyAdd(), applyDON(), applySimp(), canonProp(), canonTerm(), checkArgument(), checkExpression(), checkInconsistent() (+22 more)

### Community 25 - "Coverage statistics"
Cohesion: 0.15
Nodes (9): all_blockers, ceiling, defs, is_ambient, is_strict, normative, pct, report (+1 more)

### Community 26 - "call"
Cohesion: 0.09
Nodes (10): call, default_path, expect_json, shim_error, start, stop, t, scope_replay (+2 more)

### Community 28 - "JavaScript finite models"
Cohesion: 0.17
Nodes (30): allTuples(), consistent(), counterModel(), entails(), evalProp(), evalTerm(), FIXED, fuzzCategoricalExactness() (+22 more)

### Community 29 - "notation.ml"
Cohesion: 0.08
Nodes (14): cp_to_string, decode, is_ascii_digit, is_ascii_letter, is_bare_name, is_name_char, is_name_start, is_subscript_digit (+6 more)

### Community 30 - "canon_term"
Cohesion: 0.13
Nodes (5): positive_name, canon_term, head_roles, is_proterm_name, make_head_name

### Community 31 - "prop_to_json"
Cohesion: 0.20
Nodes (19): argument_record, count, diff_arbitrary_args, diff_args, diff_ast, diff_consistency, diff_core, diff_derive (+11 more)

### Community 32 - "JavaScript term syntax"
Cohesion: 0.08
Nodes (45): answer(), Atom(), Compound(), contradictory(), explainProof(), findCancellation(), hasLevel(), isBareName() (+37 more)

### Community 33 - "Randomized soundness checks"
Cohesion: 0.11
Nodes (16): rel, assignment, fail, fuzz_categorical, fuzz_indirect_proofs, fuzz_passive_equivalence, fuzz_relational_derivations, fuzz_statement_model (+8 more)

### Community 34 - "associate"
Cohesion: 0.11
Nodes (16): bind, print_sign, analyze, associate, key, max_arity, nested, outside (+8 more)

### Community 35 - "check_eq"
Cohesion: 0.21
Nodes (18): check_eq, check_argument, check_argument_error, check_argument_evidence, check_consistency, check_equivalence, check_focus_views, check_ground_query (+10 more)

### Community 36 - "Public runtime operations"
Cohesion: 0.06
Nodes (32): answer_profile, answer_schema, answer_verdict_name, ask_result, cancellation, certificate, check_consistency, compile (+24 more)

### Community 37 - "Environment variable loading"
Cohesion: 0.17
Nodes (4): get, load, parse_line, unquote

### Community 38 - "test_program.ml"
Cohesion: 0.05
Nodes (14): engine_error, validate_prop, validate_term, is_whitespace, cps_to_string, decide_equivalence, equivalents, parse_program (+6 more)

### Community 39 - "parse_repl_command"
Cohesion: 0.11
Nodes (13): command_and_argument, find_equivalence_delimiter, is_ascii_letter, is_bare_name_continuation, parse_repl_command, request, Ask, Describe (+5 more)

### Community 40 - "verify"
Cohesion: 0.19
Nodes (8): add, charge, exchange, position, verify, project, replace, require

### Community 41 - "tfl_command.ml"
Cohesion: 0.06
Nodes (43): consistency_presentation, consistency_status, delimiter_scan, Many_delimiters, Missing_delimiter, Unique_delimiter, describe_presentation, describe_status (+35 more)

### Community 42 - "with_terminal_control_temp"
Cohesion: 0.11
Nodes (12): exit_code, name, protect, unexpected_failure, with_interrupt_handler, with_raw_terminal, with_fifo, with_temp (+4 more)

### Community 43 - "test_ground_runtime.ml"
Cohesion: 0.08
Nodes (12): fact, G, inspect, ok, passive, positions, program, R (+4 more)

### Community 45 - "test_signed_terms.ml"
Cohesion: 0.10
Nodes (13): m, formulas, edge, expect, result, budget, check_result, compare_answer (+5 more)

### Community 46 - "parse"
Cohesion: 0.14
Nodes (17): binder, closed, fields, local, matrix, object_, outside, parse (+9 more)

### Community 47 - "test_replay.ml"
Cohesion: 0.10
Nodes (6): all_x, base, cover, goal, R, with_proof

### Community 48 - "test_statement_scope.ml"
Cohesion: 0.10
Nodes (4): agreement, rewrites, domain, parse

### Community 49 - "is_fixed_ref"
Cohesion: 0.67
Nodes (3): sanitize_prop, sanitize_term, valid_arbitrary_argument_gen

### Community 50 - "test_joint.ml"
Cohesion: 0.10
Nodes (5): check_model, compare_set, cover, D, R

### Community 51 - "Unicode source positions"
Cohesion: 0.14
Nodes (11): decoded_width, codepoint_length, line_text, located, position, range, span, span_of_range (+3 more)

### Community 52 - "test_llm_client.ml"
Cohesion: 0.05
Nodes (10): attempts_of, C, check, checks, is_body, is_fatal, is_retry, raises_fatal (+2 more)

### Community 53 - "Relational inference tests"
Cohesion: 0.10
Nodes (3): check_witness_extension, expect_work_limit, semantically_entails

### Community 54 - "prop_to_json"
Cohesion: 0.17
Nodes (18): prop_to_json, advisory, cancellation_to_json, certificate_to_json, consistency_to_json, decision_record_to_json, decision_to_json, equivalents_to_json (+10 more)

### Community 55 - "read_bounded"
Cohesion: 0.15
Nodes (8): close_noerr, file_failure, diagnostic, open_regular, operation_failure, read_bounded, regular_file_stats, unix_failure

### Community 56 - "tfl_verify.ml"
Cohesion: 0.13
Nodes (14): check, error_info, gloss_of_prop, meth_name, of_failure, opt, position_to_json, result (+6 more)

### Community 57 - "answer_policy.ml"
Cohesion: 0.12
Nodes (16): answer, Compared, Inconsistent, check, Closed, Model, decide, obligation (+8 more)

### Community 58 - "binary_form.ml"
Cohesion: 0.07
Nodes (22): claim, compare, compile, deny, edge, Facts, fixed, model (+14 more)

### Community 59 - "test_declarations.ml"
Cohesion: 0.08
Nodes (3): compiled, coordinates, reject

### Community 60 - "Term Logibra public runtime API"
Cohesion: 0.07
Nodes (31): runtime_schema, cli_schema, repl_schema, tfl check whole-file compilation, tfl-cli-0.1 one-shot JSON schema, tfl query ground support, TFL command-line reference, tfl render canonical spelling and English (+23 more)

### Community 61 - "enumerate"
Cohesion: 0.07
Nodes (27): add, assign, at_point, atoms, count, coverage, enumerate, fixed (+19 more)

### Community 62 - "test_tfl_command.ml"
Cohesion: 0.04
Nodes (11): bool_field, check_json_fields, count_char, event, int_field, json, result_or_fail, running_session (+3 more)

### Community 63 - "test_schema.ml"
Cohesion: 0.17
Nodes (3): full, ok, rejects

### Community 65 - "Verification round trips"
Cohesion: 0.12
Nodes (8): of_json, case, check_roundtrip, glossed, nest, prop, run, v_name

### Community 66 - "signed_terms.mli"
Cohesion: 0.10
Nodes (20): answer, ask, check, compile, consistency, disagreement, local, Cases (+12 more)

### Community 67 - "test_infer.ml"
Cohesion: 0.07
Nodes (17): canon_prop, contradictory, contrapositive, flip_sign, obverse, occ_step, Occ_at, Occ_neg (+9 more)

### Community 68 - "count_prop"
Cohesion: 0.14
Nodes (5): count_prop, counts, coverage, reflexivity, term_reflexivity

### Community 69 - "Source file interface"
Cohesion: 0.11
Nodes (18): diagnostic, failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment (+10 more)

### Community 70 - "cfr.ml"
Cohesion: 0.15
Nodes (7): candidates_of, candidates_of_legacy_reversed, candidates_of_with, words, first, second, source

### Community 72 - "run_editing_reader"
Cohesion: 0.09
Nodes (15): to_string, exec_tfl, input_result_json, json_records, process_exit_code, read_all, read_exact, read_streams (+7 more)

### Community 73 - "Published argument cases"
Cohesion: 0.18
Nodes (8): test, expect_not_valid, indirect, invalid, meth_name, not_valid, unknown, valid

### Community 74 - "finish"
Cohesion: 0.06
Nodes (60): consume_work, prop_work, term_work, budget, ceiling, check_candidate, check_conditions, check_ground (+52 more)

### Community 75 - "Translation classification tests"
Cohesion: 0.15
Nodes (4): classify_one, expect, outcome_name, payload

### Community 76 - "Logibra language roadmap"
Cohesion: 0.10
Nodes (25): Source positions and half-open spans, Name_resolution for an unknown checked atom, Phase 5 source spans and compiler diagnostics, Phases 30–31 planned why, why-not and program assertions, Representation, compiler, inference, runtime, interfaces and tooling, Phase 10 planned Szabolcsi and Peterson profiles, Phase 11 planned monadic cardinality decision, Phase 12 planned numerical relational complexes (+17 more)

### Community 77 - "test_filters.ml"
Cohesion: 0.11
Nodes (9): classes, compile, conditions, expect, G, join, ok, R (+1 more)

### Community 79 - "condition"
Cohesion: 0.40
Nodes (5): condition, Class, Different, Equal, Relation

### Community 80 - "check_case"
Cohesion: 0.10
Nodes (3): check_bindings, check_case, limits

### Community 81 - "Regulatory text decoding"
Cohesion: 0.17
Nodes (9): decode, decode_numeric, json_escape, replace_all, sections, squeeze, strip_tags, utf8_of_code (+1 more)

### Community 82 - "sprintf"
Cohesion: 0.18
Nodes (14): atomic_refutation, completeness_text, consistency_human, describe_human, equivalence_human, model, query_human, query_presentation (+6 more)

### Community 83 - "run_model"
Cohesion: 0.09
Nodes (5): deal, empty_tally, log_row, outcome_of, run_model

### Community 84 - "OCaml inference mechanics"
Cohesion: 0.09
Nodes (40): Term Logibra architecture, Ast signed terms and propositions, Decide.check_argument, Derive.saturate deterministic proof search, Infer canonicalization and immediate rules, Notation tokenizer, parser and printer, Program queries, consistency and equivalence, Relational passives and pronominalization (+32 more)

### Community 85 - "test_backcheck.ml"
Cohesion: 0.10
Nodes (4): ok_reply, p, rejects, caught_ids

### Community 86 - "signed_terms.ml"
Cohesion: 0.10
Nodes (20): choice, fold_atoms, fold_term, Ids, answer, ask, check, disagreement (+12 more)

### Community 87 - "witness_boundary"
Cohesion: 0.17
Nodes (10): json_equal, compare_check_argument, compare_on, compare_with_scope, core_disagreement, expect_with_scope, is_display_control_refusal, print_fn_of (+2 more)

### Community 88 - "passives"
Cohesion: 0.09
Nodes (12): Dyadic transcription, Higher arity, Passive check, is_fixed_ref, collect_names, orientations, passive, passives (+4 more)

### Community 89 - "classify"
Cohesion: 0.21
Nodes (3): classify, index_by_nl, match_key

### Community 90 - "Engine failure taxonomy and total API"
Cohesion: 0.09
Nodes (22): Differential, oracle, conformance, robustness and process tests, Terminal escaping and stdout versus stderr, Safe.check premise and conclusion attribution, test_safe contract checks and 102,000 adversarial inputs, Incomplete_search and result completeness, Lexical tokenizer refusals, Safe.parse_located and Safe.parse_term_located, Safe.parse_program guarded line parsing (+14 more)

### Community 91 - "Verification case tests"
Cohesion: 0.24
Nodes (8): class_name, expect, expect_error, invalid, not_valid, unknown, v_name, valid

### Community 92 - "Regulatory sampling protocols"
Cohesion: 0.21
Nodes (16): Corrected unlabeled regulatory samples, Fixed eCFR sampling choices, Legacy sampler reproduction, Sentence order correction protocol, Changed normative and definitional selections, Invalidated regulatory coverage estimates, Regulatory coverage erratum of August 11, D1 definitions sections (+8 more)

### Community 93 - "Fidelity evaluation history"
Cohesion: 0.11
Nodes (23): Alternate gold formalizations, Gold set groups A through K, Group K refusal cases, Negative E-form and level 3 evaluation gaps, Translation fidelity gold set, Whole argument verdict check, Disputed compound readings in group E, Four-character name anchoring rule (+15 more)

### Community 95 - "Translation prompt assembly"
Cohesion: 0.23
Nodes (8): few_shots, notation, output_contract, render_declines, render_pairs, system, untranslatable_examples, user

### Community 96 - "Translation smoke tests"
Cohesion: 0.19
Nodes (4): display, report, sentences, show_outcome

### Community 97 - "Independent annotation evidence"
Cohesion: 0.12
Nodes (24): downloadJson, Local JSON draft and export, Nine embedded regulatory sentences, Offline independent regulatory annotation form, Offline one-proposition decision rules, payload, responseFor, validateAll (+16 more)

### Community 98 - "Evaluation input loading"
Cohesion: 0.18
Nodes (3): load, mem, str

### Community 99 - "binary_tableau.ml"
Cohesion: 0.10
Nodes (13): compare, conflict, Literal_clash, Opposed, Demands, proof, Clash, Split (+5 more)

### Community 100 - "Anaphora tests"
Cohesion: 0.18
Nodes (5): check, checks, entails, p, verdict

### Community 101 - "test_safe.ml"
Cohesion: 0.10
Nodes (20): check_inconsistent, cancellation_probe, cases, deep_nesting, fuzz_bytes, fuzz_check, fuzz_deep, fuzz_pathological (+12 more)

### Community 102 - "ground_terms.mli"
Cohesion: 0.07
Nodes (27): answer, ask, check, claim, Tuple, Unary, classify, compile (+19 more)

### Community 104 - "ground_terms.ml"
Cohesion: 0.10
Nodes (20): assumption, answer, ask, check, claim, Tuple, Unary, deny (+12 more)

### Community 105 - "Notation token types"
Cohesion: 0.18
Nodes (11): token_kind, Tok_eof, Tok_lbracket, Tok_level, Tok_lparen, Tok_minus, Tok_name, Tok_plus (+3 more)

### Community 107 - "run_fidelity.ml"
Cohesion: 0.11
Nodes (16): abort_on_ceiling, argument, attempted, batch_size, call, decline, display, items_path (+8 more)

### Community 108 - "Core language contract"
Cohesion: 0.13
Nodes (14): Negative and compound terms, Normative TFL core-0.1 reference, Deterministic English display readings, Complete DNF and bounded rewrite equivalence, Term-query limits table, ASCII bare names and quoted Unicode names, Proof ancestry and synthetic contradiction line, Opaque propositional terms and one-member semantics (+6 more)

### Community 109 - "Related work in symbolic verification and natural logic"
Cohesion: 0.11
Nodes (27): Authored policybench items, Neural proposer and symbolic decider, Castro-Manzano and colleagues 2018 Programming with Term Logic, FoVer by Pei et al, Language models and Prolog execution, LINC by Olausson et al, Logic-LM by Pan et al, Matched human comparison of TFL and FOL English (+19 more)

### Community 110 - "Ordinary TFL profiles and capabilities"
Cohesion: 0.29
Nodes (7): Construction table, Ordinary TFL profiles and capabilities, Procedures and guarantees, Reader acceptance check, Selecting a profile, Statement semantics must be explicit, What the sources establish

### Community 111 - "Term logic literature"
Cohesion: 0.14
Nodes (20): Literature sweep of 2026-08-01 and synthesis, Missing-premise priority audit of 2026-08-08, GDPR Article 22 safeguards, Castro-Manzano 2019 — Tableaux for Murphree’s numerical term logic, Castro-Manzano 2020 — Modal term logic tableaux, Castro-Manzano 2024 — Syllogistic Relevance and Term Logic, Castro-Manzano, Lozano-Cobos and Reyes-Cárdenas 2018 — Programming with Term Logic, Englebretsen 1988 — Preliminary Notes on a New Modal Syllogistic (+12 more)

### Community 112 - "satisfies"
Cohesion: 0.08
Nodes (10): atom, check, encode, keys, model, satisfies, unknown, unsupported (+2 more)

### Community 113 - "issue"
Cohesion: 0.36
Nodes (4): issue, declarations, program_of_entries, verify

### Community 114 - "test_ground_terms.ml"
Cohesion: 0.08
Nodes (9): a, budget, compare_case, distinct, equal, G, opposite, parse (+1 more)

### Community 115 - "Missing-premise priority audit"
Cohesion: 0.10
Nodes (22): Missing-premise priority audit, Signed unknown and algebraic subtraction, Sommers and Englebretsen 2000 An Invitation to Formal Reasoning, Two omitted premises and candidate pairs, Sommers and Englebretsen term algebra, Reconstruction of philosophical arguments, Distributed subject, Explicit scope (+14 more)

### Community 116 - "test_signed_derivation.ml"
Cohesion: 0.09
Nodes (21): Command audit, Direct derivation audit, Other controls, Test audit of signed evidence, What escaped, ada, bad, compile (+13 more)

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
Nodes (11): candidates, check_row, claims, compile, find, G, k, ok (+3 more)

### Community 125 - "Public decision methods"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 126 - "test_source_file.ml"
Cohesion: 0.06
Nodes (8): conditions, G, print_key, program, descriptor_is_closed_on_exec, executable, refuses_special_file_within, executable

### Community 127 - "File failure categories"
Cohesion: 0.22
Nodes (9): failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit (+1 more)

### Community 128 - "Source position interface"
Cohesion: 0.20
Nodes (9): codepoint_length, line_text, located, position, range, span, span_of_range, span_on_line (+1 more)

### Community 129 - "ast.ml"
Cohesion: 0.13
Nodes (14): atom_role, Individual, Other, Relation_head, iter_prop_atoms, prop, propterm_inner, Inner_prop (+6 more)

### Community 131 - "backcheck.ml"
Cohesion: 0.08
Nodes (14): readable_orientation, check, judgement, max_tokens, outcome, Agrees, Disagrees, outcome_name (+6 more)

### Community 132 - "semantics.ml"
Cohesion: 0.08
Nodes (12): all_tuples, exhaustive_upto, iter_models, key_of, model, model_count, rand, random_model (+4 more)

### Community 133 - "Primary source verification"
Cohesion: 0.23
Nodes (12): Antoniou et al. 2001 — Representation Results for Defeasible Logic, Ciabattoni and Rozplokhas 2023 — Streamlining Input/Output Logics with Sequent Calculi, Constrained output and contrary-to-duty reasoning, Dechter, Meiri and Pearl 1991 — Temporal constraint networks, Disjunctive temporal constraint satisfaction, Floyd–Warshall distance matrix, Maher 2001 — Propositional Defeasible Logic has Linear Complexity, Parent and van der Torre 2019 — Input/output logics without weakening (+4 more)

### Community 134 - "gen.ml"
Cohesion: 0.14
Nodes (33): arbitrary_argument_gen, atom_gen, atomic_argument_gen, compound_sized, equivalence_pair_gen, G, level_gen, leveled_argument_gen (+25 more)

### Community 135 - "parse_signed"
Cohesion: 0.17
Nodes (26): advance, at_end, fail_at, is_sign, located, make_state, parse_group, parse_proposition_located (+18 more)

### Community 137 - "test_conformance.ml"
Cohesion: 0.12
Nodes (8): consistency_method_name, consistency_result_name, contract, decision_is_complete, is_ground_query_complete, J, query_verdict_name, U

### Community 138 - "Research novelty review"
Cohesion: 0.24
Nodes (9): Abi Akl 2025 — Investigating Language Model Capabilities to Represent and Process Formal Knowledge, Bisharat et al. 2026 — Can LLMs Write Correct TLA+ Specifications, Ishay, Yang and Lee 2023 — Leveraging Large Language Models to Generate Answer Set Programs, Kartáč et al. 2026 — UFAL-CUNI at SemEval-2026 Task 11, Li and Wang 2023 — Epistemic Syllogistic, Pratt-Hartmann 2005 — Temporal prepositions and their logic, SemEval-2026 Task 11, Sweep 6 — Adversarial novelty check (+1 more)

### Community 139 - "shim.js"
Cohesion: 0.20
Nodes (8): FNS, readline, rl, protect(), readline, replay(), refute(), size()

### Community 141 - "Public incompleteness reasons"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 142 - "corpus_gate"
Cohesion: 0.28
Nodes (12): comma_boundary, diff_consistency_narration, diff_explain, diff_render, has_only_nested_level, level_blocks_fixed_predicate_orientation, level_word_on_relation, note_deviation (+4 more)

### Community 144 - "check_proof_shape"
Cohesion: 0.18
Nodes (8): check_proof_shape, check_term_query, corpus_path, corpus_relative_path, json_string_list, parse_program, proof_final_text, proof_rule_names

### Community 146 - "binary_query.ml"
Cohesion: 0.22
Nodes (6): binding, report, result, Conflict, Rows, row

### Community 147 - "Controlled natural languages"
Cohesion: 0.25
Nodes (14): Attempto Controlled English, Attempto Parsing Engine, Diproche, Discourse representation structures, Fuchs 2018 — Understanding Texts in Attempto Controlled English, Grammatical Framework, Kaljurand and Fuchs 2007 — Verbalizing OWL in Attempto Controlled English, Kuhn 2010 — Controlled English for Knowledge Representation (+6 more)

### Community 148 - "Legal reasoning formalisms"
Cohesion: 0.15
Nodes (24): Blawx, OpenFisca, Alrabbaa et al. 2020 — Finding Small Proofs for Description Logic Entailments, ASPIC+ structured argumentation, Assumption-based argumentation, Baader, Brandt and Lutz 2005 — Pushing the EL Envelope, Carneades proof standards and burden of proof, CJEU C-203/22 — Dun and Bradstreet Austria (+16 more)

### Community 149 - "step"
Cohesion: 0.12
Nodes (8): add_binder, body, Object, Predicate, step, Branch, Done, Fail

### Community 150 - "str"
Cohesion: 0.31
Nodes (8): id, mem, nls_of, normalise, str, strings, taught_nl, tfls_of

### Community 151 - "compile"
Cohesion: 0.13
Nodes (8): alternatives, atom, extension, compile, consistency, pay, self, solve

### Community 152 - "Public evidence types"
Cohesion: 0.29
Nodes (7): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Singleton_refutation, Truth_table

### Community 153 - "complete"
Cohesion: 0.18
Nodes (3): call_once, complete, log_usage

### Community 154 - "checked"
Cohesion: 0.25
Nodes (6): checked, obligations, ask, project, run, verify

### Community 155 - "search_closure"
Cohesion: 0.05
Nodes (46): add_count, all_zero, assignment, cancellation, cancellation_node_budget, certificate, check_argument, check_closure (+38 more)

### Community 157 - "test_ask.ml"
Cohesion: 0.09
Nodes (7): accepted, ask, compare_models, compile, R, Ref, refused

### Community 159 - "add"
Cohesion: 0.10
Nodes (10): add, advance, declare, empty, entries, entry, mention, next_id (+2 more)

### Community 161 - "harness.ml"
Cohesion: 0.11
Nodes (11): arg, check, exit_code, expect_verdict, failed, gate, p, passed (+3 more)

### Community 163 - "Signed"
Cohesion: 0.09
Nodes (30): ask, assignment, binding, bindings, combined, comparison, consistency, coverage (+22 more)

### Community 164 - "Build and installation checks"
Cohesion: 0.13
Nodes (18): runs-on, steps, Logibra continuous integration, jobs, build-and-test, normal-install, Locked runtime dependencies, name (+10 more)

### Community 165 - "eval_rel"
Cohesion: 0.16
Nodes (3): eval_rel, eval_term, lookup

### Community 166 - "Term Logibra"
Cohesion: 0.16
Nodes (9): OCaml 4.14.5 package and CI contract, logibra-engine, Legacy check, parse and render replies, Socrates and mortality program, Archived Phase 5 guide bookmark, MIT license, OCaml 4.14.5, opam and Dune source workflow, Term Logibra (+1 more)

### Community 167 - "reader"
Cohesion: 0.16
Nodes (6): hidden, encode, header, legacy, line, reader

### Community 168 - "runtime_json.ml"
Cohesion: 0.07
Nodes (46): answer_fields, ask_fields, atom_json, cancellation_json, certificate_json, check_json, compile_fields, completeness_json (+38 more)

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
Cohesion: 0.08
Nodes (7): add_byte_escape, add_code_point_escape, escape_terminal_field, hex, is_terminal_format_control, code_point_at, rendered_excerpt

### Community 176 - "Prompt overlap checks"
Cohesion: 0.18
Nodes (3): items, lines, taught_tfl

### Community 177 - "test_bindings.ml"
Cohesion: 0.13
Nodes (8): ada, ben, cal, cases, exact, expected, library, reader

### Community 178 - "statements.ml"
Cohesion: 0.10
Nodes (20): ask, ask, bit, claims, decide_with, domain, eligible, eval (+12 more)

### Community 179 - "Term Logibra checked answers"
Cohesion: 0.25
Nodes (8): Acceptance workload, Cost and limits, Decision table, One vocabulary, Reading the evidence, Replaying an atomic answer, Term Logibra checked answers, Why a branch closes

### Community 180 - "parse_program"
Cohesion: 0.06
Nodes (19): base, check, diagnostic, duplicate, location, mismatch, check_prop, check_term (+11 more)

### Community 181 - "test_score.ml"
Cohesion: 0.17
Nodes (9): record, counts_as_correct, exactly_equal, grade_against, grade_name, structurally_equal, expect, grade (+1 more)

### Community 182 - "of_kind"
Cohesion: 0.22
Nodes (7): arguments, declines, eval_ids, of_kind, of_split, sentences, split

### Community 183 - "locate"
Cohesion: 0.18
Nodes (3): locate, position, t

### Community 186 - "score.ml"
Cohesion: 0.13
Nodes (15): common_prefix, drops_one_character, empty_env, entails, env, is_prefix, is_subsequence, iso_ordered (+7 more)

### Community 187 - "refutation"
Cohesion: 0.11
Nodes (9): Ids, member, check, model, pay, point, refutation, requirement (+1 more)

### Community 188 - "error"
Cohesion: 0.13
Nodes (10): cmd_check, cmd_parse, cmd_render, cmd_signed_find, error, handle, request_too_large_json, string_field (+2 more)

### Community 203 - "read_jsonl"
Cohesion: 0.15
Nodes (4): audit_rows, original_rows, read_file, read_jsonl

### Community 207 - "Historical regulatory coverage report"
Cohesion: 0.24
Nodes (11): Regulatory labeling criteria for the frozen samples, Seven regulatory blocker categories, Strict and ambient deontic readings, Core TFL conformance examples, Historical translation fidelity artifacts, Repository data policy, Blocker co-occurrence in the historical sample, Frozen normative and definitional percentages (+3 more)

### Community 208 - "enumerate"
Cohesion: 0.11
Nodes (11): claim, Edge, Unary, decode, edge, enumerate, holds, refuse (+3 more)

### Community 209 - "statement.ml"
Cohesion: 0.08
Nodes (23): bracket, check_sign, component, Claim, Label, formula, And, If (+15 more)

### Community 211 - "vocab_of"
Cohesion: 0.16
Nodes (5): counter_model, entails, eval_prop, seed, vocab_of

### Community 214 - "program.ml"
Cohesion: 0.07
Nodes (22): consistency, equivalence_decision, equivalent_entry, line_code, line_code_with_start, max_dnf_bytes, max_truth_table_node_visits, parsed_program (+14 more)

### Community 217 - "test_atomic_reference.ml"
Cohesion: 0.08
Nodes (8): Atoms, compare, t, exact, first, models, prop, term

### Community 219 - "value"
Cohesion: 0.18
Nodes (4): value, Known, Need, descriptor_target_is_open

### Community 225 - "named_query.mli"
Cohesion: 0.33
Nodes (5): parse, parse_condition, parsed, resolve, t

### Community 226 - "failure_kind"
Cohesion: 0.25
Nodes (8): failure_kind, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 230 - "with_retries"
Cohesion: 0.22
Nodes (3): ceiling_stop, with_retries, with_timeout

### Community 231 - "singleton_refutation"
Cohesion: 0.67
Nodes (3): singleton_refutation, Closed, Split

### Community 232 - "points"
Cohesion: 0.07
Nodes (8): contradiction, model, points, problem, refutation, Units, verify, answer

### Community 233 - "error_class"
Cohesion: 0.25
Nodes (8): error_class, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 234 - "parse_proposition"
Cohesion: 0.18
Nodes (8): parse_proposition, sign_to_string, st_to_json, term_to_json, description_boundary, negative_control, ocaml_parse, quantity_boundary

### Community 235 - "test_signed_runtime.ml"
Cohesion: 0.06
Nodes (6): all_a, joint, q, R, S, source

### Community 236 - "classify"
Cohesion: 0.20
Nodes (3): classify, head_roles, plain_base

### Community 239 - "OCaml differential handover report"
Cohesion: 0.20
Nodes (6): One numbered step with $next, 604 reference strings and 2,382 checks, OCaml differential handover report, QCheck layer-specific generators, Node engine/shim.js JSON-lines comparison, 884,000-input differential handover

### Community 243 - "query_plan.ml"
Cohesion: 0.20
Nodes (7): combine, failure, Names, test, Edge, Identity, Membership

### Community 247 - "diagnostic_of_safe"
Cohesion: 0.20
Nodes (6): source_column, column_at, diagnostic_of_safe, line_at, line_number, safe_kind

### Community 248 - "meth"
Cohesion: 0.40
Nodes (5): meth, Derivation, Indirect, Numerical, PZ

### Community 250 - "test_named_query.ml"
Cohesion: 0.18
Nodes (5): k, program, range, read, reject

### Community 251 - "t"
Cohesion: 0.29
Nodes (7): t, Conflict, Incomplete_search, Input_failure, Internal_failure, Non_entailment, Success

### Community 254 - "main"
Cohesion: 0.16
Nodes (11): emit_failure, emit_repl_result, emit_result, failure_json, human_diagnostic, outcome_json, output_human, output_json (+3 more)

### Community 265 - "rule"
Cohesion: 0.18
Nodes (10): parent, Line, Premise, position, rule, Add, Identity, IN (+2 more)

### Community 270 - "inputs"
Cohesion: 0.14
Nodes (4): inputs, variable, inputs_with, parse

### Community 275 - "run"
Cohesion: 0.19
Nodes (3): read_lines, run, run_help

### Community 276 - "named_query.ml"
Cohesion: 0.11
Nodes (10): failure, parse, parse_condition, parsed, resolve, t, parse_with, range (+2 more)

### Community 283 - "refusal"
Cohesion: 0.50
Nodes (4): refusal, Cap_exceeded, Overflow, Unmodeled

### Community 305 - "verify"
Cohesion: 0.16
Nodes (8): compare, edge, Relations, verify_consistency, t, Tuples, verify, with_claim

### Community 311 - "singleton_boundary"
Cohesion: 0.21
Nodes (7): consistency_record, difference, inconsistency_record, joint, joint_argument, query_record, singleton_boundary

### Community 340 - "print_proposition"
Cohesion: 0.19
Nodes (8): proposition_of_ast, print_level, print_proposition, print_signed_term, print_term, describe, term_of_ast, print

### Community 353 - "t"
Cohesion: 0.40
Nodes (5): t, Each, Plain, Self, Shared

### Community 402 - "columns"
Cohesion: 0.09
Nodes (8): collect, columns, compare, group, Index, Keys, reserve, t

### Community 421 - "cfr.ml"
Cohesion: 0.15
Nodes (11): contains, ends_protected, entities, has_lower, is_candidate, paragraphs, protected_abbrevs, split_sentences (+3 more)

### Community 426 - "Signed unary class decisions"
Cohesion: 0.29
Nodes (7): Acceptance examples, Building a model, Direct rule replay, Independent replay, Questions, equivalence and evidence, Signed unary class decisions, What a term means

### Community 428 - "Term Logibra decisions and surprises"
Cohesion: 0.10
Nodes (9): Indirect proof with a counterclaim and contradiction, P/Z premise and conclusion trace, Tfl_verify.check trace samples, test_readings and pinned differential exemptions, Castro-Manzano et al. 2018 validity tables, Term Logibra decisions and surprises, Sommers and Englebretsen, An Invitation to Formal Reasoning (2000), 62 literature-based regression cases (+1 more)

### Community 434 - "translator.ml"
Cohesion: 0.20
Nodes (5): item, max_tokens, parse_rate, run, stats

### Community 435 - "Signed pairs and compound terms"
Cohesion: 0.33
Nodes (6): Comparison with the printed pages, Reading a pair, Signed pairs and compound terms, Source map, Two uses of normal form, What can be flattened

### Community 440 - "sprintf"
Cohesion: 0.12
Nodes (8): ask_presentation, evaluate, present_question, signed_ask_presentation, signed_find_presentation, side, On_predicate, On_subject

### Community 477 - "operation_method"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 488 - "Query variables over named objects"
Cohesion: 0.25
Nodes (8): Acceptance examples, Free participants of a binary fact, Later positions and projection, Limits and coverage, One free subject, Pairs and repeated variables, Query variables over named objects, Substitution and evidence

### Community 489 - "corpus_gate"
Cohesion: 0.09
Nodes (5): corpus_gate, display_control_boundary, extract_js_strings, naive_strip, strippers_agree

### Community 491 - "incompleteness"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 493 - "Quantified relations"
Cohesion: 0.20
Nodes (10): Argument API, Choosing a procedure, Closed statements, Finite bound, Meaning and direction, Nested terms, Quantified relations, Search and checking (+2 more)

### Community 494 - "source_file.ml"
Cohesion: 0.22
Nodes (9): For_testing, kind_name, load, loaded, path, runtime, statement, statements (+1 more)

### Community 503 - "add"
Cohesion: 0.25
Nodes (4): add, count_labelled_in, original_accepted, unique_by_text

### Community 505 - "evidence"
Cohesion: 0.29
Nodes (7): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Singleton_refutation, Truth_table

### Community 506 - "parse_in"
Cohesion: 0.06
Nodes (12): find, G, ground, parse, parse_in, slot, substitute, t (+4 more)

### Community 511 - "replay_cost"
Cohesion: 0.38
Nodes (3): reject, replay_cost, valid

### Community 514 - "test_readings.ml"
Cohesion: 0.29
Nodes (3): reads, reads_term, t

### Community 517 - "test_scoped.ml"
Cohesion: 0.08
Nodes (9): ada, decide, get, refuse, together, ok, refused, decide (+1 more)

### Community 531 - "Combining and projecting named answers"
Cohesion: 0.33
Nodes (6): Acceptance workload, Combining and projecting named answers, Coverage and projection, Host operations, Run the example, What a row establishes

### Community 564 - "condition"
Cohesion: 0.40
Nodes (5): condition, Class, Different, Equal, Relation

### Community 582 - "term"
Cohesion: 0.33
Nodes (6): term, Atom, Compound, Neg, PropTerm, Rel

### Community 584 - "task"
Cohesion: 0.33
Nodes (6): task, Bind, Demand, Instance, Literal, Matrix

### Community 585 - "test_runtime.ml"
Cohesion: 0.08
Nodes (4): work_limit_message, catalog_tests, compile_ok, has_evidence

### Community 593 - "delimiter_scan_state"
Cohesion: 0.50
Nodes (4): delimiter_scan_state, Inside_bare_name, Inside_quoted_name, Outside_name

### Community 598 - "length"
Cohesion: 0.60
Nodes (3): contains, count_occurrences, find_substring_from

### Community 623 - "grade"
Cohesion: 0.33
Nodes (6): grade, Equivalent, Exact, Structural, Unparseable, Wrong

### Community 628 - "verdict"
Cohesion: 0.33
Nodes (6): verdict, Contradicted, Error, Invalid, Unknown, Valid

### Community 641 - "test_binary.ml"
Cohesion: 0.11
Nodes (7): census, compare_all, coverage, decide, get, exercised, total

### Community 652 - "ask"
Cohesion: 0.33
Nodes (4): ask, ok, reject, valid

### Community 653 - "escape_key"
Cohesion: 0.40
Nodes (5): escape_key, Delete, Ignore, Newer, Older

### Community 655 - "Optional single-file declarations"
Cohesion: 0.40
Nodes (5): Acceptance checks, Optional single-file declarations, Source forms, Symbols and collisions, Validation and evidence

### Community 657 - "rule"
Cohesion: 0.40
Nodes (5): rule, Complement, Name, Universal, Witness

### Community 658 - "condition"
Cohesion: 0.40
Nodes (5): condition, Class, Different, Equal, Relation

### Community 659 - "binary.ml"
Cohesion: 0.10
Nodes (13): branch, check, Tableau, parse, profile, replay, report, run (+5 more)

### Community 661 - "rule"
Cohesion: 0.40
Nodes (5): rule, Add, Identity, IN, Simp

### Community 663 - "outcome"
Cohesion: 0.40
Nodes (5): outcome, Absent, Declined, Translated, Unparseable

### Community 667 - "test"
Cohesion: 0.50
Nodes (4): test, All, Bit, Not

### Community 668 - "failwith"
Cohesion: 0.50
Nodes (3): alter, refused, with_proof

### Community 674 - "parent"
Cohesion: 0.67
Nodes (3): parent, Line, Premise

### Community 676 - "request_line"
Cohesion: 0.50
Nodes (4): request_line, End_of_input, Request, Request_too_large

### Community 681 - "effect"
Cohesion: 0.67
Nodes (3): effect, Same, Test

### Community 683 - "fact"
Cohesion: 0.67
Nodes (3): fact, Class, Edge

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
- **510 isolated node(s):** `profile`, `max_arity`, `t`, `source`, `shift` (+505 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 3066 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **457 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `finish` connect `finish` to `test_binary.ml`, `test_readings.ml`, `Fidelity dataset checks`, `test_real_text_audit.ml`, `test_scoped.ml`, `test_conformance.ml`, `test_program.ml`, `English proof rendering`, `Prompt example checks`, `test_ask.ml`, `harness.ml`, `test_ground_runtime.ml`, `test_signed_terms.ml`, `parse`, `test_replay.ml`, `test_statement_scope.ml`, `test_bindings.ml`, `test_joint.ml`, `Relational inference tests`, `test_score.ml`, `test_declarations.ml`, `enumerate`, `test_tfl_command.ml`, `test_schema.ml`, `Verification round trips`, `test_infer.ml`, `cfr.ml`, `Published argument cases`, `test_decide.ml`, `test_runtime.ml`, `Translation classification tests`, `test_filters.ml`, `test_backcheck.ml`, `test_atomic_reference.ml`, `Verification case tests`, `test_numerical.ml`, `test_signed_runtime.ml`, `test_ground_terms.ml`, `test_signed_derivation.ml`, `test_polyadic.ml`, `test_named_query.ml`, `test_relation_query.ml`, `test_source_file.ml`?**
  _High betweenness centrality (0.102) - this node is a cross-community bridge._
- **Are the 54 inferred relationships involving `finish` (e.g. with `check_prepared` and `compare_inputs`) actually correct?**
  _`finish` has 54 INFERRED edges - model-reasoned connections that need verification._
- **What connects `profile`, `max_arity`, `t` to the rest of the system?**
  _510 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_semantics.ml` be split into smaller, more focused modules?**
  _Cohesion score 0.08461538461538462 - nodes in this community are weakly interconnected._
- **Why does `Missing-premise priority audit` connect `Missing-premise priority audit` to `Related work in symbolic verification and natural logic`, `Term logic literature`, `Historical regulatory coverage report`, `passives`, `Term Logibra public runtime API`?**
  _High betweenness centrality (0.095) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Term-query limits table` and `Proof lines, certificates, numerical decisions, rewrite paths and truth tables`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Wild quantity of singular terms` and `Definite descriptions as singular terms`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._