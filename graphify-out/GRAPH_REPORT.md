# Graph Report - logibra  (2026-12-19)

## Corpus Check
- Large corpus: 127 files · ~503,353 words. Semantic extraction will be expensive (many Claude tokens). Consider running on a subfolder.

## Summary
- 3305 nodes · 6144 edges · 229 communities (160 shown, 69 thin omitted)
- Extraction: 47% EXTRACTED · 53% INFERRED · 0% AMBIGUOUS · INFERRED: 3284 edges (avg confidence: 0.51)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1e532569`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_semantics.ml
- check_inconsistent
- repl_input.ml
- test_fidelity_set.ml
- runtime.ml
- test_real_text_audit.ml
- test_safe.ml
- saturate
- safe.ml
- program.ml
- test_cli.ml
- validate
- test_differential.ml
- decide_equivalence
- test_tfl_command.ml
- call_once
- run_unit_tests
- smoke_backcheck.ml
- sample_real.ml
- read_prop
- test_prompts.ml
- sample_defs.ml
- runtime_json.ml
- corpus_gate
- tfl.js
- coverage_stats.ml
- failure_fields
- is_fixed_ref
- oracle.js
- to_string
- tfl_command.ml
- prop_to_json
- tfl.test.js
- print_proposition
- run_editing_reader
- infer.ml
- runtime.mli
- get
- test_conformance.ml
- test_program.ml
- run_fidelity.ml
- sprintf
- test_runtime.ml
- escape_terminal_field
- call
- candidates_of_with
- run_model
- score.ml
- check_equivalence
- length
- run_repl
- source.ml
- test_llm_client.ml
- test_relational.ml
- result_json.ml
- read_bounded
- tfl_verify.ml
- apply_simp
- tokenize
- finish
- TFL Core Mechanics Appendix
- canon_term
- test_source_file.ml
- read_streams
- store
- test_verify.ml
- gen.ml
- to_string
- count_prop
- source_file.mli
- tfl_cli.ml
- notation.ml
- newer
- test
- with_terminal_control_temp
- test_translator.ml
- return
- emit_failure
- validateProp
- ast.ml
- decode_numeric
- parse_repl_command
- compare_on
- TFL Core Mechanics Appendix
- test_backcheck.ml
- compile_inner
- vocab_of
- passives
- classify
- Real-Text Sampling Protocol
- test_verify_cases.ml
- eval_rel
- semantics.ml
- backcheck.ml
- prompts.ml
- smoke_translate.ml
- of_json
- load
- Corrected Fidelity Re-run
- test_anaphora.ml
- backcheck.ml
- protect
- validate_utf8
- iter_models
- token_kind
- test_numerical.ml
- Logibra Security Model
- TFL Core 0.1 Contract
- test_schema.ml
- Second Annotator Packet
- parse_response
- Adversarial Novelty Check
- check_term_query
- translator.ml
- Core Program Operations
- model_of
- input_mode
- repl_command
- compile
- Rules as Code Literature Sweep
- Parser
- diagnostic_of_safe
- operation_method
- operation_method
- source_file.ml
- failure_kind
- source.mli
- check_eq
- read_request_line
- Logibra Roadmap
- Six-Report Literature Synthesis
- Full Scope of Term-Functor Logic
- failure_kind
- error_class
- Selective Trust
- Related-Work Notes
- shim.js
- incompleteness
- incompleteness
- Build and Dependency Integrity
- cfr.ml
- diff_parse_program
- read_result
- Regulatory Fragment Coverage
- Controlled Natural Language Sweep
- Description Logic and Argumentation Sweep
- expect_verdict
- print_term
- evidence
- evidence
- llm_client.ml
- readable_orientation
- verdict
- with_interrupt_handler
- meth
- outcome
- translate
- decideEquivalence
- term_to_json
- diff_eval
- delimiter_scan
- steps
- Differential Harness
- parse_reply
- consistency_status
- query_verdict
- consistency_status
- query_verdict
- deal
- Frozen Reference Correctness Gates
- str
- config.ml
- lines
- request_line
- Q: Why is to_string the strongest cross-community bridge?
- Q: What is the strongest legitimate bridge after filtering low-confidence name collisions?
- of_kind
- log_usage
- prop_gen
- bare_name
- gate
- mkdir_quietly
- show_model
- must_parse
- TFL Core 0.1 Contract
- main
- pct

## God Nodes (most connected - your core abstractions)
1. `test` - 46 edges
2. `query_term_detailed` - 39 edges
3. `to_string` - 37 edges
4. `print_proposition` - 37 edges
5. `saturate` - 35 edges
6. `edit_terminal_line` - 34 edges
7. `tokenize` - 33 edges
8. `check_inconsistent` - 32 edges
9. `decide_equivalence` - 32 edges
10. `run_model` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Annotation Task Description` --semantically_similar_to--> `Second Annotator Packet`  [INFERRED] [semantically similar]
  tfl-verify-descr.txt → data/fidelity/real/SECOND-ANNOTATOR-PACKET.md
