# Graph Report - logibra  (2026-12-20)

## Corpus Check
- 177 files · ~342,578 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 26 file(s) not represented in the graph (top: (none) 14, .jsonl 8, .tfl 1)

## Summary
- 5483 nodes · 10254 edges · 612 communities (225 shown, 387 thin omitted)
- Extraction: 49% EXTRACTED · 51% INFERRED · 0% AMBIGUOUS · INFERRED: 5251 edges (avg confidence: 0.56)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a1728e97`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_semantics.ml
- repl_input.ml
- Fidelity dataset checks
- Runtime query records
- test_real_text_audit.ml
- signed_terms.ml
- Proof search and refutation
- Guarded parsing and inference
- consistency_request
- test_cli.ml
- test_schema.ml
- Differential test corpus
- test_answer_policy.ml
- test-audit-2026-12-20.md
- read_response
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
- check_equivalence
- JavaScript finite models
- parse_signed
- test_signed_terms.ml
- prop_to_json
- JavaScript term syntax
- Randomized soundness checks
- object_catalog.ml
- test_infer.ml
- Public runtime operations
- Environment variable loading
- test_conformance.ml
- parse_repl_command
- verify
- emit_failure
- Runtime operation tests
- test_ground_runtime.ml
- oneof_weighted
- run_model
- test_replay.ml
- scan_tokens
- p
- test_joint.ml
- Unicode source positions
- test_llm_client.ml
- Relational inference tests
- result_json.ml
- Bounded file reads
- tfl_verify.ml
- answer_policy.ml
- decide.ml
- test_declarations.ml
- Term Logibra public runtime API
- enumerate
- test_tfl_command.ml
- test_schema.ml
- read
- Verification round trips
- signed_terms.mli
- test_decide.ml
- Term structure properties
- Source file interface
- cfr.ml
- run_editing_reader
- Published argument cases
- enumerate
- Translation classification tests
- Logibra language roadmap
- program.ml
- test_env.ml
- ast.ml
- check_case
- Regulatory text decoding
- corpus_gate
- protect
- OCaml inference mechanics
- Translation review tests
- ground_terms.ml
- semantics.ml
- passives
- Translation outcome indexing
- Engine failure taxonomy and total API
- Verification case tests
- Regulatory sampling protocols
- Fidelity evaluation history
- Translation prompt assembly
- Translation smoke tests
- Independent annotation evidence
- Evaluation input loading
- Term Logibra decisions and surprises
- Anaphora tests
- test_safe.ml
- ground_terms.mli
- File encoding checks
- query_record
- Notation token types
- test_numerical.ml
- canon_term
- Core language contract
- Missing premise literature
- Ordinary TFL profiles and capabilities
- Term logic literature
- print_term
- query_term_detailed
- test_ground_terms.ml
- translator.ml
- parse
- return
- Terminal input modes
- Interactive command types
- Rules as code
- Reference expression parser
- test_relation_query.ml
- Runtime decision methods
- Public decision methods
- test_source_file.ml
- File failure categories
- Source position interface
- run_fidelity.ml
- backcheck.ml
- llm_client.ml
- Primary source verification
- rendered_excerpt
- test_signed_terms.ml
- parse_response
- names_compatible
- Research novelty review
- shim.js
- satisfies
- Public incompleteness reasons
- not
- witness_boundary
- OCaml differential handover report
- escape_invalid_utf8
- Controlled natural languages
- Legal reasoning formalisms
- check_term_query
- str
- Runtime evidence types
- Public evidence types
- consistency
- read_result
- search_closure
- English reading tests
- test_ask.ml
- sprintf
- coreLit
- Signed
- Build and installation checks
- min
- vocab_of
- source_file.ml
- runtime_json.ml
- Public consistency results
- Public query verdicts
- declarations.mli
- Graph connection analysis
- object_catalog.mli
- Model budget configuration
- escape_terminal_field
- Prompt overlap checks
- tfl_command.ml
- read_streams
- Term Logibra checked answers
- declarations.ml
- Scope and preregistered predictions
- tfl_cli.ml
- read_jsonl
- Graphify project workflow
- score.ml
- refutation
- error
- outcome
- declarations
- parse
- eval_rel
- delimiter_scan_state
- verify
- finish
- failure_kind
- test_atomic_reference.ml
- bare_name
- iter_models
- named_query.mli
- read_file
- translate
- read_rows
- singleton_refutation
- points
- cmd_signed_find
- refusal
- test_signed_runtime.ml
- descriptor_target_is_open
- test_score.ml
- read_request_line
- issue
- parse_program
- test_named_query.ml
- of_kind
- check_focus_views
- rule
- t
- atomic.ml
- run
- read
- named_bindings
- signed_replay.mli
- locate
- str
- add
- add
- cfr.ml
- Signed unary class decisions
- incompleteness
- error_class
- model_of
- grade
- program_request
- compile_inner
- Query variables over named objects
- alternatives
- replay_cost
- compile_program
- Binary facts about named individuals
- Signed pairs and compound terms
- classify
- test-audit-atomic.md
- test-audit-signed.md
- verify_tuples
- finish
- get_ok
- term
- verdict
- kind
- compare
- denotation
- length
- ask
- stop
- Optional single-file declarations
- show_model
- fragment
- handle
- request_line
- atom_role
- sign
- entries
- query_verdict
- must_parse
- failwith
- checks
- compile

## God Nodes (most connected - your core abstractions)
1. `TFL expressiveness literature survey` - 49 edges
2. `finish` - 48 edges
3. `print_proposition` - 47 edges
4. `Term Logibra active language roadmap` - 46 edges
5. `test` - 45 edges
6. `query_term_detailed` - 41 edges
7. `to_string` - 39 edges
8. `TFL core mechanics appendix` - 38 edges
9. `search_closure` - 37 edges
10. `saturate` - 37 edges

## Surprising Connections (you probably didn't know these)
- `Independent responses and disagreement` --semantically_similar_to--> `Blinded judgments before parser checks`  [INFERRED] [semantically similar]
  tfl-verify-descr.txt → data/fidelity/real/SECOND-ANNOTATOR-PACKET.md
- `witness_boundary` --calls--> `consistency`  [INFERRED]
  test/test_differential.ml → lib/tfl/program.ml
- `read` --calls--> `expected`  [INFERRED]
  lib/tfl/named_query.ml → test/test_bindings.ml
- `Raw numerical levels` --semantically_similar_to--> `Inference canonical identity`  [INFERRED] [semantically similar]
  LOG.md → docs/core-language.md
- `In-memory terminal editing` --semantically_similar_to--> `JSON request draining`  [INFERRED] [semantically similar]
  docs/command-line.md → SECURITY.md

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

## Communities (612 total, 387 thin omitted)

### Community 0 - "test_semantics.ml"
Cohesion: 0.09
Nodes (18): summarize, anchors, cap, categorical_tally, diff_categorical, diff_relational, entailment_gate, entails (+10 more)

### Community 2 - "repl_input.ml"
Cohesion: 0.04
Nodes (50): append_editor_byte, clear_echo, create_echo_state, create_editor_buffer, create_history, create_navigation, create_output_budget, default_editing_reader (+42 more)

### Community 4 - "Runtime query records"
Cohesion: 0.04
Nodes (58): cancellation_of_internal, certificate_of_internal, closure_evidence, complete, consistency_evidence, consistency_profile, equivalence_profile, evidence_of_decision (+50 more)

### Community 5 - "test_real_text_audit.ml"
Cohesion: 0.11
Nodes (7): audit_path, definitions_path, html_packet_path, markdown_packet_path, normative_path, packet_mapping, sort_ids

### Community 6 - "signed_terms.ml"
Cohesion: 0.07
Nodes (31): engine_error, validate_term, choice, dictionary, empty, fold_atoms, fold_term, Ids (+23 more)

### Community 7 - "Proof search and refutation"
Cohesion: 0.09
Nodes (15): default_max_work, derive, entry, extract, indirect_proof, line, mentioned_terms, proof (+7 more)

### Community 8 - "Guarded parsing and inference"
Cohesion: 0.07
Nodes (23): check, depth_failure, failure, kind_name, max_argument_bytes, max_argument_premises, max_depth, max_program_bytes (+15 more)

### Community 9 - "consistency_request"
Cohesion: 0.20
Nodes (7): cmd_consistency, cmd_equivalence, cmd_signed_consistency, cmd_signed_equivalence, consistency_request, equivalence_request, runtime_response

### Community 10 - "test_cli.ml"
Cohesion: 0.08
Nodes (7): evidence_kinds, exe, field, occurrence, S, signed_commands, at

### Community 11 - "test_schema.ml"
Cohesion: 0.12
Nodes (12): member, abbrev, array_field, bad, confidence_field, object_at, payload, string_field (+4 more)

### Community 12 - "Differential test corpus"
Cohesion: 0.07
Nodes (32): arbitrary_tally, corpus_exempted, corpus_prop_pin, corpus_prop_skips, corpus_term_pin, corpus_term_skips, display_control_divergences, entry_points (+24 more)

### Community 13 - "test_answer_policy.ml"
Cohesion: 0.14
Nodes (7): agreement, check_countermodel, exact, examples, I, R, rewrites

### Community 14 - "test-audit-2026-12-20.md"
Cohesion: 0.08
Nodes (20): OCaml 4.14.5 package and CI contract, Term Logibra agent guidance, Offline version 1 examples and tests, Findings, Repeatability, Test audit · 2026-12-20, What the sample caught, Five changes that escaped detection (+12 more)

### Community 15 - "read_response"
Cohesion: 0.10
Nodes (7): call_once, ceiling_stop, complete, disposition_of, read_response, with_retries, with_timeout

### Community 16 - "Notation round trips"
Cohesion: 0.10
Nodes (13): prop_eq, as_signed, atom, contains, corpus, fails_with, prop, prop_to (+5 more)

### Community 17 - "Translation review batches"
Cohesion: 0.05
Nodes (13): encode, header, legacy, line, reader, batch, chunks, display (+5 more)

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

### Community 22 - "rules.ml"
Cohesion: 0.13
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

### Community 27 - "check_equivalence"
Cohesion: 0.26
Nodes (15): check_argument_error, check_argument_evidence, check_consistency, check_equivalence, check_ground_query, check_proof_shape, expected_proof, expected_proof_kind (+7 more)

### Community 28 - "JavaScript finite models"
Cohesion: 0.17
Nodes (30): allTuples(), consistent(), counterModel(), entails(), evalProp(), evalTerm(), FIXED, fuzzCategoricalExactness() (+22 more)

### Community 29 - "parse_signed"
Cohesion: 0.15
Nodes (26): advance, at_end, fail_at, is_sign, located, make_state, parse_error, parse_group (+18 more)

### Community 30 - "test_signed_terms.ml"
Cohesion: 0.11
Nodes (18): ada, bad, compile, E, first, first_drop, ok, one (+10 more)

### Community 31 - "prop_to_json"
Cohesion: 0.16
Nodes (26): prop_to_json, equivalents_to_json, argument_record, compare_check_argument, compare_with_scope, core_disagreement, count, diff_arbitrary_args (+18 more)

### Community 32 - "JavaScript term syntax"
Cohesion: 0.08
Nodes (45): answer(), Atom(), Compound(), contradictory(), explainProof(), findCancellation(), hasLevel(), isBareName() (+37 more)

### Community 33 - "Randomized soundness checks"
Cohesion: 0.09
Nodes (20): print_proposition, rel, assignment, fail, fuzz_categorical, fuzz_indirect_proofs, fuzz_passive_equivalence, fuzz_relational_derivations (+12 more)

### Community 34 - "object_catalog.ml"
Cohesion: 0.21
Nodes (8): advance, declare, empty, entry, mention, next_id, t, record

### Community 35 - "test_infer.ml"
Cohesion: 0.08
Nodes (16): canon_prop, contradictory, contrapositive, flip_sign, node_count, obverse, occ_step, Occ_at (+8 more)

### Community 36 - "Public runtime operations"
Cohesion: 0.06
Nodes (32): answer_profile, answer_schema, answer_verdict_name, ask_result, cancellation, certificate, check_consistency, compile (+24 more)

### Community 37 - "Environment variable loading"
Cohesion: 0.17
Nodes (4): get, load, parse_line, unquote

### Community 38 - "test_conformance.ml"
Cohesion: 0.10
Nodes (11): check_argument, consistency_method_name, consistency_result_name, contract, decision_is_complete, is_ground_query_complete, J, method_name (+3 more)

### Community 39 - "parse_repl_command"
Cohesion: 0.11
Nodes (13): command_and_argument, find_equivalence_delimiter, is_ascii_letter, is_bare_name_continuation, parse_repl_command, request, Ask, Describe (+5 more)

### Community 40 - "verify"
Cohesion: 0.11
Nodes (17): term_eq, add, charge, exchange, parent, Line, Premise, position (+9 more)

### Community 41 - "emit_failure"
Cohesion: 0.09
Nodes (16): emit_failure, emit_repl_result, emit_result, extract_json, failure_json, human_diagnostic, main, outcome_json (+8 more)

### Community 42 - "Runtime operation tests"
Cohesion: 0.09
Nodes (3): catalog_tests, compile_ok, has_evidence

### Community 43 - "test_ground_runtime.ml"
Cohesion: 0.07
Nodes (12): fact, G, inspect, ok, passive, positions, program, R (+4 more)

### Community 45 - "oneof_weighted"
Cohesion: 0.25
Nodes (9): sem_categorical_prop, sem_compound_prop, sem_propterm_prop, sem_relational_argument, sem_relational_prop, sem_signed, diff_eval, diff_vocab (+1 more)

### Community 46 - "run_model"
Cohesion: 0.08
Nodes (5): deal, log_row, outcome_of, record, run_model

### Community 47 - "test_replay.ml"
Cohesion: 0.10
Nodes (6): all_x, base, cover, goal, R, with_proof

### Community 48 - "scan_tokens"
Cohesion: 0.08
Nodes (14): cp_to_string, decode, first_token, is_ascii_digit, is_ascii_letter, is_bare_name, is_name_char, is_name_start (+6 more)

### Community 49 - "p"
Cohesion: 0.19
Nodes (5): formulas, edge, expect, result, eq_up_to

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
Cohesion: 0.08
Nodes (4): work_limit_message, check_witness_extension, expect_work_limit, semantically_entails

### Community 54 - "result_json.ml"
Cohesion: 0.17
Nodes (14): advisory, cancellation_to_json, certificate_to_json, consistency_to_json, decision_record_to_json, decision_to_json, line_to_json, occ_to_json (+6 more)

### Community 55 - "Bounded file reads"
Cohesion: 0.15
Nodes (8): close_noerr, file_failure, diagnostic, open_regular, operation_failure, read_bounded, regular_file_stats, unix_failure

### Community 56 - "tfl_verify.ml"
Cohesion: 0.10
Nodes (19): check, error_info, gloss_of_prop, meth, Derivation, Indirect, meth_name, Numerical (+11 more)

### Community 57 - "answer_policy.ml"
Cohesion: 0.12
Nodes (16): answer, Compared, Inconsistent, check, Closed, Model, decide, obligation (+8 more)

### Community 58 - "decide.ml"
Cohesion: 0.08
Nodes (26): atom_key, cancellation, cancellation_node_budget, certificate, closure, Clash, Model, core_lit (+18 more)

### Community 59 - "test_declarations.ml"
Cohesion: 0.08
Nodes (3): compiled, coordinates, reject

### Community 60 - "Term Logibra public runtime API"
Cohesion: 0.09
Nodes (28): runtime_schema, cli_schema, repl_schema, tfl check whole-file compilation, tfl-cli-0.1 one-shot JSON schema, tfl query ground support, TFL command-line reference, tfl render canonical spelling and English (+20 more)

### Community 61 - "enumerate"
Cohesion: 0.12
Nodes (16): add, assign, at_point, atoms, count, coverage, enumerate, fixed (+8 more)

### Community 62 - "test_tfl_command.ml"
Cohesion: 0.04
Nodes (12): bool_field, check_json_fields, count_char, input_result_json, int_field, json, result_or_fail, run_from (+4 more)

### Community 63 - "test_schema.ml"
Cohesion: 0.14
Nodes (5): full, ok, rejects, endpoint, of_string

### Community 64 - "read"
Cohesion: 0.11
Nodes (7): dir, find, key, mkdir_quietly, path, read, store

### Community 65 - "Verification round trips"
Cohesion: 0.12
Nodes (8): of_json, case, check_roundtrip, glossed, nest, prop, run, v_name

### Community 66 - "signed_terms.mli"
Cohesion: 0.10
Nodes (20): answer, ask, check, compile, consistency, disagreement, local, Cases (+12 more)

### Community 67 - "test_decide.ml"
Cohesion: 0.11
Nodes (12): arg, check, exit_code, expect_verdict, failed, gate, p, passed (+4 more)

### Community 68 - "Term structure properties"
Cohesion: 0.14
Nodes (5): count_prop, counts, coverage, reflexivity, term_reflexivity

### Community 69 - "Source file interface"
Cohesion: 0.11
Nodes (18): diagnostic, failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment (+10 more)

### Community 70 - "cfr.ml"
Cohesion: 0.18
Nodes (6): candidates_of, candidates_of_legacy_reversed, candidates_of_with, first, second, source

### Community 72 - "run_editing_reader"
Cohesion: 0.12
Nodes (12): exec_tfl, process_exit_code, replace_file, run_editing_reader, run_from_input_streams, run_from_streams, send, start_session (+4 more)

### Community 73 - "Published argument cases"
Cohesion: 0.18
Nodes (8): test, expect_not_valid, indirect, invalid, meth_name, not_valid, unknown, valid

### Community 74 - "enumerate"
Cohesion: 0.11
Nodes (10): claim, Edge, Unary, decode, edge, enumerate, holds, refuse (+2 more)

### Community 75 - "Translation classification tests"
Cohesion: 0.15
Nodes (4): classify_one, expect, outcome_name, payload

### Community 76 - "Logibra language roadmap"
Cohesion: 0.09
Nodes (29): Source positions and half-open spans, Name_resolution for an unknown checked atom, Term Logibra delivery archive, Phase 2 total Tfl.Runtime API and JSON-lines process, Phase 3 UTF-8 source loader and installed tfl command, Phase 4 interactive shell and reload, Phase 5 source spans and compiler diagnostics, Phases 30–31 planned why, why-not and program assertions (+21 more)

### Community 77 - "program.ml"
Cohesion: 0.06
Nodes (23): consistency, equivalence_decision, equivalent_entry, line_code, line_code_with_start, max_dnf_bytes, max_truth_table_node_visits, parse_program (+15 more)

### Community 79 - "ast.ml"
Cohesion: 0.18
Nodes (7): iter_prop_atoms, iter_term_atoms, prop, propterm_inner, Inner_prop, Inner_term, signed_term

### Community 80 - "check_case"
Cohesion: 0.07
Nodes (11): ada, ben, cal, cases, check_bindings, check_case, exact, expected (+3 more)

### Community 81 - "Regulatory text decoding"
Cohesion: 0.18
Nodes (8): decode, decode_numeric, json_escape, replace_all, squeeze, strip_tags, utf8_of_code, contents

### Community 82 - "corpus_gate"
Cohesion: 0.10
Nodes (7): corpus_gate, display_control_boundary, extract_js_strings, is_display_control_refusal, naive_strip, strippers_agree, term_deviates

### Community 83 - "protect"
Cohesion: 0.14
Nodes (18): consume_work, prop_work, term_work, validate_prop, candidate, check_candidate, ground_claim, guard_input (+10 more)

### Community 84 - "OCaml inference mechanics"
Cohesion: 0.09
Nodes (39): Term Logibra architecture, Ast signed terms and propositions, Decide.check_argument, Derive.saturate deterministic proof search, Infer canonicalization and immediate rules, Notation tokenizer, parser and printer, Program queries, consistency and equivalence, Relational passives and pronominalization (+31 more)

### Community 85 - "Translation review tests"
Cohesion: 0.11
Nodes (4): ok_reply, p, rejects, caught_ids

### Community 86 - "ground_terms.ml"
Cohesion: 0.09
Nodes (21): assumption, answer, ask, check, claim, Tuple, Unary, deny (+13 more)

### Community 87 - "semantics.ml"
Cohesion: 0.16
Nodes (7): all_tuples, entails, key_of, model, rand, random_model, vocab

### Community 88 - "passives"
Cohesion: 0.10
Nodes (8): collect_names, orientations, passive, passives, pronominalization, pronominalize, scope_commutes, slot_quantity

### Community 89 - "Translation outcome indexing"
Cohesion: 0.21
Nodes (3): classify, index_by_nl, match_key

### Community 90 - "Engine failure taxonomy and total API"
Cohesion: 0.08
Nodes (21): Differential, oracle, conformance, robustness and process tests, Tfl.Safe public failure boundary, Terminal escaping and stdout versus stderr, Safe.check premise and conclusion attribution, test_safe contract checks and 102,000 adversarial inputs, Incomplete_search and result completeness, Lexical tokenizer refusals, Safe.parse_located and Safe.parse_term_located (+13 more)

### Community 91 - "Verification case tests"
Cohesion: 0.24
Nodes (8): class_name, expect, expect_error, invalid, not_valid, unknown, v_name, valid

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
Cohesion: 0.11
Nodes (24): downloadJson, Local JSON draft and export, Nine embedded regulatory sentences, Offline independent regulatory annotation form, Offline one-proposition decision rules, payload, responseFor, validateAll (+16 more)

### Community 98 - "Evaluation input loading"
Cohesion: 0.18
Nodes (3): load, mem, str

### Community 99 - "Term Logibra decisions and surprises"
Cohesion: 0.09
Nodes (11): readTerm, readProp and explainProof, Direct relational DON trace, Indirect proof with a counterclaim and contradiction, P/Z premise and conclusion trace, Tfl_verify.check trace samples, test_readings and pinned differential exemptions, Castro-Manzano et al. 2018 validity tables, Term Logibra decisions and surprises (+3 more)

### Community 100 - "Anaphora tests"
Cohesion: 0.18
Nodes (5): check, checks, entails, p, verdict

### Community 101 - "test_safe.ml"
Cohesion: 0.09
Nodes (19): check_inconsistent, cancellation_probe, cases, deep_nesting, fuzz_bytes, fuzz_check, fuzz_deep, fuzz_pathological (+11 more)

### Community 102 - "ground_terms.mli"
Cohesion: 0.07
Nodes (27): answer, ask, check, claim, Tuple, Unary, classify, compile (+19 more)

### Community 104 - "query_record"
Cohesion: 0.17
Nodes (9): check_program_consistency, query_term, consistency_record, difference, inconsistency_record, joint, joint_argument, query_record (+1 more)

### Community 105 - "Notation token types"
Cohesion: 0.18
Nodes (11): token_kind, Tok_eof, Tok_lbracket, Tok_level, Tok_lparen, Tok_minus, Tok_name, Tok_plus (+3 more)

### Community 107 - "canon_term"
Cohesion: 0.13
Nodes (5): positive_name, canon_term, head_roles, is_proterm_name, make_head_name

### Community 108 - "Core language contract"
Cohesion: 0.13
Nodes (14): Negative and compound terms, Normative TFL core-0.1 reference, Deterministic English display readings, Complete DNF and bounded rewrite equivalence, Term-query limits table, ASCII bare names and quoted Unicode names, Proof ancestry and synthetic contradiction line, Opaque propositional terms and one-member semantics (+6 more)

### Community 109 - "Missing premise literature"
Cohesion: 0.13
Nodes (21): Neural proposer and symbolic decider, Missing-premise priority audit, Signed unknown and algebraic subtraction, Sommers and Englebretsen 2000 An Invitation to Formal Reasoning, Two omitted premises and candidate pairs, Castro-Manzano and colleagues 2018 Programming with Term Logic, FoVer by Pei et al, Language models and Prolog execution (+13 more)

### Community 110 - "Ordinary TFL profiles and capabilities"
Cohesion: 0.29
Nodes (7): Construction table, Ordinary TFL profiles and capabilities, Procedures and guarantees, Reader acceptance check, Selecting a profile, Statement semantics must be explicit, What the sources establish

### Community 111 - "Term logic literature"
Cohesion: 0.14
Nodes (20): Literature sweep of 2026-08-01 and synthesis, Missing-premise priority audit of 2026-08-08, GDPR Article 22 safeguards, Castro-Manzano 2019 — Tableaux for Murphree’s numerical term logic, Castro-Manzano 2020 — Modal term logic tableaux, Castro-Manzano 2024 — Syllogistic Relevance and Term Logic, Castro-Manzano, Lozano-Cobos and Reyes-Cárdenas 2018 — Programming with Term Logic, Englebretsen 1988 — Preliminary Notes on a New Modal Syllogistic (+12 more)

### Community 112 - "print_term"
Cohesion: 0.28
Nodes (4): print_level, print_sign, print_signed_term, print_term

### Community 113 - "query_term_detailed"
Cohesion: 0.04
Nodes (13): has_level, signed_term_has_level, term_has_level, is_whitespace, any_level, cps_to_string, decide_equivalence, equivalents (+5 more)

### Community 114 - "test_ground_terms.ml"
Cohesion: 0.07
Nodes (11): a, budget, compare_case, distinct, equal, exercised, G, opposite (+3 more)

### Community 115 - "translator.ml"
Cohesion: 0.20
Nodes (5): item, max_tokens, parse_rate, run, stats

### Community 116 - "parse"
Cohesion: 0.07
Nodes (9): G, ground, parse, slot, t, value, Fixed, Variable (+1 more)

### Community 117 - "return"
Cohesion: 0.13
Nodes (34): is_fixed_ref, arbitrary_argument_gen, atom_gen, atomic_argument_gen, compound_sized, equivalence_pair_gen, G, level_gen (+26 more)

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
Cohesion: 0.10
Nodes (11): candidates, check_row, claims, compile, find, G, k, ok (+3 more)

### Community 124 - "Runtime decision methods"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 125 - "Public decision methods"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 126 - "test_source_file.ml"
Cohesion: 0.08
Nodes (6): descriptor_is_closed_on_exec, executable, refuses_special_file_within, with_fifo, with_temp, executable

### Community 127 - "File failure categories"
Cohesion: 0.22
Nodes (9): failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit (+1 more)

### Community 128 - "Source position interface"
Cohesion: 0.20
Nodes (9): codepoint_length, line_text, located, position, range, span, span_of_range, span_on_line (+1 more)

### Community 129 - "run_fidelity.ml"
Cohesion: 0.11
Nodes (16): abort_on_ceiling, argument, attempted, batch_size, call, decline, display, empty_tally (+8 more)

### Community 131 - "backcheck.ml"
Cohesion: 0.08
Nodes (14): readable_orientation, check, judgement, max_tokens, outcome, Agrees, Disagrees, outcome_name (+6 more)

### Community 132 - "llm_client.ml"
Cohesion: 0.11
Nodes (11): disposition, Body, Fatal, Retry, log_usage, max_response_bytes, response, spent (+3 more)

### Community 133 - "Primary source verification"
Cohesion: 0.23
Nodes (12): Antoniou et al. 2001 — Representation Results for Defeasible Logic, Ciabattoni and Rozplokhas 2023 — Streamlining Input/Output Logics with Sequent Calculi, Constrained output and contrary-to-duty reasoning, Dechter, Meiri and Pearl 1991 — Temporal constraint networks, Disjunctive temporal constraint satisfaction, Floyd–Warshall distance matrix, Maher 2001 — Propositional Defeasible Logic has Linear Complexity, Parent and van der Torre 2019 — Input/output logics without weakening (+4 more)

### Community 135 - "test_signed_terms.ml"
Cohesion: 0.13
Nodes (9): fido, grid, budget, check_result, compare_answer, compile, E, example (+1 more)

### Community 137 - "names_compatible"
Cohesion: 0.22
Nodes (6): common_prefix, drops_one_character, is_prefix, is_subsequence, names_compatible, normalise

### Community 138 - "Research novelty review"
Cohesion: 0.24
Nodes (9): Abi Akl 2025 — Investigating Language Model Capabilities to Represent and Process Formal Knowledge, Bisharat et al. 2026 — Can LLMs Write Correct TLA+ Specifications, Ishay, Yang and Lee 2023 — Leveraging Large Language Models to Generate Answer Set Programs, Kartáč et al. 2026 — UFAL-CUNI at SemEval-2026 Task 11, Li and Wang 2023 — Epistemic Syllogistic, Pratt-Hartmann 2005 — Temporal prepositions and their logic, SemEval-2026 Task 11, Sweep 6 — Adversarial novelty check (+1 more)

### Community 139 - "shim.js"
Cohesion: 0.20
Nodes (8): FNS, readline, rl, protect(), readline, replay(), refute(), size()

### Community 140 - "satisfies"
Cohesion: 0.14
Nodes (3): check, encode, satisfies

### Community 141 - "Public incompleteness reasons"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 142 - "not"
Cohesion: 0.27
Nodes (10): comma_boundary, diff_consistency_narration, diff_explain, has_only_nested_level, level_blocks_fixed_predicate_orientation, level_word_on_relation, note_deviation, proof_deviates (+2 more)

### Community 144 - "witness_boundary"
Cohesion: 0.10
Nodes (15): parse_proposition, json_equal, sign_to_string, st_to_json, term_to_json, query_answers_to_json, compare_on, description_boundary (+7 more)

### Community 145 - "OCaml differential handover report"
Cohesion: 0.20
Nodes (6): One numbered step with $next, 604 reference strings and 2,382 checks, OCaml differential handover report, QCheck layer-specific generators, Node engine/shim.js JSON-lines comparison, 884,000-input differential handover

### Community 146 - "escape_invalid_utf8"
Cohesion: 0.15
Nodes (3): add_byte_escape, escape_invalid_utf8, json_with_valid_utf8

### Community 147 - "Controlled natural languages"
Cohesion: 0.25
Nodes (14): Attempto Controlled English, Attempto Parsing Engine, Diproche, Discourse representation structures, Fuchs 2018 — Understanding Texts in Attempto Controlled English, Grammatical Framework, Kaljurand and Fuchs 2007 — Verbalizing OWL in Attempto Controlled English, Kuhn 2010 — Controlled English for Knowledge Representation (+6 more)

### Community 148 - "Legal reasoning formalisms"
Cohesion: 0.15
Nodes (24): Blawx, OpenFisca, Alrabbaa et al. 2020 — Finding Small Proofs for Description Logic Entailments, ASPIC+ structured argumentation, Assumption-based argumentation, Baader, Brandt and Lutz 2005 — Pushing the EL Envelope, Carneades proof standards and burden of proof, CJEU C-203/22 — Dun and Bradstreet Austria (+16 more)

### Community 149 - "check_term_query"
Cohesion: 0.24
Nodes (5): check_term_query, corpus_path, corpus_relative_path, parse_program, proof_rule_names

### Community 150 - "str"
Cohesion: 0.31
Nodes (8): id, mem, nls_of, normalise, str, strings, taught_nl, tfls_of

### Community 151 - "Runtime evidence types"
Cohesion: 0.29
Nodes (7): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Singleton_refutation, Truth_table

### Community 152 - "Public evidence types"
Cohesion: 0.29
Nodes (7): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Singleton_refutation, Truth_table

### Community 153 - "consistency"
Cohesion: 0.13
Nodes (7): evaluate, consistency, local, Cases, Fails, pay, prefer

### Community 154 - "read_result"
Cohesion: 0.33
Nodes (6): read_result, Display_limit, End_of_input, Interrupted, Line, Line_too_long

### Community 155 - "search_closure"
Cohesion: 0.08
Nodes (15): add_count, all_zero, assignment, check_argument, check_closure, find_cancellation, is_atomic_categorical, joint_assignment (+7 more)

### Community 156 - "English reading tests"
Cohesion: 0.31
Nodes (4): check_eq, reads, reads_term, t

### Community 157 - "test_ask.ml"
Cohesion: 0.09
Nodes (7): accepted, ask, compare_models, compile, R, Ref, refused

### Community 159 - "sprintf"
Cohesion: 0.11
Nodes (20): atomic_refutation, completeness_text, consistency_human, describe_human, equivalence_human, equivalence_presentation, equivalence_status, file_field (+12 more)

### Community 163 - "Signed"
Cohesion: 0.13
Nodes (22): ask, assignment, binding, bindings, comparison, consistency, coverage, Complete (+14 more)

### Community 164 - "Build and installation checks"
Cohesion: 0.13
Nodes (18): runs-on, steps, Logibra continuous integration, jobs, build-and-test, normal-install, Locked runtime dependencies, name (+10 more)

### Community 166 - "vocab_of"
Cohesion: 0.18
Nodes (4): counter_model, eval_prop, seed, vocab_of

### Community 167 - "source_file.ml"
Cohesion: 0.10
Nodes (17): source_column, column_at, compile, diagnostic_of_safe, line_at, line_number, locate_statement, For_testing (+9 more)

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
Cohesion: 0.14
Nodes (5): add_byte_escape, add_code_point_escape, escape_terminal_field, hex, is_terminal_format_control

### Community 176 - "Prompt overlap checks"
Cohesion: 0.18
Nodes (3): items, lines, taught_tfl

### Community 177 - "tfl_command.ml"
Cohesion: 0.06
Nodes (40): ask_presentation, consistency_presentation, consistency_status, delimiter_scan, Many_delimiters, Missing_delimiter, Unique_delimiter, describe_presentation (+32 more)

### Community 178 - "read_streams"
Cohesion: 0.11
Nodes (7): contains, event, json_records, read_all, read_exact, read_streams, well_formed_utf8

### Community 179 - "Term Logibra checked answers"
Cohesion: 0.25
Nodes (8): Acceptance workload, Cost and limits, Decision table, One vocabulary, Reading the evidence, Replaying an atomic answer, Term Logibra checked answers, Why a branch closes

### Community 180 - "declarations.ml"
Cohesion: 0.15
Nodes (12): base, check, diagnostic, duplicate, location, mismatch, check_prop, check_term (+4 more)

### Community 181 - "Scope and preregistered predictions"
Cohesion: 0.20
Nodes (15): Authored policybench items, Matched human comparison of TFL and FOL English, NeuBAROCO syllogistic benchmark, Selective prediction and fragment membership, Back-check prediction for c02 and c06, Belief-bias prediction, Block B real-text and auditability predictions, Defeasible coverage prediction (+7 more)

### Community 182 - "tfl_cli.ml"
Cohesion: 0.17
Nodes (4): commands, max_request_bytes, out, usage

### Community 183 - "read_jsonl"
Cohesion: 0.15
Nodes (4): audit_rows, original_rows, read_file, read_jsonl

### Community 186 - "score.ml"
Cohesion: 0.17
Nodes (13): bind, empty_env, entails, env, exactly_equal, grade_against, iso_ordered, iso_prop (+5 more)

### Community 187 - "refutation"
Cohesion: 0.10
Nodes (9): Ids, member, check, model, pay, point, refutation, requirement (+1 more)

### Community 188 - "error"
Cohesion: 0.31
Nodes (7): cmd_check, cmd_parse, cmd_render, error, string_field, with_string_field, with_string_fields

### Community 201 - "outcome"
Cohesion: 0.40
Nodes (5): outcome, Absent, Declined, Translated, Unparseable

### Community 207 - "eval_rel"
Cohesion: 0.20
Nodes (3): eval_rel, eval_term, lookup

### Community 208 - "delimiter_scan_state"
Cohesion: 0.50
Nodes (4): delimiter_scan_state, Inside_bare_name, Inside_quoted_name, Outside_name

### Community 209 - "verify"
Cohesion: 0.20
Nodes (4): edge, verify_consistency, verify, with_claim

### Community 211 - "finish"
Cohesion: 0.08
Nodes (28): create_work_budget, budget, ceiling, check_program, compare_inputs, consistency_with, G, locate (+20 more)

### Community 214 - "failure_kind"
Cohesion: 0.25
Nodes (8): failure_kind, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 217 - "test_atomic_reference.ml"
Cohesion: 0.09
Nodes (5): exact, first, models, prop, term

### Community 224 - "iter_models"
Cohesion: 0.25
Nodes (3): exhaustive_upto, iter_models, model_count

### Community 225 - "named_query.mli"
Cohesion: 0.40
Nodes (4): parse, parsed, resolve, t

### Community 231 - "singleton_refutation"
Cohesion: 0.67
Nodes (3): singleton_refutation, Closed, Split

### Community 232 - "points"
Cohesion: 0.07
Nodes (8): contradiction, model, points, problem, refutation, Units, verify, answer

### Community 233 - "cmd_signed_find"
Cohesion: 0.22
Nodes (3): cmd_signed_find, request_too_large_json, string_list_field

### Community 234 - "refusal"
Cohesion: 0.24
Nodes (7): policy, Allow_empty, Nonempty, refusal, Cap_exceeded, Overflow, Unmodeled

### Community 235 - "test_signed_runtime.ml"
Cohesion: 0.06
Nodes (6): all_a, joint, q, R, S, source

### Community 236 - "descriptor_target_is_open"
Cohesion: 0.18
Nodes (4): value, Known, Need, descriptor_target_is_open

### Community 239 - "test_score.ml"
Cohesion: 0.27
Nodes (5): counts_as_correct, grade_name, expect, grade, p

### Community 247 - "issue"
Cohesion: 0.22
Nodes (5): consistency_status_of_internal, issue, declarations, program_of_entries, verify

### Community 250 - "test_named_query.ml"
Cohesion: 0.13
Nodes (5): k, program, range, read, reject

### Community 251 - "of_kind"
Cohesion: 0.22
Nodes (7): arguments, declines, eval_ids, of_kind, of_split, sentences, split

### Community 265 - "rule"
Cohesion: 0.18
Nodes (10): parent, Line, Premise, position, rule, Add, Identity, IN (+2 more)

### Community 270 - "t"
Cohesion: 0.17
Nodes (11): exit_code, name, protect, t, Conflict, Incomplete_search, Input_failure, Internal_failure (+3 more)

### Community 272 - "atomic.ml"
Cohesion: 0.12
Nodes (9): atom, Atoms, compare, keys, model, t, unknown, unsupported (+1 more)

### Community 275 - "run"
Cohesion: 0.16
Nodes (4): check, read_lines, run, run_help

### Community 276 - "read"
Cohesion: 0.10
Nodes (10): failure, parse, parsed, resolve, t, range, read, where (+2 more)

### Community 305 - "locate"
Cohesion: 0.17
Nodes (3): locate, position, t

### Community 311 - "str"
Cohesion: 0.33
Nodes (6): audit_label, find, id, mem, str, strings

### Community 340 - "add"
Cohesion: 0.25
Nodes (4): add, count_labelled_in, original_accepted, unique_by_text

### Community 421 - "cfr.ml"
Cohesion: 0.14
Nodes (13): contains, ends_protected, entities, has_lower, is_candidate, paragraphs, protected_abbrevs, sections (+5 more)

### Community 426 - "Signed unary class decisions"
Cohesion: 0.29
Nodes (7): Acceptance examples, Building a model, Direct rule replay, Independent replay, Questions, equivalence and evidence, Signed unary class decisions, What a term means

### Community 428 - "incompleteness"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 433 - "error_class"
Cohesion: 0.25
Nodes (8): error_class, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 435 - "grade"
Cohesion: 0.33
Nodes (6): grade, Equivalent, Exact, Structural, Unparseable, Wrong

### Community 440 - "program_request"
Cohesion: 0.33
Nodes (5): cmd_ask, cmd_describe, cmd_query, cmd_signed_ask, program_request

### Community 488 - "Query variables over named objects"
Cohesion: 0.29
Nodes (7): Acceptance examples, Free participants of a binary fact, Later positions and projection, Limits and coverage, One free subject, Query variables over named objects, Substitution and evidence

### Community 489 - "alternatives"
Cohesion: 0.33
Nodes (3): alternatives, atom, self

### Community 491 - "replay_cost"
Cohesion: 0.38
Nodes (3): reject, replay_cost, valid

### Community 493 - "compile_program"
Cohesion: 0.33
Nodes (5): runtime_success, cmd_compile, compile_program, with_compiled_program, compile

### Community 499 - "Binary facts about named individuals"
Cohesion: 0.33
Nodes (6): Admission and source roles, Binary facts about named individuals, Decision and acceptance checks, Evidence for fixed tuples, Reading a fact, Why the unary bound still works

### Community 503 - "Signed pairs and compound terms"
Cohesion: 0.33
Nodes (6): Comparison with the printed pages, Reading a pair, Signed pairs and compound terms, Source map, Two uses of normal form, What can be flattened

### Community 505 - "test-audit-atomic.md"
Cohesion: 0.33
Nodes (5): Findings, Independent review and second round, Other controls, Repeated runs, Test audit of checked atomic answers

### Community 506 - "test-audit-signed.md"
Cohesion: 0.33
Nodes (5): Command audit, Direct derivation audit, Other controls, Test audit of signed evidence, What escaped

### Community 514 - "verify_tuples"
Cohesion: 0.13
Nodes (7): extension, compile, consistency, plain_base, pay, solve, verify_tuples

### Community 522 - "finish"
Cohesion: 0.10
Nodes (13): check_prepared, declarations_for, failure_for_program_error, find, stop, Ground_size, Work_limit, outside_premise (+5 more)

### Community 564 - "term"
Cohesion: 0.33
Nodes (6): term, Atom, Compound, Neg, PropTerm, Rel

### Community 580 - "verdict"
Cohesion: 0.33
Nodes (6): verdict, Contradicted, Error, Invalid, Unknown, Valid

### Community 581 - "kind"
Cohesion: 0.50
Nodes (4): kind, Object, Relation, Term

### Community 582 - "compare"
Cohesion: 0.67
Nodes (4): compare, Relations, t, Tuples

### Community 584 - "length"
Cohesion: 0.60
Nodes (3): contains, count_occurrences, find_substring_from

### Community 585 - "ask"
Cohesion: 0.33
Nodes (4): ask, ok, reject, valid

### Community 586 - "stop"
Cohesion: 0.67
Nodes (3): stop, Ground_size, Work_limit

### Community 587 - "Optional single-file declarations"
Cohesion: 0.40
Nodes (5): Acceptance checks, Optional single-file declarations, Source forms, Symbols and collisions, Validation and evidence

### Community 590 - "fragment"
Cohesion: 0.67
Nodes (3): fragment, Boolean, Literals

### Community 593 - "request_line"
Cohesion: 0.50
Nodes (4): request_line, End_of_input, Request, Request_too_large

### Community 598 - "atom_role"
Cohesion: 0.50
Nodes (4): atom_role, Individual, Other, Relation_head

### Community 599 - "sign"
Cohesion: 0.50
Nodes (4): sign, Minus, Plus, Wild

### Community 601 - "query_verdict"
Cohesion: 0.50
Nodes (4): query_verdict, No, Unknown, Yes

### Community 603 - "failwith"
Cohesion: 0.50
Nodes (3): alter, refused, with_proof

## Ambiguous Edges - Review These
- `Term-query limits table` → `Proof lines, certificates, numerical decisions, rewrite paths and truth tables`  [AMBIGUOUS]
  docs/core-language.md · relation: conceptually_related_to
- `Wild quantity of singular terms` → `Definite descriptions as singular terms`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-4-tfl-full-scope.md · relation: conceptually_related_to
- `Mozes 1989 — A deductive database based on Aristotelian logic` → `Algebraic recovery of omitted signed premises`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-4-tfl-full-scope.md · relation: conceptually_related_to
- `ASPIC+ structured argumentation` → `Nute-style defeasible logic`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-3-description-logic-argumentation.md · relation: conceptually_related_to
- `OWL 2 EL` → `SNOMED CT`  [AMBIGUOUS]
  docs/lit-sweep-2026-08-01/sweep-3-description-logic-argumentation.md · relation: conceptually_related_to
- `Åqvist dyadic deontic systems` → `Köll 2025 SMT-Based Automated Reasoning for Åqvist’s Deontic Logics`  [AMBIGUOUS]
  docs/expressiveness-literature.md · relation: conceptually_related_to
- `OCaml 4.14.5, opam and Dune source workflow` → `Compiler floor stated in the security document as OCaml 4.14.4`  [AMBIGUOUS]
  SECURITY.md · relation: conceptually_related_to

## Knowledge Gaps
- **468 isolated node(s):** `profile`, `unsupported`, `relation`, `participant`, `literal` (+463 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2715 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **387 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `finish` connect `finish` to `test_semantics.ml`, `Fidelity dataset checks`, `test_real_text_audit.ml`, `test_signed_terms.ml`, `test_answer_policy.ml`, `English proof rendering`, `Prompt example checks`, `English reading tests`, `test_ask.ml`, `test_signed_terms.ml`, `test_decide.ml`, `test_infer.ml`, `test_conformance.ml`, `Runtime operation tests`, `test_ground_runtime.ml`, `test_replay.ml`, `p`, `test_joint.ml`, `Relational inference tests`, `test_declarations.ml`, `test_tfl_command.ml`, `test_schema.ml`, `Verification round trips`, `test_decide.ml`, `cfr.ml`, `Published argument cases`, `enumerate`, `Translation classification tests`, `check_case`, `protect`, `finish`, `Translation review tests`, `test_atomic_reference.ml`, `Verification case tests`, `test_numerical.ml`, `test_signed_runtime.ml`, `test_score.ml`, `query_term_detailed`, `test_ground_terms.ml`, `test_named_query.ml`, `test_relation_query.ml`, `test_source_file.ml`?**
  _High betweenness centrality (0.101) - this node is a cross-community bridge._
- **Are the 45 inferred relationships involving `finish` (e.g. with `check_prepared` and `compare_inputs`) actually correct?**
  _`finish` has 45 INFERRED edges - model-reasoned connections that need verification._
- **What connects `profile`, `unsupported`, `relation` to the rest of the system?**
  _468 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_semantics.ml` be split into smaller, more focused modules?**
  _Cohesion score 0.0855614973262032 - nodes in this community are weakly interconnected._
- **Why does `Missing-premise priority audit` connect `Missing premise literature` to `Regulatory sampling protocols`, `Scope and preregistered predictions`, `Term Logibra public runtime API`, `Term logic literature`?**
  _High betweenness centrality (0.099) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Term-query limits table` and `Proof lines, certificates, numerical decisions, rewrite paths and truth tables`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Wild quantity of singular terms` and `Definite descriptions as singular terms`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._