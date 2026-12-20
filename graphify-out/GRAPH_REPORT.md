# Graph Report - logibra  (2026-12-20)

## Corpus Check
- 165 files · ~325,809 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 25 file(s) not represented in the graph (top: (none) 14, .jsonl 8, .opam 1)

## Summary
- 5071 nodes · 9449 edges · 521 communities (205 shown, 316 thin omitted)
- Extraction: 49% EXTRACTED · 51% INFERRED · 0% AMBIGUOUS · INFERRED: 4787 edges (avg confidence: 0.56)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d1646213`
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
- tfl_cli.ml
- test_cli.ml
- test_schema.ml
- Differential test corpus
- test_answer_policy.ml
- Test audit of checked atomic answers
- read_response
- Notation round trips
- Translation review batches
- Regulatory sentence sampling
- English proof rendering
- Prompt example checks
- Definition sampling
- runtime_json.ml
- Term logic expressiveness
- Reference proof search
- Coverage statistics
- call
- check_equivalence
- JavaScript finite models
- parse_signed
- test_signed_derivation.ml
- prop_to_json
- JavaScript term syntax
- Randomized soundness checks
- add
- infer.ml
- Public runtime operations
- Environment variable loading
- test_conformance.ml
- sprintf
- query_term_detailed
- emit_failure
- Runtime operation tests
- corpus_gate
- return
- run_model
- test_replay.ml
- scan_tokens
- test_signed_terms.ml
- test_joint.ml
- Unicode source positions
- test_llm_client.ml
- Relational inference tests
- prop_to_json
- Bounded file reads
- tfl_verify.ml
- answer_policy.ml
- canon_term
- test_declarations.ml
- Public process contracts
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
- parse_program
- Translation classification tests
- Logibra language roadmap
- side
- test_env.ml
- ast.ml
- eval_rel
- Regulatory text decoding
- request
- parse
- OCaml inference mechanics
- Translation review tests
- verify
- vocab_of
- Relational transformations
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
- atomic.ml
- File encoding checks
- parse_signed
- Notation token types
- test_numerical.ml
- apply_simp
- Core language contract
- Missing premise literature
- Ordinary TFL profiles and capabilities
- Term logic literature
- print_term
- Logibra command architecture
- decode
- translator.ml
- decide.ml
- Term Logibra
- Terminal input modes
- Interactive command types
- Rules as code
- Reference expression parser
- source_file.ml
- Runtime decision methods
- Public decision methods
- test_source_file.ml
- File failure categories
- Source position interface
- run_fidelity.ml
- backcheck.ml
- llm_client.ml
- Primary source verification
- semantics.ml
- Tfl_verify.check trace samples
- parse_response
- Preregistered research predictions
- Research novelty review
- shim.js
- model_of
- Public incompleteness reasons
- json_equal
- singleton_boundary
- OCaml differential handover report
- sem_relational_prop
- Controlled natural languages
- Legal reasoning formalisms
- check_term_query
- str
- Runtime evidence types
- Public evidence types
- value
- consistency
- search_closure
- English reading tests
- test_ask.ml
- describe_human
- coreLit
- rendered_excerpt
- Signed
- Build and installation checks
- min
- test
- diagnostic_of_safe
- with_retries
- Public consistency results
- Public query verdicts
- declarations.mli
- Graph connection analysis
- object_catalog.mli
- Model budget configuration
- escape_terminal_field
- Prompt overlap checks
- run_repl
- read_all
- Term Logibra checked answers
- declarations.ml
- protect
- compile
- ask
- Graphify project workflow
- score.ml
- refutation
- test_program.ml
- outcome
- of_kind
- consistency_status
- escape_key
- delimiter_scan_state
- names_compatible
- Signed
- find_equivalence_delimiter
- test_atomic_reference.ml
- bare_name
- escape_invalid_utf8
- named_query.mli
- rule
- translate
- failure_kind
- singleton_refutation
- points
- denotation
- refusal
- test_signed_runtime.ml
- meth
- test_score.ml
- kind
- test_named_query.ml
- sign
- failwith
- signed_commands
- rule
- parent
- satisfies
- run
- read
- declarations
- signed_replay.mli
- tfl_command.ml
- check_focus_views
- compile
- signed_proof_json
- cfr.ml
- read_file
- incompleteness
- read_request_line
- grade
- verdict
- complete
- show_model
- request_line
- delimiter_scan
- evaluate
- query_verdict
- guard
- must_parse
- proof

## God Nodes (most connected - your core abstractions)
1. `TFL expressiveness literature survey` - 49 edges
2. `test` - 48 edges
3. `Term Logibra active language roadmap` - 46 edges
4. `print_proposition` - 45 edges
5. `query_term_detailed` - 41 edges
6. `finish` - 41 edges
7. `to_string` - 38 edges
8. `TFL core mechanics appendix` - 38 edges
9. `search_closure` - 37 edges
10. `signed_commands` - 36 edges

## Surprising Connections (you probably didn't know these)
- `Phase 29 planned versioned proof objects and replay` --semantically_similar_to--> `Converse orientation in English glosses`  [INFERRED] [semantically similar]
  PLAN.md → docs/trace-samples.md
- `Independent responses and disagreement` --semantically_similar_to--> `Blinded judgments before parser checks`  [INFERRED] [semantically similar]
  tfl-verify-descr.txt → data/fidelity/real/SECOND-ANNOTATOR-PACKET.md
- `read` --calls--> `expected`  [INFERRED]
  lib/tfl/named_query.ml → test/test_bindings.ml
- `witness_boundary` --calls--> `consistency`  [INFERRED]
  test/test_differential.ml → lib/tfl/program.ml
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

## Communities (521 total, 316 thin omitted)

### Community 0 - "test_semantics.ml"
Cohesion: 0.09
Nodes (17): anchors, cap, categorical_tally, diff_categorical, diff_relational, entailment_gate, entails, G (+9 more)

### Community 2 - "repl_input.ml"
Cohesion: 0.04
Nodes (51): append_editor_byte, clear_echo, create_echo_state, create_editor_buffer, create_history, create_navigation, create_output_budget, default_editing_reader (+43 more)

### Community 4 - "Runtime query records"
Cohesion: 0.05
Nodes (54): cancellation_of_internal, certificate_of_internal, closure_evidence, complete, consistency_evidence, consistency_profile, consistency_status_of_internal, equivalence_profile (+46 more)

### Community 5 - "test_real_text_audit.ml"
Cohesion: 0.06
Nodes (24): add, audit_label, audit_path, audit_rows, contains, count_labelled_in, count_occurrences, definitions_path (+16 more)

### Community 6 - "signed_terms.ml"
Cohesion: 0.10
Nodes (24): engine_error, choice, dictionary, empty, fold_atoms, fold_term, Ids, answer (+16 more)

### Community 7 - "Proof search and refutation"
Cohesion: 0.08
Nodes (15): default_max_work, derive, entry, extract, indirect_proof, line, mentioned_terms, proof (+7 more)

### Community 8 - "Guarded parsing and inference"
Cohesion: 0.07
Nodes (22): check, depth_failure, failure, kind_name, max_argument_bytes, max_argument_premises, max_depth, max_program_bytes (+14 more)

### Community 9 - "tfl_cli.ml"
Cohesion: 0.07
Nodes (30): runtime_success, cmd_ask, cmd_check, cmd_compile, cmd_consistency, cmd_describe, cmd_equivalence, cmd_parse (+22 more)

### Community 10 - "test_cli.ml"
Cohesion: 0.08
Nodes (7): checks, evidence_kinds, exe, field, occurrence, S, at

### Community 11 - "test_schema.ml"
Cohesion: 0.11
Nodes (14): member, endpoint, abbrev, array_field, bad, confidence_field, object_at, of_string (+6 more)

### Community 12 - "Differential test corpus"
Cohesion: 0.07
Nodes (32): arbitrary_tally, corpus_exempted, corpus_prop_pin, corpus_prop_skips, corpus_term_pin, corpus_term_skips, display_control_divergences, entry_points (+24 more)

### Community 13 - "test_answer_policy.ml"
Cohesion: 0.05
Nodes (21): symbols, ada, ben, cal, cases, check_case, exact, expected (+13 more)

### Community 14 - "Test audit of checked atomic answers"
Cohesion: 0.40
Nodes (5): Findings, Independent review and second round, Other controls, Repeated runs, Test audit of checked atomic answers

### Community 16 - "Notation round trips"
Cohesion: 0.11
Nodes (14): prop_eq, parse_signed_term, as_signed, atom, contains, corpus, fails_with, prop (+6 more)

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

### Community 22 - "runtime_json.ml"
Cohesion: 0.08
Nodes (42): answer_fields, ask_fields, atom_json, cancellation_json, certificate_json, check_json, compile_fields, completeness_json (+34 more)

### Community 23 - "Term logic expressiveness"
Cohesion: 0.07
Nodes (43): Bounded completeness and finite saturation, Ciabattoni and Rozplokhas 2023 Streamlining Input Output Logics, Counting and relational fragment complexity map, Dechter Meiri and Pearl 1991 Temporal constraint networks, Defeasible priorities and tagged derivations, Endrullis and Moss Syllogistic Logic with Most, Englebretsen 1988 Preliminary notes on a new modal syllogistic, Hampson and Kurucz 2015 Temporal Logics with Counting (+35 more)

### Community 24 - "Reference proof search"
Cohesion: 0.16
Nodes (30): applyAdd(), applyDON(), applySimp(), canonProp(), canonTerm(), checkArgument(), checkExpression(), checkInconsistent() (+22 more)

### Community 25 - "Coverage statistics"
Cohesion: 0.09
Nodes (10): all_blockers, ceiling, defs, is_ambient, is_strict, normative, pct, read_rows (+2 more)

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
Nodes (20): is_ascii_digit, is_ascii_letter, is_name_char, is_name_start, is_subscript_digit, located, make_state, parse_proposition_located (+12 more)

### Community 30 - "test_signed_derivation.ml"
Cohesion: 0.11
Nodes (17): ada, bad, compile, E, first, first_drop, ok, one (+9 more)

### Community 31 - "prop_to_json"
Cohesion: 0.17
Nodes (22): argument_record, count, diff_arbitrary_args, diff_args, diff_consistency, diff_consistency_narration, diff_core, diff_derive (+14 more)

### Community 32 - "JavaScript term syntax"
Cohesion: 0.08
Nodes (45): answer(), Atom(), Compound(), contradictory(), explainProof(), findCancellation(), hasLevel(), isBareName() (+37 more)

### Community 33 - "Randomized soundness checks"
Cohesion: 0.09
Nodes (20): print_proposition, rel, assignment, fail, fuzz_categorical, fuzz_indirect_proofs, fuzz_passive_equivalence, fuzz_relational_derivations (+12 more)

### Community 34 - "add"
Cohesion: 0.10
Nodes (10): add, advance, declare, empty, entries, entry, mention, next_id (+2 more)

### Community 35 - "infer.ml"
Cohesion: 0.10
Nodes (19): canon_prop, contradictory, contrapositive, flip_sign, is_fixed_ref, obverse, occ_step, Occ_at (+11 more)

### Community 36 - "Public runtime operations"
Cohesion: 0.06
Nodes (32): answer_profile, answer_schema, answer_verdict_name, ask_result, cancellation, certificate, check_consistency, compile (+24 more)

### Community 37 - "Environment variable loading"
Cohesion: 0.17
Nodes (4): get, load, parse_line, unquote

### Community 38 - "test_conformance.ml"
Cohesion: 0.10
Nodes (11): check_argument, consistency_method_name, consistency_result_name, contract, decision_is_complete, is_ground_query_complete, J, method_name (+3 more)

### Community 39 - "sprintf"
Cohesion: 0.16
Nodes (10): atomic_refutation, command_and_argument, model, parse_repl_command, refutation_at, signed_consistency_presentation, signed_equivalence, signed_refutation (+2 more)

### Community 40 - "query_term_detailed"
Cohesion: 0.03
Nodes (40): has_level, signed_term_has_level, term_has_level, node_count, prop_nodes, is_whitespace, any_level, consistency (+32 more)

### Community 41 - "emit_failure"
Cohesion: 0.20
Nodes (7): emit_failure, failure_json, human_diagnostic, outcome_json, output_json, repl_success_json, usage_failure

### Community 42 - "Runtime operation tests"
Cohesion: 0.08
Nodes (3): catalog_tests, compile_ok, has_evidence

### Community 43 - "corpus_gate"
Cohesion: 0.09
Nodes (6): corpus_gate, display_control_boundary, extract_js_strings, is_display_control_refusal, naive_strip, strippers_agree

### Community 45 - "return"
Cohesion: 0.14
Nodes (32): arbitrary_argument_gen, atom_gen, atomic_argument_gen, compound_sized, equivalence_pair_gen, G, level_gen, leveled_argument_gen (+24 more)

### Community 46 - "run_model"
Cohesion: 0.08
Nodes (8): attempted, deal, empty_tally, log_row, outcome_of, record, run_model, translated

### Community 47 - "test_replay.ml"
Cohesion: 0.08
Nodes (11): all_x, ask, base, compile, cover, goal, R, reject (+3 more)

### Community 48 - "scan_tokens"
Cohesion: 0.19
Nodes (6): cp_to_string, is_unsafe_quoted_name_char, level_add, scan_tokens, superscript_value, unexpected_char

### Community 49 - "test_signed_terms.ml"
Cohesion: 0.09
Nodes (7): budget, check_result, compare_answer, compile, E, example, S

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
Cohesion: 0.09
Nodes (4): work_limit_message, check_witness_extension, expect_work_limit, semantically_entails

### Community 54 - "prop_to_json"
Cohesion: 0.10
Nodes (25): parse_proposition, prop_to_json, sign_to_string, st_to_json, term_to_json, advisory, cancellation_to_json, certificate_to_json (+17 more)

### Community 55 - "Bounded file reads"
Cohesion: 0.15
Nodes (8): close_noerr, file_failure, diagnostic, open_regular, operation_failure, read_bounded, regular_file_stats, unix_failure

### Community 56 - "tfl_verify.ml"
Cohesion: 0.07
Nodes (23): check, error_class, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit (+15 more)

### Community 57 - "answer_policy.ml"
Cohesion: 0.12
Nodes (16): answer, Compared, Inconsistent, check, Closed, Model, decide, obligation (+8 more)

### Community 58 - "canon_term"
Cohesion: 0.13
Nodes (5): positive_name, canon_term, head_roles, is_proterm_name, make_head_name

### Community 59 - "test_declarations.ml"
Cohesion: 0.08
Nodes (3): compiled, coordinates, reject

### Community 60 - "Public process contracts"
Cohesion: 0.07
Nodes (34): runtime_schema, cli_schema, repl_schema, tfl check whole-file compilation, tfl-cli-0.1 one-shot JSON schema, Terminal escaping and stdout versus stderr, tfl query ground support, TFL command-line reference (+26 more)

### Community 61 - "enumerate"
Cohesion: 0.09
Nodes (21): add, assign, at_point, atoms, count, coverage, enumerate, fixed (+13 more)

### Community 62 - "test_tfl_command.ml"
Cohesion: 0.04
Nodes (14): bool_field, check_json_fields, count_char, event, input_result_json, int_field, json, read_exact (+6 more)

### Community 63 - "test_schema.ml"
Cohesion: 0.17
Nodes (3): full, ok, rejects

### Community 64 - "read"
Cohesion: 0.11
Nodes (7): dir, find, key, mkdir_quietly, path, read, store

### Community 65 - "Verification round trips"
Cohesion: 0.12
Nodes (7): of_json, case, check_roundtrip, glossed, nest, prop, run

### Community 66 - "signed_terms.mli"
Cohesion: 0.10
Nodes (20): answer, ask, check, compile, consistency, disagreement, local, Cases (+12 more)

### Community 67 - "test_decide.ml"
Cohesion: 0.07
Nodes (14): arg, check, exit_code, expect_verdict, failed, finish, gate, p (+6 more)

### Community 68 - "Term structure properties"
Cohesion: 0.13
Nodes (5): count_prop, counts, coverage, reflexivity, term_reflexivity

### Community 69 - "Source file interface"
Cohesion: 0.11
Nodes (18): diagnostic, failure_kind, File, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment (+10 more)

### Community 70 - "cfr.ml"
Cohesion: 0.18
Nodes (6): candidates_of, candidates_of_legacy_reversed, candidates_of_with, first, second, source

### Community 72 - "run_editing_reader"
Cohesion: 0.10
Nodes (14): exec_tfl, json_records, process_exit_code, read_streams, replace_file, run_editing_reader, run_from_input_streams, run_from_streams (+6 more)

### Community 73 - "Published argument cases"
Cohesion: 0.18
Nodes (8): test, expect_not_valid, indirect, invalid, meth_name, not_valid, unknown, valid

### Community 74 - "parse_program"
Cohesion: 0.14
Nodes (5): diagnostic, duplicate, location, mismatch, parse_program

### Community 75 - "Translation classification tests"
Cohesion: 0.15
Nodes (4): classify_one, expect, outcome_name, payload

### Community 76 - "Logibra language roadmap"
Cohesion: 0.08
Nodes (29): Offline version 1 examples and tests, Name_resolution for an unknown checked atom, Term Logibra delivery archive, Phase 2 total Tfl.Runtime API and JSON-lines process, Phase 3 UTF-8 source loader and installed tfl command, Phases 30–31 planned why, why-not and program assertions, Phase 36 planned offline examples and standard library, Representation, compiler, inference, runtime, interfaces and tooling (+21 more)

### Community 77 - "side"
Cohesion: 0.67
Nodes (3): side, On_predicate, On_subject

### Community 79 - "ast.ml"
Cohesion: 0.10
Nodes (17): atom_role, Individual, Other, Relation_head, iter_prop_atoms, iter_term_atoms, prop, propterm_inner (+9 more)

### Community 80 - "eval_rel"
Cohesion: 0.16
Nodes (3): eval_rel, eval_term, lookup

### Community 81 - "Regulatory text decoding"
Cohesion: 0.18
Nodes (8): decode, decode_numeric, json_escape, replace_all, squeeze, strip_tags, utf8_of_code, contents

### Community 82 - "request"
Cohesion: 0.33
Nodes (6): request, Ask, Describe, Query, Signed_ask, Signed_consistency

### Community 83 - "parse"
Cohesion: 0.12
Nodes (3): base, parse, first_token

### Community 84 - "OCaml inference mechanics"
Cohesion: 0.11
Nodes (27): Infer canonicalization and immediate rules, Relational passives and pronominalization, Rules occurrence substitution, DON, Simp and Add, Add shared-subject conjunction, Atom, Neg, Compound, Rel and PropTerm, Deterministic ordering and search limits, findCancellation optional display search, Castro-Manzano, Lozano-Cobos and Reyes-Cárdenas (2018), BRAIN 9(3) (+19 more)

### Community 85 - "Translation review tests"
Cohesion: 0.10
Nodes (4): ok_reply, p, rejects, caught_ids

### Community 86 - "verify"
Cohesion: 0.14
Nodes (9): term_eq, add, charge, exchange, position, verify, project, replace (+1 more)

### Community 87 - "vocab_of"
Cohesion: 0.16
Nodes (5): counter_model, entails, eval_prop, seed, vocab_of

### Community 88 - "Relational transformations"
Cohesion: 0.11
Nodes (8): collect_names, orientations, passive, passives, pronominalization, pronominalize, scope_commutes, slot_quantity

### Community 89 - "Translation outcome indexing"
Cohesion: 0.21
Nodes (3): classify, index_by_nl, match_key

### Community 90 - "Engine failure taxonomy and total API"
Cohesion: 0.09
Nodes (19): Differential, oracle, conformance, robustness and process tests, Safe.check premise and conclusion attribution, test_safe contract checks and 102,000 adversarial inputs, Incomplete_search and result completeness, Lexical tokenizer refusals, Safe.parse_located and Safe.parse_term_located, Safe.parse_program guarded line parsing, Pratt-Hartmann theorems 15 and 16 on restricted and general anaphora (+11 more)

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
Cohesion: 0.11
Nodes (24): downloadJson, Local JSON draft and export, Nine embedded regulatory sentences, Offline independent regulatory annotation form, Offline one-proposition decision rules, payload, responseFor, validateAll (+16 more)

### Community 98 - "Evaluation input loading"
Cohesion: 0.18
Nodes (3): load, mem, str

### Community 99 - "Term Logibra decisions and surprises"
Cohesion: 0.07
Nodes (19): Term Logibra agent guidance, One numbered step with $next, Findings, Repeatability, Test audit · 2026-12-20, What the sample caught, Repeated runs, Scope of the checks (+11 more)

### Community 100 - "Anaphora tests"
Cohesion: 0.18
Nodes (5): check, checks, entails, p, verdict

### Community 101 - "test_safe.ml"
Cohesion: 0.08
Nodes (19): check_inconsistent, cancellation_probe, cases, deep_nesting, fuzz_bytes, fuzz_deep, fuzz_pathological, fuzz_tokens (+11 more)

### Community 102 - "atomic.ml"
Cohesion: 0.12
Nodes (9): atom, Atoms, compare, keys, model, t, unknown, unsupported (+1 more)

### Community 104 - "parse_signed"
Cohesion: 0.33
Nodes (10): advance, at_end, fail_at, is_sign, parse_error, parse_group, parse_signed, parse_term_inner (+2 more)

### Community 105 - "Notation token types"
Cohesion: 0.18
Nodes (11): token_kind, Tok_eof, Tok_lbracket, Tok_level, Tok_lparen, Tok_minus, Tok_name, Tok_plus (+3 more)

### Community 107 - "apply_simp"
Cohesion: 0.15
Nodes (9): can_be_plus, occurrences, term_key, apply_add, apply_don, apply_simp, donor_reading, donor_readings (+1 more)

### Community 108 - "Core language contract"
Cohesion: 0.11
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

### Community 113 - "Logibra command architecture"
Cohesion: 0.23
Nodes (15): Term Logibra architecture, Ast signed terms and propositions, Decide.check_argument, Derive.saturate deterministic proof search, Notation tokenizer, parser and printer, Program queries, consistency and equivalence, Tfl.Runtime production records, Tfl.Safe public failure boundary (+7 more)

### Community 115 - "translator.ml"
Cohesion: 0.20
Nodes (5): item, max_tokens, parse_rate, run, stats

### Community 116 - "decide.ml"
Cohesion: 0.08
Nodes (26): atom_key, cancellation, cancellation_node_budget, certificate, closure, Clash, Model, core_lit (+18 more)

### Community 117 - "Term Logibra"
Cohesion: 0.10
Nodes (16): OCaml 4.14.5 package and CI contract, logibra-engine, Legacy check, parse and render replies, Acceptance examples, Building a model, Direct rule replay, Independent replay, Questions, equivalence and evidence (+8 more)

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

### Community 123 - "source_file.ml"
Cohesion: 0.22
Nodes (9): For_testing, kind_name, load, loaded, path, runtime, statement, statements (+1 more)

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
Cohesion: 0.12
Nodes (13): abort_on_ceiling, argument, batch_size, call, decline, display, items_path, parse_gold (+5 more)

### Community 131 - "backcheck.ml"
Cohesion: 0.09
Nodes (13): check, judgement, max_tokens, outcome, Agrees, Disagrees, outcome_name, outcome_of (+5 more)

### Community 132 - "llm_client.ml"
Cohesion: 0.15
Nodes (10): disposition, Body, Fatal, Retry, max_response_bytes, response, spent, spent_usd (+2 more)

### Community 133 - "Primary source verification"
Cohesion: 0.23
Nodes (12): Antoniou et al. 2001 — Representation Results for Defeasible Logic, Ciabattoni and Rozplokhas 2023 — Streamlining Input/Output Logics with Sequent Calculi, Constrained output and contrary-to-duty reasoning, Dechter, Meiri and Pearl 1991 — Temporal constraint networks, Disjunctive temporal constraint satisfaction, Floyd–Warshall distance matrix, Maher 2001 — Propositional Defeasible Logic has Linear Complexity, Parent and van der Torre 2019 — Input/output logics without weakening (+4 more)

### Community 134 - "semantics.ml"
Cohesion: 0.14
Nodes (9): exhaustive_upto, iter_models, key_of, model, model_count, rand, random_model, subset (+1 more)

### Community 135 - "Tfl_verify.check trace samples"
Cohesion: 0.21
Nodes (6): readTerm, readProp and explainProof, Direct relational DON trace, Indirect proof with a counterclaim and contradiction, P/Z premise and conclusion trace, Tfl_verify.check trace samples, test_readings and pinned differential exemptions

### Community 137 - "Preregistered research predictions"
Cohesion: 0.20
Nodes (15): Authored policybench items, Matched human comparison of TFL and FOL English, NeuBAROCO syllogistic benchmark, Selective prediction and fragment membership, Back-check prediction for c02 and c06, Belief-bias prediction, Block B real-text and auditability predictions, Defeasible coverage prediction (+7 more)

### Community 138 - "Research novelty review"
Cohesion: 0.24
Nodes (9): Abi Akl 2025 — Investigating Language Model Capabilities to Represent and Process Formal Knowledge, Bisharat et al. 2026 — Can LLMs Write Correct TLA+ Specifications, Ishay, Yang and Lee 2023 — Leveraging Large Language Models to Generate Answer Set Programs, Kartáč et al. 2026 — UFAL-CUNI at SemEval-2026 Task 11, Li and Wang 2023 — Epistemic Syllogistic, Pratt-Hartmann 2005 — Temporal prepositions and their logic, SemEval-2026 Task 11, Sweep 6 — Adversarial novelty check (+1 more)

### Community 139 - "shim.js"
Cohesion: 0.20
Nodes (8): FNS, readline, rl, protect(), readline, replay(), refute(), size()

### Community 141 - "Public incompleteness reasons"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 142 - "json_equal"
Cohesion: 0.21
Nodes (8): json_equal, compare_check_argument, compare_on, compare_with_scope, core_disagreement, diff_ast, expect_with_scope, print_fn_of

### Community 144 - "singleton_boundary"
Cohesion: 0.12
Nodes (19): check_program_consistency, comma_boundary, consistency_record, diff_render, difference, has_only_nested_level, inconsistency_record, joint (+11 more)

### Community 145 - "OCaml differential handover report"
Cohesion: 0.29
Nodes (5): 604 reference strings and 2,382 checks, OCaml differential handover report, QCheck layer-specific generators, Node engine/shim.js JSON-lines comparison, 884,000-input differential handover

### Community 146 - "sem_relational_prop"
Cohesion: 0.28
Nodes (8): sem_categorical_prop, sem_compound_prop, sem_propterm_prop, sem_relational_prop, sem_signed, diff_eval, diff_vocab, expect_json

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

### Community 153 - "value"
Cohesion: 0.18
Nodes (4): value, Known, Need, descriptor_target_is_open

### Community 154 - "consistency"
Cohesion: 0.12
Nodes (6): evaluate, consistency, local, Cases, Fails, prefer

### Community 155 - "search_closure"
Cohesion: 0.07
Nodes (15): add_count, all_zero, assignment, check_argument, check_closure, find_cancellation, is_atomic_categorical, joint_assignment (+7 more)

### Community 156 - "English reading tests"
Cohesion: 0.31
Nodes (4): check_eq, reads, reads_term, t

### Community 157 - "test_ask.ml"
Cohesion: 0.09
Nodes (7): accepted, ask, compare_models, compile, R, Ref, refused

### Community 159 - "describe_human"
Cohesion: 0.21
Nodes (9): completeness_text, consistency_human, consistency_presentation, consistency_status, describe_human, equivalence_human, equivalence_presentation, equivalence_status (+1 more)

### Community 163 - "Signed"
Cohesion: 0.15
Nodes (13): ask, comparison, consistency, equivalent, is_equivalent, parse_find, question, report (+5 more)

### Community 164 - "Build and installation checks"
Cohesion: 0.13
Nodes (18): runs-on, steps, Logibra continuous integration, jobs, build-and-test, normal-install, Locked runtime dependencies, name (+10 more)

### Community 166 - "test"
Cohesion: 0.50
Nodes (4): test, All, Bit, Not

### Community 167 - "diagnostic_of_safe"
Cohesion: 0.20
Nodes (6): source_column, column_at, diagnostic_of_safe, line_at, line_number, safe_kind

### Community 168 - "with_retries"
Cohesion: 0.22
Nodes (3): ceiling_stop, with_retries, with_timeout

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

### Community 177 - "run_repl"
Cohesion: 0.14
Nodes (14): emit_repl_failure, emit_repl_operation, emit_repl_result, loaded_counts, loaded_fields, loaded_summary, output_human, reload_repl (+6 more)

### Community 178 - "read_all"
Cohesion: 0.18
Nodes (3): contains, read_all, well_formed_utf8

### Community 179 - "Term Logibra checked answers"
Cohesion: 0.25
Nodes (8): Acceptance workload, Cost and limits, Decision table, One vocabulary, Reading the evidence, Replaying an atomic answer, Term Logibra checked answers, Why a branch closes

### Community 180 - "declarations.ml"
Cohesion: 0.22
Nodes (7): check, check_prop, check_term, declaration, entries, extension, t

### Community 181 - "protect"
Cohesion: 0.17
Nodes (11): exit_code, name, protect, t, Conflict, Incomplete_search, Input_failure, Internal_failure (+3 more)

### Community 183 - "ask"
Cohesion: 0.33
Nodes (4): ask, ok, reject, valid

### Community 186 - "score.ml"
Cohesion: 0.17
Nodes (13): bind, empty_env, entails, env, exactly_equal, grade_against, iso_ordered, iso_prop (+5 more)

### Community 187 - "refutation"
Cohesion: 0.10
Nodes (9): Ids, member, check, model, pay, point, refutation, requirement (+1 more)

### Community 188 - "test_program.ml"
Cohesion: 0.09
Nodes (5): Reading a pair, Signed pairs and compound terms, Source map, Two uses of normal form, What can be flattened

### Community 201 - "outcome"
Cohesion: 0.40
Nodes (5): outcome, Absent, Declined, Translated, Unparseable

### Community 203 - "of_kind"
Cohesion: 0.22
Nodes (7): arguments, declines, eval_ids, of_kind, of_split, sentences, split

### Community 205 - "consistency_status"
Cohesion: 0.50
Nodes (4): consistency_status, Consistent, Inconsistent, Undetermined

### Community 207 - "escape_key"
Cohesion: 0.40
Nodes (5): escape_key, Delete, Ignore, Newer, Older

### Community 208 - "delimiter_scan_state"
Cohesion: 0.50
Nodes (4): delimiter_scan_state, Inside_bare_name, Inside_quoted_name, Outside_name

### Community 209 - "names_compatible"
Cohesion: 0.22
Nodes (6): common_prefix, drops_one_character, is_prefix, is_subsequence, names_compatible, normalise

### Community 211 - "Signed"
Cohesion: 0.08
Nodes (31): consume_work, create_work_budget, budget, ceiling, check_program, compare_inputs, guard_input, issue (+23 more)

### Community 214 - "find_equivalence_delimiter"
Cohesion: 0.50
Nodes (3): find_equivalence_delimiter, is_ascii_letter, is_bare_name_continuation

### Community 217 - "test_atomic_reference.ml"
Cohesion: 0.09
Nodes (5): exact, first, models, prop, term

### Community 224 - "escape_invalid_utf8"
Cohesion: 0.11
Nodes (5): add_byte_escape, escape_invalid_utf8, json_with_valid_utf8, to_string, out

### Community 225 - "named_query.mli"
Cohesion: 0.40
Nodes (4): parse, parsed, resolve, t

### Community 226 - "rule"
Cohesion: 0.40
Nodes (5): rule, Add, Identity, IN, Simp

### Community 230 - "failure_kind"
Cohesion: 0.25
Nodes (8): failure_kind, Incomplete_search, Internal, Lexical, Name_resolution, Outside_fragment, Resource_limit, Syntactic

### Community 231 - "singleton_refutation"
Cohesion: 0.67
Nodes (3): singleton_refutation, Closed, Split

### Community 232 - "points"
Cohesion: 0.07
Nodes (8): contradiction, model, points, problem, refutation, Units, verify, answer

### Community 234 - "refusal"
Cohesion: 0.50
Nodes (4): refusal, Cap_exceeded, Overflow, Unmodeled

### Community 235 - "test_signed_runtime.ml"
Cohesion: 0.06
Nodes (6): all_a, joint, q, R, S, source

### Community 236 - "meth"
Cohesion: 0.40
Nodes (5): meth, Derivation, Indirect, Numerical, PZ

### Community 239 - "test_score.ml"
Cohesion: 0.27
Nodes (5): counts_as_correct, grade_name, expect, grade, p

### Community 243 - "kind"
Cohesion: 0.50
Nodes (4): kind, Object, Relation, Term

### Community 250 - "test_named_query.ml"
Cohesion: 0.13
Nodes (5): k, program, range, read, reject

### Community 251 - "sign"
Cohesion: 0.50
Nodes (4): sign, Minus, Plus, Wild

### Community 254 - "failwith"
Cohesion: 0.50
Nodes (3): alter, refused, with_proof

### Community 265 - "rule"
Cohesion: 0.18
Nodes (10): parent, Line, Premise, position, rule, Add, Identity, IN (+2 more)

### Community 268 - "parent"
Cohesion: 0.67
Nodes (3): parent, Line, Premise

### Community 272 - "satisfies"
Cohesion: 0.13
Nodes (3): check, encode, satisfies

### Community 275 - "run"
Cohesion: 0.16
Nodes (4): check, read_lines, run, run_help

### Community 276 - "read"
Cohesion: 0.10
Nodes (10): failure, parse, parsed, resolve, t, range, read, where (+2 more)

### Community 305 - "tfl_command.ml"
Cohesion: 0.12
Nodes (20): diagnostic, diagnostic_json, emit_repl_safe_failure, emit_result, extract_json, input_diagnostic, load_or_fail, main (+12 more)

### Community 421 - "cfr.ml"
Cohesion: 0.14
Nodes (13): contains, ends_protected, entities, has_lower, is_candidate, paragraphs, protected_abbrevs, sections (+5 more)

### Community 428 - "incompleteness"
Cohesion: 0.25
Nodes (8): incompleteness, Bounded_refutation, Bounded_rewrite, Bounded_search, Bounded_term_saturation, Numerical_consistency_unavailable, Numerical_rule_set, Singleton_choices

### Community 435 - "grade"
Cohesion: 0.33
Nodes (6): grade, Equivalent, Exact, Structural, Unparseable, Wrong

### Community 437 - "verdict"
Cohesion: 0.33
Nodes (6): verdict, Contradicted, Error, Invalid, Unknown, Valid

### Community 440 - "complete"
Cohesion: 0.18
Nodes (3): call_once, complete, log_usage

### Community 488 - "request_line"
Cohesion: 0.50
Nodes (4): request_line, End_of_input, Request, Request_too_large

### Community 489 - "delimiter_scan"
Cohesion: 0.50
Nodes (4): delimiter_scan, Many_delimiters, Missing_delimiter, Unique_delimiter

### Community 491 - "evaluate"
Cohesion: 0.14
Nodes (10): ask_presentation, describe_presentation, describe_status, evaluate, file_field, locate_program_failure, present_question, query_presentation (+2 more)

### Community 493 - "query_verdict"
Cohesion: 0.50
Nodes (4): query_verdict, No, Unknown, Yes

### Community 522 - "guard"
Cohesion: 0.11
Nodes (9): compile_inner, failure_for_program_error, merge_failures, declarations, outside_premise, parse_derivation, program_of_entries, validation_failure (+1 more)

### Community 567 - "proof"
Cohesion: 0.67
Nodes (3): proof, Impossible, Join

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
- **410 isolated node(s):** `t`, `parsed`, `where`, `t`, `parsed` (+405 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 2473 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **316 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Missing-premise priority audit` connect `Missing premise literature` to `Preregistered research predictions`, `Public process contracts`, `Regulatory sampling protocols`, `Term logic literature`, `test_program.ml`?**
  _High betweenness centrality (0.099) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `test` (e.g. with `to_string` and `eprintf`) actually correct?**
  _`test` has 47 INFERRED edges - model-reasoned connections that need verification._