- `TFL Semantic Commitments` --semantically_similar_to--> `Open-World Semantics`  [INFERRED] [semantically similar]
  PLAN.md → docs/core-language.md
- `Layered Fidelity Scoring` --conceptually_related_to--> `Core Program Operations`  [INFERRED]
  data/fidelity/README.md → docs/core-language.md
- `Taxonomy Coverage Hypothesis` --semantically_similar_to--> `Regulatory Coverage Finding`  [INFERRED] [semantically similar]
  data/fidelity/real/PROTOCOL-2.md → LOG.md
- `Dependency Discipline` --conceptually_related_to--> `Normal-Install Dependency Boundary`  [INFERRED]
  CLAUDE.md → .github/workflows/ci.yml

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Regulatory Sampling Correction Trail** — data_fidelity_real_protocol_real_text_sampling_protocol, data_fidelity_real_protocol_2_definitional_text_protocol, data_fidelity_real_correction_protocol_2026_08_11_sentence_order_correction, data_fidelity_real_erratum_2026_08_11_regulatory_coverage_erratum, data_fidelity_real_criteria_real_text_labeling_criteria [EXTRACTED 1.00]
- **Auditable Neurosymbolic Verification** — docs_related_work_notes_logic_lm, docs_related_work_notes_linc, docs_scope_and_predictions_selective_trust, docs_lit_sweep_2026_08_01_sweep_3_description_logic_argumentation_owl_explanation [INFERRED 0.75]
- **Correction and Evidentiary Honesty Chain** — docs_fidelity_report_2026_08_01_instrument_defects, docs_fidelity_report_2026_08_02_corrected_fidelity_rerun, docs_fidelity_report_2026_08_02_v2_invalid_run_exclusion, docs_regulatory_reaudit_pass_1_2026_08_08_accepted_set_reaudit, docs_lit_sweep_2026_08_01_sweep_5_primary_source_verification_primary_source_corrections [INFERRED 0.75]
- **Fragment Discipline and Totality** — docs_coverage_report_2026_08_02_regulatory_fragment_coverage, docs_engine_surface_tfl_safe_total_api, docs_expressiveness_literature_decidability_preserving_extensions, docs_runtime_api_completeness_contract [INFERRED 0.85]
- **Logibra Language and Runtime Contracts** — architecture_logibra_architecture, plan_logibra_roadmap, readme_logibra_overview, security_security_model, docs_command_line_tfl_command_line_contract, docs_core_language_core_0_1_contract, docs_runtime_api_runtime_api [EXTRACTED 1.00]

## Communities (229 total, 69 thin omitted)

### Community 0 - "test_semantics.ml"
Cohesion: 0.09
Nodes (18): anchors, cap, categorical_tally, diff_categorical, diff_relational, entailment_gate, entails, expect_json (+10 more)

### Community 1 - "check_inconsistent"
Cohesion: 0.05
Nodes (36): add_count, all_zero, atom_key, cancellation, cancellation_node_budget, certificate, check_argument, check_inconsistent (+28 more)

### Community 2 - "repl_input.ml"
Cohesion: 0.05
Nodes (45): append_editor_byte, clear_echo, create_echo_state, create_editor_buffer, create_history, create_navigation, create_output_budget, default_editing_reader (+37 more)

### Community 4 - "runtime.ml"
Cohesion: 0.06
Nodes (47): cancellation_of_internal, certificate_of_internal, complete, consistency_evidence, consistency_profile, consistency_status_of_internal, equivalence_profile, evidence_of_decision (+39 more)

### Community 5 - "test_real_text_audit.ml"
Cohesion: 0.06
Nodes (24): add, audit_label, audit_path, audit_rows, contains, count_labelled_in, count_occurrences, definitions_path (+16 more)

### Community 6 - "test_safe.ml"
Cohesion: 0.07
Nodes (19): cancellation_probe, cases, deep_nesting, fuzz_bytes, fuzz_check, fuzz_deep, fuzz_pathological, fuzz_tokens (+11 more)

### Community 7 - "saturate"
Cohesion: 0.08
Nodes (16): consume_work, create_work_budget, default_max_work, derive, entry, extract, indirect_proof, mentioned_terms (+8 more)

### Community 8 - "safe.ml"
Cohesion: 0.07
Nodes (24): parse_gold, check, depth_failure, failure, kind_name, locate, max_argument_bytes, max_argument_premises (+16 more)

### Community 9 - "program.ml"
Cohesion: 0.06
Nodes (28): node_count, prop_nodes, any_level, consistency, equivalence_decision, equivalent_entry, line_code, line_code_with_start (+20 more)

### Community 10 - "test_cli.ml"
Cohesion: 0.06
Nodes (8): check, checks, evidence_kinds, exe, field, read_lines, run, run_help

### Community 11 - "validate"
Cohesion: 0.13
Nodes (11): abbrev, array_field, bad, confidence_field, object_at, payload, string_field, strip_fence (+3 more)

### Community 12 - "test_differential.ml"
Cohesion: 0.07
Nodes (30): arbitrary_tally, corpus_exempted, corpus_prop_pin, corpus_prop_skips, corpus_term_pin, corpus_term_skips, display_control_divergences, entry_points (+22 more)

### Community 13 - "decide_equivalence"
Cohesion: 0.05
Nodes (9): is_whitespace, cps_to_string, decide_equivalence, equivalents, parse_program, query_prop, statement_model, strip_comment (+1 more)

### Community 14 - "test_tfl_command.ml"
Cohesion: 0.06
Nodes (10): member, bool_field, check_json_fields, count_char, int_field, json, result_or_fail, running_session (+2 more)

### Community 15 - "call_once"
Cohesion: 0.13
Nodes (6): call_once, ceiling_stop, complete, disposition_of, with_retries, with_timeout

### Community 16 - "run_unit_tests"
Cohesion: 0.09
Nodes (16): prop_eq, parse_proposition, parse_proposition_located, parse_proposition_tokens, as_signed, atom, contains, corpus (+8 more)

### Community 17 - "smoke_backcheck.ml"
Cohesion: 0.05
Nodes (7): batch, chunks, judge_model, known_bad, load, results, row

### Community 18 - "sample_real.ml"
Cohesion: 0.06
Nodes (8): json_escape, mode, Corrected, Legacy, out_path, per_part, sources, split

### Community 19 - "read_prop"
Cohesion: 0.08
Nodes (10): proposition_of_ast, base_name, ends_in_relation, explain_proof, lowercase, read_prop, read_term, rel_tail (+2 more)

### Community 20 - "test_prompts.ml"
Cohesion: 0.08
Nodes (12): all_signed, contains, covers, every_signed, every_term, exists_signed, exists_term, form (+4 more)

### Community 21 - "sample_defs.ml"
Cohesion: 0.07
Nodes (10): candidates, d1, d2, load, mode, Corrected, Legacy, out_path (+2 more)

### Community 22 - "runtime_json.ml"
Cohesion: 0.14
Nodes (23): cancellation_json, certificate_json, completeness_json, consistency_fields, describe_fields, equivalence_fields, evidence_json, evidence_list_json (+15 more)

### Community 23 - "corpus_gate"
Cohesion: 0.11
Nodes (3): corpus_gate, extract_js_strings, naive_strip

### Community 24 - "tfl.js"
Cohesion: 0.17
Nodes (30): applyAdd(), applyDON(), applySimp(), canonProp(), canonTerm(), checkInconsistent(), checkProgramConsistency(), collectNames() (+22 more)

### Community 25 - "coverage_stats.ml"
Cohesion: 0.09
Nodes (10): all_blockers, ceiling, defs, is_ambient, is_strict, normative, pct, read_rows (+2 more)

### Community 26 - "failure_fields"
Cohesion: 0.20
Nodes (7): compile_fields, failure_fields, failure_json, runtime_failure_json, runtime_success, cmd_compile, compile_program

### Community 27 - "is_fixed_ref"
Cohesion: 0.21
Nodes (17): is_fixed_ref, check_program_consistency, orientations, slot_quantity, proof_to_json, comma_boundary, diff_consistency_narration, diff_explain (+9 more)

### Community 28 - "oracle.js"
Cohesion: 0.18
Nodes (28): allTuples(), consistent(), counterModel(), entails(), evalProp(), evalTerm(), FIXED, fuzzCategoricalExactness() (+20 more)

### Community 29 - "to_string"
Cohesion: 0.17
Nodes (4): json_with_valid_utf8, to_string, handle, out

### Community 30 - "tfl_command.ml"
Cohesion: 0.09
Nodes (29): cli_schema, consistency_presentation, consistency_status, delimiter_scan_state, Inside_bare_name, Inside_quoted_name, Outside_name, describe_presentation (+21 more)

### Community 31 - "prop_to_json"
Cohesion: 0.19
Nodes (22): prop_to_json, equivalents_to_json, query_answers_to_json, compare_check_argument, count, diff_arbitrary_args, diff_args, diff_ast (+14 more)

### Community 32 - "tfl.test.js"
Cohesion: 0.08
Nodes (21): EngineError, isBareName(), ParseError, parseProgram(), printHtmlTerm(), printTerm(), stripComment(), termEq() (+13 more)

### Community 33 - "print_proposition"
Cohesion: 0.09
Nodes (20): print_proposition, rel, assignment, fail, fuzz_categorical, fuzz_indirect_proofs, fuzz_passive_equivalence, fuzz_relational_derivations (+12 more)

### Community 34 - "run_editing_reader"
Cohesion: 0.14
Nodes (10): exec_tfl, input_result_json, process_exit_code, run_editing_reader, run_from, run_from_input_streams, run_from_streams, send (+2 more)

### Community 35 - "infer.ml"
Cohesion: 0.12
Nodes (18): canon_prop, contradictory, contrapositive, engine_error, flip_sign, obverse, occ_step, Occ_at (+10 more)

### Community 36 - "runtime.mli"
Cohesion: 0.07
Nodes (26): cancellation, certificate, check_consistency, compile, completeness, consistency_result, consistency_status_name, describe (+18 more)