- **What connects `t`, `parsed`, `where` to the rest of the system?**
  _410 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `test_semantics.ml` be split into smaller, more focused modules?**
  _Cohesion score 0.09274193548387097 - nodes in this community are weakly interconnected._
- **Why does `finish` connect `test_decide.ml` to `Fidelity dataset checks`, `test_real_text_audit.ml`, `test_answer_policy.ml`, `English proof rendering`, `Prompt example checks`, `English reading tests`, `test_ask.ml`, `test_signed_derivation.ml`, `infer.ml`, `test_conformance.ml`, `Runtime operation tests`, `test_replay.ml`, `test_signed_terms.ml`, `test_joint.ml`, `Relational inference tests`, `test_declarations.ml`, `test_program.ml`, `test_tfl_command.ml`, `test_schema.ml`, `Verification round trips`, `cfr.ml`, `Published argument cases`, `Translation classification tests`, `Signed`, `Translation review tests`, `test_atomic_reference.ml`, `Verification case tests`, `test_numerical.ml`, `test_signed_runtime.ml`, `test_score.ml`, `test_named_query.ml`, `test_source_file.ml`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `Term-query limits table` and `Proof lines, certificates, numerical decisions, rewrite paths and truth tables`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **What is the exact relationship between `Wild quantity of singular terms` and `Definite descriptions as singular terms`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._