### Community 37 - "get"
Cohesion: 0.09
Nodes (5): check, get, load, parse_line, unquote

### Community 38 - "test_conformance.ml"
Cohesion: 0.11
Nodes (11): check_argument, consistency_method_name, consistency_result_name, contract, is_ground_query_complete, J, method_is_complete, method_name (+3 more)

### Community 40 - "run_fidelity.ml"
Cohesion: 0.14
Nodes (10): abort_on_ceiling, argument, batch_size, call, decline, items_path, results_dir, sentence (+2 more)

### Community 41 - "sprintf"
Cohesion: 0.29
Nodes (7): completeness_text, consistency_human, describe_human, equivalence_human, query_human, query_presentation, query_status

### Community 42 - "test_runtime.ml"
Cohesion: 0.09
Nodes (3): work_limit_message, compile_ok, has_evidence

### Community 43 - "escape_terminal_field"
Cohesion: 0.15
Nodes (6): add_byte_escape, add_code_point_escape, code_point_at, escape_terminal_field, is_terminal_format_control, rendered_excerpt

### Community 44 - "call"
Cohesion: 0.09
Nodes (9): call, default_path, expect_json, shim_error, start, stop, t, shim (+1 more)

### Community 45 - "candidates_of_with"
Cohesion: 0.20
Nodes (6): candidates_of, candidates_of_legacy_reversed, candidates_of_with, first, second, source

### Community 46 - "run_model"
Cohesion: 0.11
Nodes (6): attempted, empty_tally, record, run_model, translated, line

### Community 47 - "score.ml"
Cohesion: 0.09
Nodes (25): bind, common_prefix, drops_one_character, empty_env, entails, env, exactly_equal, grade (+17 more)

### Community 48 - "check_equivalence"
Cohesion: 0.23
Nodes (16): check_argument_error, check_argument_evidence, check_consistency, check_equivalence, check_focus_views, check_ground_query, check_proof_shape, expected_proof (+8 more)

### Community 49 - "length"
Cohesion: 0.21
Nodes (5): contains, paragraphs, split_sentences, split_sentences_legacy_reversed, strip_markers

### Community 50 - "run_repl"
Cohesion: 0.21
Nodes (12): emit_repl_failure, file_field, load_or_fail, loaded_fields, loaded_summary, reload_repl, repl_failure_json, repl_usage_diagnostic (+4 more)

### Community 51 - "source.ml"
Cohesion: 0.14
Nodes (10): decoded_width, codepoint_length, line_text, located, position, range, span, span_of_range (+2 more)

### Community 52 - "test_llm_client.ml"
Cohesion: 0.11
Nodes (9): attempts_of, C, check, checks, is_body, is_fatal, is_retry, raises_fatal (+1 more)

### Community 54 - "result_json.ml"
Cohesion: 0.18
Nodes (12): advisory, cancellation_to_json, certificate_to_json, consistency_to_json, decision_record_to_json, decision_to_json, line_to_json, passive_to_json (+4 more)

### Community 55 - "read_bounded"
Cohesion: 0.14
Nodes (8): close_noerr, file_failure, diagnostic, open_regular, operation_failure, read_bounded, regular_file_stats, unix_failure

### Community 56 - "tfl_verify.ml"
Cohesion: 0.16
Nodes (10): check, error_info, gloss_of_prop, of_failure, position_to_json, result, span_to_json, trace_line (+2 more)

### Community 57 - "apply_simp"
Cohesion: 0.15
Nodes (9): can_be_plus, occurrences, term_key, apply_add, apply_don, apply_simp, donor_reading, donor_readings (+1 more)

### Community 58 - "tokenize"
Cohesion: 0.11
Nodes (7): cp_to_string, decode, is_bare_name, is_name_start, is_unsafe_quoted_name_char, tokenize, unexpected_char

### Community 59 - "finish"
Cohesion: 0.17
Nodes (9): arg, exit_code, failed, finish, p, passed, proof_rules, summarize (+1 more)

### Community 60 - "TFL Core Mechanics Appendix"
Cohesion: 0.17
Nodes (10): logibra-engine and logibra-runtime-0.1, Engine Surface, Engine Failure Taxonomy, Public Resource Limits, Tfl.Safe Total API, Complete-Program Compilation, JSON-Lines Runtime Process, Logibra Runtime API (+2 more)

### Community 61 - "canon_term"
Cohesion: 0.15
Nodes (3): canon_term, head_roles, make_head_name

### Community 62 - "test_source_file.ml"
Cohesion: 0.06
Nodes (6): descriptor_is_closed_on_exec, descriptor_target_is_open, executable, refuses_special_file_within, with_fifo, with_temp

### Community 63 - "read_streams"
Cohesion: 0.11
Nodes (8): contents, contains, event, json_records, read_all, read_exact, read_streams, well_formed_utf8

### Community 64 - "store"
Cohesion: 0.17
Nodes (5): dir, find, key, path, store

### Community 65 - "test_verify.ml"
Cohesion: 0.14
Nodes (7): case, check_roundtrip, glossed, nest, prop, run, v_name

### Community 66 - "gen.ml"
Cohesion: 0.16
Nodes (14): G, query_term_gen, sanitize_prop, sanitize_term, sem_argument, sem_atomic_term, sem_categorical_argument, sem_fixed (+6 more)

### Community 68 - "count_prop"
Cohesion: 0.12
Nodes (6): term_eq, count_prop, counts, coverage, reflexivity, term_reflexivity

### Community 69 - "source_file.mli"
Cohesion: 0.11
Nodes (18): diagnostic, failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment (+10 more)

### Community 70 - "tfl_cli.ml"
Cohesion: 0.10
Nodes (18): cmd_check, cmd_consistency, cmd_describe, cmd_equivalence, cmd_parse, cmd_query, cmd_render, commands (+10 more)

### Community 71 - "notation.ml"
Cohesion: 0.12
Nodes (29): advance, at_end, fail_at, is_ascii_digit, is_ascii_letter, is_name_char, is_sign, is_subscript_digit (+21 more)

### Community 72 - "newer"
Cohesion: 0.20
Nodes (4): erase_editor_code_point, newer, older, previous_utf8_boundary

### Community 73 - "test"
Cohesion: 0.19
Nodes (7): test, expect_not_valid, indirect, meth_name, not_valid, unknown, valid

### Community 74 - "with_terminal_control_temp"
Cohesion: 0.12
Nodes (15): exit_code, name, protect, t, Incomplete_search, Input_failure, Internal_failure, Non_entailment (+7 more)

### Community 75 - "test_translator.ml"
Cohesion: 0.15
Nodes (4): classify_one, expect, outcome_name, payload

### Community 77 - "return"
Cohesion: 0.21
Nodes (19): arbitrary_argument_gen, atom_gen, atomic_argument_gen, compound_sized, equivalence_pair_gen, level_gen, leveled_argument_gen, print_argument (+11 more)

### Community 78 - "emit_failure"
Cohesion: 0.16
Nodes (11): emit_failure, emit_repl_result, emit_result, failure_json, human_diagnostic, outcome_json, output_human, output_json (+3 more)

### Community 79 - "validateProp"
Cohesion: 0.27
Nodes (16): answer(), checkArgument(), checkExpression(), derive(), explainProof(), indirectProof(), numericalDecision(), numericalExplanation() (+8 more)

### Community 80 - "ast.ml"
Cohesion: 0.12
Nodes (15): prop, propterm_inner, Inner_prop, Inner_term, sign, Minus, Plus, Wild (+7 more)

### Community 81 - "decode_numeric"
Cohesion: 0.18
Nodes (8): decode, decode_numeric, json_escape, replace_all, sections, squeeze, strip_tags, utf8_of_code

### Community 82 - "parse_repl_command"
Cohesion: 0.16
Nodes (6): command_and_argument, find_equivalence_delimiter, is_ascii_letter, is_bare_name_continuation, parse_repl_command, split_equivalence_pair

### Community 83 - "compare_on"
Cohesion: 0.18
Nodes (5): json_equal, compare_on, is_display_control_refusal, negative_control, print_fn_of

### Community 84 - "TFL Core Mechanics Appendix"
Cohesion: 0.22
Nodes (10): TFL Canonical Form, Exact-String Rendering Contract, Forward-Chaining Proof Search, TFL+ Numerical Decision, P/Z Categorical Decision, TFL Core Mechanics Appendix, Categorical P/Z Trace, Relational Direct-Derivation Trace (+2 more)

### Community 86 - "compile_inner"
Cohesion: 0.16
Nodes (9): compile_inner, failure_for_program_error, guard_input, merge_failures, compile, equivalent, validation_failure, guard (+1 more)

### Community 87 - "vocab_of"
Cohesion: 0.16
Nodes (5): counter_model, entails, eval_prop, seed, vocab_of

### Community 88 - "passives"
Cohesion: 0.10
Nodes (6): collect_names, passive, passives, pronominalization, pronominalize, scope_commutes

### Community 89 - "classify"
Cohesion: 0.19
Nodes (3): classify, index_by_nl, match_key

### Community 90 - "Real-Text Sampling Protocol"
Cohesion: 0.19
Nodes (13): Corrected Unlabeled Sample Run, Reversed Sentence-Order Defect, Sentence-Order Correction Protocol, Strict and Ambient Deontic Readings, Real-Text Labeling Criteria, Invalidated Historical Coverage Results, Regulatory Coverage Erratum, Definitional-Text Protocol (+5 more)

### Community 91 - "test_verify_cases.ml"
Cohesion: 0.24
Nodes (8): class_name, expect, expect_error, invalid, not_valid, unknown, v_name, valid

### Community 92 - "eval_rel"
Cohesion: 0.16
Nodes (3): eval_rel, eval_term, lookup

### Community 93 - "semantics.ml"
Cohesion: 0.19
Nodes (6): all_tuples, key_of, model, rand, random_model, vocab

### Community 95 - "prompts.ml"
Cohesion: 0.23
Nodes (8): few_shots, notation, output_contract, render_declines, render_pairs, system, untranslatable_examples, user

### Community 96 - "smoke_translate.ml"
Cohesion: 0.19
Nodes (3): report, sentences, show_outcome

### Community 97 - "of_json"
Cohesion: 0.22
Nodes (5): meth_name, of_json, opt, to_json, trace_line_to_json

### Community 98 - "load"
Cohesion: 0.18
Nodes (3): load, mem, str

### Community 99 - "Corrected Fidelity Re-run"
Cohesion: 0.18
Nodes (6): Translation-Fidelity Measurement, Translation Fidelity, Corrected Fidelity Re-run, Corrected Translation-Fidelity Re-run, Translation-Fidelity Prompt Revision 2, Prompt Revision Two

### Community 100 - "test_anaphora.ml"
Cohesion: 0.16
Nodes (6): is_proterm_name, check, checks, entails, p, verdict

### Community 101 - "backcheck.ml"
Cohesion: 0.17
Nodes (9): judgement, max_tokens, outcome, Agrees, Disagrees, outcome_name, outcome_of, Partial (+1 more)

### Community 104 - "iter_models"
Cohesion: 0.25
Nodes (3): exhaustive_upto, iter_models, model_count

### Community 105 - "token_kind"
Cohesion: 0.18
Nodes (11): token_kind, Tok_eof, Tok_lbracket, Tok_level, Tok_lparen, Tok_minus, Tok_name, Tok_plus (+3 more)

### Community 108 - "Logibra Security Model"
Cohesion: 0.22
Nodes (8): Request-to-Verdict Flow, Total Public Boundaries, Bounded Non-Atomic Proof Search, Core 0.1 Known Limits, Numerical Sufficient-Condition Procedure, Correctness Maintenance Repairs, Hostile-Input Boundaries, Logibra Security Model

### Community 109 - "TFL Core 0.1 Contract"
Cohesion: 0.33
Nodes (5): TFL Kernel Dependency Stack, Open-World Semantics, Plus-Minus Propositions, Atomic-Categorical P/Z Decision, Proof-Producing TFL

### Community 110 - "test_schema.ml"
Cohesion: 0.14
Nodes (5): full, ok, rejects, endpoint, of_string

### Community 111 - "Second Annotator Packet"
Cohesion: 0.24
Nodes (8): Regulatory Blocker Taxonomy, Independent Annotation Form, Independent Annotation Validation, Offline Versioned Answer Export, One-Proposition Fidelity Decision, Second Annotator Packet, Independent Annotation Gate, Annotation Task Description

### Community 112 - "parse_response"
Cohesion: 0.18
Nodes (3): api_key, parse_response, truncate_msg

### Community 113 - "Adversarial Novelty Check"
Cohesion: 0.22
Nodes (3): Expressiveness Literature, Modal-Temporal Fusion, Adversarial Novelty Check

### Community 114 - "check_term_query"
Cohesion: 0.23
Nodes (6): check_term_query, corpus_path, corpus_relative_path, json_string_list, parse_program, proof_rule_names

### Community 115 - "translator.ml"
Cohesion: 0.20
Nodes (5): item, max_tokens, parse_rate, run, stats

### Community 116 - "Core Program Operations"
Cohesion: 0.40
Nodes (4): Protected Dev and Eval Split, Translation Fidelity Gold Set, Layered Fidelity Scoring, Research Data Layout

### Community 118 - "input_mode"
Cohesion: 0.22
Nodes (5): choose_input_mode, input_mode, Editing_terminal, Piped, Plain_terminal

### Community 119 - "repl_command"
Cohesion: 0.22
Nodes (9): repl_command, Repl_consistency, Repl_describe, Repl_empty, Repl_equivalence, Repl_help, Repl_query, Repl_quit (+1 more)

### Community 121 - "Rules as Code Literature Sweep"
Cohesion: 0.22
Nodes (6): Catala, Defeasible-Logic Toolchain, LegalRuleML, LLM Legal Autoformalization, Rules as Code Literature Sweep, Structured Argumentation

### Community 122 - "Parser"
Cohesion: 0.61
Nodes (9): Parser(), atEnd(), closeParen(), fail(), parseGroup(), parseSigned(), parseTermInner(), tokenText() (+1 more)

### Community 123 - "diagnostic_of_safe"
Cohesion: 0.28
Nodes (5): column_at, diagnostic_of_safe, line_at, line_number, safe_kind

### Community 124 - "operation_method"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 125 - "operation_method"
Cohesion: 0.22
Nodes (9): operation_method, Bounded_saturation, Derivation, DNF, Indirect, Numerical, PZ, Refutation_search (+1 more)

### Community 126 - "source_file.ml"
Cohesion: 0.22
Nodes (9): For_testing, kind_name, load, loaded, path, runtime, statement, statements (+1 more)

### Community 127 - "failure_kind"
Cohesion: 0.22
Nodes (9): failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit (+1 more)

### Community 128 - "source.mli"
Cohesion: 0.22
Nodes (8): codepoint_length, line_text, located, position, range, span, span_of_range, span_on_line

### Community 129 - "check_eq"
Cohesion: 0.15
Nodes (9): counts_as_correct, grade_name, check_eq, reads, reads_term, t, expect, grade (+1 more)

### Community 132 - "Logibra Roadmap"
Cohesion: 0.24
Nodes (9): Logibra Agent Guidance, Missing-Premise Priority Refutation, Project Decision Log, Term Logibra project rename, Completed Phases Archive, Logibra Roadmap, Phase 6 Extension Contract, Published TFL Extension Target (+1 more)

### Community 133 - "Six-Report Literature Synthesis"
Cohesion: 0.25
Nodes (6): Literature Sweep Index and Synthesis, Six-Report Literature Synthesis, coNP-Complete Input/Output Logic, Linear-Time Defeasible Logic, Polynomial Simple Temporal Networks, Primary-Source Verification Sweep

### Community 134 - "Full Scope of Term-Functor Logic"
Cohesion: 0.25
Nodes (7): Adverbial Modification, Identity and Definite Descriptions, Missing-Premise Algorithm, Full Scope of Term-Functor Logic, Missing-Premise Priority Audit, Missing-Premise Suggestion, Sommers Missing-Premise Priority

### Community 135 - "failure_kind"
Cohesion: 0.25
Nodes (8): failure_kind, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 136 - "error_class"
Cohesion: 0.25
Nodes (8): error_class, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 137 - "Selective Trust"
Cohesion: 0.29
Nodes (4): Coverage of Real Regulatory Text, Selective Prediction and Abstention, Scope and Predictions, Selective Trust

### Community 138 - "Related-Work Notes"
Cohesion: 0.29
Nodes (6): Sommers-Englebretsen Term-Logic Tradition, LINC, Logic-LM, Natural-Logic Lineage, Related-Work Notes, Sommers-Englebretsen TFL Source System

### Community 139 - "shim.js"
Cohesion: 0.29
Nodes (5): FNS, oracle, readline, rl, tfl

### Community 140 - "incompleteness"
Cohesion: 0.29
Nodes (7): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set

### Community 141 - "incompleteness"
Cohesion: 0.29
Nodes (7): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set

### Community 142 - "Build and Dependency Integrity"
Cohesion: 0.47
Nodes (4): Logibra Continuous Integration, Normal-Install Dependency Boundary, Repository Hygiene Gates, Build and Dependency Integrity

### Community 143 - "cfr.ml"
Cohesion: 0.19
Nodes (7): ends_protected, entities, has_lower, is_candidate, protected_abbrevs, take_every_kth, words

### Community 144 - "diff_parse_program"
Cohesion: 0.22
Nodes (3): diff_parse_program, display_control_boundary, strippers_agree

### Community 145 - "read_result"
Cohesion: 0.40
Nodes (5): escape_key, Delete, Ignore, Newer, Older

### Community 146 - "Regulatory Fragment Coverage"
Cohesion: 0.33
Nodes (3): Regulatory Fragment Coverage, Accepted-Set Re-audit, Regulatory Accepted-Set Re-audit

### Community 147 - "Controlled Natural Language Sweep"
Cohesion: 0.33
Nodes (5): Attempto Controlled English, Controlled-Natural-Language Usability, Controlled Natural Language Sweep, OWL Verbalization, PENG and PENG-ASP

### Community 148 - "Description Logic and Argumentation Sweep"
Cohesion: 0.33
Nodes (6): Contestable Automated Decision-Making, Description Logic and Argumentation Sweep, OWL 2 EL, OWL Entailment Explanation, SNOMED CT, Matched-FOL Auditability Comparison

### Community 149 - "expect_verdict"
Cohesion: 0.25
Nodes (5): check, expect_verdict, invalid, invalid, valid

### Community 150 - "print_term"
Cohesion: 0.27
Nodes (5): print_level, print_sign, print_signed_term, print_term, ocaml_parse

### Community 151 - "evidence"
Cohesion: 0.33
Nodes (6): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Truth_table

### Community 152 - "evidence"
Cohesion: 0.33
Nodes (6): evidence, Closure_certificate, Numerical_decision, Proof, Rewrite_path, Truth_table

### Community 153 - "llm_client.ml"
Cohesion: 0.17
Nodes (9): disposition, Body, Fatal, Retry, response, spent, spent_usd, unpriced_calls (+1 more)

### Community 155 - "verdict"
Cohesion: 0.33
Nodes (6): verdict, Contradicted, Error, Invalid, Unknown, Valid

### Community 157 - "meth"
Cohesion: 0.40
Nodes (5): meth, Derivation, Indirect, Numerical, PZ

### Community 158 - "outcome"
Cohesion: 0.40
Nodes (5): outcome, Absent, Declined, Translated, Unparseable

### Community 160 - "decideEquivalence"
Cohesion: 0.67
Nodes (4): fuzzStatementModel(), oneWorld(), decideEquivalence(), statementModel()

### Community 161 - "term_to_json"
Cohesion: 0.38
Nodes (4): sign_to_string, st_to_json, term_to_json, occ_to_json

### Community 162 - "diff_eval"
Cohesion: 0.27
Nodes (10): side, On_predicate, On_subject, sem_categorical_prop, sem_compound_prop, sem_propterm_prop, sem_relational_prop, sem_signed (+2 more)

### Community 163 - "delimiter_scan"
Cohesion: 0.50
Nodes (4): delimiter_scan, Many_delimiters, Missing_delimiter, Unique_delimiter

### Community 164 - "steps"
Cohesion: 0.16
Nodes (15): runs-on, steps, jobs, build-and-test, normal-install, name, runs-on, steps (+7 more)

### Community 165 - "Differential Harness"
Cohesion: 0.50
Nodes (3): Differential Harness, Differential Report, Documented Engine Divergences

### Community 166 - "parse_reply"
Cohesion: 0.40
Nodes (3): ok_reply, rejects, parse_reply

### Community 167 - "consistency_status"
Cohesion: 0.50
Nodes (4): consistency_status, Consistent, Inconsistent, Undetermined

### Community 168 - "query_verdict"
Cohesion: 0.50
Nodes (4): query_verdict, No, Unknown, Yes

### Community 169 - "consistency_status"
Cohesion: 0.50
Nodes (4): consistency_status, Consistent, Inconsistent, Undetermined

### Community 170 - "query_verdict"
Cohesion: 0.50
Nodes (4): query_verdict, No, Unknown, Yes

### Community 173 - "str"
Cohesion: 0.31
Nodes (8): id, mem, nls_of, normalise, str, strings, taught_nl, tfls_of

### Community 176 - "lines"
Cohesion: 0.18
Nodes (3): items, lines, taught_tfl

### Community 177 - "request_line"
Cohesion: 0.50
Nodes (4): request_line, End_of_input, Request, Request_too_large

### Community 178 - "Q: Why is to_string the strongest cross-community bridge?"
Cohesion: 0.40
Nodes (4): Answer, Outcome, Q: Why is to_string the strongest cross-community bridge?, Source Nodes

### Community 179 - "Q: What is the strongest legitimate bridge after filtering low-confidence name collisions?"
Cohesion: 0.40
Nodes (4): Answer, Outcome, Q: What is the strongest legitimate bridge after filtering low-confidence name collisions?, Source Nodes

### Community 180 - "of_kind"
Cohesion: 0.22
Nodes (7): arguments, declines, eval_ids, of_kind, of_split, sentences, split

### Community 189 - "TFL Core 0.1 Contract"
Cohesion: 0.21
Nodes (16): Project Graphify Workflow, Logibra Architecture, Command Exit-Status Contract, Structured CLI Output Contract, TFL Command-Line Contract, TFL REPL Contract, TFL Source-File Contract, Canonical Source and Inference Identity (+8 more)

## Knowledge Gaps
- **274 isolated node(s):** `cap`, `G`, `max_n`, `tally`, `cancellation` (+269 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1638 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **69 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `test` connect `test` to `test_semantics.ml`, `check_eq`, `test_fidelity_set.ml`, `test_real_text_audit.ml`, `test_safe.ml`, `test_tfl_command.ml`, `run_unit_tests`, `read_prop`, `test_prompts.ml`, `expect_verdict`, `to_string`, `infer.ml`, `parse_reply`, `test_program.ml`, `test_runtime.ml`, `candidates_of_with`, `check_equivalence`, `test_relational.ml`, `gate`, `finish`, `test_source_file.ml`, `test_verify.ml`, `test_translator.ml`, `test_backcheck.ml`, `vocab_of`, `test_verify_cases.ml`, `test_numerical.ml`, `test_decide.ml`, `test_schema.ml`?**
  _High betweenness centrality (0.133) - this node is a cross-community bridge._
- **Are the 45 inferred relationships involving `test` (e.g. with `to_string` and `eprintf`) actually correct?**
  _`test` has 45 INFERRED edges - model-reasoned connections that need verification._
- **What connects `cap`, `G`, `max_n` to the rest of the system?**
  _274 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_semantics.ml` be split into smaller, more focused modules?**
  _Cohesion score 0.08912655971479501 - nodes in this community are weakly interconnected._
- **Why does `to_string` connect `to_string` to `test_real_text_audit.ml`, `test_cli.ml`, `validate`, `call_once`, `run_unit_tests`, `runtime_json.ml`, `coverage_stats.ml`, `prop_to_json`, `run_editing_reader`, `infer.ml`, `call`, `str`, `test_llm_client.ml`, `log_usage`, `read_bounded`, `read_streams`, `test_verify.ml`, `test`, `with_terminal_control_temp`, `emit_failure`, `compare_on`, `compile_inner`, `of_json`, `load`, `test_schema.ml`, `parse_response`?**
  _High betweenness centrality (0.122) - this node is a cross-community bridge._
- **Are the 36 inferred relationships involving `query_term_detailed` (e.g. with `add` and `implies`) actually correct?**
  _`query_term_detailed` has 36 INFERRED edges - model-reasoned connections that need verification._
- **Should `check_inconsistent` be split into smaller, more focused modules?**
  _Cohesion score 0.05134575569358178 - nodes in this community are weakly interconnected._