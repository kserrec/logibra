# LOG

Decisions and surprises, newest last. One-line rationale for any deviation from PLAN.md.

## 2026-07-29

- **0.1 done** (prior session): engine vendored verbatim from `guides`; 201/201 tests, quick
  oracle (1k/suite) clean.
- **0.2 done — 100k oracle run clean across all six suites, zero failures.**
  `node engine/oracle.js -n 100000`, single core, wall time **9h 46m 47s**
  (09:46:00–19:32:47):
  | suite | result | detail | time |
  |---|---|---|---|
  | categorical exactness | 0 failures | 24,686/100,000 valid | 276.6s |
  | rule-step soundness | 0 failures | 422,714 steps checked | 11,599.7s |
  | relational derivation soundness | 0 failures | 7,260 proofs found in 100,000 tries | 9,796.7s |
  | passive equivalence | 0 failures | 103,568 equivalences; 44,250 guarded off | 2,980.5s |
  | indirect-proof soundness | 0 failures | 17,439 refutations found in 100,000 tries | 10,551.4s |
  | statement-model agreement | 0 failures | 426,866 evals; 100,000 equivalences | 1.7s |

  The three proof-search suites dominate the cost (rule-step, relational derivation,
  indirect proof: ~9 of the 9.8 hours). Combined with the same-day external check against
  Castro-Manzano 2018's validity tables (see the §12 entry below), the reference engine
  enters the port phase verified against both its own finite-model semantics at 100k depth
  and a published external source.
- **0.3 drafted**: read `engine/tfl.js` in full (2,034 lines); wrote `docs/port-spec.md` —
  notation table, AST, parser/printer contracts, validation rules, canonical form, rule
  inventory, proof search, the P/Z closure decision, the TFL⁺ term-matched condition-(iii)
  correction, verdict vocabulary (`unknown` ≠ `invalid`), NL-rendering exact-string
  contract, export inventory with not-ported/deferred lists, and a port-hazards section
  (UTF-16 vs UTF-8 string ordering, insertion-order iteration as semantics, search fuel
  defaults, Unicode tables, deep-recursion behavior). Awaiting Kyle's accuracy
  confirmation per the acceptance check.
- **Port-language decisions (Kyle, 2026-07-29)** — both questions flagged in port-spec §16
  settled. Guiding principle: JS artifacts live in the test harness, never in the engine.
  (a) *Canonical-sort ordering:* the OCaml engine compares strings byte-wise over UTF-8
  (code-point order) — no UTF-16 emulation. Sort order never affects verdicts, only which
  equivalent canonical spelling wins, so nothing unsound hides in the difference. QCheck
  name generators stay inside the BMP so the differential corpus never straddles the
  divergence; the 1.12 report documents the deliberate ordering difference.
  (b) *Bare term names are ASCII-letter only* in the OCaml engine — no `uucp`/`uutf`
  dependency. The notation's fixed non-ASCII symbols (−, ±, sub/superscripts, primes) are
  unaffected, and quoted terms still accept arbitrary text, so no expressive power is
  lost; the translation prompt will teach quoting for non-ASCII names. A non-ASCII letter
  in bare-name position gets a `Lexical`-class error advising quoting (1.14 taxonomy).
  Renderer lowercasing and the statement-variable lowercase-initial check are ASCII-only;
  differential corpora keep names ASCII; the residual divergences from the JS reference
  are documented in the differential report.
- **1.1 done.** Toolchain: no opam/dune existed on the machine; installed the opam 2.5.2
  binary user-level (`~/.local/bin`, no sudo, `--no-setup` so no shell-config edits) and
  created the `default` switch on the **system OCaml 4.14.1** (`ocaml-system`) rather than
  building a compiler — instant, and kept CPU free while the 0.2 oracle run occupies a
  core. Installed dune 3.24.1 and qcheck-core 0.91. Note: the PLAN's approved `qcheck`
  dependency lands as `qcheck-core` (the core library plus its runner; the `qcheck`
  metapackage adds OUnit integration we don't use). Scaffold: `lib/tfl/ast.ml` (variants
  mirroring port-spec §2; typed wrappers over structural equality), `test/gen.ml` (sized
  QCheck generators, parser-producible shapes only, ASCII names per the port-language
  decisions), `test/test_tfl.ml` (deterministic-seed coverage assertion over 1,000
  generated props — every constructor shape present — plus 10k-case reflexivity
  properties), GitHub Actions CI (`dune build` + `dune test` on push, OCaml 4.14 to match
  the dev machine). `dune build` + `dune test` green locally.
- **2.3 done, pulled ahead of Phase 1** — zero-dependency docs work chosen to run alongside
  the 0.2 oracle (1.2's differential gate wants the CPU the oracle is using). Covered
  Logic-LM, LINC, SymbCoT (ACL 2024), FoVer (TACL 2025), plus an NL→FOL translation-quality
  aside (arXiv:2509.22338) in `docs/related-work-notes.md` Part A; Part B (2.4) is the next
  parallel-friendly chunk. Phase 1 resumes at 1.2 once the oracle finishes.
- **2.4 done, same rationale.** Part B covers NatLog (FraCaS 70%/89%), NaturalLI (74.2%
  held-out facts), Sommers & Englebretsen 2000 (book-level; the two validity conditions,
  Englebretsen 1996 p. 167), and Castro-Manzano et al. 2018 (*BRAIN* 9(3)) — read in full
  from the PDF, not just the abstract. Confirmed from the source: their condition (iii) is
  phrased loosely ("≤ the maximum level of the premises"); our engine's term-matched
  strengthening agrees with their Tables 10–13 — the port-spec §12 note now has a primary-
  source anchor. Their named future work (relational module, numerical module, Murphree
  1998) is essentially what our vendored engine implements. All six prior-art items from
  the PLAN preamble are now covered across 2.3 + 2.4.
- **Prior-art sweep extended (Kyle's request)**: added Part C to the notes — syllogistic-
  fragment theory (Pratt-Hartmann & Moss: completeness/complexity per fragment — the
  theoretical grounding for the router claim), MonaLog (monotonicity NLI), NeuBAROCO
  (LLM syllogism benchmark; added as a 6.3 candidate in PLAN — bias annotations enable a
  "does the pipeline neutralize belief bias?" cut), LLM+Prolog pipelines (Reliable
  Reasoning Beyond NL, LoRP — the future escalate.ml hook), and autoformalization
  (Wu et al. 2022).
- **§12 double-check (Kyle's request):** re-verified port-spec §12 line-by-line against
  `engine/tfl.js` (checkArgument decision order, verdict/method vocabulary, the three
  numerical conditions — all accurate as written), then verified the engine mechanically
  against the primary source now in hand: enumerated all 4,000 two-premise syllogistic
  patterns (10 moods × 10 × 10 × 4 figures) through `checkArgument` and compared against
  Castro-Manzano et al. 2018 Table 9 plus the 15 classical no-import moods — **exact
  agreement, zero mismatches**; the paper's four worked examples (Tables 10–13) all
  reproduce; att-1 valid / att-3 invalid confirms the term-matched condition (iii) is
  what makes the engine agree with the paper's own tables where the loose phrasing would
  not. Script: scratchpad `check-cm2018.js` (not committed — the frozen engine is only
  consulted); §12 updated with the worked discriminator and verification note. These
  cases are earmarked for the 1.13 paper-cases suite.
- **Final prior-art pass (agreed cap):** SatLM (completes the pipeline taxonomy —
  declarative constraints + SAT solver), grammar-constrained decoding (design-relevant:
  the paper must answer "why not force parseable output?" — GCD would silently destroy
  the router signal and the fidelity audit; flagged as a possible ablation arm), and the
  abstention/selective-prediction surveys (the vocabulary for positioning
  `Outside_fragment`: a deterministic abstention signal outside the model vs confidence
  estimates inside it). Prior-art collection now closed until the Phase 8 write-up pass.

## 2026-07-30

- **1.2 done — tokenizer, parser, printer** (`lib/tfl/notation.ml`). All 62 parser/printer
  unit tests ported from `tfl.test.js` (HTML-printer tests excluded — courseware-only,
  spec §13; the JS file's seeded random-AST round-trip is subsumed by the QCheck
  property), plus round-trip `parse (print x) = x` at 10k QCheck cases each for
  propositions and terms. All green, and the pre-existing 1.1 suite stays green.
  Port decisions made here, all downstream of the recorded §16 language decisions:
  - **Error positions count Unicode code points** (the tokenizer decodes UTF-8 up front
    and works over a code-point array). Equal to the JS reference's UTF-16 indices on all
    BMP input — which is all the differential corpus generates — so positions compare
    exactly in 1.3.
  - **Whitespace is the JS `\s` set transcribed** (ASCII whitespace + NBSP, U+1680,
    U+2000–200A, U+2028/29, U+202F, U+205F, U+3000, U+FEFF): the reference's own test
    corpus exercises NBSP and thin space, so ASCII-only skipping would fail the ported
    suite. Fixed small set — no Unicode-tables dependency.
  - **Quantity levels saturate at 10⁹** instead of overflowing OCaml's int on absurd
    digit runs (JS accumulates into doubles; huge levels are out-of-contract per
    spec §16.3 and validation caps at 3 anyway).
  - **Unrecognized non-ASCII characters error with a quoting hint** ("quote the term to
    use non-ASCII names") — the §16.4 ASCII narrowing means a non-ASCII letter that the
    JS engine would accept as a bare name is a lexical error here; the message points at
    the supported escape hatch. Full taxonomy lands in 1.14.
  - Test layout: the shared QCheck generators (`test/gen.ml`) moved into a tiny unwrapped
    `test_gen` library so `test_tfl` and `test_notation` can both link them (dune forbids
    one module in two stanzas).
- **1.3 done — differential harness, parser/printer gated clean.** `engine/shim.js` (a new
  harness endpoint per PLAN — `tfl.js` itself untouched) answers JSON-lines `{fn, args}`
  requests with the reference engine's results for the port-spec §17 function set. OCaml
  side: `test/ast_json.ml` (ASTs in the JS engine's exact JSON shape, ASCII signs),
  `test/shim_client.ml` (one long-lived Node process per run, strict request/response
  lines), `test/test_differential.ml`. Three gates, all clean in ~16s wall:
  - **Corpus**: all 604 distinct string literals mechanically extracted from
    `tfl.test.js` (comments/templates skipped, escapes decoded) × 3 parse entry points =
    1,812 checks, 0 disagreements. Non-formula strings count too — both engines must fail
    with the same error position and message. Successful parses additionally push the
    OCaml AST through the JS printer and require byte-equal output.
  - **10k random ASTs**: JS printer reproduces the OCaml printed string; JS parser
    recovers the exact AST.
  - **10k random token strings** (mostly ill-formed): outcomes agree on all three entry
    points.
  Harness details: the §16.4 quoting-hint suffix is stripped in the harness (never the
  engine) before message comparison; a **negative control** runs first — the harness must
  detect the documented `+É+P` divergence (JS parses É as a name, OCaml raises) or the
  run fails, guarding against a vacuously-clean harness. `yojson` installed and added to
  opam depends (`:with-test` for now; becomes a runtime dep at 2.2). Test library
  `test_gen` renamed `test_support` (now: gen, ast_json, shim_client). Differential tests
  run under `dune test` (CI included — GitHub runners ship Node).
- **1.4 done — inference core A** (`lib/tfl/infer.ml`): `validate_prop`/`validate_term`
  (Engine_error with the JS messages verbatim, checks in the JS order — order determines
  which message fires first, and the differential gate compares messages), fixed
  reference (`is_proterm_name`/`is_fixed_ref`), `head_roles`/`make_head_name` (pulled
  ahead of 1.6 because canonTerm strips identity pairing subscripts), canonical form
  (`canon_term`/`canon_prop`), keys, `node_count`/`prop_nodes`, EN/IN/Contrap/It, and
  net-sign `occurrences` + `can_be_plus`. Two findings recorded while porting:
  - **Canonical form is level-less.** The JS engine rebuilds every signed term through
    2-arg `ST(sign, term)`, whose level defaults to 0 — so `canonProp` silently drops
    quantity levels (`propKey('+V²+C')` = `'+V+C'`, confirmed by probe). Levels live only
    on raw propositions and are consumed by the numerical decision (1.8). The port
    reproduces this exactly; port-spec §6 should mention it (pending Kyle's 0.3 pass).
  - `headRoles`' lazy-prefix regex means the base keeps ≥1 character even for an
    all-subscript name; ported as a trailing-run scan clamped at 1.
  Tests: 17 unit tests ported from the D2 canonical/EN-IN-Contrap/guard sections of
  `tfl.test.js` (incl. pairing-subscript canonical noise, pulled ahead with head_roles).
  Differential: shim gained `tautology`/`validateProp`/`occurrences`; the gate now runs
  all 7 core functions (canonProp, contradictory, obverse, contrapositive, tautology,
  occurrences, validateProp incl. exact EngineError messages) over every corpus string
  that parses as a proposition (240 of 604; corpus total 2,052 checks) plus 10k generated
  props — zero disagreements, ~51s wall for the whole differential suite.
- **1.5 done — inference core B**: `lib/tfl/rules.ml` (replace_at with the wild-slot
  fix-sign resolution, DON donor readings, apply_don/apply_simp/apply_add),
  `lib/tfl/derive.ml` (saturate with the JS iteration order reproduced exactly —
  unary IN/Contrap/Simp then binary DON both directions + Add against earlier lines,
  dedup by printed key, fuel semantics incl. the unguarded-overshoot corners; It
  seeding via mentioned_terms; derive; ancestry extract), `lib/tfl/decide.ml` (coreLit
  literals, the P/Z closure — implications, points as insertion-ordered literal sets,
  unit propagation with genuine case splits, fixed-reference forcing + point merging to
  fixpoint — plus find_cancellation with the wild-readings walk and 256-combo cap, and
  check_argument). Two deliberate stubs, each replaced by its own PLAN step: indirect
  proof (1.6) reports not-found — it can only widen `unknown`, never flip a verdict —
  and nonzero levels raise until the numerical decision (1.8); the differential gate
  generates only level-0 atomic-categorical arguments, where neither stub is reachable
  on the JS side either. Tests: 26 unit tests ported (P/Z, REGAL verdicts, statement
  arguments, singulars/identity incl. a traced DON derivation, Simp/Add, trace shape);
  relational-derivation and oracle-spot-check sections deferred to 1.6/1.10 with the
  layers they exercise. Differential: shim gained `derive`; new gates — 10k random
  atomic-categorical arguments through checkArgument (full result records: verdict,
  method, certificate incl. point order, clash, cancellation) and checkInconsistent,
  plus 3k whole-proof `derive` comparisons (line-for-line: n/prop/text/rule/parents)
  at maxLines 60 to keep the searches affordable. Zero disagreements; differential
  suite ~40s wall. All suites green from scratch.
- **0.3 closed — spec accuracy check delegated to Claude (Kyle, 2026-07-30).** Kyle
  reviewed §6 in depth (canonical form; confirmed after discussion of why obversion/
  contraposition stay out of the identity key) and delegated the rest. Verification
  performed: §§1–8, 10–11, 16–17 are pinned by the 1.2–1.5 differential gates (the port
  was written from the spec and agrees with the code on ~2M comparisons); §12's numerical
  tables were machine-verified against Castro-Manzano 2018 on 2026-07-29; the remaining
  sections (§9 relational, §12 checkArgument order, §13 programs/queries/equivalence,
  §14 NL rendering, §15 inventory) were re-read line-against-code today. Two corrections
  applied, per the doc's own "code wins — fix the document" rule:
  - §6: canonical form drops quantity levels (the 1.4 finding, now in the spec).
  - §14: the "few" gloss quoted "few S are not P" in a section promising byte-exact
    strings; the engine emits "is" and lowercases — corrected to the literal outputs
    (`few s is not p` / `few s is p`, probe-verified).
  No other discrepancies found.
- **1.6 done — relational layer** (`lib/tfl/relational.ml`): orientations, the passive
  transformation with the symmetry guard (dedup by prop key across orientations, raw
  props stored as in JS), pronominalization (witness marking in JS order — subject
  before predicate, objects left-to-right, depth-first; fresh-prime allocation against
  the used-set; most-witnesses-wins with first-orientation ties) and collect_names.
  `derive.ml` gained the Pass rule (guarded passives, canonicalized at push) and
  refute_set/indirect_proof (Pron/Anchor seeding parented on entries, contradictory-hit
  detection via the seen table, synthetic ⊥ closing line); `decide.ml`'s checkArgument
  lost its 1.6 stub — the full JS decision order now runs. Tests: 26 unit tests ported
  (the 1.5-deferred relational-derivation section plus D3: passive mechanics, scope
  traps, n-ary guard, the ∃∀→∀∃ one-way entailment at maxLines 1600, the verbatim
  course pronominalization, indirect proofs incl. the whole-D3-stack case, and
  no-overclaim checks). Differential: shim gained passives/indirectProof; new gates —
  10k relational props through `passives` (prop, guard verdict, swap index) and 600
  mixed relational arguments through `checkArgument` at maxLines 60 comparing **full
  records including whole proofs** (Pron/Anchor fresh-name sequences included) — zero
  disagreements. PLAN 1.6 allowed verdict-level agreement with LOG-documented proof-path
  variance; none was needed — proofs match line-for-line. Two harness lessons logged:
  the relational-argument generator must emit only fragment-valid props (a ±-signed
  predicate raises on the OCaml side instead of comparing; invalid-input agreement is
  the 1.4 gate's job), and full-fuel (maxLines 150) relational checkArgument at 1,500
  cases blew a 10-minute budget — an `unknown` costs four bounded searches on both
  engines; maxLines 60 × 600 keeps the whole differential suite at ~75s.
- **1.7 done — programs, queries, equivalence** (`lib/tfl/program.ml`): parse_program
  (code-point comment stripping — `--` in any ASCII/typographic mix — and the JS trim
  whitespace set; per-line ParseErrors collected, never thrown; no validation, per
  spec), query_term (restricted-rule saturation {IN,Contrap,Simp,DON} at 300 lines,
  orientation-based collection, tautology/obverse-tautology dropping, strongest-only
  retention via the 60-line `implies` mini-saturation, propNodes-desc sort), query_prop
  (three-way verdict with the PZ-invalid contradictory retry), check_program_consistency
  (numerical early-return, complete/incomplete split, refuteSet proofs), equivalents
  (BFS closure under obverse/contrapositive, 64-node cap, exact reading strings),
  statement_model (one-world semantics; ASCII lowercase-initial per §16.4) and
  decide_equivalence (sorted-atom truth-table DNF path with typographic-minus rows, else
  the rewrite closure). Tests: 18 unit tests ported from the D4 section (Fido/Socrates
  program included; checkExpression tests are courseware-only, not ported). Differential:
  shim's queryProp switched to AST arguments (it took program source before) and gained
  parseProgram/queryTerm/checkProgramConsistency/equivalents; five new gates — 2k random
  program sources through parseProgram (garbage lines and comments included), 1k
  queryTerm (answer content AND order), 2k queryProp (support records included), 1.2k
  checkProgramConsistency on mixed programs at maxLines 60, 3k equivalents +
  decideEquivalence pairs (half derived by obversion/contraposition so genuine
  equivalences appear) — zero disagreements. Differential suite now 12 tests, ~85s wall.
- **1.8 done — numerical quantifiers (TFL⁺)** (`lib/tfl/decide.ml`): side_coeff and
  numerical_decision with the three conditions — algebraic sum, particular counts, and
  the **term-matched** condition (iii) exactly as the JS engine implements it
  (carriedLevel = max level over +-subject premises whose subject IS the conclusion's
  subject term). check_argument's last stub is gone: any nonzero level now routes to the
  decision method with the full decision record attached (result type gained a
  `decision` field — the compiler's record exhaustiveness flushed out every
  construction site). Tests: 12 unit tests ported from the D9 section — the paper's
  Tables 10–13 (kaa-1, akt-4, bao-3, ekg-2), the att-1/att-3 term-matched
  discriminator, routing (level 0 stays P/Z), level validation placement, and the level
  guards on the 1.7 queries. The readProp many/most/few glosses move to 1.9 with the
  renderer. Differential: 10k leveled atomic-categorical arguments through
  checkArgument comparing the full decision record (valid, three conditions,
  carriedLevel, conclusionLevel, particular counts) — zero disagreements; level-0 draws
  re-cover the P/Z route in passing. Differential suite now 13 tests, ~2m36s wall.
  With 1.8 the whole inference surface is ported; 1.9 (NL rendering) is the last
  functional layer before the oracle port.
- **1.9 done — NL rendering** (`lib/tfl/render.ml`): read_term/read_prop (fixed-ref
  re-orientation, article selection by leading vowel of the rendered predicate,
  many/most/few with the "few" polarity inversion, typographic quotes around
  propositional-term readings; ASCII-only lowercasing per §16.4) and explain_proof
  (given-line narration, the ⊥ impossibility clause with the clashing pair). Byte-exact
  contract: 10 unit tests — the D5 readProp sections and D9 glosses ported, plus
  probe-verified reference strings for readTerm shapes and explainProof (the JS
  explainProof tests run through the deferred answer() layer, so its expected strings
  were captured from the reference directly). Differential: shim gained
  readTerm/explainProof; corpus gate now compares readProp/readTerm on every parseable
  corpus string (2,382 checks total); 10k random props through readProp+readTerm and
  1,500 arguments' direct + indirect proofs through explainProof — the OCaml proof
  record crosses the pipe in the JS proof shape, so both explainers narrate the same
  proof. Zero disagreements; 15 differential tests, ~1m35s wall. **The functional port
  is complete** — every exported surface in port-spec §15's "ported" table now has an
  OCaml implementation gated against the reference. Next: the oracle port (1.10).
- **Security audit of the session's work (findings, decisions).** One real ship-time
  finding, demonstrated on the reference engine: `findCancellation`'s universal-re-use
  DFS is uncapped (4^u nodes; only the wild-readings walk has the 256 cap). Probe: an
  inconsistent set whose clash can never cancel (`+A+B`, `−B−B`) plus u disjoint junk
  universals — 26ms/105ms/1.9s/6.5s at 7/9/11/12 universals, exact ×4 growth; ~7min at
  15, ~days at 20. Verdicts are decided before the search runs, so capping it is
  verdict-safe display-only work. Deferred to **1.14(d)** (PLAN updated) as a documented
  deviation from the frozen JS reference; the JS engine keeps the behavior (dev-only,
  never exposed). Accepted/no-action items so future audits don't re-litigate: the
  `sat` 2-SAT split search has an exponential worst case on paper but no slow instance
  could be constructed (unproven, left as-is); opam deps stay unpinned until 8.5
  (planned); actions stay tag-pinned until release hygiene at 8.5. Fixed now:
  `permissions: contents: read` added to ci.yml (the workflow only builds and tests;
  the default token never needed more). Hygiene sweep was clean: no secrets in tree or
  history, `.env` gitignored ahead of existence, shim dispatch prototype-safe, no
  injection paths, zero npm deps. Also from the same-day bughunt: zero confirmed bugs;
  deep-nesting Stack_overflow vs RangeError divergence is §16.5/1.14 (planned); the
  `side_coeff` non-atomic edge is unreachable from parsed input (OCaml raises a clean
  EngineError where JS TypeErrors — the saner behavior, kept).
- **1.10 done — oracle port A, the finite-model semantics** (`test/semantics.ml`). It
  lives with the tests, not in `lib/tfl`: the shipped engine certifies validity
  symbolically, and this module exists only to catch it being wrong. Ported from
  `engine/oracle.js` faithfully — bitmask denotations, complement/intersection,
  relational complexes with pairing-subscript roles and left-to-right scope, the
  propositional-term domain pun, no existential import anywhere (the empty domain is a
  model unless a singular or proterm needs a world), quantity levels ignored exactly as
  the JS oracle ignores them. Two shapes raise `Unmodeled` rather than guess, both
  places the JS oracle throws or records `undefined`: a non-atomic relation head, and a
  bare propositional term over anything but a plain unary atom.
  **Deliberate deviation:** past the model cap the JS oracle samples from an LCG whose
  state is shared with its own formula generation, so its stream is not reproducible
  from OCaml. Our sampling is our own; the differential gate therefore compares only
  vocabularies both engines enumerate exhaustively (`exhaustive_upto`), and reports how
  many instances it skipped — in practice zero, because the gate generators reuse the
  oracle's own small vocabulary (A/B/C + one singular + one proterm, relational at
  n ≤ 2 where a binary relation still contributes only 2⁴ extensions).
  Gates (`test/test_semantics.ml`, ~4s wall): 9 anchors stated as semantic facts
  (Barbara valid, Darapti invalid without import, I/E conversion, A-conversion invalid,
  the n = 0 model, fixed reference through a universal, the [A] pun, both Course 2 L3
  scope traps non-equivalent, the ∀∀ passive equivalent) + a negative control (a
  deliberately wrong entailment claim must be reported) + differential vs the shim:
  5,000 vocabularies, 10,000 per-model `evalProp` evaluations (an aggregate entailment
  check can cancel a term-level bug; this one cannot), and 5,000 entailment instances
  (3,000 categorical at n ≤ 3, 2,000 relational at n ≤ 2) — zero disagreements, with
  ~25%/~15% of instances entailed, so the gate is not degenerate. `engine/shim.js`
  gained `oracleEntails`/`oracleEvalProp`/`oracleVocab` (harness code; `oracle.js`
  itself untouched and now a dep of both shim-backed suites). `Harness.gate` extracted
  on its second use. Next: 1.11, the six fuzz suites in QCheck.
- **1.11 done — oracle port B, the six fuzz suites** (`test/test_oracle.ml`), clean at 20k
  iterations, all six, zero failures. CLI mirrors the reference's:
  `dune exec test/test_oracle.exe -- -n N` ↔ `node engine/oracle.js -n N`; the default is
  1,000 so `dune test` stays quick.

  | suite | result | detail | OCaml 20k | JS 20k (0.2 table ÷5) | ratio |
  |---|---|---|---|---|---|
  | categorical exactness | 0 failures | 5,111/20,000 valid | 15.7s | 55.3s | 3.5× |
  | rule-step soundness | 0 failures | 85,731 steps checked | 634.5s | 2,319.9s | 3.7× |
  | relational derivation soundness | 0 failures | 1,805 proofs in 20,000 tries | 536.3s | 1,959.3s | 3.7× |
  | passive equivalence | 0 failures | 21,127 equivalences, 8,832 guarded off | 124.4s | 596.1s | 4.8× |
  | indirect-proof soundness | 0 failures | 3,912 refutations in 20,000 tries | 396.1s | 2,110.3s | 5.3× |
  | statement-model agreement | 0 failures | 82,362 evals, 20,000 equivalences | 0.5s | 0.3s | 0.7× |
  | **total** | | | **1,707.4s** | **7,041.3s** | **4.1×** |

  Native OCaml is ~4× the reference's speed on identical work; the one suite the JS wins is
  the trivial one (0.5s vs 0.3s — statement models never touch the model enumerator). The
  JS column is the 0.2 100k run scaled linearly, same machine, single core. Direct
  head-to-head spot check at n = 1,000 on an otherwise idle machine, same day: JS 262.3s
  vs OCaml 69.4s — **3.8×**, confirming the scaled figure.
  **Independent-confirmation note:** the per-suite *counts* land on the reference's rates
  despite completely different generators (QCheck vs the oracle's LCG) — 25.6% valid vs
  24.7%, 4.29 rule-steps per iteration vs 4.23, 21,127 passive equivalences vs 20,714
  scaled, 8,832 guarded off vs 8,850. The proof-search suites run a little hotter (1,805
  proofs vs 1,452 scaled; 3,912 refutations vs 3,488), i.e. our generators feed the search
  slightly richer relationals — more coverage, not less.
  Where a suite's model search is incomplete the failure is one-sided by construction: past
  the cap the semantics samples, which can only miss a counter-model, never invent one.
  Suite 1 is the exception (it compares verdicts for *equality*) and its vocabulary stays
  under the cap at n = 4, so it always enumerates exhaustively.
- **1.13 done, pulled ahead of 1.12** (`test/paper_cases.ml`, 62 cases, all green, no
  engine-vs-book disagreements). Rationale for the reordering: the step is independent of
  the port by its own terms, and it was the one piece of real work available while the 20k
  oracle gate held the dune build lock for 28 minutes. Contents: the 15 syllogistic moods
  valid without existential import; the 9 subalternate moods that need import, each of
  which must therefore come back *invalid*; 4 standard fallacies; 13 immediate inferences
  (conversion valid for I and E only, obversion on all four forms, contraposition on A and
  O only); 10 relational cases including De Morgan's head-of-a-horse and the ∀∃/∃∀ scope
  trap; 4 indirect proofs (the Course 2/3 worked proofs, method asserted, plus the
  does-not-overclaim negative); and 7 numerical cases from Castro-Manzano et al. 2018's
  Tables 10–13 with the att-1/att-3 discriminator. Every expectation was written from the
  literature and hand-checked against the 1.10 semantics before running anything.
  Two verdict conventions, both from port-spec §12: inside the atomic-categorical fragment
  an invalid argument must come back exactly `invalid` (P/Z is complete there); outside it
  the search is incomplete, so those cases assert only that the engine never returns
  `valid` (unknown ≠ invalid). One correction during the pass, on test *selection* not on
  an expectation: three arguments filed as indirect proofs turned out to be found by direct
  derivation, so they moved to the relational section and the courseware's own worked
  proofs (boys/girls/cowards; some boy loves every girl) took their place with the method
  asserted.

## 2026-08-01

- **1.12 done — the mass differential gate, and the handover.** `dune exec
  test/test_differential.exe -- -mass`: 18 gates, **884,000 generated inputs** plus the
  reference's own corpus (604 distinct strings, 2,382 checks), **zero disagreements**,
  12m14s. Per-family volumes: parse/print 200k, inference core 100k, argument decision
  249k, relational 105k, programs/queries/equivalence 105k, rendering 130k. Full table and
  method in `docs/differential-report.md`. **From this commit the OCaml engine is
  authoritative**; `engine/` is frozen reference material and the harness stays in
  `dune test` at its standing counts (~100s) as a regression gate.
  Mass mode is a `-mass` flag rather than a separate executable: every gate's standing and
  handover counts sit side by side at its call site (`~count:(count 10_000 100_000)`), so
  the ratio a gate runs at is visible where it is defined. Counts differ per gate by two
  orders of magnitude because the costs do — 100k parse round-trips cost less than 5k
  relational checkArguments, each of which runs four bounded searches on each side.
  The three new gates close the two bughunt-probed coverage gaps: arbitrary-shape
  checkArgument comparing *outcomes* (19,909/20,000 refused identically, 91 decided
  identically), the same shapes sanitized to fragment-valid so the decision path is
  exercised too (2,744 decided, 1,256 refused), and consistency-proof narrations (4,269
  `refute_set` proofs, all carrying the `fact` lines no derive/indirect proof produces).
  **Surprise worth recording:** the valid-arbitrary gate errored on its first run with
  `EngineError("quantity levels are supported only in categorical (atomic) syllogisms")` on
  `+a+a; +a+a; +a¹+(+a+a) ⊢ +a+a`. Not a port bug — a *second* class of refusal that
  fragment-shaped generators can never reach: `checkArgument` guards its numerical route
  on legal propositions, after `validateProp` has already passed them. Both engines raise
  it identically; the gate now compares outcomes on both sides, and the distinction
  (fragment validation vs procedure guards) is recorded in the 1.14 taxonomy.
- **1.14 done — robustness: the total surface, the depth cap, the work cap. Phase 1 is
  complete.** `lib/tfl/safe.ml` is now the only entry point anything downstream may use.
  (a) **Taxonomy.** `Lexical | Syntactic | Outside_fragment`, classified by *where* the
  refusal was raised, never by its message text: `Safe.parse` runs the tokenizer alone
  first, so a failure there is lexical by construction and one from the parser proper is
  syntactic. Costs one extra linear pass; buys immunity from a message edit silently
  reclassifying anything. The full inventory — 22 distinct refusals — is in
  `docs/engine-surface.md`, which also records the sub-split the 1.12 gate surfaced:
  `Outside_fragment` covers both the standing fragment rules (`validate_prop`) and the
  *procedure guards* that fire on propositions the parser and validator both accepted.
  **Deviation from the PLAN's three-class list:** a fourth kind, `Internal`, for exceptions
  that should be unreachable. It classifies the engine, not the input — a bug to fix, not
  an escalation to make — and folding a crash into `Outside_fragment` would let a defect
  hide inside an expected outcome. The fuzz run is the evidence it never fires.
  (b) **Total API.** `parse`, `parse_all`, `check`; every exception mapped to a structured
  failure. `check` validates each proposition under its own label before deciding, because
  `check_argument` validates its whole input at the head and a refusal would otherwise be
  reported against the argument when one premise is at fault. Every failure names its
  input (`premise 2`, `conclusion`, or `argument`).
  (c) **Depth cap.** Nesting in this notation is exactly bracket nesting, so depth is
  measured from the token stream *before* any recursion: past 64 levels the input is a
  structured `Syntactic` refusal rather than a `Stack_overflow` (port-spec §16.5 closed
  **for the `Safe` entry points**; `Program.parse_program` is still exposed — see the
  2026-08-01 bughunt entry and PLAN 3.1).
  64 is ~20× any real formula and far below what the engine's tree walks can take.
  **Fuzz: 102,000 adversarial inputs** — 30k random byte strings (invalid UTF-8 included),
  20k token strings, 30k truncations of printed formulas cut on byte indices (so UTF-8
  sequences are sliced mid-sequence), 10k inputs nested 1–3,000 deep in both bracket
  flavours balanced and unbalanced, 2k pathological lengths to 20,000 characters, 10k
  `check` calls over garbage. No escaping exception, no `Internal`, **no case over 0.036s**
  against the 1s bound.
  (d) **`find_cancellation` work cap** — the one deliberate behavioural deviation of the
  OCaml engine from the frozen reference. 500,000-node budget shared across the call;
  exhaustion reports no cancellation. Verdict-safe by construction (the closure decides
  before the search runs; the cancellation only decorates the certificate), complete
  through 9 re-usable universals. The audit's 20-universal probe — uncapped, ~days — is
  pinned as a test and returns in under a second.
  Two findings during the pass, both caught by the new tests and diagnosed before any edit:
  `check` was losing input attribution on validation refusals (fixed as above), and the
  cancellation positive control initially reused the audit's own probe, which is *by
  construction* a set whose clash can never cancel — replaced with Barbara's counterclaim,
  which does cancel. Engine change gate (post-1.12 rule), all green: unit suites, 62 paper cases,
  the 18-gate differential at standing counts, and **the 20k oracle — all six
  suites, zero failures, 1,485.2s**. Every count is *identical* to the 1.11
  baseline: 5,111/20,000 valid, 85,731 rule steps, 1,805 proofs, 21,127 passive
  equivalences with 8,832 guarded off, 3,912 refutations, 82,362 statement
  evals. The cancellation cap changed nothing the oracle can see, which is what
  verdict-safe-by-construction should look like from the outside. (The commit
  landed a few minutes ahead of the run finishing, during a power-loss warning;
  the run completed clean and this line records it.)
- **Bughunt (whole project) — 3 confirmed, 2 fixed, 1 roadmapped; plus a verification
  gap closed.** The previous hunt (2026-07-30) predates 1.10–1.14, so `Safe`, the
  semantics module and the cancellation cap had never been examined. The 884k-input
  differential means OCaml-vs-JS port bugs are effectively excluded *on covered paths*,
  so the hunt targeted code with no JS counterpart and input shapes no generator builds.
  1. **A quoted term containing `--` broke a program line — fixed.** `strip_comment`
     scanned for two adjacent minuses anywhere, quoted spans included, so
     `+"well--known"+P` — which parses perfectly on its own — came back from
     `parse_program` as `Unclosed quote (at position 1)`: an error that blames the quote
     for a comment marker nobody wrote. The frozen reference does the same (verified by
     running it), so this was inherited, not a port defect. The stripper is now
     quote-aware: it walks name and quoted tokens whole instead of testing every
     position. **Deliberate deviation from the reference**, normalized in the harness the
     way §16.4 is — `diff_parse_program` runs the reference's naive rule beside the
     engine's and skips only sources where they legitimately differ, reporting the count.
     At standing counts 4 of 2,000 sources hit it, so without the skip the gate would
     have gone red — the random token generator does produce quoted `--`.
  2. **`explain_proof` raised on a found-but-empty proof — fixed.**
     `explain_proof {found = true; lines = []}` raised `Invalid_argument("List.nth")`
     (the reference TypeErrors on the same input). Unreachable from engine-produced
     proofs, which always have at least one line — but reachable the moment 3.1
     deserializes a proof record from JSON, which is 3.1's job. Now returns None, matching
     the documented "None for missing/failed proofs" contract and the accepted
     side_coeff precedent: unreachable input gets the saner answer, not a crash.
  3. **`Program.parse_program` still stack-overflows on deep input — roadmapped to 3.1.**
     1.14's depth cap lives in `Tfl.Safe`, so the program-loading path is unguarded:
     measured a hard `Stack_overflow` at 200,000 levels where `Safe.parse` returns a
     clean syntactic refusal. No contract is violated (1.14's contract names `Tfl.Safe`),
     but the LOG line claiming "§16.5 closed" was overstated and is now corrected.
  **Verification gap closed (not a bug):** the semantics differential generated only
  atoms and relational complexes, so `Semantics.eval_term`'s Compound and PropTerm
  branches — which the oracle's rule-step suite leans on heavily — were never compared
  against `oracle.js`. Checked by hand first (8 propositions × every A/B/C assignment at
  n = 1 and 2 = 576 evaluations, identical), then closed permanently: `sem_compound_prop`
  and a new `sem_propterm_prop` now feed both `diff_vocab` and `diff_eval`.
  Cleared without action, so they are not re-litigated: `too_deep`'s running bracket
  counter can go negative on excess closers, but the parser always errors on an unmatched
  closer before recursing; `Safe.parse` tokenizing twice cannot reclassify a failure;
  the cancellation budget abandons only call-local state; `head_roles` on an
  all-subscript quoted name falls back to identity roles; level saturation on a huge `^`
  run is the documented §16.3 out-of-contract case.
- **Security audit (second full pass; first was 2026-07-30).** New ground since the last
  one: `Safe`, the semantics module, the oracle suites and the cancellation cap. Two real
  findings, both proven by measurement, both **inherited from the frozen reference** and
  both unreachable through `Tfl.Safe` today — deferred to **8.4**, where the CLI and
  Python client first expose the library to callers who are not our own pipeline:
  (a) `decide_equivalence` enumerates every assignment of the *union* of two propositions'
  atoms, while the 16-atom cap is per proposition — so two 16-atom statements give 2³²
  rows. Measured ×4 per two atoms: 0.80s at 2²¹, 3.59s at 2²³, 15.68s at 2²⁵, so ~33
  minutes at the maximum, from roughly 160 bytes of input. That asymmetry is what makes it
  a denial of service rather than mere slowness.
  (b) the parser allocates ~120× the input size — `Notation.decode` builds a cons list of
  every code point before converting to an array, and `Safe.parse` decodes twice. 20 MB in
  → 2.4 GB allocated, 1.38 GB peak heap; time stays linear at ~0.35 s/MB, so this is
  memory, not an algorithmic blowup. It also scopes the 1.14 "no case over one second"
  claim: that held for the ≤20 KB fuzz corpus; 5 MB takes 1.5s.
  **Fixed now:** `data/raw/`, `data/results/` and `data/eval/` are gitignored — CLAUDE.md
  asserted that protection in the present tense and it did not exist, while `git add -A`
  is this repo's habitual commit pattern and Phase 6 downloads licensed corpora into
  exactly those paths. A licensing accident, not an attacker, but history is the part you
  cannot take back. CI now fails if an ignore rule is dropped or a corpus file becomes
  tracked. Created **SECURITY.md** with the known-trust-decisions the repo had nowhere to
  record.
  **Re-verified, unchanged:** no secrets in tree or history (sampled every commit), CI is
  `on: push` with no `pull_request_target` and a `contents: read` token, four well-known
  opam dependencies with no install scripts, zero npm dependencies, shim subprocess
  quoted and dev-only. The `sat` search accepted as exponential-on-paper in the last audit
  now has data: flat ~0.15s to 30 disjoint universals and a 25-long chain, and that 0.15s
  is the cancellation budget, not the search.
- **Open question for Kyle (raised 2026-08-01, unanswered — carried forward).** PLAN
  1.14(a) names three failure classes; the implementation has a fourth, `Internal`, for
  exceptions that should be unreachable. The argument for it: it classifies the engine
  rather than the input, so folding a crash into `Outside_fragment` would let a defect
  hide inside an expected outcome, and the router would escalate where it should page
  someone. The argument against: it is a deviation from the plan's vocabulary, and the
  fuzz shows it never fires. It is implemented, documented in `docs/engine-surface.md`,
  and reversible in about ten lines if Kyle prefers three classes.
- **2.1 done — pipeline scaffold.** Four dune libraries: `translate/` (carrying the
  `.env` loader the 2.2 client will read keys from), `router/`, `bench/`, `analysis/`
  (empty stanzas their phases will fill — no placeholder code). `data/` tree created with
  a committed README naming which subdirectories are gitignored and why; a root `dune`
  marks `data/` as `data_only_dirs` so dune never interprets what Phase 6 downloads
  there. README rewritten per the step: the two claims, quickstart, layout. New
  `test/test_env.ml` (11 checks) guards the quiet key-handling failures: stray
  whitespace/quotes on a key breaking auth without a useful error, a missing `.env`
  reading as no bindings rather than an exception, the process environment beating a
  stale file. Full `dune test` green.
  `ocamlformat` 0.29.0 was installed into the switch to pin `.ocamlformat` to a real
  version — a dev-only tool, not a library dependency; CLAUDE.md already names
  ocamlformat defaults as the project style.
- **Style commit alongside 2.1: repo-wide `dune fmt`.** The pre-config tree was
  hand-approximated ocamlformat style; the real formatter reflows 27 existing files,
  nine of them engine modules. The diff is whitespace/reflow only (ocamlformat refuses
  to emit output whose parse tree differs from its input), so this is not an
  engine-logic change — but because engine files are touched at all, it lands only
  after the full post-1.12 gate: unit suite + paper-cases + 20k oracle + mass
  differential, all green on the reformatted tree.
  Result: quick suite green; mass differential `success (ran 18 tests)`, zero
  disagreements; oracle clean at 20k across all six suites, 1,486s. Committed.
- **2.2 done — OpenRouter client.** `translate/llm_client.ml`: one `complete ~model
  ~system ~user ~max_tokens` surface over cohttp-lwt-unix; three attempts with
  exponential backoff and a per-attempt wall-clock timeout, retrying only what is
  transient (429, 5xx, timeout, network) — auth and malformed-request errors fail fast;
  every call appends tokens/cost/request-id to `data/usage.jsonl` (gitignored: a growing
  local ledger, never credentials). Model slugs looked up live and **tier-matched** so no
  vendor is represented by a flagship while another sends its budget model:
  `anthropic/claude-sonnet-5` ($2/$10 per Mtok), `openai/gpt-5.6-terra` ($1/$6 — there is
  no plain "gpt-5.6"; Terra is the middle tier between the Sol flagship and the Luna
  budget model), `moonshotai/kimi-k3` ($3/$15). Live smoke: all three answered "OK";
  total spend $0.0028, ledger verified key-free. `smoke.exe` is hand-run only — it
  spends money and needs the key, so it is never wired into `dune test`.
  Dependencies added per the approved set (CLAUDE.md): `yojson` moves to runtime,
  plus `lwt`, `cohttp-lwt-unix`, `tls-lwt` (never hand-roll TLS). One system
  prerequisite surfaced: `zarith` needs `pkg-config`, installed by Kyle via apt
  (GitHub's ubuntu runners ship it, so CI is unaffected).
- **3.1 done — the verification API.** New library `lib/verify/` (`Tfl_verify`, public
  name `tfl-verify.verify`): `check ~premises ~conclusion` on plain strings returns
  `{verdict; meth; trace; explanation}` with verdict
  `Valid | Invalid | Contradicted | Unknown | Error of error_info` (the 1.14 taxonomy),
  and the Unknown ≠ Invalid contract documented at the head of the module. JSON goes both
  ways: `to_json`/`of_json` are exact inverses (round-trip-tested on every method the
  engine can produce plus synthetic corners it can't yet, e.g. `Internal`), and `of_json`
  is total — malformed payloads return `Error msg`, never an exception.
  **Trace policy (a design point the PLAN left open):** proof-carrying verdicts
  (derivation/indirect) render the proof's own lines — step text, rule, parents, and a
  deterministic English gloss per line via 1.9, the synthetic ⊥ line glossed "which is
  impossible"; certificate and search-less verdicts (P/Z, numerical, failed searches)
  render the argument itself as numbered premise/conclusion lines, so **no verdict is
  ever traceless** — the auditable-trace claim shouldn't have a silent hole for the very
  method that decides most of the fragment.
  One live bug caught by probing before pinning tests: the framing trace numbered the
  conclusion 1 — OCaml evaluates `@`'s arguments right to left, so the conclusion's
  counter increment ran first. Sequenced explicitly; pinned in the suite.
  `Safe.parse_program` lands with it (the roadmapped §16.5 gap): per-line, pre-parse
  bracket-depth check on the same comment-stripped text the program parser reads, naming
  the offending line; 300k-level nesting — past the measured 200k crash — now a
  structured `Syntactic` refusal, pinned. `docs/engine-surface.md` updated; while there,
  removed a `val describe` the table listed but the code never implemented.
  Gate for the safe.ml change: unit suites + paper-cases green; 20k oracle and mass
  differential recorded below.
  Gate results for the 3.1 safe.ml change: mass differential `success (ran 18 tests)`,
  zero disagreements; oracle clean at 20k across all six suites, 2,236s.
- **3.2 done — the verification suite.** `test/test_verify_cases.ml`: 35 arguments
  through `Tfl_verify.check` end to end — 8 valid moods, the import traps and standard
  fallacies, immediate inferences, 7 relational cases (De Morgan's head-of-a-horse, the
  ∀∃/∃∀ scope trap under paper_cases' not-certified contract, the worked indirect proof),
  3 numerical, and the API's own ground: empty conclusion, empty and whitespace-only
  premises, invalid bytes (lexical), the wild-sign fragment refusal, the depth cap, and
  an empty premise list (legal input — the conclusion alone decides, invalid). Verdict
  expectations are shared with paper_cases so the engine surface and the public API can
  never quietly disagree. Green.
- **3.3 drafted — trace samples for the legibility review.** `docs/trace-samples.md`:
  three verbatim `Tfl_verify.check` traces (P/Z categorical, direct relational
  derivation, indirect proof), generated by a throwaway executable and pasted unedited,
  plus the three known legibility caveats named for the review — canonical
  re-orientation of premises in proof lines, bare relation-name glosses ("lov"), and
  DON parent order. Awaiting Kyle's format approval per the acceptance check; the PLAN
  box stays open until then.
- **Refactor of the Phase 3 work — zero functional change.** One real duplication: 3.1's
  depth check re-implemented, inside `safe.ml`, the exact `decode → strip_comment →
  trim_cps → cps_to_string` pipeline `Program.parse_program` uses — two copies of a
  pipeline that *must* agree, since drift would leave the depth check inspecting
  different text than the parser. Extracted as `Program.line_code`, called from both, so
  the invariant is structural rather than a comment promising it. (The one deliberate
  addition to the engine's exported surface; nothing existing changed signature.)
  Also in `safe.ml`: the `code = ""` guard was provably redundant — empty input either
  tokenizes to no tokens (`too_deep` returns None) or raises into the existing catch-all,
  None either way — and the hand-rolled `scan` recursion became `List.find_map`, still
  short-circuiting. Both new test suites hand-rolled their own pass/fail counters instead
  of the shared `Harness`; both now use it, which revealed the case suite's hardcoded
  "35 cases passed" was off by one (36 test blocks).
  One test added, pinning behavior measured rather than assumed: the depth pass decodes
  and tokenizes each line itself, ahead of the parser, so it is a second place hostile
  bytes reach — invalid UTF-8, lone surrogates, NUL bytes, control characters and a deep
  line ending in an invalid byte all stay per-line recorded errors, no raise. (The
  suspected escape — an exception slipping past the `guard` and breaking Safe's
  never-raises contract — was checked empirically first and does not happen:
  `Notation.decode` uses `String.get_utf_8_uchar`, which substitutes rather than raises.)
  Full engine gate on the refactored tree: quick suite green (12 files), mass
  differential `success (ran 18 tests)` with zero disagreements, oracle clean at 20k
  across all six suites (2,490s).
  Considered and deliberately skipped, with Kyle's agreement: hoisting the two suites'
  six-line `v_name` into `test_support` (would link `tfl_verify` into every engine test
  executable, coupling engine testing to a downstream layer), and the double parse in
  `Tfl_verify.check` for proofless verdicts (removing it needs `Safe.check` to return its
  parsed propositions — an interface change).
- **3.4 done — readable gloss orientation (from Kyle's 3.3 review).** Kyle's one complaint
  about the trace samples: `+(Lov+Girl)+Boy` glosses as "some lov some girl is boy", which
  he found harder to read than the TFL it explains — and the E-form sibling
  "no lov some coward is boy" the same way. Cause: canonical form puts the relational
  complex in subject position, and the renderer concatenates word-for-word, having no
  relative-clause machinery. Same proposition, readable the other way round.
  Fix, entirely in our trace layer: gloss the converse orientation when one exists —
  "some boy lov some girl", "no boy lov some coward". **The formal step is never
  rewritten**; only its English gloss moves, so the proof record stays byte-faithful to
  what the engine derived. No change to `Render`, so no deviation from the frozen 1.9
  contract and no impact on the rendering differential gate — the trace record has no
  counterpart in the JS engine at all.
  The correctness guard matters more than the readability: converting a form conversion
  is invalid on would make the gloss assert something the step does not — a lying audit
  trail, worse than an awkward one. `Relational.orientations` supplies a converse only
  for I- and E-forms (A and O return unchanged), and we add a level check of our own
  because that converse is built with `Infer.st`, which sets level 0 — glossing a "most"
  step as a bare "some" would understate it. All three guards pinned: A-form, O-form and
  levelled subjects are asserted *identical* after the call, not merely different.
  **Two open items, both now visible in `docs/trace-samples.md`.** (a) `explain_proof` is
  frozen, so the explanation sentence still reads "Because some lov some girl is boy…"
  directly beneath trace lines that read well — the inconsistency is more conspicuous
  than the original uniform awkwardness, and improving it is a deliberate deviation with
  the full gate. Kyle's call. (b) Universals with a relational subject (De Morgan's
  head-of-a-horse: "every head some horse head some animal") cannot be converted at all —
  A-forms do not convert — and reading them well would need real English machinery inside
  the frozen renderer.
- **3.3 accepted.** Kyle approved the trace format on the post-3.4 samples ("these sound
  good now"). Phase 3 is complete. Carried forward, not silently closed: the frozen
  `explain_proof` sentence still renders relational subjects the old way, so it reads
  inconsistently with the trace lines directly above it. Fixing it is a deliberate
  deviation from the frozen reference plus the full engine gate, and Kyle has not been
  asked to spend that — it stays a named open item in `docs/trace-samples.md` rather than
  a quiet acceptance.
- **4.1 done — the translation contract.** `translate/schema.ml`: the strict JSON shape a
  translator model may answer with, validated for *shape only* — whether a `tfl` string is
  a real proposition is 4.3's question, so the `translate` library stays independent of the
  engine and a malformed wrapper is never confused with an unparseable formula. Two
  deliberate leniencies, both to stop a formatting habit being scored as a translation
  failure: an absent array reads as empty (a model with nothing to decline routinely omits
  `untranslatable`, and rejecting the payload would discard real translations *and*
  corrupt the parse-rate metric), and one markdown code fence is stripped. An empty object
  is still a refusal — "neither array is present". Rejections carry the path to the
  offending value (`translations[2].confidence`), because that reason is the only evidence
  we get when a model's rate collapses mid-run. `test/test_schema.ml`, 26 checks, paired
  accept/refuse cases plus an assertion that each refusal names the *right* index.
- **4.2 done — the translation prompt.** `translate/prompts.ml`: 15 few-shot pairs whose
  formulas are propositions from `paper_cases` (or term-structure instances of them) with
  English attached, so the shapes we teach are shapes the engine is known to decide
  correctly. Every few-shot uses the ASCII aliases (`-`, `+-`); the one exception is the
  passive's pairing subscripts, which have no ASCII spelling in the notation.
  **No verdicts anywhere in the prompt** — showing a model a valid/invalid judgement would
  invite it to reason to the answer and fit a formula to it, which is exactly the confound
  the fidelity claim has to avoid. Four worked *decline* examples carry the other half of
  the contract; the router claim rests on a model refusing rather than forcing a lossy
  formula. `test/test_prompts.ml`, 21 checks: the acceptance check (every formula parses)
  plus round-tripping through the printer, coverage assertions naming each construction
  the set keeps alive, a check that the passive example's subscripts really read as
  pairing roles rather than degrading into a relation named "Lov₂₁", and an assertion that
  no verdict vocabulary leaked into the prompt text.
- **Second literature sweep (Kyle's redirect toward expressiveness and real-world impact).**
  Six parallel sweeps, archived verbatim in `docs/lit-sweep-2026-08-01/` with a README
  carrying the synthesis. Not a PLAN step; no plan was rewritten on the basis of it.
  **Three things it killed:** a deontic layer on input/output logic (Governatori and
  Ciabattoni — the formalism's own authors — already published LLM→defeasible deontic logic
  on real regulatory text, arXiv:2506.08899; the "Ross's paradox is blocked in OUT₁/OUT₃"
  claim in `expressiveness-literature.md` §2.3(f) is **inverted**, since all eight I/O
  logics satisfy weakening of output; and constrained output, the contrary-to-duty device,
  sits at the second level of the polynomial hierarchy rather than coNP). Deterministic
  back-rendering as *our* differentiator (prior art in ACE since 2008, plus PENG and GF).
  And the claim that no modal/temporal extension of TFL exists (Englebretsen, NDJFL 29(3),
  1988).
  **What it found instead:** missing-premise suggestion is an *unpublished* result, not a
  port — TFL's first validity condition is an equation over a free abelian group on signed
  terms, so the missing premise is `C − ΣPᵢ`, no search, on the fragment where P/Z decides;
  it also answers the "why was I *not* found eligible?" question that description logics
  need abduction for. Murphree's numerical term logic (NDJFL 39(3), 1998) is a strict
  superset of our TFL⁺ levels. Nute-style defeasible logic beats ASPIC+/ABA for our case
  because the superiority relation is free inside the linear algorithm, where adding
  preferences to ABA lifts grounded reasoning from P to Δ₂ᴾ.
  **Two cautions.** The audit gap is real and named in print by three independent groups —
  Fuchs (CNL 2018), ACE's own author, designed this exact experiment and wrote "For lack of
  resources I did not do the experiment" — but Alrabbaa et al. (RuleML+RR 2022) measured
  laypeople on logic proofs at a mean of 2.36/12, so a logic-based trace is not
  automatically comprehensible. And the systems with real production footprints use the
  *least* expressive formalisms; the richest logics have the weakest deployment records.
  **Method finding that reaches backwards.** Four of six sweeps independently caught the
  PDF summariser fabricating content, in one case from undecodable binary noise; all four
  switched to `curl` + `pdftotext`. That is almost certainly the origin of the inverted
  Ross claim. Any citation in this project not sourced from extracted primary text should
  be treated as unverified until it is — including much of the earlier survey.
  **Left untouched deliberately:** `scope-and-predictions.md` §1 (pre-registered
  predictions — rewriting them after the fact would destroy the only reason they exist)
  and the two known errors in `expressiveness-literature.md`, both recorded in the new
  README instead. Kyle's call.
- **4.3 done — the translator harness.** `translate/translator.ml` plus
  `translate/cache.ml`. Four outcomes per input sentence; `Absent` is the one that had to
  be invented, because a model that silently drops a sentence would otherwise shrink the
  denominator and flatter every rate we report. Matching replies to inputs is on a
  normalised key (case-folded, whitespace-collapsed) and **refuses paraphrases**: pairing a
  formula with a sentence it may not be about is undetectable downstream — the parse rate
  still computes, the back-check compares the wrong pair, and the fidelity audit measures
  nothing. Reporting `Absent` is strictly better than a plausible wrong pairing.
  A test caught a real bug before the live run: `index_by_nl` deduped at indexing time, so
  a model answering the same sentence twice had its second formula silently discarded
  rather than surfacing in `extra` — which is exactly the "model disagrees with itself"
  signal we would want to see. Fixed by consuming one reply per claimed sentence.
  Cache keyed by a digest of the exact (model, system, user) triple — deliberately *not*
  fuzzy, since a hit must mean "this exact question was asked", never "something like it".
  `data/cache/` gitignored and added to the CI untracked guard.
  **Live smoke, $0.035 total:** all three models, 5 sentences, **100% parse rate** (4/4
  attempted each), and all three declined the tense sentence with a temporal reason — the
  router signal fired on its first real test.
  **Two things the run showed that the parse rate hides**, both now on the record for the
  fidelity experiment: (a) the three models produced three *different* structures for "No
  temporary worker is eligible for the pension" — Sonnet quoted it as one term, GPT read
  "the pension" as a singular inside a relational, Kimi read "temporary worker" as a
  compound (+Temporary+Worker), which glosses as "no temporary **and** worker…". All three
  parse; they are not the same claim. (b) Relation naming diverged across models (`Wrk` /
  `Work_for` / `Work`) — harmless for one sentence, but two premises of one argument that
  name the same verb differently will not connect, so term-naming consistency across a
  multi-premise item is a threat the fidelity measurement must cover explicitly.
- **4.5a done — the fidelity gold set.** `data/fidelity/items.jsonl`: 85 items, 91
  translatable sentences, 8 arguments, 10 declines, across 51 construction tags. Ours,
  authored, committed. `test/test_fidelity_set.ml` (25 checks) runs on every `dune test`
  and guards the three ways a gold set silently becomes fiction: an unparseable gold
  formula (the model gets charged for our typo), a wrong stated verdict (a faithful
  translation scored as producing the wrong answer), and **contamination** — a test
  sentence that also appears in the few-shot prompt measures copying, not translation,
  and the contaminated items are exactly the ones that look like successes.
  Group J exists because of a gap in the 4.3 smoke: relation naming diverged *across*
  models (`Wrk`/`Work_for`/`Work`), which is harmless since we never mix models inside an
  argument — but no smoke item reused a relation, so the failure mode that *would* matter,
  one model naming a relation two ways across premises of one argument, went untested.
  Every group J item reuses one.
  **Scoring decision recorded here because it changes what the experiment means:** exact
  string match against gold is the wrong primary metric. Term names are arbitrary — three
  models wrote three different stems for one verb in the smoke and all three were right.
  The primary metric is structural isomorphism to the gold under a *consistent* renaming
  of terms, with the engine's own equivalence decision as the next layer down.
  Honest limitation, recorded in `data/fidelity/README.md` rather than discovered later:
  these sentences are authored, not sampled from statutes. Sentences written by someone
  who knows the notation are biased toward being translatable, so this set yields an upper
  bound and must be reported as one. A real-text arm is owed.
- **4.5b done (bare few-shot arm) — the fidelity risk is measured, and it did not
  materialise.** Full write-up: `docs/fidelity-report-2026-08-01.md`. 45 calls, $0.44.
  Kimi 100% (91/91), Sonnet 99% (90/91), GPT 96% (87/91) faithful; **273 formulas, zero
  unparseable**; 30/30 out-of-fragment sentences declined with correct reasons and no
  over-declining; 24/24 argument verdicts reproduced end-to-end.
  **Genuine model errors across all three models: two**, both GPT-5.6-terra, both the same
  bug — it flips the quality sign on an E-form with a negative subject, writing
  `-(-Member)+Eligible` for "No non-member is eligible", which asserts the opposite. Two
  for two on that construction. It is also exactly the error class this pipeline exists to
  catch: parses, reads plausibly, means the reverse.
  **The out-of-distribution fear is refuted for syntax.** The sweep's calibration point
  (NL→TLA+ at 26.6% syntactic, attributed to corpus scarcity) does not transfer. Best
  explanation: TFL's structural simplicity — four parts, no variables, no quantifier scope
  — outweighs its absence from training data. That countervailing force was named before
  the run but could not be sized.
  **Naming consistency is a non-issue.** Group J existed solely to catch a model naming one
  relation two ways across premises of one argument. It caught nothing, 24/24.
  **Prediction check, recorded rather than quietly updated:** the pre-registered threshold
  was ≥70% structural accuracy for viability. Actual 96–100%. Wrong by a wide margin, in
  the good direction. `scope-and-predictions.md` §1.3's "parse rates possibly no better
  than FOL, plausibly worse" also looks wrong here, but stays open — there is no matched
  FOL arm yet.
  **Instrument defects, disclosed.** (a) Post-hoc: group D accepted both the compound and
  quoted readings of an intersective adjective+noun — decided *before* the run — and group
  E, the same construction, did not. Models read "long-term resident" as long-term ∧
  resident, correctly; my gold called it wrong. Five items patched and flagged
  `"scoring":"disputed"`. Raw pre-correction numbers (94.5 / 97.8 / 91.2) are reported
  alongside the corrected ones, because the fix came after seeing data. (b) Post-hoc: name
  anchoring used subsequence matching, which handles a dropped letter (Wrk/Work) but not a
  substituted one (Notifi/Notify); added a 4-character common-prefix rule. (c) Two scorer
  bugs caught *pre-run* by its own tests — canonicalising before comparison made the scorer
  blind to quantity levels (`Infer.st` sets level 0), and also commuted I/E forms so a
  conversion scored as structurally identical. Both fixed by comparing raw trees.
  **Bound on all of it:** the sentences are authored, not sampled from statutes, so this is
  an upper bound on well-formed input — not evidence that translation is solved on real
  regulatory text. The real-text arm is now the most valuable measurement remaining.
- **PLAN rewritten from Phase 4 onward; `expressiveness-literature.md` corrected.** Kyle's
  instruction was to take the *end-state* of the day's decisions, not the intermediate
  positions — several of which were reversed once the sweeps landed. What changed:
  **Dropped.** The input/output-logic deontic layer, on three independent counts: the
  ground is occupied by the formalism's own authors (Horner/Mateis/Governatori/Ciabattoni,
  arXiv:2506.08899, LLM→defeasible deontic logic on real regulatory text); the
  "Ross's paradox is blocked in OUT₁/OUT₃" claim was **inverted** (all eight I/O logics
  satisfy weakening of output, so Ross holds in every one); and constrained output — the
  contrary-to-duty device — is at the second level of the polynomial hierarchy, not coNP.
  Contrary-to-duty now goes through defeasible rule priorities instead, at linear cost.
  **Deferred with reasons.** Metric time (STN): the one non-TFL component, and its headline
  certificate is weaker than the survey claimed — the published algorithm detects a
  negative cycle by a diagonal sign, yielding a yes/no plus a node, not the readable chain
  of deadlines. Deadlines become terms for now. Grammar prompting: nothing left for it to
  fix at a 100% parse rate. Murphree numerical: blocked behind the 5.3 soundness audit.
  **Promoted.** Missing-premise suggestion to Phase 6.1 — it is an *unpublished* result
  (`C − ΣPᵢ` over the free abelian group), has no FOL counterpart, and answers the
  "why was I *not* found eligible?" question description logics need abduction for. 4.4's
  back-check from nicety to correctness mechanism, with a pinned acceptance test: it must
  catch GPT's `c02`/`c06` sign flip unaided. Phase 9 (the auditability study) created as
  its own phase — per the sweeps it is the actual contribution, and three groups name it
  open in print, Fuchs having designed the experiment and written that he never ran it.
  **Added.** 4.6 real-text arm (coverage has replaced fidelity as the largest unknown),
  4.7 matched FOL arm (core claim 1 is comparative and currently unsupported), 4.8 dev/eval
  split before any prompt tuning, 5.2 anaphora-policy pin, 5.3 numerical soundness audit,
  6.2 definitions layer using the 1.7 programs code nothing currently calls.
  **Phases renumbered:** old 6→8, 7→10, 8→11; a mapping note sits at the end of PLAN.
  `expressiveness-literature.md` now carries a READ-THIS-FIRST header and three inline
  `⚠️ CORRECTED` blocks. The Castro-Manzano citation it warned against does not exist under
  that title — the paper is "Remarks on the Idea of Non-monotonic (Diagrammatic)
  Inference," *Open Insight* 8(14):243–263, 2017 — and its claim that no certified modal
  extension of TFL exists is wrong (Englebretsen, NDJFL 29(3):381–395, 1988).
- **Predictions frozen; Block B pre-registered.** `scope-and-predictions.md` §1 now carries
  a 🔒 header and is untouched otherwise (Kyle's approval). A new §1B records six
  post-redirect predictions made before the measurements exist — real-text coverage 25–45%
  (now the project's largest unknown), real-text fidelity 80–92%, back-check false-positive
  rate 5–20%, TFL and FOL within 5 points on accuracy with TFL winning only on
  auditability, non-expert audit accuracy 70–85%, and the defeasible layer worth +10–25
  points of coverage at flat accuracy. The already-scored 4.5b threshold is carried in the
  scorecard as ❌ wrong.
- **4.4 done — the back-check, and it found more than it was built to find.**
  `translate/backcheck.ml`: render the model's formula through the 3.4 readable orientation,
  then ask a judge whether that reading makes the same claim as the source sentence. The
  judge never sees the TFL — showing it the formula would let it rate the formula it can
  see rather than the English it produced, which is the failure being tested for. Missing
  judgements fail *closed* (scored 0), because silence must never read as "no disagreement".
  `test/test_backcheck.ml` (14 checks) leads with the test that decides whether the
  mechanism can work at all: a meaning-inverting formula must render into *different*
  English from the correct one. It does — `-(-Member)-Eligible` reads "no non-member is
  eligible", `-(-Member)+Eligible` reads "every non-member is eligible".
  **Acceptance PASSED.** Over all 91 GPT translations from 4.5b, judged by Sonnet: both
  known-bad items flagged **unaided**, with accurate diagnoses ("quantifier reversed,
  opposite claim"). False positives 3/87 = **3%**, against a pre-registered 5–20% and a
  20% abandon threshold.
  **Two of those three "false positives" are real defects in our own artifacts** — the
  check surfaced them without anyone looking, which is a stronger demonstration than the
  pinned catch:
  (a) **The renderer drops quantity levels whenever the predicate is a relational complex.**
  `+Officer^1+(Sign+Contract)`, `^2` and `^3` all read "some officer sign some contract",
  identical to level 0. `render.ml` gates the quantifier word on `not rel_pred`, and
  port-spec §14 documents the same, so this is inherited from the frozen reference, not a
  port bug. It matters now that the rendering is an *audit surface*: a human checking a
  levelled relational proposition is shown "some" where the formula says "many", and the
  back-check is correspondingly blind to a dropped quantifier there.
  (b) **Our own gold for i04 is semantically wrong, and the 4.2 prompt taught the error.**
  Port-spec §14: **`few` inverts the English polarity** — `+S³+P` → "few s is not p",
  `+S³−P` → "few s is p", because level 3 is the *predominant complement*. So "Few
  volunteers are employees" is `+Volunteer^3−Employee`; our gold has `+Volunteer^3+Employee`,
  which asserts the opposite. All three models matched the wrong gold, which is not a
  coincidence: `prompts.ml` teaches "^3 few" with no mention of the inversion — the same
  loose phrasing that caused the mistake. Nothing changed yet: fixing `prompts.ml` changes
  the cache key and invalidates the 4.5b run (~$0.44 to redo), so it is Kyle's call.

## 2026-08-02

- **4.8 done — the dev/eval split, drawn before anything has been tuned.**
  Every item in `data/fidelity/items.jsonl` now carries `"split"`: **42 dev, 43
  eval**. Nothing else in the file changed — it is byte-identical to what 4.5b
  graded apart from the added field — so the frozen report stays reproducible
  and the whole set re-cuts by split off cache for $0.
  Assignment is stratified within each group so both halves carry the same
  constructions, with one override: **every item already implicated in an
  observed error is forced to dev**, since a prompt fix for it is foreseeable —
  `c02`/`c06` (the E-form sign flip), `i04` (the `few` inversion our own gold
  gets wrong), `i06` (the renderer level-drop on relational predicates), `b04`
  (the definite-description convention we chose rather than sourced).
- **The guard that earned its keep was the one PLAN didn't ask for.** The step
  specified an eval-contamination check. Writing it surfaced a second, quieter
  failure: dev and eval *shared material*. Group J's arguments are assembled
  from the same sentences as groups A, F and I, so the first cut of the split
  had three collisions — `a01`/`j04`/`j05` and `a03`/`i01`/`j08` among them.
  Promoting dev item `a01` into the few-shot prompt would have contaminated
  **eval** item `j04`, invisibly, which is precisely the outcome the split
  exists to prevent. `test_fidelity_set.ml` now checks that no sentence and no
  proposition (compared canonically, not as a string) straddles the split, and
  the split was re-cut so each collision class sits wholly on one side. Found
  by the test, not by inspection — the hand-drawn split looked fine.
  Third guard: the eval id list is **pinned in the test file**, so relabelling
  an item that came back wrong is a reviewable code change rather than a quiet
  data edit. 29 checks, up from 25; full `dune test` green.
- **Re-cutting 4.5b by split, at no cost.** `bench/run_fidelity.ml` now tallies
  and reports eval / dev / all separately, and the TSVs carry the split in
  column 1. The `all` column reproduces the frozen 4.5b numbers exactly
  (Kimi 100%, Sonnet 99%, GPT 96%).

  | model | eval | dev |
  |---|---|---|
  | kimi-k3 | 100% (44/44) | 100% (47/47) |
  | claude-sonnet-5 | 98% (43/44) | 100% (47/47) |
  | gpt-5.6-terra | 98% (43/44) | 94% (44/47) |

  The shape is what the burn rule predicted: **both meaning-inverting errors
  (`c02`, `c06`) are in dev.** Every remaining miss across all three models is
  the *same* disagreement — group E's multiword terms (`e02`, `e03`, `e06`),
  where a model read "person under eighteen" or "duly authorized officer" as a
  compound our `also_ok` list happens not to enumerate. Those are structural
  reading choices, not errors of meaning.
  **Deliberately not fixed:** widening `also_ok` on `e02`/`e06` would be editing
  *eval* gold in response to an eval result. Same self-serving move as moving a
  failed item to dev, one layer down in the scorer. Flagged for Kyle instead.
- **Two eval coverage holes follow from the burn rule**, recorded in
  `data/fidelity/README.md` and owed to 4.6: eval has no negative-term E-form
  (both are burned) and no quantity level 3 (`i04` is the only level-3 item in
  the set, and its gold is wrong).
- **Still Kyle's call, unchanged from 2026-08-01:** the `prompts.ml` "^3 few"
  wording and the `i04` gold. Both are now dev items, so fixing them costs no
  eval measurement — which is exactly what 4.8 was for. It still invalidates the
  cached 4.5b run (~$0.44 to redo).

- **The `few` inversion, fixed — and the back-check was right about our gold.**
  Kyle approved the spend, so both halves landed: the `i04` gold and the
  `prompts.ml` level-3 wording. Verified against the frozen JS reference before
  touching anything, rather than trusting the port-spec restatement —
  `readProp(parseProposition('+Volunteer^3+Employee'))` returns *"few volunteer
  is not employee"*, so our gold for "Few volunteers are employees." asserted
  the opposite of its own sentence. Gold now `+Volunteer^3−Employee`; the
  notation block states the flip in both directions; a worked pair
  ("Few voters are radicals." → `+Voter^3−Radical`) teaches it, because the
  *rule alone* is precisely what had failed. Sixteen few-shots now, one over
  PLAN 4.2's 10–15 — deliberate: dropping a working pair to make room would
  have traded proven coverage for the fix.
  `test_prompts.ml` pins it two ways (structural: a `Few …` pair must carry
  level 3 and a minus predicate; independent: it must **read back** through the
  engine without a negation), both verified to fire on the inverted formula.
- **Re-run 4.5b in full — Kimi 100%, Sonnet 100%, GPT 98% (88/90, one refusal).**
  `docs/fidelity-report-2026-08-02.md`; `-08-01.md` carries a SUPERSEDED banner
  and is kept unedited. 45 calls, $0.54; back-check re-measure 8 calls, $0.08;
  session total 53 calls, **$0.62**.
  **The result that matters is what did *not* change.** The prompt rewrite fixed
  all four group-E multiword misses and every model's `i04`. It did nothing to
  `c02`/`c06`, GPT's E-form sign flip — the only meaning-inverting errors in the
  study. PLAN 4.4 stated "prompt patching buys coverage, the back-check buys
  correctness" as a prediction; this is it observed.
  **4.4 re-measured: acceptance PASSED again**, both known-bad flagged unaided,
  false positives **2/88 = 2%** (was 3/87). The one that disappeared was `i04` —
  it had never been a false positive.
  Both survivors are again **our** renderer's defects, not judge errors: `i06`
  (quantity level dropped when the predicate is a relational complex) and `d03`
  ("registered voter" read back as "registered and voter"). True false-positive
  rate against a correct renderer: 0/88.
- **The prompt fix also broke something, and it is recorded rather than chased.**
  GPT now *refuses* `b08` ("Priya is both a director and a shareholder."),
  which it translated correctly before, calling it "two predicates joined by
  conjunction" — but `(+Director+Shareholder)` is a compound term and exactly
  what the notation is for. It is an **eval** item. Attributing it to the added
  pair versus the reworded block needs an ablation, and tuning further against
  an eval item is what 4.8 exists to prevent. Left alone, reported in the
  report's failure section. It is also why that report now carries a *missing*
  column: a refusal is invisible to a percentage computed over attempts.
- **Two defects found in our own plumbing, one fixed here, one flagged.**
  Fixed: `smoke_backcheck.ml` parsed the fidelity TSV expecting 5 columns, and
  the 4.8 commit earlier today added a 6th (`split`). It would have silently
  loaded **zero** rows and printed a 0/0 false-positive rate that reads as a
  pass — so the header check is now fatal rather than skipped. A regression I
  introduced, caught only because the back-check happened to be the next thing
  run.
  Flagged, not fixed: `llm_client.ml` treats an empty 200 body as `Llm_error`,
  not `Retryable`, so it does not retry. Two Kimi batches hit it mid-run and 22
  sentence-slots vanished; the reported percentages still looked healthy
  (100% of 71) because `attempted` excludes missing. Re-running filled them for
  $0.05, but 4.6 is a bigger run and will hit this again.
  Also noted: `CLAUDE.md` says "the cost ceiling in config is enforced in code."
  There is no ceiling in `translate/config.ml` and none enforced anywhere.

- **Scope amendment — PLAN rewritten from Phase 4 onward. No code changed.**
  Kyle's framing: a lot of the plan was spending effort on things that already
  exist and are done better elsewhere, which produces no real-world value.
  Redirect onto what only the term-logic approach makes possible. The amendment
  block sits at the head of PLAN with the execution order; the per-step changes
  are recorded in place. Four findings drove it, three of which corrected Kyle's
  own starting position:
  1. **The back-check's round trip is occupied prior art.** Amrollahi, Lopez &
     Barrett (arXiv:2604.25031, 2026) do formalize → back-translate → re-formalize
     → check equivalence, on Texas statutes. Lit sweep 1 §11b/§15 already ranked it
     the second-largest novelty threat and said our claim must pin to the
     human-facing rendering. Our 4.4 is also machine-consumed (an LLM judge reads
     the rendering), so on that axis we are currently in the same bucket. What
     survives: the verbalizer is a **total deterministic function** rather than a
     second language model, and Phase 9 puts it in front of a person. **Consequence
     for the plan: Phase 9 is the centrepiece, not the epilogue** — without it,
     capability 1 reduces to "our English generator is deterministic."
  2. **The missing-premise feature is a build, not a port, and "subtraction" is
     too simple.** `engine/tfl.js:1863`/`:1909` is bounded brute force — enumerate
     every two-term proposition over ≤8 term names and test each — i.e. guess-and-
     check, which is exactly what abduction has always been. Porting it buys zero
     novelty. And P/Z permits **re-using universal premises** (`tfl.js:389–396`), so
     the closed form solves a small integer equation with unknown multiplicities,
     not `C − ΣPᵢ` literally. The reference's own comment knew it. Claim wording
     fixed everywhere: "closed form where others must search", never "no FOL
     counterpart."
  3. **The renderer is load-bearing under three keepers and had no PLAN step.**
     New step **5.0**. `lib/tfl/render.ml` — our OCaml — drops quantity words when
     the predicate is a relational complex (line 107 gates on `not rel_pred`) and
     reads compound terms as conjunctions. Those two are the *only* remaining 4.4
     false positives (true rate against a correct renderer: 0/88), and each would
     put wrong English in front of a Phase 9 participant, making the study measure
     our bug. Verdict-safe by construction, so the frozen-reference rule does not
     block it.
  4. **The pronoun-policy check was about to be dropped and protects a headline
     claim.** If our pronominalization implements general anaphora the fragment is
     undecidable, and the paper's "decidable where ACE is not" sentence is false —
     taking the router claim's substrate with it. One session. Kept, and moved to
     the front of Phase 5.
- **Decisions Kyle made in the same conversation.**
  - **The JS reference's authority is split.** Frozen forever and *never edited* —
    a reference you may edit becomes a mirror, and the day someone "fixes" it to
    match an OCaml bug the gate goes silent. Authoritative on **verdicts** forever
    (two independent implementations agreeing on 884k inputs is real evidence);
    **no authority at all** over English rendering, where it is one earlier draft
    with two proven bugs. Rendering deviations exempt only the constructions
    actually changed and **report the exempted count**, the same pattern
    `diff_parse_program` already uses for the comment stripper. Nothing is lost
    that was worth having. (Kyle's question — "should we update both?" — answered
    no, for that reason.)
  - **Phase 9 item sourcing.** The faithful half is easy (88 correct translations
    exist); the unfaithful half is the design's weakest joint, because the entire
    4.5b study produced **two** meaning-changing errors and they are the same error
    twice. Decision: real errors first, harvested from the 4.6 real-text run;
    hand-made items only to fill the gap; every item labelled which kind it is and
    the two reported separately. Mix fixed in writing before the first participant.
    **4.6 now owes an error-collection deliverable it did not have.**
  - **Phase 9 runs as a pilot with ~10 friends and colleagues first**, explicitly
    labelled a pilot before it runs, then a decision on a paid panel. Recorded with
    what n≈10 cannot buy (at that size, 55%–90% are indistinguishable) and the fact
    that friends are not non-experts *about this project*. The label matters: a
    pilot may change its design freely; an unlabelled run scaled up after an
    encouraging number is contaminated.
- **Cuts, deferrals and one reshape.**
  - **Phase 7 (defeasible) deferred outright**, and **8.3 (DeonticBench) with it** —
    DeonticBench exists to evaluate Phase 7, so it is one decision. The proposed
    reopening trigger ("only if coverage starves Phase 9") was **withdrawn as
    unfireable**: the study needs ~40 items and 4.5b alone supplies 91. Replaced by
    the real trigger — §1B.1 predicts multi-clause structure and cross-reference
    dominate the refusals, in which case the cheap coverage lever is **sentence
    splitting before translation**, which is nowhere in the plan and costs a
    fraction of a defeasible engine.
  - **6.3 (Murphree) cut**, not deferred: it widens the fragment, which runs against
    this project's own thesis that the narrowness is the product.
  - **6.2 (definitions layer) kept as a tool feature, cut from the paper.** Ported in
    1.7 and nothing calls it; it is the difference between an argument checker and
    something you can point at a policy document, and Kyle's first priority is the
    tool.
  - **4.7 reshaped, not kept as written.** Building a FOL parser + structural
    comparator was the largest remaining build and the largest remaining chunk of
    reimplementing others' work — to confirm a tie §1B.4 already predicts (within 5
    points). Now three parts: a cheap accuracy number off an existing prover, the
    **head-to-head moved into Phase 9 as a control arm** (participants audit our
    rendering vs a raw FOL formula — the experiment that actually supports claim 1),
    and the FOL→TFL transduction arm, which nobody has run.
  - **Phase 8 trimmed** to policybench + the syllogism set. The syllogism set is kept
    for a **corrected reason**: belief bias is precisely SemEval-2026 Task 11's
    subject with dozens of published systems, so it is the most crowded ground left,
    not our clearest win — but after the trim it is the only public benchmark in the
    plan and the only external comparability point a reviewer can be pointed at.
  - **New step 4.9**: the empty-200-body retry bug (22 sentences silently vanished
    last run; the log had already warned 4.6 would hit it again) and the cost ceiling
    `CLAUDE.md` claims exists and does not. Both run before the real-text measurement.
  - **CLI moved earlier** out of 11.4 — 4.6 and 6.1 both want it.
- **Predictions affected, recorded rather than dropped.** Block A §1.5 (FOLIO
  coverage) and Block B §1B.6 (defeasible coverage) become unmeasurable and are
  marked *not run*. Block A §1.6 (selective accuracy ≥98%) **survives** the Phase 8
  trim: policybench alone still yields the (coverage, accuracy-given-coverage) pair.

- **4.9 done — the two plumbing defects closed before the real-text run.**
  Both were recorded on 2026-08-02 and unactioned; both bite a bigger run.
  - **The empty-200-body bug.** The classification lived inline in `call_once`
    and only ever produced "2xx → body". An empty body therefore travelled all
    the way to `parse_response`, which raised `Llm_error` — **outside** the
    retry loop, by construction. Fixed by splitting the decision out as a pure
    `disposition_of ~code ~raw : Body | Retry | Fatal`, with an empty or
    whitespace-only 2xx classified `Retry`. The retry loop is now `with_retries`,
    generic over its thunk. Both changes exist so the behaviour is testable
    without a network — a test needing a live endpoint would never be run, and
    this defect survived precisely because nothing tested it.
  - **Confirmed the test is not vacuous.** The empty-body check was reverted for
    one run: `test_llm_client: empty 200 body is retried` fails on the old
    classification. Restored immediately. 25 checks in the new suite, covering
    the classification, that a `Retryable` actually produces further attempts
    (the half the 22 lost sentences needed — classification alone buys nothing),
    and that fatal errors and the ceiling are not retried.
  - **The cost ceiling.** `Config.cost_ceiling_usd = 5.0`, checked in `complete`
    before every request, so a runaway loop overshoots by at most one call.
    Sized against real spend: the whole 4.5b run across three models was $0.54,
    so five dollars is roughly ten full runs — it will never interrupt honest
    work, and a bug cannot get far. Cache hits never reach the client and are
    never counted, which is the right accounting: they are free.
  - **A stopped run prints no summary.** `run_fidelity` catches `Cost_ceiling`,
    reports the spend, and exits 1 without the summary table. A half-run
    reported as a run is the *same* failure as the 22 missing sentences: every
    percentage still computes and nothing in the output says the denominator is
    wrong. That is now two occurrences of this shape, so it is worth naming as a
    class — **a measurement that degrades quietly is worse than one that fails.**
  - **`CLAUDE.md` left standing, because it is now true.** Its claim has two
    halves and only the ceiling half was missing; spend reporting is now in
    `run_fidelity` and all three smokes, so the sentence needed no rewording.
  - **Found while there:** the cost reader matched only `` `Float ``, so a
    genuinely free call — JSON `0`, which yojson types as `` `Int `` — would have
    been filed as unpriced. Fixed. The residual hole is real and reported rather
    than hidden: a reply OpenRouter prices at nothing *at all* cannot be counted,
    so the spend line names how many such calls there were and says the total is
    a lower bound. The ceiling is only ever as good as the provider's accounting.
  - No OCaml engine logic touched (changes are in `translate/`, `bench/`,
    `test/`), so the 20k oracle and mass differential gates are not triggered.
    `dune test` green.

- **5.2 done — and the answer is a third option nobody wrote down: the engine
  implements *no* anaphora resolution at all.**
  The question mattered because Pratt-Hartmann Thm 15/16 put a knife-edge on
  the same syntax — restricted anaphora NEXPTIME-complete, general anaphora
  **undecidable** — and the paper claims our fragment is decidable where ACE is
  not. The plan expected RA or GA. It is neither.
  - **A primed name is a constant.** `Boy′` denotes one individual and is
    related to nothing: not to `Boy`, not to any antecedent, not by proximity
    and not by co-indexing. The prime's entire effect is `Infer.is_fixed_ref`,
    the same predicate `*` satisfies, and the 1.10 semantics assigns proterms
    single domain elements in the same table as singulars.
  - **Two independent proofs that nothing is resolved.** `±Boy′+Boy` — "that boy
    is a boy" — is not valid, and has a one-element countermodel. And
    `pronominalize` records an explicit `±T′+T` anchor for every witness it
    introduces; nothing would need anchoring if the reference resolved itself.
    That function turned out to be **Skolemization for indirect proof**, running
    in the opposite direction from anaphora resolution: it creates constants for
    existential witnesses rather than consuming a pronoun and finding its
    antecedent. The name is what made this look like a live risk.
  - **Not a stop-and-report, but the paper's justification changes.** We sit
    strictly *below* both RA and GA rather than between them: Thm 16's tiling
    encoding needs a pronoun co-varying with a quantified antecedent, and that
    is inexpressible here. So the sentence must be **"our fragment has no
    anaphora"** — never "restricted anaphora", which would claim Thm 15's
    NEXPTIME expressiveness we do not have. PLAN's Phase 11 claim list is
    corrected accordingly and §1.3 of `expressiveness-literature.md` now points
    at the answer instead of asking the question.
  - **The same fact is a coverage cost.** Pratt-Hartmann's witness sentence —
    "Every artist who admires a beekeeper hates every carpenter who despises
    him" — cannot be translated at all: `him` is either a general term (does not
    co-refer) or a proterm (one fixed individual for the whole formula). 4.6
    should expect back-references among the `Outside_fragment` reasons, and it
    belongs in the limitations. Decidability and coverage are the same fact from
    either side, which is the project's thesis stated in miniature.
  - **Method note worth keeping.** Every *negative* in the test is carried by an
    exhibited countermodel from the 1.10 semantics, never by an engine verdict:
    outside the categorical fragment the engine answers `Unknown` where the
    truth is "invalid", so a verdict can never establish a negative. The
    discriminating pair — a proterm object does not co-vary, a general-term
    object does — would have been unprovable from verdicts alone, since the
    control comes back `Unknown`. That `Unknown` is now pinned too.
  - No engine logic touched: this step is a test and two documents. `dune test`
    green, 18 new checks.

- **5.0 done — the renderer is now ours, and it is the audit surface.**
  Kyle approved the readings on 2026-08-02 after reviewing them one construction
  at a time. Three deviations from the frozen JS renderer, each verdict-safe by
  construction (an English reading decides nothing), each commented at its
  branch, exempted by name in the differential, and pinned in a golden test.
  - **Two proven bugs, one line of logic each.** The level gate
    `lvl > 0 && not rel_pred` became `lvl > 0`: `rel_tail` already rendered a
    relational predicate in both polarities, so nothing else moved, and level 3's
    polarity inversion carried over unchanged. The compound joiner became `" "`
    from `" and "` — a compound is one term, and English writes an intersection
    by juxtaposition. These were the **only two remaining false positives** in
    the 4.4 back-check.
  - **A third deviation Kyle asked for after seeing the readings: the comma
    seam.** A relational subject trails off with no closing word and an
    affirmative relational predicate opens with none, so "every head some horse
    head some animal" ran together with nothing between. A comma marks it. Chosen
    over inserting "is" for a reason that generalises: **the comma needs no
    knowledge of English words.** "is" is right for a noun-like relation and
    wrong for a verb-like one ("every lov some woman is lov some girl"), and the
    renderer cannot tell them apart. Where the tail already opens with "does
    not", that word is the marker and no comma is added.
  - **The pinned corpus exemption earned its keep immediately.** Adding the comma
    took the corpus count from 5 to 7 and the gate failed, naming the two new
    strings (the De Morgan head-of-a-horse pair) before anything was committed.
    That is the whole point of pinning an exact number rather than reporting one:
    a widening exemption becomes a reviewable diff instead of a silent drift.
  - **The exemption predicate is exact, and the gate corrected it once.** A
    rendering differs from the reference *iff* it hits one of the three
    constructions. The first cut was not recursive through propositional terms
    `[…]`, whose interiors `read_term` renders via `read_prop` — the differential
    failed loudly with "few … does not d__4_ …" against "some …". Now mutually
    recursive over terms and propositions.
  - **Two decisions from Kyle worth keeping.** "Of" is refused as a *decision*,
    not a deferral: the object's sign carries the quantity while the preposition
    is lexical to the relation and slot, and a guessed preposition asserts a
    relationship the formula never states, on the audit surface, where the
    back-check cannot see it. Term naming reaches the first object slot only.
    And "Alice is registered voter", missing its article, is accepted as
    readable.
  - **A new defect found while explaining a formula to Kyle, deferred as 4.10.**
    A negative relational predicate renders `"does not " ^ reading`, which forces
    a noun-like relation into a verb slot: "some employee does not member some
    union". **It is not confined to counterclaims** — that example is an ordinary
    true statement. Same root cause as "of" and as the comma-vs-"is" choice, and
    term naming cannot rescue it (`"member of"` gives "does not member of some
    union"). The lever is naming relations verb-like in `prompts.ml`, which Kyle
    approved and deferred, together with the 4.5b re-run the prompt change forces
    by invalidating the cache.
  - **Gates, all green on the final source.** `dune test` (21 reading groups, 62
    paper cases, 604 corpus strings, 0 disagreements); mass differential 884k
    inputs through 18 gates, **zero disagreements**, 14m50s, exemption holding its
    pin at 7+1 with 123,247 renderings still compared byte-for-byte and all three
    deviations reached; 20k oracle all six suites, **zero failures**, 25m59s. Both
    long gates were re-run from scratch after the comma landed rather than
    trusting the earlier pass.
  - Also corrected: `render.ml`'s own header still claimed its strings "mirror
    the JS renderer exactly" and are a byte-exact contract. False after three
    deliberate deviations, and it would have told the next reader the reference
    still governs English here.

- **5.3 first pass — the numerical layer asserts a wrong verdict. Reported, not
  fixed; the change is verdict semantics and that is Kyle's call.**
  - **The defect.** `check_argument` routes any nonzero level to
    `numerical_decision` and then does `verdict = (if d.n_valid then Valid else
    Invalid)`. There is **no `Unknown` branch on the numerical path**, so every
    inference the three additive conditions cannot derive is positively asserted
    invalid. Pratt-Hartmann 2009/2013 prove no finite syllogistic rule set is
    complete here, so those inferences must exist — and the incompleteness
    surfaces as a **false `Invalid`**, not as an abstention. The rest of the
    engine respects that boundary; `Unknown ≠ Invalid` is documented in the 3.1
    interface for exactly this reason.
  - **Witness, run against the engine:** `+S^2+P ; +S^2+Q ⊢ +P+Q` — "most S are
    P", "most S are Q", therefore "some P is Q" — comes back **`Invalid`**,
    method `numerical`. Valid on our own stated reading of `^2` (most): two
    strict majorities of one set must intersect, |S∩P| + |S∩Q| > |S| so
    |S∩P∩Q| > 0. Empty domain is safe rather than an existential-import trap:
    if |S| = 0 the premise is false and the argument is vacuously valid.
    Condition (ii) is what kills it — two particular premises against one
    particular conclusion, which is precisely the shape an additive rule set
    cannot see.
  - **No false `Valid` found.** Monotone shapes and the genuinely invalid
    controls (most does not convert, most is not transitive, two "many" sets need
    not meet) all came back correct. The gap looks confined to the `Invalid`
    direction — still a wrong verdict by this project's bar.
  - **Why nothing caught it, which is the more useful finding.** The semantic
    oracle **does not model quantity levels at all** — `test/semantics.ml` says
    so in as many words, and `test_oracle.ml` never mentions a level — so the six
    fuzz suites give this layer zero coverage. And the differential gate cannot
    help *by construction*: the frozen JS reference implements the same rule, so
    both engines agree on the wrong answer. **Two independent implementations
    agreeing on 884,000 inputs is strong evidence about the port and no evidence
    whatsoever about a rule they share.** Worth remembering the next time the
    884k number is quoted as general assurance. The only thing that has ever
    checked this layer against meaning is five hand-verified paper cases.
  - **Options put to Kyle:** (a) return `Unknown` instead of `Invalid` on
    numerical non-derivability — safe, honest, costs the layer its ability to
    assert invalidity; (b) decide it algorithmically, since `Sat(Syl+Num)` is
    only NP-complete and integer reasoning gives real verdicts instead of rules
    that provably cannot be complete; (c) document and leave, which the
    correctness bar rules out. Recommended (a) now, (b) only if 4.6 shows
    most/many/few actually occur in real regulatory text.
  - **Owed either way and cheap:** a semantics for level 2. Strict majority is
    unambiguous, so the fuzz suites can cover `^2` even while `^1` and `^3` stay
    unmodelled for want of a threshold. That is what would have caught this.
  - No code changed. `dune test` untouched and green.

- **5.3(a) done — the numerical layer abstains instead of asserting invalidity.**
  Kyle's call after the finding was reported. One line in `decide.ml`:
  `verdict = (if d.n_valid then Valid else Unknown)`.
  - **What it cost, deliberately.** Three paper cases and one verify case that
    the literature presents as *invalid* now come back `unknown` (Tables 10 and
    11, att-3). The layer can certify validity and can no longer deny it. Those
    tests were **retargeted at the decision record** rather than weakened — the
    three conditions must still fail for exactly the paper's reasons, so the
    rule is as tested as it ever was; we have only stopped drawing an unlicensed
    conclusion from it. The book's verdict now lives in each test's name.
  - **Correction to the finding as first reported.** I said condition (ii) alone
    rejected `+S^2+P ; +S^2+Q ⊢ +P+Q`. Conditions (i) and (ii) both fail: the
    shared subject S appears in each premise and in neither side of the
    conclusion, so it never cancels. The additive algebra cannot express the
    inference at all. The witness is now a pinned test.
  - **The differential normalizes rather than exempts**, which is strictly
    better: our `Unknown` is mapped back to the reference's `invalid` for the
    verdict field only, so the **entire decision record** — three conditions,
    both particular counts, carried and conclusion levels — is still compared
    byte-for-byte. 62,880 normalizations in the mass run, all with matching
    records, so the rule is provably unchanged and only the conclusion is weaker.
  - Gates: `dune test` green, mass differential 884k inputs / 18 gates / **zero
    disagreements** / 19m36s, 20k oracle six suites / **zero failures** / 37m59s.

- **4.10 done, and the first attempt at its re-run did not count.**
  - **The prompt change**: relation names must be verb stems even when the
    English nominalizes them ("the holder of a permit" → `Hold`, never
    `Holder`), because the renderer puts the relation name where a verb goes and
    cannot tell a noun from a verb. Readability, not soundness — a term name is
    opaque to the engine.
  - **Result: unchanged, and one problem cleared.** Sonnet 99%, GPT 99%, Kimi
    100%; zero unparseable in 273 attempts, zero missing, 30/30 declines, 24/24
    argument verdicts, $0.05. GPT's `b08` over-refusal is gone without being
    targeted; Sonnet lost one item. One item each way is noise at this size and
    is reported as unchanged. **Neither remaining failure involves a relation
    name**, so the guideline is untested here — its real test is 4.6.
  - **Both failures are decomposition choices, not meaning inversions.** `e02`
    decomposed "person under eighteen" into a compound where the gold kept a
    quoted term; `e07` did the reverse with "non-resident". Worth carrying into
    10.2: "more analytic than our gold" is a different failure from "wrong".
  - **The first attempt reported Kimi 100% (71/71)** — twenty sentences short —
    with a clean summary and exit 0. Three defects, all fixed:
    **(1)** 4.9's fix was in the wrong layer. The empty-body check went into
    `call_once`, inside the retry loop, but `parse_response` still ran *outside*
    it, so every other unreadable 200 stayed fatal on the first attempt. Now
    inside the loop.
    **(2)** A failed batch tallied nothing, not even `missing`. **Third
    occurrence this session of the same shape — a measurement degrading quietly
    instead of failing.** It now counts them and a run with any missing slot
    declares itself not a measurement and exits non-zero.
    **(3)** Found by the new test rather than in the wild: `index 0` on an empty
    `choices` array raises `Undefined`, not `Type_error`, so it escaped
    `parse_response` uncaught and would have killed the process.
  - **Open, not solved:** what the provider actually returned. The old message
    discarded the payload; an empty body was ruled out by probing yojson
    directly. Messages now carry byte count and first 300 bytes.

- **CLI done (`bin/tfl_cli.ml`, pulled ahead from 11.4).** JSON in, JSON out,
  one object per line; `check`, `parse`, `render`. It never crashes and never
  exits non-zero on bad input — a line protocol loses **every queued request
  behind** a crash, not just the one that caused it, so the test interleaves
  garbage with real work and counts replies (14 checks). The taxonomy class
  survives to the JSON, which is what makes 4.6's coverage measurable from
  outside the engine, and both of today's engine changes surface correctly
  through the boundary. One harness bug worth remembering: `Unix.pipe` is not
  close-on-exec by default, so the child inherited its own stdin write end and
  never saw EOF — the test hung until `~cloexec:true`.

- **4.6 done — real-text coverage is 5%, and it reorders the project.**
  Full result in `docs/coverage-report-2026-08-02.md`; scope consequences in
  PLAN's second 2026-08-02 amendment. Three samples, three pre-registered
  protocols, **three wrong predictions, all recorded wrong.**
  - **Normative regulation 5%** (3/60 strict, 7/60 ambient-deontic) against a
    predicted 25–45%. **Definitions sections 25%** (5/20) and **standards of
    identity 3%** (1/30), both predicted 35–60%.
  - **46 of 60 normative sentences are blocked more than once**, which is the
    finding that matters. Blockers: multi-clause 65%, deontic 48%,
    cross-reference 35%, tense 27%, arithmetic 25%, not-a-proposition 18%,
    defeasible 7%.
  - **Sentence splitting — the cheap lever this plan pre-authorised — buys three
    points**, 5% to 8%. It is aimed at the most common blocker and is still
    nearly worthless, because the sentences it fixes are usually deontic too.
    That is the practical lesson of labelling every blocker instead of one.
  - **Defeasibility is the rarest blocker.** The field treats exceptions as the
    hard problem of legal formalization; here they block 7% of normative
    sentences and 0% of standards of identity, while arithmetic and
    cross-reference block three to five times as much. Phase 7's deferral was
    right for the wrong reason.
  - **"Definitional" was the wrong genre cut.** Definitions sections reach 5x the
    normative baseline with the corpus held constant — genre does matter — but
    standards of identity are definitions too and came back *worse than
    obligations*, because they define numerically ("Cream contains not less than
    18 percent milkfat"; arithmetic blocks 47% of them, the highest single
    blocker measured anywhere in this project). What the six tractable sentences
    share is that all are **naming or class-inclusion** statements: the fragment
    fits taxonomy, not description, quantification or obligation.
  - **Taxonomy is not the new product**, and I proposed it before thinking it
    through. Description logic is purpose-built for subsumption, standardised and
    tooled, and does 294k SNOMED concepts in six seconds. 6.2 stays a tool
    feature with no paper claim.
  - **The correction that actually matters to how the project is run:** I had
    been treating coverage as load-bearing for the whole project. It is
    load-bearing for exactly one framing — point it at a regulation and verify
    decisions — which is now dead. **Phase 9 and 6.1 never depended on it**, and
    both survive untouched.
  - **Method notes worth keeping.** No upper length bound on candidates, on
    purpose: dropping long sentences would have deleted the evidence for the
    dominant blocker and inflated coverage by exactly the amount that matters.
    Genre selected at the section level, never by sentence. Raw XML parsed from
    primary source, never through a summariser. 7 CFR 273 contributed nothing to
    the definitions sample because it has no section headed "Definitions" —
    recorded rather than repaired, because adding a source after seeing a zero is
    the adjustment a pre-registered protocol exists to prevent.
  - `bench/cfr.ml` holds the shared extraction so the samples cannot drift apart
    through a reimplementation; `sample_real` regenerates byte-identical after
    the refactor.

## 2026-08-08

- **Deep-review decision persisted as a bounded five-phase go/no plan.** The former
  regulatory-verification roadmap is superseded. The regulatory product, router,
  policybench, coverage chasing, missing-premise build, and broad packaging work are
  unscheduled. The OCaml engine remains worth a narrow research/teaching release. Before
  any further paper work, the project must complete: primary-source priority audit;
  formula-backed re-audit of the nine accepted regulatory records with an independent
  second human annotator; matched deterministic FOL verbalizer and counterbalanced study
  design; short surviving-claim register; and a task-coherence pilot with an explicit
  paper go/no decision.

- **Gate A done — the missing-premise novelty claim is refuted by the canonical book.**
  Sommers and Englebretsen, *An Invitation to Formal Reasoning* (2000), Chapter 5,
  §3, pp. 118–122 was read from a local primary copy. On pp. 119–120 the authors
  introduce an unknown signed missing premise, place it in the validity equation, and
  isolate it by subtracting the stated premise from the conclusion. On pp. 120–121 they
  solve a two-missing-premise case by reducing the equation and enumerating candidate
  pairs. This occupies the exact broad idea formerly described here as unpublished and
  closed-form where others must search.
  - **Disposition:** Phase 6.1 is cancelled. A multiplicity-aware OCaml implementation
    could be useful engineering or a narrower formal generalization, but there is no
    priority evidence strong enough to justify building it. It must also never be sold as
    the real-world reason for an eligibility denial: it supplies a proposition sufficient
    for derivation, not evidence that the proposition is true or relevant.
  - Evidence and source provenance:
    `docs/missing-premise-priority-audit-2026-08-08.md`. PLAN, README, the literature
    synthesis, the original sweep, coverage report, scope notes, and related-work notes
    were synchronized. No code or data changed, so no engine test was required.

- **Gate B first pass locked; the independent-human gate remains open.** The nine original
  strict accepts are frozen and enumerated in `data/fidelity/real/audit-pass-1.jsonl` rather
  than overwriting either pre-registered label file. Seven now have exact canonical TFL
  formulas and engine-generated readings; two are provisionally rejected:
  - `d03`: regulatory `means` is exhaustive, while the formula formerly embedded in its
    note states only that every nonmedical source is a non-medical source of evidence. The
    converse needs a second proposition, outside the one-proposition contract.
  - `d47`: “It” refers to the sieve introduced by the preceding sentence. A primed or
    starred term creates a constant but does not bind that antecedent; the engine's pinned
    no-anaphora policy makes this record out of fragment.
  - Provisional sensitivity: **7/110** raw versus the frozen 9/110, and **6/107** after
    removing all three exact duplicate pairs versus the frozen 8/107. `r41`/`d11` remains
    duplicated and receives one identical formula. `r25` and `d05` remain in but are
    explicitly marked convention-dependent because fixed singular descriptions are an
    engineering convention, not a sourced description theory.
  - The standalone packet `data/fidelity/real/SECOND-ANNOTATOR-PACKET.md` exposes no first-
    pass labels or formulas. Phase B cannot complete, and Phase C cannot start, until an
    independent human returns and signs that packet. The focused verifier reports 7/7
    checks passed; it pins the population, source text, parses, renderings, duplicate, and
    both raw/de-duplicated counts, and prevents any first-pass formula from leaking into
    the independent packet.

- **Gate B's independent-human packet now has a participant-facing offline form.**
  `data/fidelity/real/INDEPENDENT-ANNOTATION.html` presents the same nine blinded rows with
  conditional formula/blocker fields, live progress, completeness validation, a signed
  independence confirmation, draft save/load, and a versioned JSON export. It is one file
  with no dependency, server, account, network request, or browser storage. A newly opened
  copy starts blank, and answers are never embedded into the HTML: Kyle can try the form
  without his answers travelling in the untouched file sent to the independent annotator.
  Headless Chrome rendered all nine cards and the export control; embedded JSON and
  JavaScript syntax checks passed. The focused audit verifier is now **9/9**, additionally
  pinning exact HTML item multiplicity, absence of first-pass formulas, offline-only
  behavior, and the response schema marker.

## 2026-12-19

- **Renamed Dualithor to Term Logibra.** The package changes from `dualithor`
  to `logibra`, with public libraries `logibra.tfl` and `logibra.verify`.
  Clients must replace the `dualithor` engine with `logibra-engine` and
  `dualithor-runtime-0.1` with `logibra-runtime-0.1`. This pre-1.0 change
  has no compatibility alias. TFL, `.tfl`, `Tfl`, the human `tfl` command,
  its CLI and REPL schemas, and the logic remain unchanged. Package metadata
  targets `kserrec/logibra`. The GitHub move from `kserrec/dualithor`, the
  checkout move and the local project context migration are complete.
- **Verified the moved checkout at `eb8a9f8`.** The clean build on OCaml 4.14.5,
  both opam manifest checks and all 118 conformance, runtime, file and command
  checks passed. The locked installation added only Dune and Yojson as
  dependencies. Outside the checkout, both commands resolved to the new switch.
  Successful and failed compilations differed from the previous installation
  only in the schema label. Legacy parsing, file checks and the interactive
  session returned identical records. The previous package and pin were removed
  after verification. Graphify and Glossabet were refreshed at the new root.

### Step 6.1

- Adopted the revised roadmap on `next` at `2aefbe4`, preserving Phase 5S and
  the completed rename. The next item after this repair is 6.2, the separate
  singleton coverage error.
- Before the repair, `±s*+(R−A+B)` and `±s*+(R−A+(Q+B))` in either orientation
  gave `valid` and `yes` by indirect proof for `+B+B`, and `inconsistent` when
  combined with `−B−B`. A one-element domain with empty A, B and relations
  refutes the argument. The witness walk skipped the universal but continued
  into its scope. Refutation then added an unconditional `+B+B'` anchor.
- The OCaml walk now leaves the entire suffix under a general universal
  untouched. A nested universal affects only its own list. Fixed references
  always denote, and earlier witnesses remain available. No change to the
  work limits, the refutation procedure or the frozen JavaScript engine.
- Retested the same inputs through the built JSON-lines engine. Checks and
  queries reach the 8,000,000-node limit (`resource_limit`). Consistency
  reports `undetermined` without evidence. At 60 lines both internal searches
  return unknown with no proof. Both `±s*+(R+A+B)` and `±s*+(R−A+B)` with
  `+A+A` retain a direct proof at the default 400 lines.
- Enumerated all input models of sizes 0–2 for seven witness rewrites.
  All 135,900 satisfying models admitted assignments to the fresh names
  preserving the old interpretations and satisfying the rewrite and every
  anchor together. A separate two-element model requires a different B for
  each A. The regressions also cover name collisions and nested scope.
- The original full-record comparison exposed the same scope error on
  generated arguments and consistency checks at seeds `66492573` and
  `240651674`. Both were reproduced and replayed. In the first, even
  `+A+(Lov−A+B)` with `−B−B` gives the reference an unsafe B anchor.
  A exists here, so a B must exist, but one fixed B need not work for all A's.
  The second places the dependent object in `(R+(Lov−C+C))`, where C may
  be empty.
- The [test-only replay](test/witness_replay.js) uses the public operations of
  the frozen engine. A disagreement must reproduce both original records.
  Double negation hides dependent objects from the reference's witness walk,
  then disappears in canonicalization. The replay checks canonical identity,
  preserves the absolute size and line limits and compares complete proofs.
  Fixed cases cover four one-element counterexamples (including a counterclaim
  and a replay with exactly zero remaining size allowance),
  one unsafe consistency proof and three matching nearby proofs. Deliberately
  replacing the expected result with null fails the comparison.
- OCaml 4.14.5 build passed. Ran all 31 permitted Dune test executables,
  including 32 relational tests, 17 public runtime tests, 26 conformance
  cases and 62 literature cases. Excluded only `test_env` because it creates
  and reads a dotenv fixture. The frozen Node unit suite passed 201/201.
- `test/test_differential.exe -mass` (seed `282132813`) passed all 18 groups
  and 884,000 generated inputs. The 604-string corpus gave 2,374 checks with
  no disagreement. The two generated scope differences concerned the same
  `±x'+(Lov₂₁₃−B+C)` with `−C−C`. The old engine contradicted the latter
  and refuted the pair using `+C+C'`. Both differences passed full replay.
  The separate JavaScript model evaluator confirmed that a single individual
  with B, C and Lov empty satisfies both lines. Rechecked every recorded
  difference and the fixed cases with the final size-cutoff assertion.
- `test/test_oracle.exe -n 20000` completed all seven suites in 2,506.2 seconds
  with zero failures. The original indirect suite found 3,912 refutations.
  Of these, 3,670 were exhaustive through size three and 242 used sampling.
  The added mixed-quantity two-object suite found 3,642 refutations, all
  exhaustive through size two. Neither indirect suite had a refusal or
  unmodeled input. The new generator uses one ternary relation with atomic
  head, including in nested terms. These finite checks leave larger models
  and other vocabularies open.
- Independent review caught the randomized comparison issue, clarified the
  fixed-subject converse in the mechanics appendix and identified the
  zero-allowance replay case. The final review confirmed the scope walk
  and integer size cutoff. The replay now checks that cutoff explicitly.

## 2026-12-20

### Step 6.2

- Replayed the three requests in [finding B](PLAN.md#findings-at-the-review-commit)
  against the built engine. The old closure proved each witness possible in
  isolation and overlooked that three incompatible witnesses had to share two
  singleton names. It returned `invalid`, complete `unknown`, and complete
  `consistent`.
- The [revised closure](lib/tfl/decide.ml) checks a construction with one
  individual per remaining point. Every point has to admit the simultaneous
  absence of all names it does not own. The [argument for this
  test](docs/core-language.md#81-atomic-categorical-pz-decision) covers empty
  domains and coincident names. When this construction fails and no clash was
  proved, the decision stays open until Step 6.4.
- B now returns `unknown`, incomplete `unknown`, and `undetermined` with no
  evidence. The query and consistency records report `singleton-choices`.
  Both human and JSON queries exit with status 3. Checked both directions,
  aliases, transitive coverage, primes, renaming, permutations, two distinct
  unconstrained names, and the third-person countermodel without coverage.
- OCaml 4.14.5 build, all 31 permitted Dune test executables and 201 Node
  unit tests passed. Only `test_env` was excluded because it creates and
  reads a dotenv fixture. The 26 conformance and 62 literature cases passed.
- `test/test_differential.exe -mass` (seed `17572645`) passed all 18 groups,
  884,000 generated inputs. Among them 642 arguments abstained where the
  frozen engine reported invalid. The comparison accepts only a P/Z abstention
  with no evidence and a coupled counterclaim. No generated consistency
  record differed or witness-scope replay was needed. The 604-string corpus
  gave 2,374 checks with no disagreement.
- Independent review found the random consistency generator cannot produce
  complemented subjects that force a choice of names. Both fixed comparisons
  now use the same helpers as the generated ones. The covered case must
  register one argument and one consistency difference, while the control
  without coverage must register neither. The rerun passed all 18 groups
  (seed `535105367`). Added a complete consistency control for two names
  forced to differ and reran all 20 runtime checks.
- A second reviewer found a numerical query with a coupled secondary P/Z
  attempt. On `−(−a*)+b*`, query `+P^2+P` now keeps the
  `numerical-rule-set` reason. Its level-zero counterpart still reports
  `singleton-choices`. This metadata correction passed 21 runtime, 43 CLI,
  27 command and 26 conformance checks and independent review. The first
  extra suite run received SIGTERM. The unchanged rerun passed all 31
  permitted Dune executables and all 201 Node tests. The numerical
  fallback itself remains in Step 6.5.
- `test/test_oracle.exe -n 20000` passed all seven suites in 2,725.3 seconds.
  Of 20,000 categorical arguments 5,111 were valid, one was undecided with
  a countermodel through size four, and the others were invalid. The
  original indirect suite checked 3,912 refutations, 3,670 exhaustively
  through size three and 242 by sampling. The mixed-quantity suite checked
  3,642 refutations exhaustively through size two. Neither suite refused
  a case. These bounded results do not prove general completeness.

### Security audit after Step 6.2

- Reviewed the guarded OCaml operations, file and terminal boundaries,
  CI and install manifest, dependency lock, history and the offline research
  tools. See [the security record](SECURITY.md#audit-history) for scope.
  Both opam manifests passed lint. The lock and CI use OCaml 4.14.5.
  Corrected the previous compiler and source-pin descriptions. No package
  versions or installed dependencies changed.
- An offline probe showed that HTTP 401, 429 and 502 messages echoed a
  sample newline, tab and escape byte. Three malformed or error envelopes
  also included the sample text. None of the six messages echoed it after
  the change. No credentials, live requests, paid runs or historical
  measurements were used.
- The optional translation client now retains up to 1 MiB of response
  body per attempt. Overflow is fatal even when draining fails. An old
  oversized cached reply fails before allocating its contents or initiating
  a replacement call. This protects development tools outside the normal
  install. The human command's existing field escaping moved into a
  shared private module.
- Review caught loss of valid TFL during report escaping. The new `got-v2`
  header distinguishes reversible fields from legacy literal fields. The
  round trip covers controls, Unicode and literal backslashes. Missing
  verdicts can still flag a translation for review. The acceptance run now
  requires a full batch, both known IDs graded wrong, and explicit flags
  for each. A correct translation flagged by the judge is a false positive.
- Built the changes in isolation and ran all 31 permitted Dune test
  executables (excluding only the dotenv fixture) plus 201 Node tests.
  The final grading guard passed 17 back-check, 72 client and 12
  translation checks. All were offline.

### Step 6.3

- Added a test-only [exhaustive evaluator](test/atomic_reference.ml) and
  [proof of the bound](docs/core-language.md#small-model-bound-for-unary-literals).
  It takes parsed syntax, assigns each name independently, and evaluates
  membership and the truth of the original goal directly. Explicit
  vocabulary can keep an otherwise unused name denoting. No production
  code or frozen JavaScript changed.
- With the cover, B gave four satisfying premise models out of 4,740
  interpretations through size four. Adding the denied goal gave zero
  out of 30,340 through size five. A total cap of 30,339 refused the
  latter run. Without coverage the argument gave 12 countermodels among
  85 interpretations through size three, all requiring three individuals.
  Both A variants were unmodeled. The empty-domain separator, coincidence
  of two out of three names, goal-only names, integer overflow and cap
  recovery passed. No exact run sampled.
- The 12 reference tests include 19,584 comparisons against
  `Semantics.eval_prop` (288 signed forms on all 68 interpretations of
  two names and two predicates through size two). The general evaluator
  passed its nine anchors and four comparison groups. All 27 decision
  tests, 21 runtime tests and 26 conformance cases passed. OCaml 4.14.5
  build passed. The production inference gates were unchanged.

### Step 6.4

- [Atomic closure](lib/tfl/decide.ml) now returns satisfying assignments
  or a refutation. A witness that must share a name is joined in turn to
  each possible owner. Each join removes a point. A full tree of closed
  cases gives [joint evidence](docs/runtime-api.md#operations-and-records).
  The three requests in B now give `valid`, complete `yes` and complete
  `inconsistent`. Asking the opposing question gives complete `no`.
- The default 8,000,000 work units include implication checks and branching.
  Both directions of a query share the budget. So do closure and any
  follow-up proof of a local inconsistency. The optional cancellation
  display retains its own limit. Fourteen auxiliary witnesses followed by
  three incompatible ones under two-name coverage gave `resource_limit`.
  The same process answered the next request normally.
- The [joint tests](test/test_joint.ml) checked all 64 ordered triples of
  signed X/Y witnesses under two-name coverage, also in reverse premise
  order. Forty triples fit and 24 closed. The tests evaluated returned
  assignments against the original facts and independently replayed B's
  refutation. A separate offline comparison used 68 interpretations up to
  renaming individuals under a fixed two-name cover, with two additional
  names and two predicates. All 4,000 generated arguments agreed (1,256
  valid, 2,744 invalid), including a second pass with reversed premises.
- Review found that the new P/Z proof could also authorize a numerical
  `no` after losing the goal's level. The query now rejects support from
  a different method. Preventing the unwarranted attempt itself is Step 6.5.
  Review also caught a fresh budget for a second proof and a missing rule
  for reconstructing point numbers. Both are addressed above and in the
  [procedure](docs/port-spec.md#11-the-categorical-decision-pz-via-closure).
- Refactored point collection and forced merges in the decision module.
  The inferred OCaml interface and 1,215 serialized query and consistency
  responses compared byte for byte before and after that refactor. Focused
  decision, joint, program, CLI, conformance and runtime checks passed.
- The first two differential runs exceeded the independent reference's
  million-model cap. The reduced cases needed 6,650,692 and 1,030,980
  interpretations at the original bound, with zero counterexamples in
  full offline enumerations. The comparison now tests all predicate
  assignments at an unnamed point first. Only when every one is impossible
  can it use the name count as the bound. The same cap pays for that test.
  For a negative answer it evaluates the program together with the original
  question, without using the engine's negation rule.
- Replaying both seeds (`280067573`, `101057671`) passed all 18 groups
  of `test/test_differential.exe -mass` with 884,000 generated inputs
  per run. The replays independently confirmed 3 and 10 generated joint
  refutations and rechecked 6 and 2 witness-scope differences. Each
  also checked five fixed singleton divergences, five controls and the
  604-string corpus with 2,374 comparisons and zero disagreements.
- OCaml 4.14.5 build, 33 Dune test executables and all 201 Node unit tests
  passed. Only `test_env` was excluded because it reads dotenv fixtures.
  No changes to the frozen JavaScript reference.
- Both `test/test_oracle.exe -n 20000` runs passed all seven suites
  (2,868.1 and 2,756.0 seconds). All 20,000 categorical results agreed
  through size four, 5,111 valid. The additional full-bound census covered
  19,044 cases and refused 956 over cap. Of 3,912 indirect proofs, 3,670
  were checked exhaustively through size three and 242 by sampling.
  The two-object suite checked all 3,642 proofs through size two. Neither
  indirect suite refused a case.

### Step 6.5

- The numerical procedure first checks the original question. On a miss,
  [Program.query_prop](lib/tfl/program.ml) now stops before constructing a
  contradictory if the question carries any nonzero level. Checking an
  ordinary denial under the same numerical procedure is still possible
  when only premises have levels. A generated wild subject prevents that
  second check. Explicit unsupported inputs still give fragment errors.
  No parser, numerical rule or representation changed.
- With one work unit the previous version tried P/Z after missing
  `+S²+P` over `−S−P` and exhausted the budget. The result now stays
  numerical and incomplete, with `unknown` and no support. The previous
  fallback also introduced `±A*+V` for `−V−A*` over `+V²+A*`, causing
  a fragment error. Both focused tests failed before the guard and passed
  after it. The original quantity remains in `query.tfl`. The legacy
  `canonical` field is still level-less.
- Review identified a same-method case. On `+A²+V*`, the previous code
  answered `no` to `+V*²−A` by proving `+A+V*`. Reproduced on the
  previous revision with a starred and a primed name. Both now abstain.
  For `+V*−A` the ordinary denial is supported and still gives `no`.
- The frozen reference never retries after numerical abstention. For
  `−E+H` over `+C³−H` and `−C+E`, the OCaml answer remains incomplete
  `no`. The denial `+E−H` matches the coefficient sum, one particular
  premise and level zero. The differential check compares the complete
  support record with the reference's direct check of that denial. Four
  nearby queries agree, including the quantified miss and ordinary P/Z
  refutation over `−S−P`.
- OCaml 4.14.5 build, all 33 permitted Dune executables and 201 Node
  tests passed three times. Only the dotenv fixture test was excluded.
  A temporary installation passed six checks three times outside the
  checkout. The installed user commands were left in place.
- All seven suites of `test/test_oracle.exe -n 20000` passed in 2,321
  seconds. The exact unary census reached the full bound on 19,044 cases
  and refused 956 above its additional cap. All 20,000 agreed through size
  four. The first indirect suite checked 3,670 exhaustively and 242 by
  sampling. The two-object suite checked all 3,642 exhaustively through
  size two. Neither models numerical quantities. Three 884,000-input
  `test/test_differential.exe -mass` runs passed (seeds `147816653`,
  `321345503`, `4699740`). Each confirmed six generated joint proofs
  and replayed respectively five, three and three scope differences.

### Step 6.6

- Added [versioned source and capability tables](docs/ordinary-tfl.md).
  Verified the edition's printed section map against the publisher
  preview, checked two primary articles and marked the unavailable full
  book chapters explicitly. Proposed profile selection adds no parser
  syntax, command options or dependencies.
- Probed 41 cases against the Step 6.5 temporary installation. The
  one-world table gives the row `+a` for both `+a+a` and `−(−a)+a`,
  while the class argument is invalid. Confirmed the guarded role swap,
  explicit anchor, whole-statement example, compound projection and
  two resource refusals. Reconciled descriptions of operation order,
  first support, evidence, incompleteness and refusals.
- Enumerated all 256 choices for two readers and two books independently
  of the engine. Separate claims held in 81 cases, a shared witness per
  reader in 49, a global witness in 31 and keeping every chosen book
  with nonempty choices in 25. The intended rule entails a shared book
  for Ada in all 49 cases and either particular named book in only 28.
- Two more equivalence probes confirmed that quoted `"a*"` and `"aö"`
  pass the legacy truth-table test. On nine copies of `−A−B` with
  `+X+Y`, `+U+V`, `+A+B` the closure found the clash but exhausted
  the optional cancellation budget. Moving `+A+B` first produced a
  cancellation with the same verdict. Corrected the shared-budget
  description in the reference and source comment.
- The description check also exposed a level being lost inside a requested
  term. Recorded Step 6.6a before changing any inference code. This pass
  changed documentation and one source comment only.

### Step 6.6a

- Before the repair, describing `[+C²+P]` on `−[+C+P]+A` returned
  the level-zero fact. Validation allowed a quantified proposition
  inside brackets and canonical lookup then lost the level. The program
  now checks the full requested term before constructing its key.
  No parser, ordinary description rule or numerical procedure changed.
- Three tests failed before the guard. The focused rerun passed 15
  numerical, 24 runtime, 52 process, 26 program, 27 human command and
  26 conformance checks. Cases include a complement, a compound, a
  relation and nested brackets. A one-unit budget distinguishes early
  refusal from searching. The reported span counts Unicode code points.
  The following request returns the original fact and its proof. A file
  probe gave status 2 for the unsupported term and 3 for the supported
  but non-exhaustive description. Review clarified the error inventory.
- OCaml 4.14.5 build, 33 permitted Dune executables and 201 Node tests
  passed. The dotenv fixture was excluded. The 884,000-input comparison
  (seed `476878885`) passed all 18 groups. It also checks one fixed
  difference with the frozen engine and one ordinary agreement for
  description, four generated joint proofs and five scope differences.
- The 20,000-iteration oracle passed all seven suites in 2,085.7 seconds.
  All categorical cases agreed through size four. The additional full-bound
  check reached 19,044 and refused 956. Of 3,912 indirect proofs, 3,670
  were checked exhaustively and 242 by sampling. All 3,642 two-object
  proofs were checked exhaustively through size two. Neither suite
  refused a case. The model oracle itself does not interpret levels.

### Test audit after Step 6.5

- [Full test audit](docs/test-audit-2026-12-20.md), including per-suite
  timings, independent repetitions and mutation results. Across three
  runs of the 33 permitted Dune executables and the JavaScript unit
  suite there were no intermittent failures. Both long OCaml model
  runs, three full differential runs and two frozen JavaScript model
  runs passed. The frozen source hashes matched.
- Seventeen of twenty one-at-a-time changes in an isolated copy were
  caught at first. Two weak assertions missed three regressions. The
  revised CLI check follows all branches of the serialized proof. The
  file test now distinguishes byte width from code-point columns on
  the line containing a malformed sequence. All three regressions were
  caught on replay, including against Step 6.6a. No tests were removed.
  No executable behavior changed.

### Step 6.7

- Defined [logibra-answer-0.1](docs/database-answers.md) for a checked
  ground question. Restrict all atoms to the compiled vocabulary. A new
  individual could remove the empty model. Refusing fresh predicates
  also makes a misspelled predicate detectable. No existing operation,
  syntax, argument rule or schema changed.
- The [policy](lib/tfl/answer_policy.ml) retains evidence and orders the
  three checks. Four test groups passed, covering every completed pair,
  a premise conflict with neither side called, 20 interrupted paths and
  eight cases evaluated independently through their finite bounds. This
  includes the coupled singleton example. The test oracle evaluates Q
  itself in each model. Also passed 14 reference, 26 program and 24 runtime
  checks. No existing inference behavior changed.

### Step 6.8

- Split the runtime from the command work in 6.8a before implementation.
  [Runtime.ask](docs/runtime-api.md#checked-ground-questions) fixes all
  atom identities at compile time. It rejects new symbols and unsupported
  mixtures. It shares P/Z search with the inherited operations, keeps
  the closing point number and skips the legacy cancellation display.
  [Atomic](lib/tfl/atomic.ml) evaluates the original formulas on every
  returned model. The checked answer has its own version. Existing commands
  and the legacy query still have their original contracts.
- Seven [runtime test groups](test/test_ask.ml) passed, including three
  exhaustive 36 × 36 grids of signed premises and questions. Independent
  checks cover decisions, the actual models, empty rows, identity, quoting,
  primed names, complement, statement spans, work and recovery. Separate
  probes accepted a 65,536-byte question and 64 nested complements. One
  byte or level more was refused. A 1,024-statement case exhausted search
  and 1,025 statements exceeded the compiler limit.
- In a separate seeded comparison (`680912`), picked one to four premises
  and a question using only their atoms, with up to three nested complements,
  starred and primed names, quoted stars and Unicode. The reference initially
  refused 325 checks at 100,000 interpretations. Replaying all inputs with
  only the reference ceiling raised to 1,200,000 gave 193,366,726
  interpretations across 20,000 cases. All agreed through their bounds,
  with 4,212 yes, 4,197 no, 6,060 open and 5,531 conflicts. No sampled
  models or refusals on replay. No relation, compound or level is covered.
- [Workload](docs/database-answers.md#acceptance-workload) in source order,
  on OCaml 4.14.5. CPU times are means of 500 calls on an already compiled
  program. Evidence counts use model rows or refutation nodes for K,
  then the positive and negative checks. The three invalid inputs returned
  the expected diagnostics without evidence in 1.3–2.0 µs. On case 1
  the budget used 2,642 units of preparation, then 221, 36 and 242.
  Stopping at 2,642, 2,863, 2,899 or 3,140 yielded only `resource_limit`.
  The original result returned on retry. These are development measurements.

| Case | Answer | Evidence | Work | CPU µs |
|---:|---|---|---:|---:|
| 1 | yes | 1 row, 1 node, 1 row | 3,141 | 32.4 |
| 2 | no | 1 row, 1 row, 1 node | 3,151 | 32.3 |
| 3 | open | 1 row, 1 row, 1 row | 3,369 | 39.3 |
| 4 | open | 0 rows, 0 rows, 1 row | 2,749 | 16.7 |
| 5 | no | 0 rows, 0 rows, 1 node | 2,531 | 17.6 |
| 6 | conflict | 1 node | 2,597 | 10.2 |
| 7 | conflict | 1 node | 2,545 | 10.5 |
| 8 | yes | 2 rows, 11 nodes, 2 rows | 7,413 | 242.0 |

- Build, 35 permitted OCaml executables and 201 Node checks passed.
  The dotenv fixture was excluded. The full 884,000-input differential
  gate (seed `91896277`) passed 18 groups and the 604-string corpus.
  It confirmed five generated joint proofs and one generated scope
  difference in addition to the fixed controls.
- All seven 20,000-iteration oracle suites passed in 1,797.4 seconds.
  Categorical agreement through size four, with 19,044 full-bound checks
  and 956 over the additional cap. Of 3,912 indirect proofs, 3,670 were
  exhaustive through size three and 242 sampled. All 3,642 two-object
  proofs were exhaustive through size two. Neither proof suite refused a case.

### Step 6.8a

- Connected `ask` to [logibra-engine](docs/runtime-api.md#checked-answer-records),
  [tfl and its REPL](docs/command-line.md#ask). Each renders the runtime
  answer. Legacy `query` and the three outer schemas keep their contracts.
  A checked conflict gets status 5, distinct from positive support,
  logical non-entailment and input errors.
- Installed to an isolated Dune prefix and ran from outside the checkout.
  Compared engine, command and REPL records across 14 requests. All eight
  decisions and four refusals in the [workload](docs/database-answers.md#acceptance-workload)
  matched. The eight checked objects were 435–1,021 bytes before adding
  provenance. With 110 tautologies and one stated fact, the model of
  K and a positive proof fit but checking the opposite claim exhausted
  the remaining work. No verdict escaped. A different question on that
  same REPL program and the original positive engine request succeeded.
- [Security review](SECURITY.md#audit-history) found malformed UTF-8 could
  match a valid quoted name in memory. The previous file guard and response
  escaping did not protect argument decoding. Four regression groups
  failed before the repair. The shared notation decoder now rejects invalid
  sequences before trimming, and the program parser collects the line
  errors. Retested the original three collisions and a valid U+FFFD through
  the installed commands. All 14 well-formed engine responses matched
  their pre-repair bytes. No inference rules or valid syntax changed.
- Passed 68 process checks, 31 command tests, eight runtime groups for
  checked answers, 15 safe-contract tests and 102,000 generated inputs.
  Independent review exposed weak tests for absent fields versus explicit
  nulls. Six isolated mutations covering both skipped checks, extra null
  answer and proof fields, text in place of a boolean, and a budget reset
  were all caught. Original file hashes and passing controls were restored.
  Clarified REPL whitespace and guard ordering after confirming both
  differences with installed commands.
- Final offline review confirmed the corrections. OCaml 4.14.5 build,
  35 permitted Dune executables and 201 Node tests passed. Excluded the
  dotenv fixture. Rechecked both command suites after tightening the
  assertions. The full comparison (seed `336882058`) passed all 18 groups
  on 884,000 generated inputs plus the 604-string corpus, confirming 12
  generated joint proofs and three generated scope differences.
- The 20,000-iteration model run passed all seven suites in 1,828.4 seconds.
  Of 20,000 categorical checks through size four, 19,044 also completed
  the full bound and 956 exceeded the additional cap. Checked 3,670
  indirect proofs exhaustively through size three and 242 by sampling.
  All 3,642 two-object proofs were exhaustive through size two.

### Step 6.9

- Added ordered occurrence IDs, text and spans to the typed and JSON
  checked answers. [Replay](docs/database-answers.md#replaying-an-atomic-answer)
  binds them to the compiled premises and the separate question.
  `Tfl.Runtime.verify_answer` accepts sufficient evidence without
  repeating search. Refutations use implication reachability. The
  verifier shares the compiler, canonical notation and direct model
  evaluator. Its work allowance is separate from inference. It checks
  the range of reported work without claiming to verify the original
  expense. Loading saved proofs remains a Phase 29 task.
- Checked the 14 installed command requests from Step 6.8a at an isolated
  prefix. The first eight decisions now occupy 795–1,592 bytes apiece,
  including statement text. The simple positive and joint proofs used
  3,725 and 8,319 work units. A separate 41-line example needed 381,892
  units to answer and 19,336 to replay. With 50,000 units only the replay
  succeeds. The 110-tautology request still refuses late and recovers.
- The permanent checks replay all 3,888 answers in the signed grid.
  Offered a leaf in 1,280 clause and witness combinations, comparing
  acceptance to enumeration. Rejected 51 alterations to a joint proof.
  Separately offered all six witness orders to 256 programs with three
  witnesses and two names, varying signs, stars, primes and coverage.
  Enumeration checked 3,892,224 interpretations. All six orders worked
  on the 48 inconsistent programs and none worked on any of the 208
  consistent ones (288 accepted of 1,536 offered).
- Two runs at seed 680912 replayed the same 20,000 generated cases in
  333.7 and 253.2 seconds, including exact enumeration of 193,366,726
  interpretations per run with no reference refusals. Both agreed on
  4,212 yes, 4,197 no, 6,060 open and 5,531 conflict. The larger
  50,000-case sample checked replay only.
- The [focused test audit](docs/test-audit-atomic.md) and independent
  review isolated missed failures in work accounting, row bounds, name
  denotation and repeated IDs. All 29 deliberate faults failed their
  tests on the final pass. All 29 restored controls passed. No product
  behavior changed during the audit.
- On OCaml 4.14.5, the build, 36 permitted OCaml test executables and
  201 JavaScript checks passed three times in total. The dotenv fixture
  was excluded. The 884,000-input comparison with seed `138229653` passed
  all 18 groups and the 604-string corpus. It confirmed ten generated joint
  proofs and one generated witness scope difference.
- All seven 20,000-iteration suites passed in 2,063.0 seconds. All
  categorical inputs agreed through size four, 19,044 also at the full
  bound and 956 over the additional cap. Of 3,912 indirect proofs, 3,670
  were exhaustive through size three and 242 sampled. The 3,642 two-object
  proofs were exhaustive through size two. Neither proof suite refused.

### Step 7A.1

- Added the [signed notation map](docs/signed-dyads.md). Checked the
  publisher's contents and the categorical and singular notation in
  Castro-Manzano and Reyes-Cárdenas. The previously identified full
  scan was unavailable. The page-level comparison remains open in the
  plan. No production code, source spelling or inference rule changed.
- Tested nested and flat parser trees and their printed forms. On all
  73 interpretations of three classes through size two, the positive
  association, double complement and inclusive union agreed with the
  set operations. Distributing a negative group into two exclusions
  changed the result in 30. Checked 16 assignments of a class and two
  names at size two, including identity and distinct denotations.
  Pinned all three satisfying rows of the statement implication example.
- Passed notation (69 unit tests and 20,000 generated round trips),
  inference (20), program (26), conformance (26), runtime (24), checked
  answers (9), replay (11) and model semantics (9 anchors and four
  differential properties).

### Step 7A.2

- Extended the [small-model proof](docs/core-language.md#extending-the-bound-to-boolean-unary-terms)
  and test reference to finite signed intersections and complements at
  level zero. The default still refuses compounds. Opting into Boolean
  evaluation visits every subterm before enumeration, even beneath
  negations and inside empty classes. Production inference is untouched.
- [New tests](test/test_boolean_reference.ml) compare the full set
  evaluator and the pointwise reference on 272 signed formulas in 228
  models, checking denial each time. Compared both directions of
  canonicalization, obversion and applicable contraposition, and each
  emitted Simp (546), Add (416) and DON (1,205) implication. The census
  visited 75,993 interpretations in all, without sampling or refusal.
- The roadmap's first projection follows. The second has a one-person
  countermodel and the advertised two-person example. The third has
  exactly two labelled countermodels through the bound. The two
  individuals each witness a different premise. Checking the same
  individual for both properties becomes valid with a reusable universal
  or a shared fixed name.
- An additional 3,000 generated problems (seed 73911, nesting through
  depth three) compared the full census, coverage optimization and
  explicit denial. Across 45,059,957 model visits and 15,331 checks of
  unnamed types, 77 bounds shrank without losing a satisfying model.
  All 1,824 returned countermodels passed direct evaluation. No cap
  refusals. Six one-at-a-time mutations to sign handling, group
  flattening, rule eligibility and intersection membership all failed
  the new suite. All restored controls passed.
- Build, 37 permitted OCaml test executables and 201 JavaScript tests
  passed on OCaml 4.14.5. The dotenv fixture remained excluded.

### Command refactor after Step 7A.2

- File and REPL requests now share evaluation, presentation and diagnostic
  labels for `ask`, `query` and `describe`. The JSON-lines command shares
  field extraction and compilation across those three operations.
- Before and after the change, 70 engine checks, 31 command tests and
  24 runtime tests passed. Compared isolated installations on 198 file
  commands, 16 REPL sessions and 108 engine requests. All output and
  diagnostic bytes and all exit codes matched, including invalid input,
  conflicts, missing files and reload. The 14-request checked workload
  and malformed UTF-8 checks passed again. No inference or test changes.

### Step 7A.3

- Split the new decision procedure, typed evidence checking and public
  adapters into separate passes before implementation. Reproduced the
  existing `check` proof and two work refusals. All three `ask` requests
  were outside the atomic profile. The [new procedure](docs/signed-terms.md)
  returns yes, open, open with models or refutations, consuming 962, 1,085
  and 3,619 units including indexing. No changes to legacy inference or
  public command selection.
- Compared every result in a 1,632-question grid and all 64 triples of
  witnesses under two-name coverage with exact enumeration. Checked
  returned models on the original inputs. The 24 triples with all three
  witness types distinct required joint refutations.
- Two runs of seed 73911 with 20,000 signed questions and 2,000 two-way
  class comparisons each agreed with enumeration. Per run, 169,870,493
  interpretations, 34,517 returned question models checked, 3,061 yes,
  3,129 no, 7,379 open, 6,431 conflict, no resource or census refusals.
- An early branch choice replaced the witness requirement with the last
  undecided atom, expanding a single split to 4,095 on a direct contradiction
  with eleven unrelated tautologies. Prioritizing required literals restores
  one split. A projection with 20 unions previously exhausted 8,000,000
  units. It now uses 28,564. At 320 unions it used 3,323,904 units, and
  at 640 it refused. No ceiling change.
- Independent review found reversing particulars did not change which
  requirement the solver visited first. A version always taking the
  first unresolved atom passed until fixed-name pairs exercised both
  universal orders. The final tests caught that mutation, always choosing
  the last atom, dropping joins, ignoring a member sign and denying only
  one outer sign. Restored controls passed. The build, 38 permitted OCaml
  executables and 201 Node tests passed on OCaml 4.14.5, excluding the
  dotenv fixture. Reran the focused suite after strengthening the test.

### Step 7A.3a

- Added [typed signed operations](docs/runtime-api.md#signed-class-operations)
  and [evidence replay](docs/signed-terms.md#independent-replay).
  Each producer calls the verifier before releasing evidence and accounts
  for the check. The verifier consumes the original terms, including a
  required truth value for the question. Replaying does not call search.
  Typed costs for the three Step 7A.3 examples were 3,981, 4,239 and
  7,132 units with source preparation and replay.
- Rechecked the Step 7A.3 generated workload with replay (seed 73911).
  No differences or refusals across 20,000 answers, 2,000 two-way
  comparisons and 169,870,493 independently enumerated interpretations.
  A second workload issued and replayed 50,000 typed questions, 50,000
  consistency checks and 50,000 equivalence reports. The question counts
  were 7,226 yes, 7,220 no, 16,024 open and 19,530 conflict. This larger
  run checked internal agreement only.
- [Test audit](docs/test-audit-signed.md) caught 19 of 23 deliberate
  faults at first and all 23 after strengthening the assertions. Fresh
  review confirmed the four repairs. All nine signed runtime groups
  passed three times along with the signed decisions and reference tests.
  All 39 permitted OCaml executables and 201 Node tests passed, excluding
  the dotenv fixture. The 322 earlier file, REPL and engine comparisons
  retained the same bytes and statuses after sharing source charging
  and error construction between the profile adapters.

### Step 7A.3b

- Added explicit signed questions, consistency and comparison to the
  [commands](docs/command-line.md#signed-class-commands) and
  [engine](docs/runtime-api.md#signed-answer-records). The existing
  operations keep their meanings. Compared an isolated source install
  against the Step 6.9 build on 198 file commands, 16 interactive
  sessions and 108 engine requests. Bytes and statuses matched on
  this workload. Help and the command lists now include the new names.
- From outside the checkout all three interfaces agreed on 17 questions,
  four consistency checks and five class comparisons. The 17 engine
  questions took 0.591 seconds together, including startup and one work
  refusal. Six yes, one no, three open, one conflict, three unsupported,
  one unknown name, one syntax failure and one work limit. The three
  roadmap questions used 3,981, 4,239 and 7,132 units and returned
  902, 827 and 1,011 bytes of compact UTF-8 answer data respectively.
- An independent process check formed 196 propositions from seven
  terms over A and B, with both outer signs in each position. Tested
  every pair with tautologies for A and B to fix the question vocabulary.
  The 16 possible sets of membership patterns include the empty domain.
  All 38,416 questions agreed, including 6,664 conflicts. All 38,144
  comparisons mentioning both atoms agreed. Evaluated all 126,242
  models against their own obligations. This grid excludes singletons
  and checks truth, without independently replaying the 51,966 proofs.
- [Security review](SECURITY.md#audit-history) and
  [test audit](docs/test-audit-signed.md#command-audit) cover the
  installed forms, proof output, malformed input, work refusal and
  recovery. All 39 permitted OCaml executables and 201 Node tests
  passed, excluding the dotenv fixture. Reran both command suites
  after strengthening the tests.

### Step 7A.4

- Added the [direct proof checker](docs/signed-terms.md#direct-rule-replay).
  It replays the signed yes report, then checks one addressed rewrite
  at a time from the cited source occurrences and prior lines. No new
  syntax or command. The printed conventions for disjunctive and
  implicational terms remain outside the verified source material.
- The [rule grid](test/test_signed_derivation.ml) checked 356 candidate
  steps on 68,492 interpretations through the independent Boolean bound.
  All 222 accepted steps preserved truth. Of the 134 rejected steps,
  100 had countermodels and 34 were valid implications without the stated
  rule's side conditions. No case was unmodeled, capped or sampled.
- The isolated installation verified both Ada projections, a mixed
  particular and universal introduction, a nested elimination under
  two minuses and three identity substitutions. Compiled and ran the
  [API example](docs/runtime-api.md#direct-signed-derivations) verbatim.
  All three installed interfaces agreed on the previous 26 signed
  cases. The 322 legacy comparisons retained the same output and status.
  [Test audit](docs/test-audit-signed.md#direct-derivation-audit) caught
  16 of 25 deliberate faults initially. Fresh review identified three
  additional gaps. The final pass detected all 28.
- The additional comparison against the frozen reference started
  on the command build before this typed extension. All 18 groups
  passed on 884,000 generated inputs (seed 500183164) and 604 distinct
  strings with 2,374 corpus checks. It replayed two generated witness
  scope differences and confirmed five joint singleton proofs.
  The existing rendering, numerical and normalization differences
  remained separately counted.
- All 40 permitted OCaml test executables passed (128.7 seconds),
  excluding the dotenv fixture. All 201 Node tests passed (52.4 seconds).
- The additional native oracle on the Step 7A.3b build finished with
  zero failures in all seven groups (20,000 iterations each, 1,935.1 s).
  The work included 85,731 rule steps, 1,805 relational proofs, 21,127
  passive comparisons and 3,642 two-object proofs checked exhaustively
  through domain size two. Of the 3,912 general indirect refutations,
  3,670 were exhaustive through size three and 242 used sampling. The
  categorical census reached the full bound in 19,044 cases and the
  cap in 956.

### Step 17.1

- Added the compiled [named object catalog](docs/runtime-api.md#named-objects).
  It retains every occurrence of a written fixed object, with original
  token spans and statement numbers. First mention determines order.
  Relation heads, bare statement symbols and local witnesses add nothing.
  No syntax change, declaration support or new command in this step.
- Seed 17192 generated 5,000 programs while recording independent expected
  roles, names and positions during construction. All 62,810 mentions
  across 28,555 entries matched. The two isolated installations before
  and after this step produced byte-identical engine compile replies
  for the same inputs. The earlier 322 command comparisons and 26 signed
  cases across three interfaces passed. The compiled documentation
  example printed Ada*, Ben* and Cal* at column two of lines 1–3.
- Stress programs retained 102,400 distinct names in 816,633 bytes,
  337,920 mentions of one name in 1,019,903 bytes and 336,000 mentions
  over 16 wide lines in 1,008,095 bytes. The permanent checks cover
  1,024 propositions, refusal at 1,025 and unknown names after compilation.
- The [Step 19 workload](PLAN.md#phase-19--first-end-to-end-database)
  still uses six individual signed questions here. The unoptimized
  run took 0.284 seconds for 10,000 compilations and 0.343 seconds for
  1,000 repetitions of the six questions over one compiled value.
  Reader gave yes, no, open at 9,600, 9,968 and 10,403 units.
  Non-Staff Reader gave yes, no, no at 10,759, 10,719 and 11,249.
  The previous build gave identical outcomes and work counts.
- All 40 permitted OCaml executables passed (113.5 seconds), excluding
  the dotenv fixture. All 201 Node tests passed (51.5 seconds).

### Step 17.2

- [Defined optional declarations](docs/declarations.md) and kept the
  executable syntax unchanged in this design step. All three initial
  `@` lines were lexical errors in the Step 17.1 build.
- The [independent reference](test/test_atomic_reference.ml) checked
  all 32 subsets of five proposed object and term names with six
  premise sets and three question modes. Direct vocabulary extension
  and reflexive premises gave identical reports in 576 comparisons,
  632,233 interpretations on each route. Four cases exceeded the
  initial 40,000-model test cap. The exact maximum for two names,
  three predicates and up to two witnesses is 70,408. The full run
  with that test-only cap had no refusals or sampling.
- The installed signed checker kept the empty model for the two
  Step 6.3 universals with a reflexive class inclusion and refuted
  consistency with a fixed name. With just the reflexive object and
  predicate statements Ada's membership was open. Focused tests
  passed in all 15 atomic reference, seven Boolean reference, eight
  signed decision and nine signed runtime groups.

### Step 17.3

- Implemented the [file extension](docs/declarations.md). The guarded
  program parser handles whole-line directives only at compile time.
  The core tokenizer reads one name at its original offset. A shared
  traversal distinguishes individual positions and nested relation
  heads before normalization. The file compiler resolves later and
  earlier uses together. Arity never allocates a participant list.
- Object and term declarations contribute one logical statement each.
  The [runtime](docs/runtime-api.md#declarations) and command adapters
  retain declaration positions separately. A failed reload preserves
  both the previous premises and the previous table. A limit probe
  initially counted malformed directives as entries. The compiler now
  counts syntactically valid entries including name errors, leaving
  1,025 malformed directives as 1,025 independent diagnostics.
- Repeated all 576 [reference comparisons](#step-172) using the actual
  compiler output, with identical counts. Both checked profiles replayed
  declared sources. The installed example gave four statements, four
  declarations and yes. Removing its fact left three statements and
  an open answer.
- Outside the checkout the isolated install matched the prior engine
  byte for byte on 5,000 declaration-free programs, with 28,555 keys
  across the catalog runs and 62,810 expected mention locations. The
  earlier compatibility sample matched across 198 file calls, 16 REPL
  sessions and 108 engine requests. All 26 signed cases agreed across
  interfaces. See the [security review](SECURITY.md#audit-history)
  and [test audit](docs/test-audit-declarations.md). The strengthened
  tests caught all 31 deliberate changes.
- The 41 permitted OCaml test executables passed in 174.7 seconds
  and all 201 Node tests in 74.0 seconds. Excluded the dotenv fixture.
  Repeated the seven focused suites three times after adding assertions.
- The six declaration-free [database questions](PLAN.md#phase-19--first-end-to-end-database)
  returned the exact Step 17.1 bytes including evidence and work
  counts. Reader gave yes, no, open. Non-Staff Reader gave yes, no, no.

### Step 18.1

- Defined [named unary queries](docs/query-variables.md). The first
  form binds only the subject. Ground checks retain explicit negatives,
  open cases and conflicts. Coverage counts completed candidates and
  leaves the unfinished suffix visible. This step changes no executable.
- In the installed Step 17.3 build, program lines with `±?who+Reader`,
  `+-?x+(+Reader-Staff)`, `±?_+Reader` and `+Subject+?X` all failed
  lexically at the question mark. The quoted `"?who"*` was a regular
  name. An unquoted variable also failed in a ground signed question.
- The [independent evaluator](test/atomic_reference.ml) examined
  18,244 interpretations through size four, of which 342 satisfied
  the four facts. Cal was a Reader in 204 and outside Reader in 138.
  All five models of the alias example supported both names. With
  domain coverage by a or b and a required Reader, each name had
  two counterexamples among seven satisfying interpretations.
  No sampling or cap refusal occurred.

### Step 18.2

- Added the [executable table](test/test_bindings.ml) before implementing
  variable syntax. Eleven cases specify 19 completed rows, their exact
  compact claims and verdicts, plus an interrupted suffix of Ben and Cal.
  The empty catalog cases include both a required anonymous witness and
  conflicting premises. No unnamed witness becomes a candidate.
- Checked the consistency and evidence of each base program, including
  the empty catalogs. For each completed row the independent Boolean
  interpreter partitioned the same interpretations by satisfaction of
  the ground claim. The separate signed question returned the expected
  verdict and replayed. No sampling or cap refusal. The partial case
  specifies an expectation only. Step 19.2 must actually stop there.
- The eleven new groups and the 47 declaration, atomic reference,
  Boolean reference, signed decision and signed runtime groups passed.
  No production code changed.

### Step 19.1

- Added [typed parsing](docs/runtime-api.md#named-query-parsing) for
  one named subject slot. The core scanner handles the quantity and
  the predicate at original offsets. A shared signed term traversal
  checks the original predicate. Resolution reads only its name tokens
  after fragment admission, without creating a placeholder atom.
- The [six parser groups](test/test_named_query.ml) and nine related
  suites passed, including eight property tests. A separate seeded
  run (191737) matched 10,000 generated signed predicates against the
  existing parser with Ada as subject. All 10,000 variable forms were
  refused by the ground parser. All 10,000 misplaced variables were
  located exactly. No command accepts the syntax in this step.

### Step 19.2

- Implemented [enumeration](docs/runtime-api.md#named-subject-enumeration).
  Reuse the signed consistency operation and pass the remaining work to
  each ordinary checked ground question. The printed slot and predicate
  come from separate structural values. Both the checked prefix and the
  untouched suffix preserve catalog identities and source references.
- All eleven [expected cases](test/test_bindings.ml) agreed row for
  row with the ground reports and replayed. The [baseline](PLAN.md#phase-19--first-end-to-end-database)
  includes both full queries and the 20,000-unit cutoff. At 10,000
  units all three keys remained unchecked. At 39,319 the last one
  remained. An exact 39,320 completed all three. A large declaration
  and an earlier row exhausted the work budget before the byte test.
  A single occurrence instead isolated a 65,536-byte claim and the
  separate refusal one byte over. A middle oversized key preserves
  the previous row and the full unchecked suffix.
- The 25 binding groups and nine related suites passed. A separate
  generated comparison (seed 182192) made 1,200 full requests,
  checked 5,735 rows against direct calls and replay, then tried a
  lower work limit on each request. There were 1,021 partial reports.
  Before and after extracting ground construction and candidate checking,
  the 3,303,988 bytes of serialized results matched exactly.
- The additional full differential run on the Step 17.3 source copy
  finished successfully, seed 78205480. All 18 groups passed, covering
  884,000 generated cases. The 604-string corpus gave 2,374 checks
  with zero disagreements after the documented exemptions. Generated
  cases replayed five scope differences and confirmed two joint proofs.

### Step 19.3

- Added `signed-find` to both executables and the REPL with a
  [runnable file](examples/readers.tfl). Eighteen installed cases
  agreed across the three paths. Reader used 39,320 units and
  6,476 engine reply bytes. Non-Staff Reader used 42,291 and 6,781.
  At 20,000 the Reader reply used 3,483 bytes and left Ben and Cal
  unchecked. Tested conflict, restoration and reload. The earlier
  198 command, 16 REPL and 108 engine comparisons matched byte for byte.
- The [security review](SECURITY.md#audit-history) covered malformed
  requests, terminal output and larger catalogs. The [test audit](docs/test-audit-bindings.md)
  added checks for missing work charges, name identity, refusal reasons
  and a known conflict during partial enumeration.
- The first wider run hit a one-second CPU assertion in the legacy
  `Safe.check` property. Seed 58657982 passed twice and failed once
  over three isolated replays of the same test. The original generated
  argument was `−(s+N')−[Qo_RY4']` with goal `+"bvd-qta"−A5_`.
  The instrumented run measured 1.0067 seconds. Five direct runs took
  0.8195–0.9153 seconds. All six reached the same 8,000,000-node
  refusal. Of 813 allocation samples, 590 included substitution
  (DON) and 142 included compound introduction (Add). Both rebuild
  canonical term keys for repeated comparisons across pairs of lines.
  Step 19.3a keeps the original assertion and deterministic budget.
- A separate forced run passed all 43 permitted OCaml executables
  and 201 frozen JavaScript tests. Excluded the dotenv fixture suite.
  The final four focused suites passed three more times after review.
  Passing a different random seed leaves the timing issue open.

### Step 19.3a

- Reused the charged weight and lazily prepared donor, target and
  subject comparisons in [saturation](lib/tfl/derive.ml). Reuse ends
  when the board is returned. At most the first 400 lines of at most
  32 nodes and 512 printed bytes each retain comparisons. Larger
  hosts compare one target at a time. Both paths share the
  [original substitutions and introduction order](lib/tfl/rules.ml).
  Measuring the storage threshold by inference work initially left
  short wide compounds uncached. The retained node count bounds the
  stored tree directly. Charges still include the quadratic width cost.
- The [original argument](#step-193) used 0.4507–0.5019 CPU seconds
  over five calls, reaching the same limit. Three replays of the
  unchanged original test at seed 58657982 passed in 20.1, 19.9 and
  20.5 seconds for the executable. Timings describe this machine.
  The [one-second checks](test/test_safe.ml) now include that input
  and a reduced case. No assertion or work limit was relaxed.
- Compared five boards, five rule selections and four budgets before
  and after. All 1,836,413 bytes matched, including intermediate lines,
  parents, early hits and balances. Included long names and 68 objects.
  All 22 [inference groups](test/test_infer.ml) passed. Removing one
  Add direction, discounting each pair by one unit or skipping nested
  targets each failed a test. Each source restoration matched its hash
  and restored a passing control.
- The forced run passed all 43 permitted OCaml executables and 201
  frozen JavaScript tests. The final independent Add count and budget
  checks also passed in a focused run. Both extra long comparisons
  started on separate copies of this implementation. Their results
  remain pending while the book comparison proceeds.

### Step 7A.1 source comparison

- The local scan matched the recorded edition and SHA-256 digest.
  Compared printed pp. 67–69, 73–76 and 92 with the
  [source map](docs/signed-dyads.md#comparison-with-the-printed-pages).
  The all-positive association preserves one witness. The minus
  variation loses its converse. Optional denotation on p. 75 would
  need another profile. Documented the supplied plus in the nested
  example on p. 92. No parser or inference change.
- The two new groups check ten claims by signed decision, replay and
  independent model enumeration. The six focused suites passed 143
  groups and two properties. The installed command also confirmed
  the positive association, a one-person countermodel for the universal
  converse and the fixed-name equivalence.

### Step 7B.1

- Checked printed pp. 88–93 and the current parser, conversion and
  [roles](docs/named-relations.md). Six installed parsing probes
  showed canonical conversion to a relation on the left, retention
  of the legacy ₁₁ spelling and collapse of fixed object quantities.
  The signed unary command refused a relational question as expected.
- Enumerated both names and every binary table through size two.
  In 66 cases the active and passive readings agreed, for both
  polarities. Of 33 positive cases, 17 were self-edges and eight
  refuted the unmarked reversal. No executable change.

### Step 7B.2

- Added an independent binary table interpreter and count with no
  production role decoder, solver or canonicalizer. The four groups
  in [the census tests](test/test_ground_reference.ml) cover the
  66-structure example, simultaneous identity and edge constraints,
  different relations, an anonymous unary witness, quotation, empty
  structures, refusals and the 65-model cutoff. A second relation
  permits both outcomes in 257 models apiece with the first fact true.
- The five related suites passed all 68 groups. No production change.
  Split the solver and certificate work from runtime source tracking
  and public admission before implementation.

### Step 7B.3

- Added the [fixed-tuple decision and verifier](lib/tfl/ground_terms.mli).
  A signed model either extends directly or supplies a pair of
  conflicting tuples. Refute every possible separation to close
  a branch. Replay reconstructs tuple coordinates from source roles.
  No legacy operation or syntax changed.
- The [decision tests](test/test_ground_terms.ml) matched 1,075
  questions over 123,760 independently enumerated interpretations
  without sampling or cap refusals. Independently evaluated every
  returned model. Tested missing, repeated and reordered branches,
  altered tables, wrong relation arity, unknown symbols, both
  orientations, limits and recovery. Six focused suites passed
  all 62 groups.

### Step 7B.3a

- Added `Tfl.Runtime.Ground` for questions, consistency and independent
  verification. Source evidence binds explicit declarations, original
  participant roles, polarity and spans, including multiline queries
  and repeated quoted names. The [runtime tests](test/test_ground_runtime.ml)
  cover alias-dependent conflicts, malformed evidence, empty and
  declaration-only programs, exhaustion and recovery.
- A thousand passive questions on a compiled file with one declaration
  and fact took 0.0246 CPU seconds. Each used 9,029 units and 451 bytes
  using OCaml Marshal without sharing for measurement only. An identity
  clash used 8,995 and 313 bytes. A 1,024-edge probe returned a work
  refusal. The following ordinary question matched the first.
- The [audit](docs/test-audit-ground.md) detected all 28 original
  mutations and five additional changes from independent review.
  Three final runs passed 16 groups each, with 1,077 questions checked
  across 123,892 interpretations.
- The extra Step 19.3a differential run received a termination signal
  during categorical comparisons. The full restart on the same source
  and seed 511339262 passed all 18 groups, 884,000 generated cases
  and 2,374 checks on 604 strings. No corpus disagreements beyond the
  documented exemptions. Generated cases replayed three scope differences
  and confirmed four joint singleton proofs. The long oracle is still running.

### Step 20.1

- Added the [participant parser](lib/tfl/relation_query.ml) and
  `Ground.find`. Both orientations, exclusion and the object position
  matched all 20 direct checks across five names, including an alias
  and a quoted variable lookalike. Counting characters confirmed the
  test initially pointed one column early at the sign. Corrected the
  expected range. Seven suites passed all 60 groups.
- For 100 in-process calls over the [test program](test/test_relation_query.ml)
  the reader template took 0.0628 CPU seconds, the object template
  0.0524. Both checked five rows each time. Work was 120,510 and
  115,349 units per call with 3,877 and 3,954 bytes in the local
  unshared Marshal measurement. Tested exact allowance, an interruption
  before the last name and an oversized first claim.

### Step 20.2

- Enumerate one assignment at a time. Multiplication checks for
  overflow before expansion. Three templates over five names matched
  all 75 direct checks, including complete ground evidence and replay.
  [Tests](test/test_relation_query.ml) also cover aliases, self-edges,
  negative facts, unrelated pairs, no edges, no names, an empty
  conflicting result and both sides of an interior work cutoff.
  Seven focused suites passed 63 groups.
- Per call over the same five names as Step 20.1, two variables
  completed 25 rows at 526,413 units. A repeated variable completed
  five at 115,738. A hundred calls took 0.2362 and 0.0503 CPU seconds.
  Unshared in-process measurements were 17,875 and 3,977 bytes.

### Step 21.1

- Enumerated every nonempty subset of the four joint truth assignments
  of two claims. Seven of 15 leave both components open. In two of
  these the conjunction is false throughout. In the other five it
  is open. The [two file examples](docs/filters.md#what-a-row-establishes)
  distinguish these cases. Added the nine-assignment workload before
  implementation. No runtime change.

### Step 19.3a long comparisons

Both long runs on the isolated refactor are complete. The [differential
restart](#step-7b3a) passed. All seven model groups passed 20,000
iterations each in 1,682.3 seconds. Categorical comparisons checked
through four individuals, 19,044 at the full bound and 956 above it.
There were 85,731 rule steps, 1,805 relational proofs, 21,127 passive
equivalences with 8,832 guarded off and 82,362 statement evaluations.
Of 3,912 indirect refutations, 3,670 were exhaustive through size three
and 242 sampled. All 3,642 two-object refutations were exhaustive
through size two. Neither group had a refusal.

### Step 21.2

- Implemented the [condition list](lib/tfl/query_plan.ml) and shared
  the plain enumerator between relation queries and joins. The four
  earlier one- and two-variable workloads retained their work and
  measurement sizes. The join checked nine rows at 463,506 units,
  18,112 unshared bytes and 0.2798 CPU seconds per hundred calls.
- [Focused tests](test/test_filters.ml) matched all 27 individual
  ground reports, checked all 16 table pairs, separated filter and
  compound questions, and covered empty products, independent hidden
  slots, aliases, explicit difference and unknown identity. The
  1,025th condition initially reported only a general query limit.
  The diagnostic now identifies its index. Eight suites passed 69
  groups, including the unchanged single-subject and relation tests.

### Step 21.3

- Added [selection](docs/runtime-api.md#selecting-columns) and an
  [offline development example](examples/reading_list.ml). The
  nine assignments yielded one reader with two contributing rows.
  Rechecked all six supporting ground reports individually. Measured
  466,802 work units, 18,141 bytes by unshared Marshal and 0.2236
  CPU seconds per 100 calls on the in-memory program.
- Eight focused suites passed 78 groups. Tests cover aliases,
  hidden slots, ordering, duplicate evidence, zero columns, a final
  positive just past a cutoff, a second oversized condition, both
  sole-reader models and a closed base without names. The late
  conflict check uses mixed statuses directly. A genuine closed
  file reports the conflict already at the base. A separate forced
  suite started on an isolated copy of the code.

### Step 7C.1

- Compared printed pp. 77–85 and 203–207 with the core parser,
  existing statement model and finite evaluator. Three [boundary
  groups](test/test_statement_scope.ml) confirmed the two-term
  requirement, bracket lifting through domain size two, opacity
  and the legacy lowercase gate. No production change.
- The isolated Step 21.3 forced suite passed all 48 permitted OCaml
  executables and 201 JavaScript tests. The dotenv fixture suite
  remained excluded.

### Step 7C.2

- Passed 6 statement, 69 notation and 26 program groups plus 2 notation properties (seed 253460483). Single-letter B reads “b” under the existing renderer. Core parser and engine unchanged.

### Step 7C.3

- 4 groups passed including 24 independently tabulated rows, 6 argument patterns, replay corruption, 4 refusals and recovery. No existing inference changes.

### Step 7C.4

- 8 groups passed. 216 disjunction questions agreed with independent enumeration across 1,296 branch checks. The two-person AB/AC model refutes the reverse. Rejected omitted, extra, shifted and corrupted refutations and empty forged rows.

### Step 7C.5

- Signed terms, statement scope, statements, notation and program tests passed three times in 5.3, 4.7 and 5.1 seconds (10, 6, 10, 69 and 26 groups plus 2 properties). Final statements suite passed 11 groups. The rule “New features require their own independent semantics and tests” is exercised by manual tables and the signed census.
- Test audit on 7C. 17/21 changes caught initially. Isolated admission checks from shared work exhaustion, corrected a long-label fixture with an extra goal symbol, and moved genuine evidence between rows that differ only on a label. All three actionable survivors now detected. Relaxing 16 to 17 is redundant since 17 × 4 × 131072 already exceeds 8 MiB. Removing the guard entirely was detected separately at machine width. Controls passed and source hashes restored.
- Security review of local text input, rendering, budgets and typed replay. All 128 invalid single-byte suffixes in comments rejected. 30,500 conjuncts, 16,100 lifts and a 65,536-byte line completed. Canonical expansion refused and subsequent small input succeeded. No command, dependency or file access added.
- Fresh static review found no blocking issue. Independent enumeration covers bracket-free claims. The lifting checks use explicit examples and share the compiler with replay.

### Step 7D.1

- Passed 2 binary scope, 6 statement scope and 32 legacy relational groups. Checked a chain of two edges without its transitive shortcut. The 7C suite passed all 50 permitted OCaml executables (153.1s after build).

### Step 7D.2

- Checked both directions by structural induction, including the denial of the Ada query. A nested restriction can reuse x only while the ancestor is inaccessible. Design only.

### Step 7D.3

- Compared exhaustive grounding and a native tableau against the two readers, diagonal and shared-book cases. Constructed the three-layer finite model and checked reverse pair collisions. No timing assumptions or new package. The 7C frozen JavaScript run passed 201 tests in 73.6s.

### Step 7D.4

- 4 groups passed. 144 questions each checked against all 132 labelled structures under a two-name coverage premise, including aliases. Checked empty restrictions, omitted and duplicate proof children, corrupted facts, resource refusal, located diagnostics and recovery.

### Step 7D.5

- 9 groups passed. 64 additional questions over 132 structures each agreed with the independent evaluator. Direct Pass and indirect counterclaim results replayed as tableau closures. Depth 65 refused in parsing, 64 with a small budget stopped safely.
- A nested self-entailment with a coverage premise exhausted 8M. Isolated denial still exhausted 80M while the other two sides used 1,852 and 2,130. Re-expanding opposite complex demands before checking them caused redundant witness search. Persistent per-branch checks cut that denial to 2,555,718. Fresh review found no correctness blocker. Clarified the new clash kind and checked forgery at a different point.

### Step 7D.6

- 11 binary and 11 statement groups passed. 25 conditionals agreed with all 132 covered structures. Checked joint inconsistency, both inference directions, name denotation in a vacuous branch and inverse edges.

### Step 7D.7

- Binary, scope, statements, statement scope, relation queries and filters passed three times (13, 2, 11, 6, 7 and 11 groups, 2.1/0.9/0.8s). Final binary suite passed 15. Bridge workload returned a supported and an open row, then one conflict with a distant contradiction. Empty catalogs still check consistency.
- Following “New features require their own independent semantics and tests”, the 7D test audit caught 18 of 20 targeted mutations initially. Reversing all edges together preserves verdicts while corrupting model coordinates. Removing the early child bound still rejected surplus name children at the end, but could attempt an invalid compound index. Added ordered pair assertions for three head forms and an extra compound proof child. Both changes now detected. Hash-verified controls passed.
- Review identified an admission gap. Reproduced a returned row that failed separate verification at 4,096 premise terms and another at 1 MiB including the short pattern. The substitution had not been charged against the combined argument. Now revalidate every expansion, including the ground vocabulary. Both probes refuse before returning rows. Tested exactly at and one beyond both limits. Final 16 binary, 7 relation-query, 11 statement and 11 filter groups passed. Before that correction, 52 permitted OCaml executables (162.5s) and 201 frozen JavaScript checks (72.7s) passed.
- Fresh read-only recheck found no further replay blocker at either expansion boundary.

### Step 7E.1

- Inspected pp. 99–101, 151–161 and 227–229 alongside Infer.is_fixed_ref and Relational.pronominalize. Checked the printed diagonal and cheating conditional against the proposed scopes. Existing parser, prime meaning and query placeholders are behaviorally unchanged.

### Step 7E.2

- 4 scoped and 16 binary groups passed. Tested both directions of the inverse-role expansion, all four truth combinations, one returned owner and two distinct object choices, wrong names, capture and role quantities.

### Step 7E.3

- 6 scoped and 16 binary groups passed. Distinguished shaving oneself from a second barber, shaving one fixed individual and a vacuous universal. Legacy suffix parsing unchanged.

### Step 7E.4

- 8 scoped groups passed. Checked both paraphrase directions, renaming, no existential import, application at Ada, incomplete antecedents, leaked occurrences and capture.

### Step 7E.5

- The combined workload exposed redundant search. In a rule branch allowing the consequence even outside its guard, the weaker reading reached 32 individuals (129 levels, 380,012 units). The named Blue denial reached 8M. After assigning names, test singleton restrictions directly. Split universals into disjoint guard-false and guard-true-with-body cases. The weaker denial now returns three points in 1,435 units in either premise order, Blue closes in 2,491. The projected object test returns Ada open and supports Blue only with an explicit premise.
- 12 scoped, 16 binary and 11 statement groups passed across focused runs. Independently supplied four-point and three-point structures refute the attempted strengthenings. Fresh review found no blocker in scope, branching or projection.

### Step 7E.6

- 14 scoped groups passed. Verified both directions of an unsold-book relative clause, and rejected third-point, three-place, backward, plural and unbound uses in scoped roles.

### Step 7F.1

- Checked the sailor dyad on printed pp. 92–93 and 224–225. All 3 groups passed, including reversals at every admitted arity, a shared person, five located refusals and display of the nested quantities.

### Step 7F.2

- 5 groups passed. For 8 quantity triples and 2 swaps each, compared all 256 ternary extensions × 64 unary assignments at size two (262,144 comparisons). Each guarded exchange agreed everywhere and each blocked one had a countermodel. Also checked negative edges at 3 distinct owners and the empty A/B case.

### Step 7F.3

- 7 groups passed. Checked both implications at 2 role orders × 256 two-point structures, round trips and 5 unlicensed forms. Source correspondence on pp. 95 and 97.

### Step 7F.4

- 9 groups passed. All 256 two-point ternary extensions preserved forward projection. Found a reverse counterexample. Checked five inadmissible role lists or contexts.

### Step 7F.5

- 5 polyadic ground, 6 ground (1,077 prior questions), 7 query, 11 filter and 16 binary groups passed. 36 new questions matched 1,026 structures each. Replayed 27 assignments in each of two orders. Only the Ada, Bea, Book triple was supported. Tested arity mismatch, contradiction and work refusal.

### Step 7F.6

- Design check. Two nonempty classes overlap on a singleton, may be disjoint on two points. With no points there is one nameless interpretation and zero with a fixed owner. No CLI default or domain-closure assumption added.

### Step 7F.7

- 5 structure, 14 scoped and 9 polyadic groups passed. Hand-checked giving, permutation, alias, case A, quantity order, a shared pair and a diagonal. Nine malformed structures refused. Small budget stopped a six-place scan, then a new request succeeded.

### Step 7F.8

- 8 groups passed. Enumerated 1,024 distinct two-name ternary structures and compared 16 questions against independently constructed columns. Checked four explicit size effects, zero interpretations, countermodel and closure corruption, case A, projection in both directions, an inclusive 131,072-case bound, refusals and recovery.

### Step 7F.8a

- 10 finite groups passed. All 8 assignments for two names and three variables matched separate ground decisions and checked evidence at both sizes. Coverage changed from 8 supported to 1. Repeated variables, bad columns and empty answers checked.

### Step 7F.8b

- Scoped review of 7E and 7F under “New features require their own independent semantics and tests”. Ran 11 related executables three times unchanged (2.9/1.4/1.3 seconds). Scoped 14, binary 16, statement scope 6, statements 11, polyadic 9, polyadic ground 5, structure 5, finite 10, relational queries 7, ground 6, filters 11. No instability observed.
- Test audit. 29/29 compiling changes detected across binding identity, capture and projection, role permutation and tuple evidence, supplied structure validation, enumeration, polarity, capacities and replay. Each isolated control passed with the original file hashes restored. Discarded a noncompiling mutation and used a shifted role instead. No low-value tests removed. The legacy suites were regression checks, not part of the 29 mutations.
- Local API hardening. No new process, filesystem, dependency, network, permission or credential path. The new source operations checked only the original size and nesting. An ASCII minus expanded a 65,535-byte claim to 65,537 bytes, adding an index exceeded the bound in association, existential projection added 12 bytes and moving a depth-64 term produced depth 65. Reparse and compare the actual output at all three exits. Explicit exact-boundary and over-limit tests plus a wide signed class now pass (10 groups). Disabling the new guard was detected separately. No protocol change.
- Fresh read-only review found no blocker. Scoped the guarantee to the three source operations because the earlier raw passive transformation has no such output contract.

### Phase 7 binding refactor

- Factored the three first-occurrence variable products into Relation_query.map_assignments. Each caller keeps its previous work charge, candidate ordering, admission checks and evidence. No dependency or command change.
- Two passes across 11 related executables took 2.6 and 1.0 seconds. All 112 serialized before/after reports (129,801 bytes) matched, including low limits, repeated variables, role permutations, unknown keys and ternary bindings.

### Step 7F.9

- The final 12 polyadic groups include 49,152 independent comparisons of two mixed blocks and one repeated-role formula with their exact denials. Every unrestricted tuple request for these quantified blocks was refused at source. Restricting a two-point cycle to its named point destroys the successor premise. The open binary answer correctly retains both possibilities.
- On OCaml 4.14.5 the isolated build took 15.5s. All 57 permitted OCaml executables passed in 101.6s, including the short differential and model checks. The environment fixture suite test_env was excluded because its fixtures are off limits. The frozen JavaScript tests passed 201/201 in 51.8s. The additional 256-assignment reader census passed in the focused final structure suite (6 groups). Of those assignments 49 met the shared rule and 81 met the weaker one. No change to the legacy calculus or frozen engine in 7C–7F. The [long comparisons](#step-193a-long-comparisons) cover the preceding inherited inference change. New exact fragments have independent checks recorded above.
- Installed in a temporary prefix. Matched the earlier 198 file invocations, 16 interactive sessions and 108 engine requests. The signed workload matched across three interfaces (26 cases), including recovery. Checked 665 malformed input variants, 12 mixed limits and 7 terminal controls. Named query checks included 399 malformed cases, 42 terminal checks and 432 engine calls. The temporary installation did not change the normal opam switch.
- Ran the library examples. Ada's shared-book answer was yes and the only candidate name stayed open. Exactly one giving tuple was supported among 27 assignments. The size-one overlap was yes and size two was open. Both reports verified. See the [operation table](docs/ordinary-tfl.md#explicit-ocaml-operations).
- Phase 7 ends here. The first unstarted item in roadmap order is 22.1. Neither it nor Phase 8 has been started.

### Phase 7 follow-up review

- [Review and test evidence](docs/phase-7-review.md). Corrected structural refusals that reported a spent inference allowance. Shared argument traversal and expanded-query byte checks preserve the existing bounds and refusal order.
- The binary search now shares the remaining names and indexes assigned owners. A 1,800-name comparison went from 4.525 to 0.034 CPU seconds here. The harder legacy comparison also crossed the one-second assertion under concurrent load on both original and intermediate binaries. A single validating pass over printed names and fewer string copies brought it below 0.6 seconds across 12 focused runs. No timing assertion or work charge was relaxed.
- Added seeded independent model comparisons, proof tampering and boundary tests. The larger sweep agreed on 16,019 comparisons. All 36 targeted and sampled faults failed a test, with successful controls after restoration. Rechecked 75,548 printer outcomes and 836 argument outcomes. Added an external Dune consumer to the normal-install CI job and verified it locally against a fresh prefix.
- All 59 permitted OCaml executables and 201 frozen JavaScript unit tests passed three times. The environment fixture suite remained excluded. Both 884,000-case comparisons, both seven-group OCaml oracle runs and the six-group frozen JavaScript oracle passed. No further phase was started.

### Hosted verification after Phase 7

- The translation settings test now supplies synthetic settings in memory and checks the public file path with ordinary arithmetic text. The same line reader and process-first lookup serve the client. This lets the entire Dune suite run without a dotenv fixture.
- All 15 settings checks and 72 offline client checks passed. An isolated change that made every readable file yield no entries survived the first in-memory test. The public path check caught it and the restored loader passed.
- Both hosted jobs passed on [`ecd7426`](https://github.com/kserrec/logibra/actions/runs/50696777678), including installation outside the checkout and a separate library consumer.

### Step 22.1

[Decision and examples](docs/rule-boundary.md) · [executable checks](test/test_rule_boundary.ml)

- The original core classification replayed before and after the relational queries. The join checked all 64 assignments and found exactly (a,c) and (b,d). The equality variant kept both middle spellings for (a,d). A separate closed conditional proved its specified pair.
- With two inclusions per source, all 16 Path and all 16 Edge answers replayed. Six paths and three edges followed. The other answers stayed open. All 64 endpoint checks across the 16 two-name graphs agreed with the direct graph test. These finite examples supplement the induction and countermodels in the decision.
- The anonymous-middle example gave four open named edge answers and a checked two-step consequence. The ground join rejected the quantified input as outside its fragment. Separately, adding the two general inclusions for a to that premise and asking Path(a,c) reached the 32-point search limit. The deliberately one-unit Path enumeration also stopped without an answer. No refusal counted as a negative result.
- A fresh OCaml 4.14.5 build took 12 seconds. All 61 Dune tests passed in 93 seconds, including seven new groups, both translation suites, and the short oracle and differential checks. Step 22.1 adds tests and documentation only. No inference change.

| Default request | Completed | Work units | Answer bytes | Median CPU ms |
|---|---:|---:|---:|---:|
| Core classification | 1/1 | 4,195 | 43 | 0.020 |
| Join on three edges | 64/64 | 1,904,823 | 26,538 | 7.433 |
| Direct Edge pairs after the transformation | 16/16 | 139,888 | 4,241 | 2.572 |
| Path pairs after the transformation | 16/16 | 3,584,088 | 316,442 | 94.093 |
| Path(a,d) alone after the transformation | 1/1 | 70,384 | 6,051 | 1.082 |

Local measurements over the four-name chain for the relational requests.
CPU times use 11 calls on prepared inputs, excluding separate verification.
Work is reported by the core and join. For binary calls the least successful
work allowance was checked again one unit below it. Bytes sum OCaml
`Marshal.No_sharing` sizes of answers including models, with the base
check included separately for the join. These are local size measurements.
Counting each split and clash in the positive refutations gives 72 nodes
for all Edge answers, 30,072 for all Path answers and 554 for Path(a,d).

### Step 22.2

- The [finite rule contract](docs/finite-rules.md) allows feedback in rounds on consistent premises with the catalog fixed. Every growing round adds at least one previously unrecorded signed head. A conflict stops the operation before any rule can read the conflicting batch.
- The [seven new groups](test/test_rule_feedback.ml) check hand-grounded traces. An unseeded cycle produced nothing. Seeding it produced Linked and then Accepted, in either rule order. The two opposite edges forced a difference and enabled Alert in the next round. With identity, each edge alone was consistent but both orders of the batch gave a premise conflict even on the unrelated alert question.
- All 41 independent comparisons agreed across 11,388 model evaluations including repeated snapshots. All 42 successful ground questions and 19 consistency checks replayed. The three deliberate refusals were an exhausted budget, an unknown object and an unsupported quantified edge. Reports with the wrong sign or a later snapshot failed replay.
- Across these checks the successful reports charged 562,175 work units and their result fields totaled 5,257 bytes using OCaml `Marshal.No_sharing`. Median CPU time was 2.724 ms across 11 runs of the ground calls including refusals, excluding compilation, separate verification and model enumeration. These figures measure the existing operations on the examples. The future rule evaluator has no measurements yet.
- All 35 focused groups passed. A clean OCaml 4.14.5 build took 12 seconds and all 62 Dune tests passed in 93 seconds. This step adds a specification and tests. No production grammar, inference or interface change.

### Step 22.3

- [Decision](docs/rule-alternatives.md) · [Executable comparison](test/test_rule_alternatives.ml). On the Step 21.3 premises the existential is yes, both individual memberships are open and neither rule fires. Alert(a) remains open. Both classical implications together entail it in either order. Removing either implication, coverage or the existential leaves it open.
- The independent census covered all 36 labelled interpretations satisfying the coverage premise before additional constraints. All 486 ground judgments and 162 statement judgments in the 162 variants completed, agreed with the corresponding reference and replayed. The readings agreed on 76 yes, 12 no, 12 open and 58 conflict results. Two inputs gave open versus yes and two gave no versus conflict. In each difference the reader could vary and identity was either unspecified or explicitly denied.
- Outside that census the two one-unit requests returned resource refusals. A report for both implications failed replay with only one. The positive proof for both implications covers all 32 Boolean assignments. Only the case denying both memberships while requiring a reader and coverage needed a class refutation.

| Original example | Answer | Work units | Answer bytes | CPU ms per call |
|---|---|---:|---:|---:|
| Reader(a) | open | 12,396 | 62 | 0.0448 |
| Reader(b) | open | 11,892 | 64 | 0.0430 |
| Alert(a) after neither rule fires | open | 11,868 | 64 | 0.0385 |
| Some reader exists | yes | 11,472 | 58 | 0.0387 |
| Alert(a) under both implications | yes | 12,881 | 137 | 0.0901 |

Local measurements of the existing operations on prepared inputs, median
of 11 batches of 100 calls, excluding separate verification. Bytes measure
the answer alone with OCaml `Marshal.No_sharing`. Ground reports supply
work. The statement allowance was checked at the minimum successful value
and one unit below it.

All 48 focused groups passed. A clean OCaml 4.14.5 build took 12 seconds
and all 63 Dune tests passed in 95 seconds. This closes Phase 22 with tests
and documentation. The rule parser and evaluator remain in Phases 23–24.

### Step 23.1

- [Rule validation](docs/rules.md) reuses the core lexer, fixed-name catalog and ground profile. Added read-only access to validated premise occurrences and the existing ground preparation operation.
- Six [test groups](test/test_rule_syntax.ml) passed, including reversed roles, negative conditions, ground heads, source locations, cycles, incompatible premises and overflow. The two-name join counts eight assignments. No change to TFL file parsing or existing judgments.

### Step 23.2

- The [acyclic operation](docs/rules.md#asking-and-checking) checks each snapshot and records its proof table, grounded applications and alternative witnesses. The [nine groups](test/test_rule_engine.ml) check the real API against a separately expanded ground program and selection, including changed proofs and the Step 22.3 example.
- The three-name join completed in two rounds with one addition and a verified answer. It took 171,745 units, 2,951 OCaml Marshal bytes for the shared certificate and 2.8 ms local CPU. Four names gave two additions, 383,846 units, 6,895 bytes and 5.9 ms. A one-unit shortfall withheld the three-name result and the exact allowance worked again.
- Following the project rule “Tests protect concrete threats”, isolated changes to scope, role order, trigger status, proof comparison, field count and indirect dependency detection each failed the intended test. Every restored control passed and source hashes matched.
- Independent review reproduced a skipped structural work charge on a 3,000-part rule question and misplaced diagnostics for quantified inputs, arity and oversized substitutions. Extracted the existing ground question checks for reuse. The three query probes now agree with the original operation. Rule expansion errors locate the original condition or head.
- Seven additional mutations initially survived. Strengthened the tests for first and alternate witnesses, body proof replay, consistency replay, final answer replay, mixed signs, aggregate bytes and aggregate binding overflow. Each mutation now fails with a passing restored control. No new dependencies, network calls, file readers or CI permissions.
- A work stop at 9,217 units was incorrectly attributed to a generated query. Checking the entire field under its original location fixed the mismatch. The test sweeps 1,024-unit intervals through the successful join allowance.

### Step 24.1

- All five [recursive groups](test/test_rule_recursion.ml) and nine acyclic groups passed. Every endpoint on all 16 two-name graphs agreed with the independent test. The diamond kept b as the first witness and c as another. The unseeded cycle produced nothing. The seeded cycle and forced-difference case grew twice, then stabilized. Identity stopped the conflicting case after one batch. Short work withheld the result.
- The four-name chain required 1,705,426 units, 35,084 shared certificate bytes and 20.543 ms local CPU. The diamond needed 1,329,581 units, 27,738 bytes and 15.749 ms. The four-cycle needed 2,949,293 units, 64,482 bytes and 40.867 ms. Each scan repeated 32 ground questions even after all Edge answers were known. All three certificates verified.

### Step 24.2

- All eight recursive groups agree on the verdicts, conflicts, first witnesses and alternatives of the reference and incremental operations. Both certificates replay. The four-cycle went from 160 to 88 ground reports, 2,949,293 to 1,466,301 units, 64,482 to 29,917 shared certificate bytes and 47.412 to 19.616 ms CPU in a paired run. The chain went from 128 to 72 reports and the diamond from 96 to 62.
- Independent review checked the proof for skipping. Removing wakeups, cancellation, the TFL fallback or deduplication failed a focused test. A cancellation on a batch boundary reported the previous round. The next round now owns that poll. Reporting all components at every assignment initially survived the test. Requiring the exact remaining components caught it and the restored test passed.

### Step 25.1

- The [policy](docs/support.md) preserves every source of each sign and excludes refutation and contraposition. The [two classical controls](test/test_support_policy.ml) confirmed refusal on direct and rule-created conflicts, including reordered duplicates and an unrelated goal. All eight recursive groups passed. Step 25.2 is split by inference family before implementation so each addition has a separate proof and check.

### Step 25.2a

- [Three direct groups](test/test_support_facts.ml) and two policy controls passed. Reordering two supporting occurrences and one denial preserves both sides. An unrelated fact still has support. The same input triggers classical conflict. Opposite edge orientations, unsupported premises, altered evidence and one-unit shortfalls have separate checks.

### Step 25.2b

- Five [fact groups](test/test_support_facts.ml) and the classical controls passed. Positive chains transported both edge and membership signs. A negative identity survived symmetry and failed to propagate transitively. Dropping the positive path invalidated the report. No rule can create an identity.

### Step 25.2c

- All ten support groups passed. The [recursive tests](test/test_support_rules.ml) covered every input subset of two signed memberships under mutual positive propagation and a one-way negative rule. Both disputed guards and aliases fire. Earlier parent IDs, independent witnesses, altered evidence, a local conflict created by a rule and an incomplete lookup were checked.

### Step 25.2d

- The [selection checks](test/test_support_query.ml) cover all 16 pairs of signed row states. A disputed difference filter preserves both aliases and all four assignments. Empty products, delayed opposition, altered rows and exhaustion before projection had their expected separate outcomes. All eleven focused fact, rule and query groups passed.

### Step 25.2e

- [Human](docs/command-line.md#support) and [engine](docs/runtime-api.md#named-support) clients share a request decoder and evidence records. The language reference distinguishes explicit support from classical conflict. All 38 command groups and 127 engine checks passed, including exact statuses, both proof references, malformed requests, terminal escaping, selection and session recovery.
- Independent review found repeated variable names omitted from the cost of each proof and a missing source excerpt for an unsupported second line. The shared binding charge and original statement locations now cover those cases. The reviewed tests exercise three large widths and an indented second line.
- One of six deliberate changes survived the original tests. A four-round cycle now detects stopping after one round. All six failed the intended tests on a second pass and all restored controls passed. The final independent review found no further issues in these corrections.

### Step 25.3

- The [scanner](lib/tfl/integrity.ml) evaluates denials against one closed proof table. A completed match carries its own binding and evidence for both signs. A stopped scan keeps completed matches and identifies its unchecked suffix. A failed preparation or closure withholds the report. This operation changes no classical verdict.
- [Five integrity groups](test/test_support_integrity.ml) passed, including the exhaustive 16 two-name input sets, alias and rule evidence, duplicates, aggregate overflow, exact allowance and partial reports. All 39 command groups and 132 engine checks passed. [Session tests](test/test_tfl_command.ml) compare statuses, counts, violations and evidence with fresh checks before and after reload, after an invalid replacement and after removing support. Repeat after Step 28.3 introduces incremental updates.
- The clean build's commands passed five [example](examples/disputed.tfl) checks. An independent two-name calculation tried every subset of four signed Reader facts and four directed Likes edges. Positive and negative Reader each imply the corresponding Flag for the liked name. Three constraints forbid both, positive, and negative Flag respectively. All 584 violations across 1,536 assignments on 256 graphs matched. Every cited rule parent led to an earlier matching fact.
- For the example with a second denial forbidding Book, 172 reduced allowances refused before enumeration and 182 returned exactly the completed prefix. The exact 8,845-unit allowance found both matches. One unit less preserved only the first and reported three of four assignments checked.
- Direct support, the disputed selection and both constraints cost 4,330, 7,456 and 8,845 units respectively. Shared evidence took 278 OCaml Marshal bytes. Whole reports took 320, 447 and 429 bytes. Median local CPU time per call over eleven batches of 100 on a compiled program was 7.93, 12.95 and 16.54 microseconds respectively. These are workload observations.
- Seven isolated changes tested disputed matches, retained prefixes, the next index, aggregate counts, report verification, partial exit status and serialized constraint IDs. All seven failed the intended tests. Independent review identified duplicate references that could pass text comparisons. Repeating one ID and dropping one reverse reference each survived before the stronger assertions. Both now fail. All restored controls passed. Final independent review confirmed both directions and the original source positions.
- Three forced runs of the full 71-test Dune suite passed on OCaml 4.14.5. A fourth clean build and run with the strengthened assertions took 16 and 103 seconds respectively. All 184 checked source, package, example and test files matched the final copy. All 201 frozen JavaScript tests passed. The full suite includes its usual differential and model checks. The separate long gates were not repeated because this work adds explicit operations and preserves existing inference behavior.
- No new dependency, build permission or external service. A limited local pattern scan of the changes since Step 22.1 found no private-key headers, common token formats or long literal credential assignments in the included files. This cannot exclude every possible secret.

### Step 8.1

- Checked the 2020 article, the tableau paper posted in 2023 for the 2024 issue, and the 2022 treatment of import. The [comparison](docs/existence.md#which-questions-change) fixes the denotation conditions before implementation. Each policy has separate syntax and proof steps.
- Probed the unchanged signed operation. A name with a property supplied a witness, self-identity followed, positive identity transferred a property and a bare inclusion left its particular open. All 19 signed runtime and decision groups passed.

### Step 8.2

- Added [source validation](lib/tfl/existence_syntax.ml) and shared the existing finite structure index through an explicit symbol list. The original finite operation still supplies its own vocabulary.
- [Four model groups](test/test_existence_models.ml), 18 existing finite groups and 19 signed groups passed. Tested empty X, distinct and shared owners, directed tuples, invalid structures, unsupported mixtures and input limits.

### Step 8.3

- The [proof tests](test/test_free_terms.ml) passed seven groups plus all four model groups. The independent enumeration compared 64 premise sets with eleven questions each. One named point and at most one additional witness suffice for these comparisons because every original restriction is universal or a fact at the name. No proof is inferred from a bounded sample.
- All eight targeted changes failed their intended tests after strengthening the refutation tests. Bypassing replay and omitting the opposing-sign check initially survived. The corrected tests preserve the source lines while changing the proof and use the genuine edge ID twice. Both restored controls passed and independent review confirmed the intended rejection paths.

### Step 8.4

- [Three groups](test/test_restricted.ml) checked empty, mixed and full classes, unnamed witnesses, coincident names, invalid restrictions, spans and aggregate limits. The eleven free-term and seven supplied-structure groups also passed.

### Step 8.5

- Every pair of eight dyads under five different restriction lists agreed with independent enumeration of all 16 two-class occupancies. All 320 comparisons replayed. Class-only witnesses did not become facts at a chosen name. Reusing evidence under a changed restriction or Free failed. All 16 existence groups passed.

### Step 8.6

- [Direct checks](test/test_import.ml) compared 256 distinct formulas against all 16 region occupancies, including no points, for 4,096 agreements. Both ordinary signs and complemented classes were checked. Cross-policy import, import on names or edges and a missing commitment were refused. All 19 existence groups passed.

### Step 8.7

- The [public interface](lib/tfl/existence.mli) fixes the policy in the request and evidence. The [proof checker](lib/tfl/existence.ml) generates ground obligations and requires every refuted alternative. All 65,536 ordered pairs of the 256 formulas agreed with the independent truth sets. All three subject-import squares and the nine-branch double denial passed. Removing an alternative or adding a spurious proof failed verification.
- A separate client linked against the clean staged package checked all 24 [comparison cells](docs/existence.md#which-questions-change) against the real operations, including the ordinary signed control. All 18 explicitly selected certificates verified. The documented OCaml examples compiled and ran.
- Another independent client tried 1,024 subsets of ten signed facts at two names, with 15 questions each. It enumerated both possible outer sizes through two points, all owner assignments, existing subsets, property subsets and directed edges. The 1,032 labelled interpretations suffice for these fixed-name facts because restricting to the owners preserves them. All 15,360 results agreed, including 7,050 conflicts, 3,846 Yes, 1,202 No and 3,262 Open.
- Six targeted changes to restriction enforcement, complement interpretation, whole denial, proof generation, extra branches and case coverage all failed their tests. All restored controls passed with the original hashes. Independent review found no remaining blockers. The [security record](SECURITY.md#audit-history) covers the resource checks and package review.

| Timed argument | Answer | Work units | Certificate bytes | CPU microseconds |
|---|---|---:|---:|---:|
| Free, A(t) to some existing A | Open | 12,138 | 547 | 124.77 |
| Same with E!t | Yes | 13,961 | 611 | 158.47 |
| All S are P to some S is P, require S | Yes | 9,570 | 427 | 78.31 |
| Same dyads under Language_adaptive without import | Open | 7,057 | 330 | 48.46 |
| Inhabited S and all S are P to the universal with both classes inhabited | Yes | 16,842 | 528 | 133.37 |

All five completed and verified at the exact limit. All five refused
one unit below it. Bytes use OCaml Marshal with sharing. Times are
local medians per call over eleven batches of 100 including parsing,
proof construction and replay. They describe this workload only.

On the locked OCaml 4.14.5 switch a clean Dune build took 18 seconds.
Three forced runs of all 75 Dune test executables passed in 101, 95
and 97 seconds. The 191 checked source, package, test and example
files matched the tested copy. The full suite includes the ordinary
differential and model checks. The separate long inference gates
were not repeated. All new meanings require an explicit policy
and the shared index extraction preserves existing judgments.

### Phase 8 follow-up review

The [review record](docs/phase-8-review.md) covers all seven steps.
Model verification now follows the supplied alternatives directly.
The shared finite evaluator charges for repeated symbol bytes.
The record includes the revised work measurements and the independent
checks for single commitments and overlapping spellings.

### Step 9.1

- Read Murphree (1998) in full and both 2019 tableau papers. The [contract](docs/numerical-terms.md) fixes the four forms, denial, zero and one, and the two dicta. The 2020 tableau paper was not accessible.
- A direct count confirmed that the printed zero-sum closure accepts `−25S+L` from `−6C+L`, `−20S+C` and an unrelated `+1X+Y`. A model with 26 exceptions satisfies all three premises. All 6,561 assignments of zero to two members to the eight regions of three classes respected the adopted rules.

### Step 9.2

- Added [source validation and direct counting](lib/tfl/numerical_syntax.ml) over region sizes. [Six groups](test/test_numerical_models.ml) passed. They cover the four forms and their denials over 525 models and seven values, equivalent forms, the largest value and its neighbours, malformed models and recovery after a limit.

### Step 9.3

- The [rules](lib/tfl/numerical.ml) keep the strongest bound per intersection and stop when none improves. [Nine groups](test/test_numerical_rules.ml) passed, covering Murphree's syllogisms, sorites, minimum memberships and their nearest failures.
- For 9,646 questions over every pair of 52 small claims the outcome matched a separate table closure. Each of the 1,394 settled outcomes held in all 6,561 models of zero to two members per region. That bounded comparison tests soundness. It establishes nothing about the unsettled questions.
- Changing any value, side, class, parent, rule, source or outcome failed verification. The unrelated premise of [Step 9.1](#step-91) leaves the invalid conclusion underived.

### Step 9.4

- [Eleven groups](test/test_numerical_rules.ml) passed, including Murphree's examples on pp. 357–361, the next value after each, removal of the maximum and maxima that are themselves derived.
- 10,395 questions over pairs and 20,000 over sampled triples from 54 claims matched the separate closure. All 6,612 settled outcomes held in every one of the 6,561 bounded models that satisfied the premises. Swapped parents, a changed remainder and the wrong rule name failed verification.

### Step 9.5

- [Twelve rule groups](test/test_numerical_rules.ml) and six model groups passed. Direct counting compared exact counts over the same 525 models and seven values. A minimum or maximum alone leaves the exact count underived, with a countermodel for each. Reordering, repeating or dropping a half failed verification. The formula printed in 2019 for exactly three holds with two.

### Step 9.6

- Added signed intersections, the simplification rule and the [public interface](lib/tfl/numerical.mli). [Seven model groups](test/test_numerical_models.ml) and [fifteen rule groups](test/test_numerical_rules.ml) passed.
- On 6,000 sampled arguments at zero and one, including intersections and complements, no settled outcome disagreed with the complete ordinary decision. They settled 3,658 alike. The ordinary decision settled another 744 that these rules leave underived.
- The first round of deliberate faults left several checker faults undetected, because each edited proof also broke a later line. Forged proofs with a single unsupported line now cover them. All 29 faults failed the final tests and the unmodified control passed.

| Timed argument | Outcome | Lines | Work units | Certificate bytes | CPU microseconds |
|---|---|---:|---:|---:|---:|
| All but 11 and all but 15 to all but 26 | Derived | 3 | 2,241 | 207 | 36 |
| The same to all but 25 | Not derived | 0 | 1,880 | 155 | 17 |
| Murphree's sorites, p. 356 | Derived | 7 | 5,021 | 343 | 47 |
| 11 and 15 of at most 20 to at least 6 | Derived | 5 | 3,597 | 273 | 30 |
| Exactly 10 with 6 in P to exactly 4 outside | Derived | 6 | 3,435 | 275 | 27 |

All five refused one unit below their work. Times are local means of
200 calls on OCaml 4.14.5 and describe this workload only. Existing
inference is unchanged, so the two long inference gates were not repeated.

### Phase 9 follow-up

- **A forged certificate could prove a false conclusion.** The first checker bounded input values and assumed that each premise is added once. Adding a line to itself 23 times wrapped the value below zero, and `verify` accepted `−0A+B` from `−5A+B` and an unrelated maximum. Derived bounds now stop at 10¹⁸ in both the search and the checker. The forged proof is a test.
- Contradictory memberships that tighten each other in small steps end in a conflict for small values and a limit error for large ones, never in `Not_derived`.
- Another 8,000 questions compared intersections with values up to five against 400 sampled region models each. All 4,538 settled outcomes held in the models that satisfied their premises. [Eighteen rule groups](test/test_numerical_rules.ml) passed.

- An independent reviewer wrote separate semantics, a complete decision for small cases and a second closure. It found no unsound outcome in 922,086 small arguments and no accepted false certificate. It did find uncharged work in `verify` for hand-built certificates and two easy conclusions that the rules missed. All four are fixed and tested.
- The engine moved to [counts.ml](lib/tfl/counts.ml) and [class_terms.ml](lib/tfl/class_terms.ml) for a second reading. The reviewer's program, extended to the new rules, then agreed on 433,104 further arguments. It rejected 2,322,936 altered proofs and accepted 8,685 whose conclusions do follow.

### Step 10.1

- Read Peterson (1996) and the 2025 account of Szabolcsi. The [contract](docs/quantities.md) separates four systems by reading, existence and context. The 1979 and 2008 originals were not accessible. Szabolcsi's subjective quantities stay blocked, since the account prints “most” and “few” in the same form.
- Compared Peterson's 105 printed forms with every one of the 4,000 figures and moods over 4,228 region models, taking “many” as one third. Two printed forms fail and the two obvious corrections hold. No other difference was found.

### Step 10.2

- [Tests](test/test_szabolcsi.ml) pair five written forms with Murphree's reading, including one that is consistent in one system and contradictory in the other. All readings matched direct counts on 150 models, and Tables 1 to 3 hold with a countermodel at the next value.

### Step 10.3

- Table 5 gives fewer than 8,000,000 P outside C, as printed. Two strict comparisons improve that by one, and a model shows that the next value fails.
- The first version counted upwards without end on “more S than M are P” with “all S are M”. The inclusion rule turns this into a conflict. 12,000 sampled arguments settled 7,184 questions without disagreeing with any of 600 random models. Forged difference lines were rejected.

### Step 10.4

- All 16,384 three-term arguments over eight quantities agreed with Peterson's four rules. The settled ones also held in the admissible models among 3,000 random ones. 12,000 longer arguments with intersections settled 8,970 questions without a disagreement in 500 random models.

### Step 10.5

- Checked all 4,000 moods and figures with “many” as 1/3, 1/1000 and 499/1000. Each gave exactly the 105 printed forms after the two corrections.
- 42 deliberate faults in the four modules were run. Three do not change a result: two are equivalent rewrites and one only changes the charge for a name. After new tests for wrong witnesses, unrelated pairs and late lines the others all failed.

| Timed argument | Outcome | Lines | Work units | Certificate bytes | CPU microseconds |
|---|---|---:|---:|---:|---:|
| Most, most to some, figure 3 | Derived | 4 | 7,194 | 224 | 39 |
| Almost all, many to some, figure 3 | Derived | 4 | 7,547 | 224 | 33 |
| Szabolcsi's Table 6 | Derived | 3 | 8,484 | 222 | 40 |
| Szabolcsi's Table 5 | Derived | 7 | 8,303 | 447 | 43 |

Times are local means of 200 calls on OCaml 4.14.5. Existing inference is
unchanged, so the two long inference gates were not repeated.

### Phase 10 follow-up review

- A second independent reviewer checked 550,890 count arguments and 409,264 share arguments against separate semantics, closures and premise orders, and about 17 million forged lines. It found no wrong answer and no accepted false proof.
- It did find that comparisons missed an inclusion when both classes of the larger pair are the same. “More S that are M than M” was left open. Its closure then showed that [Include](docs/quantities.md#szabolcsis-counts) needs an explicit condition on the pairs, and that `+nS+P` should give `+nS+S`. All three are fixed in the search and the checker.
- With the rules updated in both, the reviewer's programs found no difference in 930,407 further arguments against the final engine. A redundant step in the search was removed on that evidence.
- The final run of deliberate faults caught 42. Four survive and cannot make a proof wrong.
- The documented capacity for Peterson was too high and is now about 35 connected statements.

### Phase 10 test audit and final review

- A fresh reviewer checked commit `2584d04` against region models: 814,937 outcomes, 746,650 of them with proofs citing Members or Include, with no unsound answer. It also tried 25,742,160 forged Members and Include lines and found no false line accepted. Comparing 4.28 million arguments with the parent commit showed no answer lost. Its one finding was wording: Include needs each pair compared in some statement, not both in one. [Quantities](docs/quantities.md#szabolcsis-counts) now says so.
- The [test audit](docs/test-audit-quantities.md) reran the 42 earlier faults and added 35 more. Nine passed all four suites: three conflicts and a tighter `Within` maximum that the checker should refuse, two uncharged checker scans, a proportion conflict, an open answer with lines, and no check on the documented chain sizes. New tests catch each one. A cold review of those tests found a tenth, a maximum for another pair sharing a class, now also tested. Two survivors cannot make a proof wrong.

## 2026-12-21

### Step 11.1

- The [counting contract](docs/exact-counting.md) shows why finite models
  suffice for Murphree's constant bounds even on unrestricted domains.
  The other three readings explicitly range over finite models. Solver
  selection and implementation are pending.
- A temporary OCaml check assigned each labelled individual one of the
  eight membership patterns for A, B and D, over sizes zero through six.
  Direct counts on all 299,593 assignments agreed with the existing
  evaluators on the selected bounds, complements, exact counts, comparisons
  and shares. Evaluations were reused across equal region sizes. Of 3,003
  distinct size vectors, 210 had empty A and Peterson excluded the 553
  missing an instance of A, B or D. The check used 1/3 for “many”.
- Of 245,814 assignments satisfying `−2A+B` and `−3A+D`, none exceeded
  five exceptions to B ∩ D and 310 exceeded four. The Murphree rules
  returned `Not_derived` for five and their certificate verified.
- An independent Python enumeration checked the witness bound on two
  classes. For each of the 16 unions of the four regions it tested
  minima of 1 and 2, maxima of 0, 1 and 2, and exact counts of 0, 1 and 2.
  Capping each region at three preserves all eight tests, giving 256
  size vectors. For every satisfiable branch, including
  each way to deny equality, the minimum size was at most the sum of
  its lower bounds. The 128³ ordered arguments with two premises gave
  343,876 yes, 392,848 no, 1,031,724 open and 328,704 conflicts. These
  are reference results for this small fragment.
- All 47 groups passed across `test_numerical_models`, `test_numerical_rules`,
  `test_szabolcsi` and `test_proportions` under OCaml 4.14.5. The active
  switch lacked `qcheck-core`, so the checks used a temporary build of
  the locked 0.91 from cached source. This was a design step with no
  inference changes.

### Step 11.2

Chose [binary digits of region sizes](docs/exact-counting.md#deciding-the-region-counts).
The checks below used temporary Python and OCaml programs. The exact
operation is still to be implemented.

**Majorities.** For sizes zero through six, each labelled person could
have any of the eight memberships in M, P and S. Directly counting
members and nonmembers agreed with `Tfl.Proportions.evaluate` on all
299,593 assignments, reusing the 3,003 distinct region vectors. The
question was `Some_of` on `+(+M+P)+S`. The counts below include only
admissible models satisfying both premises.

| Shares of M in P and S | Models with a shared member in M, either system | Disjoint under Szabolcsi | Disjoint under Peterson |
|---|---:|---:|---:|
| Both more than half | 49,047 | 0 | 0 |
| One more than half, one at least half, per order | 66,495 | 0 | 0 |
| Both at least half | 101,331 | 16,225 | 10,764 |

The [rule tests](test/test_proportions.ml) ask whether some S is P.
The stronger question keeps the witness in M. The rules gave
`Not_derived` for all eight versions of that question. Every certificate
verified. The prototype returned open for the two weak halves under
each reading and yes for the other six cases.

**Refutations.** The prototype combined columns into distinct digit
sums. A separate check enumerated bit choices directly on the retained
columns. It accepted the evidence for all 24 checks of consistency and
the two polarities. The checker rejected all 65 attempts to remove a
single reachable state across six refutations. It also rejected all
six additions of an accepting state. Changing one size in the two-person
countermodel from one to two invalidated it under both readings.

| Refuting disjoint strict majorities | Nonzero columns | Digit sums | States | Transitions to check using the sums |
|---|---:|---:|---:|---:|
| Szabolcsi, equal columns merged | 4 | 12 | 19 | 228 |
| Szabolcsi, all reductions | 2 | 3 | 3 | 9 |
| Peterson, equal columns merged | 7 | 112 | 538 | 60,256 |
| Peterson, all reductions | 3 | 8 | 22 | 176 |

**Integer counts.** Using the 128 claims and 256 size vectors of
[11.1](#step-111), every ordered pair of one premise and one question
agreed with enumeration. There were 1,826 yes, 2,056 no, 11,990 open
and 512 conflicts. The [singleton example](docs/exact-counting.md#why-this-procedure)
needed 40 states and 320 transitions to exclude one. Zero and two
both had models. The [five-exception proof](docs/exact-counting.md#a-bound-the-rules-leave-open)
took 12 states and 48 transitions. The same premises allowed five
exceptions, refuting a bound of four.

**Cost limit.** Requiring exactly one member per class permits a single
occupied region. Trying that first avoids generating all digit sums.
Making the first two classes disjoint defeats that shortcut. Building
every sum before looking for a model exceeded the prototype's limit
of 100,000 sums at six classes. Checking for a model during construction
improved this case. The counts include the initial zero sum.

| Classes | Full set of sums | Sums built before success with the early check |
|---|---:|---:|
| 4 | 443 | 32 |
| 5 | 31,539 | 475 |
| 6 | Limit | 32,014 |
| 7 | Limit | Limit |

At seven the early check still reached the limit despite a two-person
model, one in the first class and one in all remaining classes. The
next checks on integer rows at 10¹² and 10¹² + 1 passed. The latter is
an internal threshold only. Digit sums are separate from OCaml work units.

The four numerical suites from 11.1 again passed all 47 groups under
OCaml 4.14.5. No runtime or test code changed.

## 2026-12-22

### Step 11.3

- [Numerical.Exact](docs/exact-counting.md#asking-and-replaying) checks
  its answer before returning. The [tests](test/test_exact_counts.ml)
  reproduced the 16,384 outcomes in 11.2. The rules settled 3,596 without
  contradicting any of the 256 size vectors. The integer decision also
  excluded the fractional solution for the singleton pair.
- All 10 exact groups and 29 existing Murphree groups passed. Replay
  rejected each deletion from the 12-state proof, missing denial branches,
  changed sources and false models. A work unit below the required amount
  stopped search with verification and independent replay separately.
  Retrying with the measured budget succeeded.
- Local OCaml 4.14.5 samples include automatic verification. Certificate
  bytes use OCaml Marshal for measurement only. The five-exception proof
  used 5,853 work units, 251 bytes and 61 CPU microseconds. At four the
  figures were 2,563, 157 and 28. The singleton test used 44,644, 834 and
  320 respectively.

### Step 11.4

- [Exact comparisons](test/test_exact_comparisons.ml) agreed with direct
  counts on all 9,216 ordered pairs of 96 claims under a premise limiting
  the whole domain to two. The 15 region vectors include the empty domain
  and people outside both classes. The rules settled 4,086 with no
  disagreement. All four new groups, ten exact Murphree groups and eight
  existing Szabolcsi groups passed.
- Strict inclusion gave yes in 2,911 work units, 183 certificate bytes
  and 34 CPU microseconds in one local call. A lower work allowance
  stopped the check and a fresh request recovered. Replay also rejected
  a changed second span, changed spelling and a different domain.

### Step 11.5

- The [fraction tests](test/test_exact_shares.ml) agreed with direct
  counts on 1,024 ordered pairs for a single subject and a signed
  predicate. Sizes zero through five cover every tested threshold and
  interval. The rules settled 416 with no disagreement. All five new
  groups, 14 earlier exact groups and ten existing share groups passed.
- All four combinations of strict and weak halves gave the expected
  overlap inside M. The rules left all four unresolved. Replay checked
  the three-state refutation and distinguished shares one person apart
  in a population of a trillion. The strict pair used 4,244 work units,
  195 certificate bytes and 41 CPU microseconds in one local call.
  Search and replay stopped at low budgets and a fresh call succeeded.

### Step 11.6

- [Peterson's exact operation](docs/exact-counting.md#petersons-quantities)
  agreed with direct counts on all 1,600 ordered pairs in the
  [share tests](test/test_exact_shares.ml). The rules settled 936
  with no disagreement. At a threshold of one third replay accepted
  ten of thirty as many and nine as few. A changed context, a missing
  instance and a proof with a required state removed all failed replay.
  The tests also cover a question that makes the base inconsistent.
- Strict overlap with import took 31,713 work units, 562 certificate
  bytes and 216 CPU microseconds in one local call. Both search and
  replay stopped at low budgets. A fresh request succeeded. The same
  Szabolcsi example used 4,244 units, 196 bytes and 45 microseconds.
- Phase 11 closed with 28,224 exact questions across four exhaustive
  families and 9,034 settled separately by the rules. The families
  cover two atoms with bounded counts, comparisons through domain
  size two and signed shares of a single subject at the tested thresholds.
  Larger intersections, context changes and refusals have separate
  focused tests. The totals exclude those tests.
- OCaml 4.14.5 built the install targets. All 76 groups passed across
  the answer policy, four existing numerical suites and three exact
  suites. The four examples in the [guide](docs/exact-counting.md#asking-and-replaying)
  compiled and returned yes. The new OCaml operations leave the existing
  inference paths separate. No change to file syntax, CLI or dependencies.

### Phase 11 review and test audit

- The [independent checks](docs/test-audit-exact-counting.md) found no
  wrong production answer or accepted false certificate. Direct enumeration
  agreed on 390,625 arithmetic systems and 10,000 multi-premise questions
  with a domain bound. Small models contradicted none of the completed
  answers in 4,000 sampled share questions. Twenty-six Peterson requests
  reached the work limit.
- The three exact suites missed 17 of 48 deliberate faults. An independent
  review found two more gaps involving “almost all” and nonzero state bounds.
  A second reviewer checked the added examples. The revised suites caught
  all 50 faults. All 81 groups in the eight relevant suites passed twice.
  The install targets built. No production code or language changes.

### Step 12.1

- [Counted positions](docs/numerical-relations.md#counted-positions)
  preserve order, tuple roles and individual prefix spans. The tests
  distinguish exact zero, vacuous universals, predicate quality and
  numbers inside quoted names. Counts on parts, arity drift, malformed
  numbers, levels and over-budget inputs were refused.
- Five [parser groups](test/test_counted.ml) passed along with 12
  polyadic, eight supplied-structure, eleven finite and seven numerical
  model groups. The original parser still refuses inline counts.

### Step 12.2

- [Counted_finite](docs/numerical-relations.md#a-supplied-structure-or-a-supplied-size)
  uses 7F's membership, interpretation space and rank replay. The
  [independent census](test/test_counted_finite.ml) checked eight
  truth values on all 16,384 two-point interpretations. All 131,072
  agreed. Five decisions and their certificates also agreed with the
  census. The two-book implication used 2,981,983 work units. Sharing
  to separate choices used 3,058,075 and the open reverse used 2,896.
- The tests cover a five-point countermodel, empty restrictions,
  aliases, malformed tuples, forged ranks and intervals, size limits
  and work exhaustion with recovery. Install targets built and all
  86 groups across ten relevant suites passed. The shared helper
  extraction preserves the ordinary finite and binary interpretations.

### Step 12.3

- [Counted_rules](docs/numerical-relations.md#limited-derivations)
  reproduced Murphree's five substitutions, including their order,
  parents and roles, in 7,601 units and 587 bytes of OCaml Marshal
  evidence. Each scope order works on its own. Crossed roles and each
  claim one above a derived minimum were left underived.
- The [tests](test/test_counted_rules.ml) checked 30 local implications
  on all triples of subsets of three points, 15,360 cases. They include
  a countermodel to weakening inside equality, the corrected 2025
  Table 4, altered steps, refusal and recovery. Five rule groups and
  the 33 counted syntax, finite and Murphree rule groups passed.

### Step 12.3a

- [Counted_general](docs/numerical-relations.md#general-decisions)
  decides aligned blocks over arbitrary domains. The [test](test/test_counted_general.ml)
  compares three judgments. From exactly two books, one follows in
  general, at size two and by weakening. Three is open in general,
  false at size two and underived. Both questions conflict at size
  one. The general implication took 4,610 work units and 316 bytes
  of OCaml Marshal evidence.
- An independent binary census matched all 9,604 pairs of 98
  statements on 3,431 populations. These enumerate zero to six
  objects and multisets of up to six subject row sums. For the
  tested thresholds through two, retaining up to three hits and
  three misses per row suffices. Larger rows can be padded to six
  on a side with at least three. Keeping up to three relevant
  subjects for each of two outer comparisons preserves both truths.
  Higher arities and multiple premises have separate focused tests.
- Automatic replay caught a search that took a numerically larger
  mask even when it omitted a premise. Search now looks up only the
  two masks satisfying every premise. Tests cover both directions,
  shared class sizes across prefixes, altered proofs, malformed
  trees, unsupported mixtures, work refusal and recovery.
- OCaml 4.14.5 built the install targets. All 174 groups across
  19 relevant suites passed, including 22 in the four new suites.
  All five [examples](docs/numerical-relations.md) compiled and
  returned the documented results. Phase 12 adds explicit OCaml
  operations. File syntax, CLI, existing inference behavior and
  dependencies stay the same.

### Phase 12 review and test audit

- The [independent checks](docs/test-audit-numerical-relations.md)
  matched all 56,448 two-premise questions in a bounded family of
  three-place statements and 4,000 sampled structures with two to
  nine roles. No wrong verdict or accepted false proof was observed.
- The original suites caught 34 of 60 deliberate faults. Two fresh
  reviews prompted 12 more cases. The revised tests caught all 72.
  The checks distinguish argument order, missing premises, altered
  certificates, count limits and work shared by search and replay.
- OCaml 4.14.5 built the install targets. All 183 groups in 19
  relevant suites passed twice. The full development suite passed
  on OCaml 4.14.4. No change to production code or dependencies.

### Step 13.1

- The [modal contract](docs/modal-tfl.md) fixes two placements of
  necessity and possibility. The [indexed interpretation](docs/modal-tfl.md#which-interpretations-count)
  uses a shared nonempty domain, changing classes and access to
  every world. The published strength ranking cannot license
  arbitrary changes of scope. The 1988 and 2020 fifth conditions
  disagree on the argument in footnote 7 of the 2020 paper.
- Two temporary checks used two labelled people in two worlds,
  with world 0 actual. Python evaluated quantifiers over individual
  memberships. OCaml used set intersection and union for modal
  predicates and Boolean operations on complete statements.
  For each of A, E, I and O, all four axioms held on all 256
  interpretations of S and P. Denying twice restored the reading.
  Moving necessity from statement to predicate failed in 17, 17,
  12 and 12 cases respectively. Moving possibility from predicate
  to statement failed in 12, 12, 17 and 17.
- Assigning S, M and P independently gave 4,096 interpretations.
  Of 125 choices of placement and force on the two premises and
  conclusion of Barbara, 39 had no counterexample at this size.
  These included all twelve entries of Table 5 and nine of Table 6
  (plain Barbara occurs twice). Both orders of necessity and
  possibility in the footnote pattern survived. Replacing the
  necessary major by a plain one gave 121 countermodels. The
  [three invalid variants](docs/modal-tfl.md#barbara-as-a-discriminator)
  II(r), I(d) and II(d) had 108, 176 and 176 countermodels.
  The enumeration proves no general completeness result.
- OCaml 4.14.5 passed 39 groups across statement scope, statements,
  signed terms, existence models and counted syntax. Both ordinary
  readers refused all eight proposed modal spellings tried. Ordinary
  dyads and quoted operator names still parsed in the core. This
  step changed documentation only. The modal reader comes next.

### Step 13.2

- [Modal syntax](docs/modal-tfl.md#reading-a-claim) keeps operators
  on statements and predicates distinct through printing and denial.
  The parser shares ordinary tokenization and keeps original spans.
  All twenty forms round-trip. Step 13.2 passed 45 groups in six suites.

### Step 13.3

- The [indexed tableau](docs/modal-tfl.md#running-and-replaying-a-proof)
  rechecks every line and branch. Direct evaluation of supplied models
  agrees with independent set operations on 5,120 claim values.
  The 100 strength comparisons gave 52 proofs and 48 countermodels.
  The 16 wholly modal Barbara patterns within one placement gave
  seven proofs and nine countermodels. All 52 groups in seven suites
  passed, including rejection of incorrect world and individual indices.

### Step 13.3a

- [Plain and mixed arguments](docs/modal-tfl.md#supported-mixtures)
  cover all 21 entries in Tables 5 and 6, including their shared
  plain Barbara. Both premise orders passed. Among all 64 plain
  first-figure patterns with the stated term order, the four
  controls proved and the other 60 returned outside-fragment errors.
- [All 125 placements](docs/modal-tfl.md#proof-checks) gave 23 proofs,
  14 countermodels and 88 refusals for distinct S, M and P. A separate
  temporary check included all five ways to identify these class names.
  Across 625 cases it found 157 proofs, 30 countermodels and 438
  refusals. All returned evidence replayed and agreed with enumeration
  on two worlds and two people, requiring equal names to have equal
  memberships. When all names coincide either premise can supply the
  major, so two additional inputs fit a supported argument.
- OCaml 4.14.5 built the install targets and passed 233 groups across
  25 suites, including the nine Phase 12 review groups. All three
  examples in the modal guide compiled and ran. The full development
  suite passed on OCaml 4.14.4. Ordinary inference, file and command
  syntax and dependencies keep their existing behavior.

### Step 14.1

- The [relevance contract](docs/relevance.md) specifies occurrence
  flags, individual labels, closure and proof coverage. The 2022
  diagrams and the 2023 worked proof require flag coverage across
  the tips of one tree. The 2024 abstract describes the motivation.
  Its full text was unavailable.
- A temporary Python check evaluated all three-class dyads over
  the 255 nonempty sets of membership patterns. Exactly 18,153
  of the 46,656 ordered two-premise arguments were classically
  valid. Restricting the term positions to the first figure gave
  AAA, EAE, AII and EIO. On three Boolean labels, 36,885 of
  74,088 arguments held under all eight valuations. These totals
  include repeated names and repetitions of the conclusion. They
  test ordinary validity separately from the relevance criterion.

### Step 14.2

- [`Tfl.Relevance`](docs/relevance.md#checking-an-argument) checks
  flat categorical arguments and flat labelled statements separately.
  Each proof retains its point, closure pairs, occurrence flags and
  defects. Direct replay checks a proof. Report verification repeats
  the search to check alternatives, usage and coverage. No inference
  about unused premises follows from their absence in a partial search.
- The [tests](test/test_relevance.ml) compare ordinary validity and
  countermodels against the independent semantics from Step 14.1.
  All 46,656 categorical and 74,088 labelled arguments agreed. Of
  the 18,153 and 36,885 valid arguments, respectively, the analyzer
  found 252 and 4,545 relevant. For valid categorical cases with
  distinct names within each pair the tests also check the signed
  counts and particular count independently.
- Tests cover the four first-figure moods, detachment, explosion,
  verum ad, petitio principii, non causa ut causa, duplicate premises
  and alternative proofs. They reject forged branches, witnesses,
  flags, coverage claims and countermodels. Modal and numerical
  combinations are outside this profile. The [source limits](docs/relevance.md#sources-and-choices)
  from Step 14.1 still apply.
- A temporary OCaml check with seed 1402 generated 6,000 arguments
  per language with three to eight premises and reversed each list.
  Every search completed, agreed with direct evaluation and passed
  report verification. Reversal preserved relevance and which
  occurrences participated in at least one proof.
- A separate 64-premise chain proved relevant in 318,144 work units
  and passed replay. A second example with 31 pairs of duplicate
  steps before a short proof exhausted the default work budget
  and returned `Resource_limit` without a verdict.
- OCaml 4.14.5 built the install targets and passed 243 groups across
  26 suites. Both OCaml examples in the guide ran. The duplicate
  example produced four proofs using 3,678 work units. The full
  development suite passed on OCaml 4.14.4. Existing inference,
  command and file syntax and dependencies keep their prior behavior.

### Phase 14 review and test audit

- The [independent proof checks](docs/test-audit-relevance.md)
  agreed on 123,882 arguments with up to two premises and 12,000
  longer arguments in both premise orders. A separate four-name
  sample checked 62,118 searches at different proof limits.
- Direct replay accepted exactly the 14 expected proofs among
  720,600 candidate traces. The original tests missed changes to
  premise use, closure, supported syntax and resource checks.
  The [revised suite](test/test_relevance.ml) caught 50 of 51
  deliberate changes, including eleven from [independent review](docs/test-audit-relevance.md#independent-review).
  The remaining change looked up the same closing literals with
  redundant comparisons.
- OCaml 4.14.5 built the install targets and passed 251 groups
  in 26 suites twice. The full development suite passed on OCaml
  4.14.4. No production code or dependencies changed.

### Step 15.1

- The [2023 profile table](docs/synthetic-tfl.md#source-and-profiles)
  reconstructs the eight systems in Section 2.5. A separate subset
  check covered all 512 triples for absorption, distributivity and
  complement, with 12 single-feature inclusions.
- Table 6 and the trees in Figures 11–12 distinguish the accounting
  vector from semantic denial. The numerical example yields 19.
  The relational example leaves three subjects and preserves four
  objects. Table 3 requires an explicit exception to a literal
  reading of the strength ranking. All three are conformance cases.

### Step 15.2

- [`Tfl.Synthetic`](lib/tfl/synthetic.mli) now admits α, ν, ρ and
  νρ for the two first-figure schemas. Occurrences retain their
  spelling and source span. Direct replay reconstructs a cited pair.
  Report verification repeats the bounded search.
- The [tests](test/test_synthetic.ml) compared 736 combinations of
  bounds, signs and premise orders with the two exact rules. All
  88 matches held for each of the 512 interpretations of three
  classes on three individuals. Other checks cover the four
  ordinary moods, duplicated and unrelated premises, the count
  ceiling, evidence changes and work refusals.
- The install build and 52 groups across synthetic TFL, numerical
  models and rules, and relevance passed on OCaml 4.14.5.

### Step 15.3

- μ and μρ align source positions after denial. The checker records
  the individual, common and individual-dependent worlds, modal
  comparison and counts of outer diamonds. Tests check duality
  against `Modal`, stale indices, extra premises and both reductions.
- For each ordinary mood the 125 placements were tried in both
  premise orders. In one order 149 of 500 had proofs, 344 had a
  counterexample on two worlds and two individuals and seven were
  outside the published side conditions despite no counterexample
  at that size. All matched the independent finite check together
  with the side conditions. Each case covered 4,096 interpretations.
  The four affected suites passed 43 groups on OCaml 4.14.5.

### Step 15.4

- νμ checks the placement of the numerical bound as well as the
  three world matches. For instance two possible memberships at
  different worlds can each fall under the one allowed exception.
- Of 1,000 counted modal cases in one premise order, 288 had
  proofs, 696 had counterexamples and 16 were excluded by the
  source conditions despite no counterexample at this size.
  Reversing the premises preserved every result. The permanent
  check uses all 262,144 interpretations of three names over two
  worlds and three people for each case. Two people missed 11
  counterexamples for the positive predicates. A separate matrix
  calculation with three and four people confirmed the distinction.
- All 56 groups across synthetic TFL, modal syntax and tableaux,
  numerical models and rules passed on OCaml 4.14.5.

### Step 15.5

- The [relational example](docs/synthetic-tfl.md#running-and-replaying-the-example)
  combines ν, μ and ρ. All six matches close in the actual world.
  Subject and first object counts balance separately. The compiled
  guide returned `Ok true` for both checks. Derivation used 4,327
  work units and the OCaml 4.14.5 marshalled report took 463 bytes.
- The [suite](test/test_synthetic.ml) checked all 512 profile
  triples, 12 one-feature reductions and all six orders of the
  three premises in each of eight profiles. Replay rejected altered
  positions, worlds, participants, substitutions, charges and a
  cyclic trace. Misplaced modalities and unsupported object forms
  failed at input.
- Direct evaluation of the uncounted projection found 14,467 of
  262,144 one-world structures on two individuals satisfying the
  premises. All satisfied the conclusion. With fixed classes and
  sampled relations on two worlds and five individuals, 485 of
  2,000 structures met the original premises. All met the goal,
  184 with exactly three qualifying subjects in both worlds.
- OCaml 4.14.5 built the install targets and passed 265 groups
  in 27 suites, including 14 synthetic groups. The forced full
  development suite passed on OCaml 4.14.4.

### Phase 15 review and test audit

- [Independent review](docs/test-audit-synthetic.md) found that a malformed
  role suffix could be used in a verified proof. The synthetic reader
  now checks the entire relation head. Diagnostics distinguish malformed
  text from excluded features and keep the offending token's span.
  The proof rules, public interface and other profiles retain their
  previous behavior.
- A comparison against `018df08` on 40,000 inputs preserved every
  retained report. All 888 new refusals had a trailing subscript on a
  relation head. Independent checks covered 500 counted modal cases
  and 720 relational variants.
- The [revised tests](test/test_synthetic.ml) detected 50 of 51
  deliberate changes. The remaining condition duplicates a restriction
  already enforced by the world labels. A fresh reviewer checked
  the final corrections in 3,600 cases across eight profiles.
- OCaml 4.14.5 built the installation and passed 270 groups across
  27 suites twice. The full development suite passed on OCaml 4.14.4
  and the final incremental run passed. Both guide checks succeeded
  against the install tree.

### Step 16.1

- The [source map](docs/moss.md#which-results-apply) compares Tables
  1–14 and 19–23 of [Castro-Manzano (2026)](https://doi.org/10.6018/daimon.466741)
  with Moss on complements and comparatives, Pratt-Hartmann and Moss
  on relational grammar and Kruckman and Moss on nested terms.
- The sources differ on the empty domain. Requiring at least one
  point changes the consequence of including every non-P in P.
  A converse swaps the ordered pair. Transitivity is an additional
  condition on selected relations. Neither a two-variable bound
  nor completeness of a finite list of rules transfers to all eleven
  selections. Step 16.2 is split by selection for separate checks.

### Step 16.2a

- Added `Tfl.Moss.compile`, `ask` and `verify`. Proofs replay on
  the re-read propositions. Models also have to satisfy the original
  formulas. A separate existential over the universe implements
  `Nonempty` without adding vocabulary.
- The Moss and binary tests passed. Paths, reversal, identity, aliases,
  Unicode, quoted names, invalid syntax, fixed names and changes to
  the target text or domain are covered. Direct binary evidence agrees.

### Step 16.2b

- Both Moss groups passed. One hound that is a pet witnesses an
  overlap of pets and dogs after inclusion. Two overlaps with Pet can
  be witnessed separately. Re-reading the generated TFL returns the
  same verdicts. The witness order introduced in Step 16.2d can
  change the proof shape or numbering of the individuals.

### Step 16.2c

- Three Moss groups passed. Checked contraposition, disjointness,
  negative answers, inconsistent premises, both complement spellings
  and the empty-domain distinction. The positive languages reject
  complemented nouns.

### Step 16.2d

- With the ordinary last-in-first-out queue, the denial in Table 6
  exceeded 32 points even after reversing the claims. Each fresh
  individual could introduce a new witness ahead of the Dog or Cat
  obligation that would close the branch. Moss search and replay
  now serve the oldest witness first. The binary entry points retain
  their prior order, rules and budgets.
- Four Moss groups and 19 binary and scope groups passed. Table 6
  holds. Removing the premise supplying a cat leaves it open.
  Checked swapped pairs, missing edges, empty object classes, both
  object quantifiers, disallowed nesting and role suffixes.

### Step 16.2e

- Five Moss groups passed. A witness seeing a non-cat entails a
  non-cat exists, leaves cat existence open and refutes the matching
  absence claim. Checked the shallow grammar on both sides and the
  restriction to at least one noun literal.

### Step 16.2f

- Six groups passed. Checked all three Table 10 patterns, two
  reversals in the universal reading of Table 7, and direct TFL
  countermodels to the stated readings of Tables 8 and 9.
  A negative restriction inside a clause or two negative outer
  terms require the dagger variant.

### Step 16.2g

- Seven groups passed. The inclusion from hounds to dogs reverses
  for non-dogs and non-hounds and reverses again under a universal
  object. The converse direction stays open. Both plain RC and the
  shallower R† reject the combined construction.

### Step 16.2h

- All four Table 11 cases and the giraffe chain of Table 12 close
  under the declared comparison. Without it, ordinary TFL and RC
  find countermodels. Replaying without the declaration fails.
- The opt-in tableau propagates transitive pairs and checks returned
  structures by enumerating triples. It always branches on a fresh
  point when transitivity is active. Reaching the cap refuses the
  search. No completeness claim relies on a size bound for this case.
- Eight Moss and 30 binary, scope and statement groups passed.

### Step 16.2i

- Nine groups passed. Non-P and non-Q can occur in the comparison
  rule. Its analogue for missing edges and its analogue for an
  unrelated verb each have countermodels. Plain RC(tr) refused the
  complemented object.

### Step 16.2j

- Ten groups passed. Both converse spellings use roles 2 then 1.
  Table 14 follows with opposition and stays open if smaller is
  independent. All eight patterns of Table 13 are exercised.
- The sixth conclusion as printed on pp. 116 and 126 is open. In a
  three-point chain with Q at the top and P at the bottom, the middle
  point satisfies the premise. Q reaches P, not conversely. The test
  checks the printed and forward conclusions separately.

### Step 16.2k

- Eleven groups passed. Tested converse with negative subjects,
  negative verbs and nested negated objects. The R* outer polarity
  test permits a negative noun opposite a positive clause. Confirmed
  that only the dagger variant accepts the negative object here.

### Step 16.3

- The [example](docs/moss.md#try-an-argument) shows a four-point
  countermodel without transitivity and a checked proof with it.
  Direct TFL also permits a compound intersection outside positive S.
  The [source notes](docs/moss.md#reading-the-published-examples)
  preserve the explicit readings and countermodels for Tables 8,
  9 and 13.
- [Independent review](docs/test-audit-moss.md) covered source
  evaluation, the refusal boundary, witness order and evidence replay.
  Fixed punctuation classification and removed redundant nonempty
  witnesses. The test suite caught all 23 sampled faults after
  strengthening the checks.
- The forced development suite and subsequent incremental runs
  passed. On OCaml 4.14.5 all 290 groups in the 28 related suites
  passed twice. The install tree and guide examples passed their
  checks. The graph and manifest include the reader and tests.

### Step 26.1

- The [module contract](docs/modules.md) fixes declaration visibility,
  explicit paths and profile selection before accepting new syntax.
  The reading club requires both an imported rule and a local rule.
  The two-model check for Ben guards against treating absence as denial.
- Checked the decision against the current declaration, named relation
  and rule contracts. This step changes documentation only.

### Step 26.2

- `Tfl.Modules.load` checks the import graph, qualifies declarations
  and passes the combined theory to the existing ground and rule
  validators. A small POSIX binding pins each path component with
  `openat`. The bounded reader also checks the opened file.
- On OCaml 4.14.5 the ten module groups passed, including exactly
  128 files and exactly 1,024 imports followed by refusals one over.
  Source file, declaration and three rule suites passed twice
  (43 groups per run). The install tree built.
- An isolated removal of the extension guard escaped the original
  test because the wrong-case file was absent. With a real source
  at that path, all ten isolated changes to the loader and linker
  were detected.
- Independent review found that parser positions and the arity
  declaration line referred to generated input. Diagnostics now map
  back to the original field and name. The direct declaration reader
  now guards both input sizes and malformed UTF-8. The new checks
  distinguish pre-open traversal rejection from missing files.

### Step 26.3

- [Ask and replay](docs/modules.md#questions-and-replay) retain original
  file bytes, module identities, relative paths, declaration and rule
  spans and the object declarations used in each substitution. The
  proof uses the existing named rule engine. The new interface does
  not change inference for existing programs.
- The reading club completed two questions and refused the private
  reference. Ada was eligible and Ben's status stayed open. Each
  proof used three scans and two additions. On a run from another
  directory, Ada took 195,954 work units and 2.245 ms, Ben 197,676
  units and 1.431 ms. OCaml Marshal measured 3,050 and 3,062 bytes
  for the in-memory evidence. These are sample timings and sizes.
- The [independent review](docs/test-audit-modules.md) records 64
  two-name comparisons, the guard and replay tests, source diagnostics,
  forced suite, install-tree check and the isolated failure experiments.

### Phase 26 follow-up review

- [Correctness and test review](docs/test-audit-modules.md#phase-26-follow-up)
  covered import locations, relation roles, original names, multiline
  diagnostics and exact descriptor limits. A positional read replaced
  the first repair's assumption that reported file size is accurate.
- [Local security checks](SECURITY.md#audit-history) covered filesystem
  access, work and field limits, terminal output and package contents.
  The loader and linker now stop earlier on oversized inputs. The
  reading club escapes output while retaining exact evidence.
- The refactor preserved both example answers, work counts and proof
  sizes. Three forced Dune runs passed. The final six focused suites
  passed 67 groups three times. The revised tests caught all 40
  isolated changes. Phase 27 remains next.

## 2026-12-23

### Step 27.1

- The [project contract](docs/projects.md) uses the directory of the
  explicitly selected `logibra.json` as its root. One entry supplies the
  scope for questions. The manifest pins the language and profile.
  Declared data counts toward build identity. Phase 34 will define how
  external records can supply facts.
- The [example](examples/reading_club/logibra.json) parsed as JSON with
  the five required fields and matched the guide byte for byte. An
  external OCaml check loaded its entry through the existing module
  interface, checked the profile and file order, and compared
  reports after relocation with a different working directory.
  Four snapshots produced eight replayed answers and four private-name
  refusals. A comment invalidated the earlier evidence. Adding Ben
  to Staff changed his answer from open to yes.
- Single-file `tfl check --json` gave identical output beside an absent,
  valid or malformed manifest. All 24 module groups and 39 command
  groups passed. This step adds a specification and example only.
  The command implementation and fingerprint comparisons remain in
  Steps 27.2 and 27.3.

### Step 27.2

- `Tfl.Modules.build`, `tfl check` and `tfl build` use one pinned root
  and one work budget for manifest validation, module linking and
  declared data. [Build JSON](docs/projects.md#build-output) exposes
  the qualified program. Both commands report the fingerprint. The
  loader never interprets declared data as premises.
- Digestif supplies streaming SHA-256 for the compiler and project
  identities. The [dependency check](SECURITY.md#audit-history) covers
  cost and advisories. The regenerated lock changed only the install
  scope of Digestif and Eqaf. Both manifests passed opam lint. Locked
  dependency dry runs with and without tests needed no changes in the
  development switch.
- The first dispatch treated `wrong.TFL` as a project. Selecting only
  `logibra.json` automatically preserves the suffix diagnostic.
  Charging the decimal digit count of the work limit also let a
  smaller limit save one unit on retry. The fixed reservation now
  gives the same cost at the exact boundary and refuses one less.
- The install build and all 82 focused groups passed, covering six
  project groups, 24 module groups, 12 source-file groups and 40
  command groups. The command cases launch the executable and check
  both output streams.

### Step 27.3

- Clean release and development builds on OCaml 4.14.5 produced the
  same 996 bytes for `tfl build --json` on the reading club.
  [Independent calculations and review](docs/test-audit-projects.md)
  confirmed compiler identity and project fingerprint. The separate
  installed-library consumer passed. Changing one compiler input
  changed both identities. Restoring it reproduced the exact output.
- Each build took 18,630 work units. Observed build times were 5.029
  and 1.565 ms. Across both copies four questions completed in three
  rounds each and two private references were refused. All answers
  replayed, including both first-copy answers on the second snapshot.
  The table uses OCaml Marshal bytes for evidence and wall-clock
  milliseconds for each request. Refusals carry no work or proof value.

  | Goal | Verdict | Work per answer | Evidence bytes | Ask, copies 1 / 2 | Replay, copies 1 / 2 |
  |---|---|---:|---:|---:|---:|
  | Ada eligible | yes | 195,954 | 3,050 | 18.596 / 7.039 | 6.655 / 2.504 |
  | Ben eligible | open | 197,676 | 3,062 | 10.975 / 5.651 | 4.848 / 2.522 |
  | Ada on Staff | private name refused | — | — | 0.053 / 0.034 | — |

- The [diagnostics](docs/projects.md#missing-configuration) distinguish
  missing fields, input paths and import sites. Both human and JSON
  errors previously displayed a line from data also imported as source.
  Checking the path before opening it prevents this disclosure.
- Three forced Dune suite runs passed during the phase in 206, 217 and
  212 seconds. After the last test additions the ordinary suite, build,
  install build and isolated project tests passed. All 91 focused groups
  passed three consecutive times and caught 33 isolated changes.
  This work changes the project interface and preserves inference
  behavior. The extended inference gates did not apply.

### Phase 27 follow-up review

- The [correctness and test review](docs/test-audit-projects.md#phase-27-follow-up)
  reproduced a relative build failure in a deep working directory.
  The loader now opens the selected directory directly and carries the
  checked manifest as one value through graph loading. The
  [security checks](SECURITY.md#audit-history) covered root selection,
  diagnostic output, install contents, CI and locked dependencies.
- The refactor preserved all compared results across 592 command cases.
  The follow-up correction to work exhaustion changed twelve validation
  messages. The reading club still costs 18,630 build units with the
  same program, questions, proof sizes and replay outcomes. Compiler
  source changes intentionally give projects a new fingerprint.
- Three forced full runs passed during review, the last in 157 seconds.
  All 96 focused groups passed three times on the final code. The tests
  caught all 38 isolated changes after strengthening six cases.
  Step 28.1 remains next.

### Step 28.1

- Recorded the [acceptance workload](docs/sessions.md#acceptance-workload).
  [Session](lib/tfl/session.mli) retains the source behind a compiled file
  and checks a whole candidate before returning a new immutable version.
  No file edits, new dependencies or changes to inference.
- On OCaml 4.14.5 all five [session groups](test/test_session.ml),
  12 source-file groups and 29 public runtime groups passed. The checks
  cover duplicate occurrences, Unicode and CRLF, earlier uses of a changed
  declaration, retained versions, invalid edits and the byte, line and
  proposition boundaries.

### Step 28.2

- The [REPL](docs/command-line.md#repl) and installed OCaml consumer
  use the same session operations. The human listing escapes control
  characters. The JSON stream preserves line contents and reports edit
  status and the new statement and declaration locations.
- All 45 command and five session groups passed, as did the install
  build and library consumer. Verified file preservation, malformed
  commands, failed reload after edits and successful reload from disk.
  The existing engine continues to take complete programs.

### Step 28.3

- [Session reuse](docs/sessions.md#what-carries-over) preserves classical
  consistency evidence for identical premise trees and the initial
  support index for identical located inputs and names. The
  [rule evaluator](lib/tfl/session_rules.ml) checks actual dependencies
  for each rule and round. Every scan starts from written support,
  keeps fresh work accounting and reconstructs the source references.
  Each edit still validates the complete source.
- The [Step 25.3 comparison](#step-253) now includes in-memory edits.
  [Independent checks](docs/test-audit-sessions.md) covered 800 seeded
  edits, final support removal in a cycle and 256 two-name graphs.
  A pre-phase engine and the current engine returned identical bytes
  for all 768 compared requests. The live session agreed with the
  independent calculation on 584 violations and 1,024 parent references.
- On the [100-name workload](docs/test-audit-sessions.md#workload-measurements)
  median local CPU time for an edit and scan was 3.984 ms versus
  4.457 ms for fresh compilation and scanning. A repeated scan took
  1.655 ms versus 3.222 ms. The proof JSON matched byte for byte.
- Independent review covered reuse and work limits, test assertions
  and the REPL stream. All 25 isolated faults were caught after
  [five stronger checks](docs/test-audit-sessions.md#deliberate-faults).
  The final 126 focused test groups and 132 process checks passed
  three times in 4, 3 and 4 seconds. A separate project used the
  temporary installation successfully. All 201 frozen JavaScript
  tests passed.
- Four forced full Dune runs passed in 107, 107, 117 and 161 seconds
  on OCaml 4.14.5. The last additional serialized parent assertion
  followed the fourth run and passed the focused runs above. Existing
  inference behavior is preserved, so the separate extended model
  and differential gates did not apply. No new runtime dependencies.
  Step 29.1 is next.

### Phase 28 follow-up review

- The [review](docs/test-audit-sessions.md#phase-28-follow-up) found no
  reproducible stale answer or leak. A session now retains immutable
  support data for a new proof table per scan. Rule-free scans skip
  history construction. Source listings and snapshot summaries render
  only the requested output format. All 18 compared transcripts matched.
- The [new history suite](test/test_session_history.ml) checks 720
  edit orders, alternate branches, exact two-parent proofs and simultaneous
  firing. All 146,949 sampled workload outcomes across five exhaustive
  allowance sweeps matched fresh checks. All 35 isolated faults were
  detected after strengthening the proof and retention checks.
- The [100,000-edit workload](test/session_stress.ml) measured 30,752
  live OCaml heap bytes after release at each of 20 checkpoints in the
  final run. Reuse saved time for comments and independent facts.
  Full recompilation remained faster for some other workloads.
- Three forced Dune runs passed on OCaml 4.14.5 in 145, 141 and 143
  seconds. The third included the additional simultaneous rule test.
  The final 129 focused groups and 132 command-process checks passed
  three times in 13, 6 and 7 seconds. The separate installed consumer
  and 201 frozen JavaScript tests passed. No inference changes or new
  dependencies. Independent review checked both the implementation and
  the repaired tests. [Step 29.1](PLAN.md#phase-29--stable-proofs-and-provenance)
  remains next.

### Step 29.1

- Added the [versioned evidence writer](docs/evidence.md) and typed
  verification for 51 operations. Generated concrete codecs use the
  existing OCaml compiler at build time. No new package or inference rule.
- Module replay takes the original dependency-ordered texts through the
  same path validation, graph traversal, scope resolution and rule checker
  without a filesystem reader. Ordinary file loading retains its reader.
- Four evidence groups, 24 module groups and 17 project groups passed.
  The evidence tests include a cyclic value, a changed model, altered
  premises, rejected closure and a project removed before verification.

### Step 29.2

- Added typed, bounded decoding and offline replay with an optional
  independent request. Included the separate Safe.check argument operation.
  The test suite freezes the [version 1 declarations](docs/evidence-v1.txt).
- All 52 operations passed byte-for-byte round trips. The 18 groups
  include every strict prefix of an atomic record, changed source identity,
  a self-reference, an escaped witness, changed scope and world, malformed
  strings and an incompatible schema.
- An existence argument with Z before R exposed a structural comparison
  of OCaml set trees. Sorted decoding preserved membership but changed
  the tree. Compare relation sets by membership and every other field
  exactly. Both decisions and evaluations passed the regression. The
  separate free-term, restricted and explicit-import suites passed 23 groups.
  No inference behavior changed.

### Step 29.3

- Separated display summaries from checked evidence and bounded full
  export by exact serialized byte length. Added [command-line export
  and replay](docs/command-line.md#saving-and-replaying-evidence).
  Saving covers atomic and signed questions. Replay accepts all 52
  operations and optionally checks the original file and question.
- The frozen Ada example replays in a separate process and occupies
  1,573 UTF-8 bytes. One byte less emits nothing. Recomputed the request
  identifier independently and rejected four altered input records even
  after regenerating their identifiers. A summary cannot act as a proof.
- Independent review found that projected assignment counts could hide
  group counts, and that a partial relevance search can already succeed.
  The final tests distinguish both coverage states, inconsistent bases,
  projected groups, conflicts and assignments checked. The finite example
  checks eight assignments and supports two groups on one point but one
  group on two points. Final independent review found no remaining
  projection issue.
- Two forced Dune runs passed in 140 and 147 seconds. After the final
  finite display adjustment, the build, 23 evidence groups, 11 finite
  groups and 46 command groups passed. A standalone command-test run
  against an older executable correctly rejected its compiler fingerprint.
  Build the executable and test together or use Dune's test alias.
  No inference rules changed. Next is [Step 30.1](PLAN.md#phase-30--explanations).

### Phase 29 follow-up

- The [review](docs/test-audit-evidence.md) found two error paths.
  A wrong identifier reached the native verifier before rejection.
  An unreadable standard input escaped as an internal failure.
  Independent review also reproduced it on a nonblocking pipe with
  a writer still open.
  Replay now checks the canonical request bytes before decoding the
  proof, and reports input read failures with status 2. The generator
  refactor produced identical OCaml and schema bytes. No inference or
  public type changed.
- The original evidence suite caught nine of 52 deliberately disabled
  operation checks. The expanded suite caught all 52, including in a
  separate run using only the proof edits. It also caught all nine
  changes to limits, identity checks, canonical quoting, the schema
  and partial coverage.
  Keep the [52 original records](test/evidence-v1.records) as a version
  compatibility check. The independent calculations and local replay
  measurements are in the review.
- Three baseline runs passed the command, evidence, JavaScript and
  forced Dune suites. On the revised build, 79 evidence groups, 47
  command groups, the forced Dune suite and 201 JavaScript tests passed.
  A temporary installation replayed the original example and linked
  module record. Next is [Step 30.1](PLAN.md#phase-30--explanations).
- A later forced run exposed a [legacy timing case](docs/test-audit-evidence.md#legacy-argument-timing)
  in the checker used by saved arguments. Reusing printed compound
  sort keys and skipping unnecessary role decoding cut CPU time on
  the reduced example with the original work refusal and deadline.
  The three isolated replays before and three after the change all
  passed. The two examples now run on every invocation. The 150,000
  canonical propositions and 180 searches agreed with the prior build.
  The comparison also records the memory cost of keeping the sort keys.

### Step 30.1

- Added [`why`](docs/explanations.md) to the file command, REPL and
  JSON engine. It recomputes a question against the current program.
  The same traversal renders signed proof branches, named support
  parents with bindings and identity links, and scoped proof trees.
- The reader example gave yes, no and open. At 20,000 work units the
  trace covered Ada and marked Ben and Cal unchecked. The shared-book
  example proved existence while the only named candidate stayed open.
  Separate existential statements left the goal open.
- Passed 140 engine checks and 49 command groups. These include a
  shorter second rule application, comparison with the signed proof,
  live edits, terminal escaping and recovery after a refused request.
  Inference and saved evidence formats are behaviorally unchanged.
  Next is [Step 30.2](PLAN.md#phase-30--explanations).

### Step 30.2

- [`why-not`](docs/explanations.md) shows the checked countermodel
  when the question fails and both models when it is open. It keeps
  signed inconsistency separate from two independent named derivations.
  Suggestions have their own field. Refusals and unchecked names carry
  no invented proof. No solver or saved evidence format changed.
- The [shared-book example](docs/explanations.md#did-ada-choose-and-keep-the-same-book)
  proved the goal with no supported name. The weaker rule allowed
  Ada at 0 to choose book 1 and keep book 2. A separate model used a
  common book. Adding the explicit Blue premise identified it by name.
- Independent review found four issues. Dispatch now recognizes the
  subject variable before checking its predicate. A null limit is
  rejected, the decoder reports the right request, and only the marked
  predicate relations are described as sharing an object. Tests also
  cover recovery after the display budget runs out.
- On OCaml 4.14.5 the build, 161 engine checks, 51 command groups,
  forced Dune suite and temporary installation passed. All 201 JavaScript
  tests passed. For each command 21 cases agreed across the installed
  file command, REPL and engine, including 20 equal explanation records
  and one work refusal. The same comparisons passed from the checkout.
- Fresh review after the fixes compared 384 signed binding rows and
  256 named support results with native evidence and found no blocker.
  The guide explains how the proof profile for a signed row relates
  to the enumeration profile of the native binding record.
- An additional conditional check exposed an existing limit. Given
  the shared rule alone, the solver closed its denial in 688 work units.
  With Ada's premise included, the denial of the entire rule exhausted
  8,000,000 units in the binary tableau itself. Checking the premises
  alone took 368 units and adding the rule as a question took 481.
  The ordinary ground and
  projection examples finish within the limit. The interface preserves
  this refusal. Next is [Step 31.1](PLAN.md#phase-31--testable-programs).

### Phase 30 follow-up review

- [Evidence and test review](docs/test-audit-explanations.md) corrected
  the choice of recorded proofs when several names denote the same
  individual. Scoped refusals now preserve physical locations for both
  plain statements and declarations. No inference rule changed.
- The revised tests detected all 12 deliberate output changes. Fresh
  review found no blocking issue. The build, 203 engine checks, 52
  command groups and final forced Dune run passed. An earlier run hit
  the existing comparison deadline once. All 24 direct timing probes
  and three replays of the original seed passed with the limit intact.
- The temporary installation passed 21 comparisons per command across
  the file command, REPL and engine. Additional checks covered 816
  combinations of identity paths and 3,072 traces with both signs.
  Next is [Step 31.1](PLAN.md#phase-31--testable-programs).

### Step 31.1

- Defined [separate assertion files](docs/program-tests.md) with an
  explicit method and a version header. No assertion supplies a fact.
  The first workload covers readers and disputed evidence, including
  an open answer, independent signs, an unsupported predicate and the
  unchecked suffix after 20,000 units.
- Before implementing the runner, checked all seven reader cases and
  all six disputed cases against the existing JSON engine. The contract
  records how to falsify a claim, a set, coverage and a saved proof.
  Next is [Step 31.2](PLAN.md#phase-31--testable-programs).

### Step 31.2

- Added [`tfl test`](docs/program-tests.md) with a read-only compiled
  program and prevalidated suite. Each observation uses its native
  operation and successful results pass the evidence checker before
  comparison. Refusals match on both class and input label.
- Both example suites passed. The command tests caught a self-support
  attempt, changed membership, a missing or extra name, changed coverage,
  reordered unchecked names, a different refusal and malformed suites.
  All 56 command groups, 12 source-file groups and 203 engine checks
  passed. Next is [Step 31.3](PLAN.md#phase-31--testable-programs).

### Step 31.3

- Added [versioned snapshots](docs/program-tests.md#answer-and-evidence-snapshots)
  and a [saved reader suite](examples/readers.snapshot.jsonl).
  Recording buffers the whole output until every assertion passes.
  Replay checks the current source and case, the observed answer and
  the proof against the exact live request. A refusal has no proof.
- Changing the saved verdict, exchanging proofs between queries,
  changing a premise reference and changing only a checked record's
  work count produced four distinct failures. A failed assertion and
  an oversized snapshot each produced zero bytes on standard output.
- Review found that the UTF-8 reader attached a private source line
  to suite errors, general string trimming accepted form feeds and
  the help omitted test failures from exit 1. The runner now keeps
  just the diagnostic and location, recognizes JSON whitespace and
  documents both uses of exit 1. Sorting object keys also exposed
  two spurious answer failures. Answer objects compare by key,
  unchecked names in order and checked proofs byte for byte.
- A temporary installation matched the native engine on all 13 cases.
  The readers returned five complete results, one partial scan and one
  expected refusal. Their six reports used 95,403 work units and saved
  15,214 evidence bytes in an 18,674-byte snapshot. All six disputed
  cases completed in 27,256 units with 12,510 evidence bytes in a
  15,374-byte snapshot. Median times over ten installed JSON comparisons
  including process startup and proof replay were 10.60 ms and 7.61 ms
  respectively. Each suite emitted identical reports across the ten runs.
- Fresh independent review found no blocker. The build and final forced
  Dune run passed in the local switch. The run took 154.50 seconds and
  included 59 command groups, 203 engine checks, 79 evidence checks,
  12 source-file groups and 16 safety checks. No inference rule changed.
  Next is [Step 32.1](PLAN.md#phase-32--indexes-and-planning).

### Phase 31 follow-up review

- [Program test review](docs/test-audit-programs.md) found that blank
  Unicode labels could pass validation and malformed snapshot fields
  could be reported as changed results. The reader now checks names
  consistently and validates the entire saved input before evaluation.
- The expanded tests detected all 34 deliberate changes. The installed
  commands agreed on 1,024 generated observations and work counts.
  The output refactor preserved stdout, stderr and exit status on 174
  comparisons. Both one MiB snapshots and eight MiB reports passed
  at their exact limits and refused one extra byte.
- The forced suite, installed consumer and fresh independent review
  passed. No inference change or new dependency. Next is
  [Step 32.1](PLAN.md#phase-32--indexes-and-planning).

### Step 32.1

- [Offline database measurements](docs/database-planning.md) include
  a partial reader scan and a refused graph request. The driver checked
  and replayed eight evidence records. The four-node cycle took 20.426
  ms at the median, with 16 derived paths and 1,471,481 work units.
  A separate 100-run profile attributed 0.886 of 2.135 seconds to
  signed replay. Nine focused suites passed, including 1,077 ground
  questions over 123,892 interpretations and 79 evidence checks.
  Next is [Step 32.2](PLAN.md#phase-32--indexes-and-planning).

### Step 32.2

- [Indexed atomic operands](docs/database-planning.md#replaying-a-rule-round)
  during consistency replay. The index belongs to one rule round.
  Rule scheduling, inference, tuple roles and the saved format retain
  their existing behavior. Direct replay remains available through
  `Rule_engine.ask_reference`.
- All three recursive examples improved in all seven paired runs.
  The four-cycle median fell from 21.3418 to 13.6459 ms. The original
  and both new evidence streams matched exactly. Fourteen focused
  suites passed. The [model comparison](test/test_model_index.ml)
  checked 1,017 valid and malformed inputs at exact work boundaries.
  Next is [Step 32.3](PLAN.md#phase-32--indexes-and-planning).

### Step 32.3

- [Rule plans](docs/rules.md#inspecting-a-rule-plan) expose ordered
  components, binding order, assignment counts, stable conditions
  and replay strategy. Planning shares request validation with
  execution and verification. The cycle example describes 80 initial
  assignments in 16,949 work units without enumerating them.
- [Same-budget comparisons](docs/database-planning.md#comparisons-at-the-same-budget)
  covered 96 generated requests at five allowances. Indexed and
  direct evaluation agreed on all 192 completed and 288 refused
  pairs. A separate comparison of installed Phase 31 and Phase 32
  libraries matched on 189 completions and 195 refusals.
- Independent review found that the one-unit benchmark could accept
  a successful answer and the plan guide implied every failure had
  a location. The benchmark now requires a work refusal. A temporary
  copy with the limit raised passed the old check and failed the new
  one. A zero-budget test confirms that parsing has no location to
  report yet. Dune compares both benchmark record streams.
- The build, forced suite (192.11 seconds), installed consumer and
  seven reader snapshot cases passed. The final benchmark and plan
  checks passed after review. No new dependency, inference rule or
  evidence format. Next is [Step 33.1](PLAN.md#phase-33--operational-safety).

### Phase 32 follow-up review

- The [review](docs/test-audit-indexes.md) checked 1,262 altered rule
  certificates and 837 changes to saved records. All were rejected.
  Both verification paths agreed on exact and insufficient budgets.
  Independent review exposed a gap when only one direction of a
  comparison was altered. Separate checks now catch that case and
  the focused tests detect all 32 deliberate implementation changes.
- Signed replay shares the preparation charge and builds the index
  without an intermediate mapped list. The original benchmark output
  and public interfaces matched. A single compound check still has
  setup costs. Project builds identify the changed compiler source.
- The final forced suite (118.17 seconds), both extended OCaml checks,
  the frozen JavaScript checks and the installed package passed.
  The [existing comparison deadline](docs/test-audit-indexes.md#existing-comparison-deadline)
  was exceeded under load and passed on three lighter reruns with
  the same executable. Next is [Step 33.1](PLAN.md#phase-33--operational-safety).

### Step 33.1

- [Operational limits](docs/operational-safety.md) now share named
  ceilings. The engine previously accepted a request with an ignored
  128-deep value. The preflight rejects it before decoding and the next
  line succeeds. Both process adapters bound the rendered reply.
- A one-byte evidence export and a one-unit replay previously gave the
  same diagnostic. Detailed entry points and the command now preserve
  the resource name. Existing evidence callers can still match Limit.
  Count and byte refusals for generated and linked expressions are
  distinct. No search budget, inference rule or proof format changed.
- All 17 focused suites passed, including 205 stream checks, 79 evidence
  cases and 67 command tests. Next is [Step 33.2](PLAN.md#phase-33--operational-safety).

### Step 33.2

- [Time limits and cancellation](docs/operational-safety.md#time-limits-and-cancellation)
  are opt-in for single-threaded POSIX callers. A fork lets the parent
  stop work even in a blocking read. Only a complete result can replace
  an interactive session. The parent owns output and child reaping.
  The OCaml 4.14 build uses a small monotonic clock binding.
- Six supervision tests cover invalid controls, blocked and busy workers,
  cancellation after preparing an edit, transfer boundaries, worker
  failures and reaping. The 214 engine checks and 69 command cases
  include a stopped replay with stdin still open and a successful
  follow-up after an expired search. A Linux probe sent SIGINT during
  five separate requests each to the REPL and engine. All ten follow-ups
  succeeded in the same two parent processes.
- The installed consumer, project build, seven snapshot tests and engine
  compile passed outside the checkout. No new dependency or inference
  change. Next is [Step 33.3](PLAN.md#phase-33--operational-safety).

### Step 33.3

- The [seeded samples](docs/operational-safety.md#recovery-checks)
  cover six boundaries with a known-good follow-up after each mutation.
  Source compilation accepted 111 and refused 401. Projects accepted 92
  and refused 164. Queries accepted 74 and refused 438. Sessions accepted
  114 and refused 398. The engine accepted 29 and refused 163. The REPL
  accepted 22 and refused 74. All 2,080 follow-ups succeeded.
- Fixed two test expectations during development. A final newline can
  already separate the next appended line. The summary must flush before
  terminal probes fork. The focused rerun passed all four library groups,
  409 engine checks and 70 command tests. Phase acceptance follows the
  independent review.

### Phase 33 review

- The full forced suite passed in 253.47 seconds before the review
  fixes. Independent review found that starting a worker before
  recognizing a blank line could emit a spurious REPL timeout. The
  parent now skips blank lines. Repeating three 1 MiB blank lines
  at 5 and 10 ms yielded only ready, lines and quit in both runs.
- A worker pipe numbered 1024 failed under select while 1023 worked.
  POSIX poll now handles both. The suite exercises high descriptors
  where the open-file allowance permits them. All ten SIGINT probes
  passed again with successful follow-up requests.
- Documented initial timeout status 3, LF accounting and search
  thresholds between batches. Specialized search and model limits
  now use shared constants. Moss identifies whether the count of
  comparative names or a name's byte length exceeded its limit.
- Independent recheck found no further defects. The focused rerun
  passed 71 command tests, 409 engine checks, seven supervision tests
  and all seven related logic and program suites. Installed checks
  passed again. Five timed engine operations matched the untimed
  responses byte for byte. A saved proof from before the phase
  replayed with and without a deadline. No inference semantics,
  proof format or package dependencies changed.
- Next is [Step 34.1](PLAN.md#phase-34--data-and-embedding).

### Phase 33 follow-up review

- A blocked replay worker kept its pipes open past the deadline after
  supervisor loss. The child now reserves its own timer and Linux
  requests termination on parent death. All three parent termination
  probes released the output pipe. A delayed-parent test also covers
  inherited signal settings.
- The parent bounds the private frame before allocating its payload.
  At the 64 MiB limit this halved parent allocation for a returned
  string. Small interactive replies showed higher sampled resident
  memory. The REPL reader now consumes blank input before dispatch.
- The [review report](docs/test-audit-operations.md) covers all 52
  shared limits, 34 targeted mutations, 2,080 recovery checks and
  repeated engine and REPL calls. The installed consumer and timed
  package checks passed. The two-worker suite exceeded the existing
  comparison CPU assertion once. All 20 direct calls gave the correct
  refusal and the unchanged safety executable passed three reruns.
  The forced single-worker suite passed in 282.34 seconds.
- Independent reviews exposed six more gaps in the initial tests
  and two one-byte changes missed by the first large-frame test.
  The expanded 14-test supervision suite caught all eight mutations
  and passed three consecutive runs.
- Next is [Step 34.1](PLAN.md#phase-34--data-and-embedding).

### Step 34.1

- Defined the [mapping and workload](docs/data-import.md) before
  implementation. The base explicitly declares every subject, object,
  class and relation. Linked project builds keep data opaque.
- Ran the four hand-written reference questions through the existing
  support engine on the expected expansion. Ada's derived membership and
  link had support only. Ben's reader claim had opposition only. Ben's
  membership had neither. No new language syntax or inference rule.

### Step 34.2

- Added the in-memory CSV reader and shared typed admission path.
  The seven [import tests](test/test_data_import.ml) checked hand-written
  premises, quoted line and column positions, explicit opposition,
  repetitions, wrong declarations, late rejection and resource limits.
  Relations consume entries without taking premise IDs.
- All five session, eight declaration, ten support fact and rule, and
  seventeen project tests passed. The restricted CSV grammar requires
  one forward scan and no new runtime dependency.

### Step 34.3

- Added object-array JSON using the existing Yojson dependency. The
  shape check bounds nesting before decoding. Reject duplicate decoded
  members, extra fields, coercions and malformed strings.
- All ten import tests passed. Both loaders compiled the same program
  for 162 two-subject combinations of flags, missing values, links and
  polarity. The comparison includes both positive and negative links.
  The reference expansion remains an independent check for both formats.

### Step 34.4

- Added [version 1](docs/embedding.md) over OCaml and the existing
  JSON-lines engine. The caller negotiates a compatible protocol and
  uses immutable snapshot identities. Edits revalidate the original
  batch. Timed calls return a new session to the parent only after
  successful serialization. Named support keeps both signs and replay
  checks the caller's question, rules and expanded program.
- The installed consumer and a separate Python client loaded both
  formats outside the checkout. All eight questions completed, with no
  refusals. The work counts in example order were 14,116, 14,085,
  14,116 and 14,152 per format. Local timed round trips took 1.24–2.48
  ms. Each 5,075-byte membership proof replayed and traced to the first
  record's `reads` field. These are example measurements.
- The four embedding tests passed five consecutive runs, including
  timeout recovery. A later assertion also confirmed that a proof too
  large for a replay request is withheld while the question still works.
  The forced suite passed in 217.00 seconds. No inference code changed.
  In a separate run 120 alternating loads and 120 late rejections
  preserved all 240 expected answers. Eight interrupted replacements
  left the prior snapshot accessible. Review findings follow separately.

### Phase 34 review

- The CSV scanner knew the cell number but lost its header name when
  rejecting a malformed quote. Expansion deferred the line count to
  final compilation and lost the overflowing field. Both regressions
  failed before the repairs and now pass. Record length diagnostics
  distinguish the first extra cell from a missing field at the record
  end, including when quoted cells span lines.
- All thirteen import tests and four embedding tests passed. Independent
  review also led to stronger checks for rollback. The rejected prefix
  asserts the opposite of an existing fact. Both clients check that the
  old positive fact remains unopposed alongside the derived membership,
  link and Ben's answers. The protocol documents that named support
  eligibility is checked at query time.
- New runtime dependencies total zero. Project data stays opaque unless
  a client explicitly supplies bytes to the separate import operation.
  As with other library source changes, the compiler stamp and project
  fingerprints change. The frozen evidence format remains version 1.
- Next is [Step 35.1](PLAN.md#phase-35--formatter-and-editor).

## 2026-12-24

### Step 35.1

- `tfl format` emits source or JSON on stdout. The private formatter
  prints the compiler's original trees, preserves declaration lines and
  uses the compiler's quote-aware comment boundary. No inference or file
  mutation is involved.
- All four formatter tests passed, including 500 generated trees compared
  after a second pass, mixed line endings, nested terms, role permutations,
  primes, quoted comment markers and output exceeding the line limit.
  All 74 command, 8 declaration and 12 source-file tests and the notation
  suite passed. The command test compares rejected input with `check`.

### Step 35.2

- `logibra-lsp` shares the compiler and formatter, with full versioned
  snapshots and bounded JSON-RPC over stdio. It takes text from the
  client and treats URIs as labels. No new dependency.
- All five protocol tests passed, including a subprocess comparison with
  `tfl check --json`, non-BMP and combining characters, CRLF, stale and
  oversized changes, recovery, framing and shutdown. A malformed edit
  missing its text previously bypassed invalidation. The regression
  failed before the handler began retiring that version's old answers.
- The installed-command CI smoke now checks formatting twice and starts
  and stops the server without installing an editor.

### Step 35.3

- Hover returns plaintext compiler readings. Navigation pairs source
  tokens with the original tree's roles and targets explicit declarations
  in the same buffer, including forward references.
- All eight protocol and eight declaration tests passed. The checks
  distinguish same-spelled unary and relational names, nested heads,
  reordered roles, quoted starred names, comments, surrogate interiors,
  simultaneous documents and moved or invalid declarations.

### Step 35.4

- Added local, prefix-filtered completion with whole-token edits and a
  Neovim configuration. No plugin manager or new runtime package.
- All ten protocol and four formatter tests passed. A clean prefix
  installation supported the external OCaml client, project build,
  program suite, engine and formatter. Neovim 0.11.5 passed using that
  installed server, both on a file that stayed byte-identical and in
  a fresh buffer. Checked hover, `gd`, formatting, diagnostics at a
  byte position after an emoji, clearing errors and name completion.
- A separate installed-client comparison on 26 conformance inputs, five
  examples and 96 varied Unicode documents matched `tfl check` on all
  127 inputs. It compared 84 hover readings, formatted all 75 valid
  inputs twice and withheld edits on all 52 rejections.

### Phase 35 review

- The completion scanner confused carriage returns with content, compared
  a code-point count to a byte limit, and grouped fixed and statement
  positions with general terms. Tests now cover LF and CRLF, an empty
  line after a carriage return, exact UTF-8 limits, fixed names after
  both forms of the wild sign and separate bare statement symbols.
  The compiler treats a lone CR within a statement as whitespace.
- The protocol had accepted nonstandard JSON and malformed headers,
  rejected batches of replacements and could alias invalid Unicode
  IDs or exceed the reply budget while echoing an ID. Each regression
  failed before repair. The installed server rejected a 5,592,406-byte
  ID made of DEL characters and served the next request. The engine
  retains its previous JSON settings. No inference or dependency change.
- The forced suite's only failure was the existing one-second CPU check
  for a compound comparison at 1.112 seconds. All 20 direct probes
  returned the expected work refusal in 0.104–0.820 CPU seconds. The
  byte-identical safety executable passed three reruns. The subsequent
  `dune build` and `dune runtest -j 1` passed, rerunning the failed and
  affected suites including 19 editor protocol tests, 74 command tests
  and 409 engine boundary checks. The threshold stays at one second.
- Fresh independent review found no remaining material issues. Repeated
  the 127-input comparison and both Neovim checks on the final clean
  installation. The server needs no workspace access or running editor
  to serve a client over stdio.
- Next is [Step 36.1](PLAN.md#phase-36--examples-and-standard-library).

### Phase 35 follow-up

- [Editor review](docs/test-audit-editor.md) covers the formatter,
  editor operations, protocol, installed package and tests. Fixed
  completion in gaps, arity selection, preservation of written roles
  and physical-line counting. Rejected partial replacement metadata
  and unsupported encodings. Independent review extended the fixes
  to empty relation heads and quoted header parameters.
- Reusing one successful compilation for up to 64 KiB of source reduced
  measured median hover and definition latency from 18.50 and 16.96 ms
  to 1.51 and 1.72 ms. Replacement and completion were slower in this
  sample. The compiler, dependencies and inference behavior are unchanged.
- Tests caught all 41 sampled mutations after strengthening assertions.
  All six formatter and 30 protocol tests passed three runs. Neovim
  completed 300 paired-buffer edits with 20 undo and redo cycles per
  extended run. Both editor tests, 127 comparisons and 600 document
  transitions passed with the clean installation.
- The forced run hit the known comparison CPU check. It failed once
  in three unchanged reruns. All 20 direct checks returned the correct
  work-limit refusal. The subsequent project test run passed, including
  all 16 safety tests. No change to the timing limit.
- Next is [Step 36.1](PLAN.md#phase-36--examples-and-standard-library).

### Step 36.1

- Added the [tour](examples/README.md) and two working modules. A
  parent chain proves ancestry and an escalation chain establishes
  on-call coverage. Both currently define the same two rules.
- Ran all 22 sections independently and together. Both human and JSON
  outputs agreed byte for byte. Three invalid selections returned
  usage status 2 without answers. Replayed all 96 exported records
  through the file command and matched their source IDs and byte
  counts. The requests covered all 52 evidence operations, including
  eight synthetic profiles and eleven Moss fragments. Seven explicit
  refusals returned the expected diagnostic class.
- The binary solver reached its 32-point limit on the regrouped pair.
  Recorded that refusal, a separate two-point result and an unrestricted
  example distinguishing an existential from a named binding. The legacy
  rewrite example keeps the successful result and the incomplete flag.
- Ran the existing reading list, club, Moss and roster examples. Both
  imports traced the proof to record 1, field `reads`. No language,
  compiler, installed executable or dependency changes.

### Step 36.2

- Extracted the identical direct-link and path relations and two
  recursive rules from the family and organization programs into
  [PathsV1](examples/stdlib/v1/paths.tfl). Both use explicit versioned
  imports. No application facts or policies moved into the library.
- Replayed all 96 records again. All tour text matched after accounting
  for the new qualifier. Exactly the five affected records changed.
  All four module records include the exact same dependency bytes and
  identify PathsV1 as the owner of the two rules.
- Loaded three additional temporary clients and verified nine answers
  against their snapshots. An empty graph left all three queries open.
  A single directed edge supported only the forward query. A two-edge
  cycle supported both directions and a path back to the start.

### Step 36.3

- Added the OCaml tour to `dune test` and [the full example check](examples/check_offline.py)
  to CI. Ran it in a fresh copy of the required inputs with
  `opam exec -- dune build @examples/offline --sandbox=copy --force`.
  It uses the existing Python client and the standard library only.
  The build supplies the engine by its internal name. A temporary
  directory exposes that binary as `logibra-engine` to the client.
- Matched the guide, 22 selectors and all 52 version 1 operations.
  All 96 records replayed independently. Changed source and question,
  truncated evidence and a short verification budget all withheld
  the result. An undersized export emitted no prefix.
- Checked five formatted inputs, 13 program assertions, saved evidence,
  two scoped explanations, rejected session edits, retraction, addition
  and reload. Ran all four existing clients. A local system-call trace
  of the check and its children showed no IPv4 or IPv6 sockets.
- Seven separate edits to temporary copies of the facts and rules
  were detected, including removal of either library rule and a lost
  book witness. All original programs passed before those edits.

### Phase 36 review

- Independent review identified that a different failure of the same
  class could pass the two limit examples. The tour now checks the
  reason for all seven refusals, including the 32-point search ceiling
  and the 131,072-interpretation bound. It also checks the premise flags
  of each relevance proof and both copies across the complete search.
  The guide explains the expected status 1 of the open question.
- The forced single-worker suite passed in 298.04 seconds, including
  16 safety tests, 79 evidence tests and 409 engine checks. After the
  review, the focused tour, isolated offline check and project tests
  passed. Checked the guide's 43 local links and headings.
- Installed into a temporary prefix. An independent OCaml consumer,
  project build, seven reader snapshots, formatter and engine passed.
  The installed command replayed all 96 records outside the checkout.
  Those records matched the final tour's output byte for byte.
- The tour and standard library are checkout examples. No changes to
  inference, supported syntax, installed commands or package dependencies.
  A fresh review found no remaining material issues.
- Next is [Step 37.1](PLAN.md#phase-37--comparative-trials).

### Step 37.1

- Recorded the [comparison protocol](bench/trials/protocol.md) and
  hand targets before implementing the pairs. Cross-checked the class
  choices on 64 assignments, the paths with walks through length four
  and the finite exception bounds. The final numerical constraints
  require both five and at most two badge exceptions, hence conflict.
- Selected existing local tools for opt-in runs only. Racket 8.10
  supplies Datalog with its parser and syntax libraries. Racket and
  racket-common occupy 437,878 KiB here, with system compression,
  terminal and C libraries. The lp-solve 5.5.2.5 package occupies
  700 KiB plus COLAMD and SuiteSparse configuration (118 KiB here)
  and system libraries. These run the actual alternative programs.
  Neither enters the opam, install or production dependency graph.
  The installed versions matched local package index candidates.
  Security advisory status is unverified.

### Step 37.2

- Both programs matched all 16 eligibility answers against the fixed
  targets and exhaustive local models. Replayed four Logibra records,
  checked low-budget refusal and rejected a truncated copy of each.
- A probe of the Racket parse/eval route returned no row for a matching
  fact because the predicate key included a location. Used quoted
  predicates there and checked the same unquoted clauses with the
  ordinary Datalog reader. Both executions agreed on all snapshots.
  The spelling reverses the source size ordering.
- [Recorded](bench/trials/classes.json) nine fresh-process pairs and
  nine batches of 20 in-process requests per revision. The speed
  ordering varies in the warm case. Logibra supplies checked evidence,
  while the comparison driver combines positive and opposition tuples.
- The isolated CI target reruns Logibra and validates the observations.
  It detected all six sampled recording edits. Four duplicate, misplaced
  or malformed tuple probes were also rejected. Live comparisons remain
  an explicit offline run with the external tools installed.

### Step 37.3

- All 64 ordered pair states agreed across Logibra, Racket Datalog,
  the fixed targets and independent walks through four links. The
  ordinary Datalog language reader also matched both returned signs.
  Opposing support survived the cycle and both edits.
- Checked parent counts and actual middle bindings for desk to lead.
  Both initial paths survived adding the back edge. After one deletion
  only legal remained. The second removed the last path.
- [Recorded](bench/trials/routes.json) every sample and the two
  Datalog answer sets. Logibra had lower warm medians on these inputs.
  Datalog used fewer bytes. No demonstrated expressiveness or edit
  advantage for TFL on reachability.
- The isolated target passed for both tasks. Rejected six edits per
  recording to sources, returned answers, work, size and sample count.

### Step 37.4

- Both tools gave open, yes, no and conflict in order for the four
  [credential queries](bench/trials/counts.json). The independent
  checks tried 216 candidate triples per revision, with 20, 8, 6
  and 0 feasible. They checked both optimizer witnesses and mapped
  every Logibra model back to the same three exception counts.
- The Logibra operation checks the original class goal and exports
  replayable evidence. The two lp_solve inputs together were shorter
  and the optimizer reported the attainable range. The timing includes
  two launches on that side. It supports no solver speed claim.
- All twelve live pairs passed. The isolated recording check passed
  in a fresh build without needing the other tools. Eighteen edits
  to copies of the recordings were rejected. Further probes rejected
  four malformed solver messages, eight invalid optima or statuses,
  two bad path lists and a substituted model.

### Phase 37 review

- All twelve live pairs matched the predeclared targets and independent
  checks. They covered 16 classifications, 64 route states and four
  numerical decisions. All twelve Logibra records passed replay and
  the checks rejected truncated records and insufficient work budgets.
- Independent review checked the protocol against commit `dd943fd`,
  verified the timing summaries, byte counts and numerical bounds,
  and reran all twelve cases with recorded comparison outputs. The
  reviewer found no material issues.
- The build and forced single-worker suite passed in 253.57 seconds
  of test time, including 16 safety tests, 79 evidence tests and 409
  engine checks. The isolated CI target passed in a fresh build and
  the checkout. It reruns Logibra and checks recorded alternatives.
  Live runs used Racket Datalog and lp_solve locally.
- The [report](bench/trials/README.md) distinguishes startup, host work
  and evidence from solver performance. The measurements support no
  general speed or scaling claim. The drivers are private to the trials.
  Inference, installed commands and package dependencies are unchanged.
- Next is [Step 38.1](PLAN.md#phase-38--documentation-packaging-and-version-1).

### Phase 37 follow-up

- [Comparative trial review](docs/test-audit-trials.md) checked the
  expected answers independently, including all 15 partitions of the
  four names. Fifteen live runs gave identical results. Repeated timings
  changed the eligibility ordering on three snapshots. The report
  separates solver work, driver formatting and host interpretation.
- The original verification could accept repeated JSON keys, incomplete
  replies, inconsistent replay statuses, mistyped numbers, a missing
  task and stale tables or ranges. The trial checks now reject those
  cases. Cold review extended the checks to replay results, extra
  diagnostics, duplicate ranges and the UTF-8 output and diagnostic
  contract. The existing CI target includes ten regression tests.
  They detected all 24 sampled changes after strengthening the duplicate
  row and optimality cases.
- The forced single-worker project suite passed in 298.61 seconds,
  including 16 safety tests, 79 evidence tests and 409 engine checks.
  The final trial target passed three times in the isolated export.
- Preserved the original protocol, targets, measurements, trial programs
  and inference behavior. No new dependencies.
- Next is [Step 38.1](PLAN.md#phase-38--documentation-packaging-and-version-1).

### Phase 37 extension design

- Reopened Phase 37 after `6e1cef5`. Preserve the original protocol,
  trials, measurements and review. The [extension protocol](bench/compare/protocol.md)
  fixes the comparison questions, independent checks and resource limits.
  Evaluate policy changes before choosing the scaling cases. The independent
  programming exercise starts before any of its test cases are exposed.
- Hold Phase 38 until the comparative work and review are complete.

### Step 37.5

- [Re-audit](bench/compare/audit.md) reproduced the twelve originals from
  a clean export of `6e1cef5`. The new sandbox target passed 73 checks,
  including six valid substitutions rejected against external requests.
- Freeze both independently authored attempts for Step 37.10 before
  disclosing the requirements change or creating hidden tests.

### Step 37.6

- [Five baselines](bench/compare/baselines.md) matched all 20 combinations.
  The earlier route timing advantage disappears against Python traversal
  and indexed SQLite on those four-node inputs. Z3 provided exact extrema.
  The optional tools, costs, native features and omissions are documented.
- Freeze the [policy protocol](bench/compare/policy_protocol.md) before
  observing business-rule results.

### Step 37.8 fixtures

- [Source generator and independent formulas](bench/compare/fixtures.py)
  fix 38 contrasts before timed searches. ZEN handles the collect table
  and returns the ordered row IDs. Preflight checked all 38 translations
  on their threshold boundaries and rejected 11 unsupported cases.
  The generator supplies cases to the search arms without witness inputs.

### Step 37.8

- [38 paired JDM revisions](bench/compare/policy.md). Four complete
  approaches found all 17 violations. The fixed and generated samples
  detected seven and twelve. All 453 returned witnesses ran as claimed.
  Four test groups passed. No violation was found exclusively by
  Logibra. The host contributes the interval cover.
- Freeze [cost cases](bench/compare/cost_protocol.md) for explanations
  and scaling.

### Step 37.9

- [Trust experiment](bench/compare/trust.md). Saved six examples each for
  ZEN, Z3, Logibra and independently checked row receipts. The first
  preflight rejected equal objects in different key order. Corrected
  host comparison to sort object keys while preserving array order and
  reran all six. No external solver proof verification claimed.
- The native timer also records preparation, repeated query, session
  edits and replay for the scale experiments.

### Step 37.7

- [339 measured processes](bench/compare/scale.md) across ten
  families. Retained 12 partial scans, 30 work refusals and three SQL
  timeouts. All other outcomes agreed with expected results. No engine
  optimization. Reaching 16 nodes with checked recursive answers and
  completing the 64-name catalog are concrete future targets.
- Both isolated attempts also supplied separate revisions for a fourth
  flag and a restricted change search. Freeze revisions before scoring.

### Step 37.10

- [Independent implementations](bench/compare/effort.md) and their
  undisclosed change passed all 536 implementation and table pairs.
  The separate scorer checked every witness. Both approaches chose the
  same finite bitset technique. Measured code, edits and limitations.
  This is evidence about a restricted problem, not developer productivity.

### Step 37.11 review protocol

- Two fresh reviewers checked the six policy searches, evidence, scale
  records and implementation exercises. They reproduced all 453 original
  policy witnesses and all 536 agent results. Preparation had only one
  separate observation, the comparative mutation design was known to
  the author and the receipt check collapsed individual signs. Keep the
  original results and freeze a separate [review addendum](bench/compare/review_protocol.md)
  before the additional runs. No changes to the six search implementations.

### Step 37.11

- [Assessment and priorities](bench/compare/README.md). For the tested
  subset, use interval checking and source execution. Logibra added no
  detection advantage. Its checked multi-step provenance merits a user
  trial before optimization or integration. Demand remains unknown.
- The [review protocol](bench/compare/review_protocol.md) at `7e4a1af`
  preceded 180 additional setup observations and four recorded SQLite
  plans. All four showed the primary-key join. On 24 fresh pairs the
  four complete searches each detected 20/20 changes, fixed examples
  detected 11 and Hypothesis 16. All 308 witness entries ran as claimed.
  The generator was known. The search implementations were frozen.
- The timed row check merged the IDs for both effects. A separate
  [projection](bench/compare/receipts.py) now checks each sign against
  the source, the trace, model assignments and missing conditions.
  The initial offline summary also accepted modified detail and sample
  counts. [Regression tests](bench/compare/test_recordings.py) cover
  those cases. No historical timings include the extra checks. A fresh
  final reviewer confirmed the signs and fresh scores with no further
  findings.
- A forced local Dune suite passed including 79 evidence tests, 16 safe
  contract tests and 409 CLI checks. Clean tracked exports with the
  pending checks copied in passed both copy-sandbox aliases, the four
  live translation tests and four offline test groups. Repeating both
  six-way comparisons reproduced all counts, statuses and 761 witness
  entries. The four plans and the source inventory reproduced as well.
  CI runs the offline checks on `next`. Live competitors remain optional.
  No changes to inference, package dependencies, or `bench/trials`.
  Phase 38 remains unstarted.

### Step 37.12 design

- At `14e1806`, the assessment identified disputed multi-step decisions
  as an untested hypothesis. The [protocol](bench/compare/dispute_protocol.md)
  fixes a two-revision, eight-observation approval chain before evaluation.
  Support.fire selects one parent per condition. Test whether following
  only those parents recovers all sufficient reasons. A toy ZEN probe
  confirmed that two collect nodes can share the first node's output.
  Keep all earlier scores and inference behavior unchanged.

### Step 37.12

- [Disputed payment](bench/compare/dispute.md) after the protocol in
  `50140cc`. Native support, GoRules ZEN and Python matched independent
  expectations for both revisions across all 512 cases. Four decisions
  changed. Another twelve changed reasons without changing state.
  Following only final parent links recovered 172 of 184 reasons and
  suggested 16 ineffective withdrawals. The full records plus source rows
  recovered all 184 reasons and 440 minimal withdrawals for each approach.
  This is a distinction between a proof and all sufficient reasons, with
  no evidence of an inference defect or exclusive advantage.
- Added an offline independent domain check, five regression groups and
  the [reviewer exercise](bench/compare/payment_review.md). A fresh reviewer
  independently reproduced the population and counts, checked costs and
  found no material issues. No users participated. Replay of the general
  proof format still depends on the original implementation.
- Ran the focused copy-sandbox dispute alias. A clean export plus pending
  sources passed the comparative, original and example aliases, then a
  second live run matched all 512 sets of observations, aggregate scores,
  six native wires, six receipts and six ZEN traces excluding timings.
  The existing CI comparison target includes this test. No package,
  inference or historical recording changes. Phase 38 remains unstarted.

### Step 38.1

- The [literature review](docs/v1-literature.md) at `e3e04fd` sets the
  cutoff at 24 December 2026 Pacific time. Retain the version 1 baseline.
  It records the admission decisions, sources checked and remaining
  access gaps. Updated the [quantity source history](docs/quantities.md#sources).
- Tables 5 and 9 of the 2024 statistical tableaux paper differ on the
  conclusion's sign. The [four-person check](docs/v1-literature.md#a-sign-that-changes-the-answer)
  and a separate enumeration with Boolean tuples gave the same result.
  Of 256 assignments, 55 meet the premises at σ = 2. All 55 satisfy the
  negative conclusion and 46 satisfy the positive one. This tests the
  stated reading only. Statistical inference remains outside version 1.
- All 23 focused test executables passed. Reproduce from the repository
  root with the following POSIX shell commands. This step changes only
  documentation. No inference, dependency or test suite changes.
  Step 38.2 is next.

```sh
sh -e <<'SH'
suites='anaphora scoped free_terms restricted import numerical_models numerical_rules
szabolcsi proportions exact_counts exact_comparisons exact_shares counted
counted_finite counted_rules counted_general modal modal_tableau relevance
synthetic moss support_rules support_policy'
set --
for suite in $suites; do
  set -- "$@" "test/test_$suite.exe"
done
opam exec -- dune build -j 3 "$@"
for file in "$@"; do
  "_build/default/$file"
done
SH
```

### Step 38.2a

- At `4fe2dea` the installed command could build modules but asking
  required OCaml. Split the manual step in PLAN before implementation.
  [Project questions](docs/command-line.md#project-ask) use the existing
  module snapshot, checker and evidence schema. The build fingerprint
  covers declared data. Logical evidence binds the entry, reachable
  texts and goal. Inference and the 52 record types are unchanged.
- `opam exec -- dune runtest test/test_tfl_command.exe --force` passed
  75 tests including all four verdicts, private names, work and byte
  limits, and refusal after an edited dependency or a different goal.
  `opam exec -- dune build @examples/offline --sandbox=copy --force`
  passed the tour and the new [family project](examples/logibra.json)
  checks. The two-hop recursive question gives yes and the direct edge
  stays open. Both replay against the original request. Step 38.2b is next.

### Step 38.2b

- The [version 1 manual](docs/v1.md) connects the normative references,
  source decisions, available interfaces and exclusions. Updated the
  entry points and earlier descriptions of single-file and rule support.
  The [tutorial](docs/tutorial.md) uses shipped inputs and no development
  commands. The [error guide](docs/errors.md) separates process status,
  support, completeness, refusal and session recovery.
- Built `@install` and executed all tutorial shell blocks with the local
  install directory first on PATH and pipeline failure propagation.
  Checked all 24 usage lines against `tfl --help`, the unknown-class error
  and recovery after a declaration, and 172 local links in the manual,
  README, command reference and changed guide text. Step 38.3 is next.

### Step 38.3

- Selected Ubuntu 24.04 on x86-64 as the first binary target. The
  [builder](release/build.py) packages the three public commands, tour,
  comparison workers, offline inputs, manual, locked versions, dependency
  notices, revision and checksums. No new dependency in either opam
  graph. Dune binaries are read-only, so strip into a separate output.
  The first link conversion missed source references. The checked
  version preserves fenced examples and keeps the historical reports.
- Rehearsed from an isolated tracked source snapshot. Both opam files
  passed lint. The archive had 152 files and eleven locked build entries.
  Checked the manual's local targets, byte equality of its code blocks,
  four component notices, exact evidence fixtures and the six executables'
  library declarations. The [install check](release/check.sh) passed in
  an unprivileged, offline Ubuntu container with no OCaml, opam, Dune
  or Python. Tested bare names, engine and LSP, tutorial, recursive
  project, changed import, 96 new and 52 frozen replays and uninstall.
- A second disposable run added only a read-only Python 3.12 standard
  runtime with SQLite for the comparison checks. All recorded checks
  passed. The normal-install CI job also builds and tests the bundle.
  Step 38.4 will check the actual candidate revision. No tag or upload.

### Step 38.4 review

- An independent review of `abc30cb` found two packaging faults.
  The comparison script looked up `tfl` on PATH. It could miss the command
  or test an unrelated installation. The bundle now selects its own
  executable, tested with a competing command first on PATH. The manual
  conversion skipped same-directory examples and the byte-preserved
  benchmark reports. We counted 28 unresolved references in those guides.
  Package the cited sources and check local links and heading targets
  during assembly. A second archive check found zero unresolved links.
- The reviewer also identified an omission in the error guide. Usage
  errors and supervised stops can report the outer operation `command`.
  Reproduced both, documented the envelope and checked timeout and
  cancellation in the CLI suite. All 75 tests passed. The revised
  archive passed both isolated installations and all comparison checks.

### Step 38.4 reproducibility

- A second reviewer checked `e40e52d`, the 166 archive members, all
  165 internal hashes, the guide links and code blocks, all command
  forms and the 148 replays. No further issues in those checks.
- Two independent builds on this host differed at bytes 873–892 of
  the six executables. ELF inspection identified the GNU build ID.
  Removing only that note from the stripped copies made all pairs
  identical. Repeating both builds from scratch with that packaging
  change produced identical archives. The clean installations passed
  again. CI now requires this comparison. The checksums identify
  packaged bytes and `BUILD.json` identifies the commit.

### Step 38.4

- The [completion check](PLAN.md#version-1-completion-check) applies to
  the [published boundaries](docs/v1.md#capability-and-limitation-table).
  The new command exposes existing operations. The kernel, frozen
  reference, versions of the wire formats and application records did
  not change. The [source manifest](docs/v1.md#source-manifest-and-conformance)
  and [admission review](docs/v1-literature.md) keep the unresolved
  readings separate.
- Built a fresh tracked snapshot of `24e17fd` with OCaml 4.14.5 and
  Dune 3.25.0. The full Dune suite passed, including 26 conformance
  cases, 62 paper cases, 102,000 adversarial inputs, 79 evidence tests,
  409 CLI boundary checks, 75 command tests and 30 editor tests.
  Installed to a temporary prefix and built and ran the external OCaml
  consumer. The independent packaging review found no further issue.
  Checked public naming, MIT license, component notices, changelog,
  both opam files with lint and all 74 locked versions.
- Checked the ordinary constructions with the signed, statement,
  binary and scoped suites, including role order and witness scope.
  The existence, numerical decision, modal, relevance, synthetic and
  Moss suites passed within their specified domains. The support,
  query, integrity and recursion checks cover conflicting evidence,
  partial work and named answers. The offline tour covered 22 examples,
  52 operations, eight synthetic profiles and eleven Moss fragments.
  Replay uses Logibra's own checks. Only a separate supplied request
  establishes the match to the intended inputs.
- All 18 differential groups passed with seed `373655504`, 884,000
  generated cases, and 2,374 checks over 604 corpus strings. Replayed
  two generated witness differences and confirmed six joint proofs.
  Of 20,000 arbitrary shapes, 80 were decided and 19,920 rejected
  identically. The existing exceptions still apply, including 53
  quoted-comment sources skipped, rendering exemptions, intentional
  semantic differences and normalizations. The frozen JavaScript
  engine passed 201 tests and its six default 1,000-iteration groups.
  Stopped a separate optional 20,000-iteration JavaScript run early.
  No result is claimed for that extra run.
- All seven OCaml oracle groups passed at 20,000 iterations each in
  3,015.9 seconds. Categorical checks covered size four in every case,
  with 19,044 reaching the full bound and 956 over the cap. Checked
  85,731 rule steps, 1,805 relational proofs and 21,127 passive
  equivalences with 8,832 guarded out. Of 3,912 indirect refutations,
  3,670 were checked exhaustively through size three and 242 sampled.
  All 3,642 two-object refutations were checked through size two.
  Neither group had refusals. Statement checks covered 82,362
  evaluations and 20,000 equivalences.
- Ran the [live comparisons](bench/compare/README.md#reproduction)
  with isolated output, including generated changes, held-out cases
  and disputed payments. The checked summaries matched the originals.
  Logibra's scaling results still include 12 partial work outcomes
  and 30 resource limits alongside 180 successes. SQLite still timed
  out three times. Retained the original measurements and protocols.
- Two builds of `24e17fd` produced byte-identical 166-file archives
  on this host. Both [installation checks](docs/distribution.md#test-before-publication)
  passed in disposable Ubuntu 24.04 x86-64 containers without network
  access, including 96 generated and 52 frozen replays. The second
  run included Python 3.12 and SQLite for the recorded comparisons.
  No claim of byte identity across hosts or support on other platforms.

Reproduce the source checks in the [test switch](README.md#build-and-test-from-source).

```sh
opam exec -- dune build
opam exec -- dune runtest --force
opam exec -- dune build @examples/offline @bench/trials/recorded @bench/compare/verify --sandbox=copy --force
opam exec -- dune exec test/test_differential.exe -- -mass -seed 373655504
opam exec -- dune exec test/test_oracle.exe -- -n 20000
node engine/tfl.test.js
node engine/oracle.js
```

Step 38.5 requires release approval after checking the candidate on
`origin/next` and its CI result. Promotion, tagging, publishing and
retesting the download remain separate from these candidate checks.

### Step 38.5

- Version 1.0.0 was approved for publication after the Step 38.4
  checks and [passing CI](https://github.com/kserrec/logibra/actions/runs/51702041404)
  on `a1e0dd7`. The release revision replaces candidate labels with
  installation and download information. No executable, dependency,
  test, example, or evidence record changed.
- The [release procedure](docs/distribution.md#release-decision) requires
  rebuilding after that documentation edit. Compare all six binaries
  with the approved candidate, verify the exact commit on `next`,
  fast-forward `main`, tag `v1.0.0`, and check a fresh download
  against the tested bytes. Record the result after publication.

### Step 38.5 publication

- Published [Term Logibra 1.0.0](https://github.com/kserrec/logibra/releases/tag/v1.0.0)
  on 24 December 2026 Pacific time. The annotated tag `v1.0.0` and
  `main` pointed to
  `45080b706ded2882a49b04b39d6de4b44e9ad5d6` at publication.
  GitHub CI passed on [next](https://github.com/kserrec/logibra/actions/runs/51704591420),
  [main](https://github.com/kserrec/logibra/actions/runs/51705265529)
  and [the tag](https://github.com/kserrec/logibra/actions/runs/51705260985).
- The clean source build, full Dune suite, offline examples,
  recorded comparisons, installation and separate OCaml consumer
  passed. Only six Markdown files changed from the approved candidate.
  The Step 38.4 long runs cover the same inference and test code.
  Two fresh builds produced identical archives on the release host.
  All six executables matched the approved binaries byte for byte.
  Only the bundled README and changelog differed after accounting
  for revision references and checksums.
- The Ubuntu 24.04 x86-64 archive contains 166 files. Its SHA-256 is
  `b1b93cbc7971fbde2add4ab28db5a96fc5649ba0f3e79cc6842733eef11b88c2`.
  Both public downloads matched the tested files byte for byte.
  Verified the commit in `BUILD.json`, all 165 internal file hashes
  and the separately downloaded checksum.
- Repeated the [installation checks](docs/distribution.md#test-before-publication)
  from the downloaded archive in two disposable offline containers.
  Installation, command discovery, engine, language server, tutorial,
  recursive project, rejection of a changed import, 96 generated and
  52 frozen record replays, and uninstall passed. The second container
  also passed the recorded comparisons with Python 3.12 and SQLite.
  The results cover this distribution and Logibra's own replay checks.
  No cross-platform or independent proof certification claim follows.

This entry records the verification after publication on `next`.
The release tag stays on the tested sources. Phase 38 is complete.

### Step 38.6

- Reviewed the [published archive](https://github.com/kserrec/logibra/releases/tag/v1.0.0)
  against a clean build of `1af98bf` on the new branch
  `review/phase-38`. The [review report](docs/test-audit-release.md)
  records the failing examples, deliberate changes and limits of the
  comparison. All six logged CI builds of the tag's revision matched
  the release digest. Compared 96 generated and 52 frozen records and
  exercised four verdicts, changed data, changed sources and mismatched
  requests in 466 process invocations. No change to production code,
  dependencies, historical records or release artifacts.
- A one-unit refusal could come entirely from project loading.
  The [command tests](test/test_tfl_command.ml) now separate build,
  query, answer checking, supplied replay and its own rebuild.
  Temporarily dropping each work limit in isolation failed the revised
  test. All five restorations passed 76 tests. Dropping the expected
  request or substituting the project fingerprint for the source ID
  already failed the existing test.
- The old [archive check](release/check.sh) duplicated installation
  and removal commands. It accepted an instruction set missing the
  language server. Run the shipped instructions with a space in the
  home path and compare installed bytes with the checked copies.
  The first revision of the test ran the instructions before checking
  the commit. A mismatched build reached `tfl --help`. The corrected
  check stops before executing the guide. Separate missing-install
  and missing-removal examples failed as intended.
- Independent review also found that the checker's shell could supply
  a missing variable. Reproduced with an uninstall line using `$prefix`.
  The guide now runs in isolated shells and the same edit fails there.
- On OCaml 4.14.5 the unmodified full Dune suite passed three forced
  runs (211, 177, 153 seconds). Each included 26 conformance cases,
  17 project, 24 module and 79 evidence tests, 409 CLI boundary checks
  and 102,000 adversarial inputs. The 75 command tests also passed
  separately (10, 7, 11 seconds). Offline examples and both recorded
  comparison aliases passed (41, 13, 21 seconds). Original comparison
  installs took 55, 54, 54 seconds.
- With the new tests the build, forced full suite and offline aliases
  passed (48, 108, 24 seconds). The public archive passed one clean
  installation (3 seconds) and two with comparison checks (21, 23
  seconds) in unprivileged offline Ubuntu containers. Durations include
  varying concurrent work. No inference change, so the Step 38.4 long
  gates still cover the same code.
- A second fresh reviewer checked both test changes, including an
  exported `prefix` probe and the five work-limit cases. No further
  findings. The full suite and deliberate changes above were run
  separately from that review.

### Step 39.1

- On `feature/project-fingerprints` from `2a9baf2`, added an optional
  [expected fingerprint](docs/projects.md#checking-a-saved-fingerprint)
  to the three project question commands. Each compares the caller's
  saved value with the actual build used for the operation. A mismatch
  gives `different_build` before answering or reading evidence. Project
  export accepts the matching work limit. No change to inference, the
  fingerprint algorithm, the evidence format or the released files.
- Against a temporary installation, checked a downloaded 1.0.0 reader
  and writer in both directions. Relocation, a normalized entry and
  reordered data retained identity. The new family export matched
  all 41,322 bytes produced before the edit. Changing only a roster
  row left the unguarded proof identical and stopped all three guarded
  commands with empty human stdout. Repeated five edit and restoration
  cycles. Replay returned before input arrived on an open pipe.
  A matching current build does not establish historical authorship.
- The full forced Dune run passed, including 409 command boundary
  checks, 79 evidence tests and 102,000 adversarial inputs. Offline
  examples and the two recorded comparison aliases passed. Executed
  the documented shell example and compared all 24 usage lines with
  the installed help. No new runtime dependency.
- In isolated copies the command tests failed when the comparison
  was omitted for any one of ask, export or replay. Skipping module
  proof verification accepted a substituted proof in a valid envelope
  and failed the test. Independent review identified a gap in the
  rejection order check. Reading one byte before refusing a mismatch
  passed the initial tests. The final test checks the shared file
  position and rejected that edit. All restorations passed. The
  final 78 command tests passed three consecutive forced runs.
  A second independent review confirmed the input position check
  and found no further issue in the command, tests or reference.

### Step 40.1

- Started the [post-v1 performance milestone](PLAN.md#milestone-xi--post-v1-performance-at-unchanged-results)
  on `feature/project-fingerprints` from
  `c40967762ce6521812d541b01451adf4bebf254a`. No tracked differences.
  The untracked `docs/tfl-proof-survey.html` was excluded throughout.
  The branch contains the publication record, review tests and Step
  39.1 beyond `v1.0.0` at `45080b706ded2882a49b04b39d6de4b44e9ad5d6`.
  Compared to Step 37.7 at `eab06e8`, no change under `lib/tfl` or in
  the native scale driver or generator. No branch switch, push or
  release. This pass adds a private benchmark, tests, results and
  documentation. No application code or normal build dependency changes.
- Used a clean tracked export of the base. On OCaml 4.14.5,
  `opam exec -- dune build -j 3` passed (42 seconds), then
  `opam exec -- dune runtest -j 3 --force` passed (97 seconds),
  including 102,000 adversarial inputs, 79 evidence tests, 78 command
  tests and 409 CLI checks. The forced copy-sandbox build of
  `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed (25 seconds). These are offline checks. No live alternative
  or separate long inference run this step. The kernel is unchanged.
  Rebuilding the release archive at this commit reproduced the earlier
  local and CI checksum
  `5dd37f20e8b66691e9fc6240da739941fb30355cff70671d36ac9865a2a0063f`.
- Wrote the [compatibility matrix and protocol](bench/performance/README.md)
  before measurement. See [commands, raw observations and results](bench/performance/baseline.md).
  Nine pairs per case and a second series in reversed order gave
  216 complete samples, 36 partial and 36 work refusals. All 252
  generated reports with evidence passed cross-replay and re-export.
  The original and 52 frozen records passed in each clean build.
  Five offline harness tests cover the observations and negative controls.
- The host declined native perf events. In temporary instrumented
  builds, path 8 made 4,608 assignment visits and rendered 13,005
  ground keys per solve. Estimated render allocation was 6,034,320
  of 11,676,520 bytes. Same-source timing varied substantially.
  No speedup claimed. The profile build matched the logical proofs
  but correctly rejected the original project fingerprint. Keep that
  difference visible. Next is a private bounded formatting experiment
  in [Step 40.2](PLAN.md#phase-40--recursive-support).

### Step 40.1a

- Reviewed the [baseline](bench/performance/baseline.md) on
  `feature/project-fingerprints` from `f00d902274ad06b89cf00651944fcb6b990137bb`.
  The [review protocol](bench/performance/review-protocol.md) and
  [results](bench/performance/review.md) keep the original measurements
  separate. The original runner passed another comparison against
  `c409677` before the changes. Both historical recordings give identical
  summaries with the old and new readers.
- The saved reader trusted incorrect outcomes when the live checks
  were absent. The new reader checks the original deterministic
  outcomes, measurements, process controls and build identities.
  Three runs of seven deliberate changes in disposable builds passed
  in 111, 124 and 104 seconds, including restoration. Changed compiler
  identity blocks strict v1. The explicit diagnostic mode predicts the
  changed IDs and checks approval rejection in both directions.
- OCaml allocation stack sampling on path 8 attributed 14,993 of 29,181
  samples to rendering (51.38% against 51.68% by counters). The sample
  patterns repeated across processes. All six larger-batch wall timings
  remained too noisy. Grouping four adjacent pairs on path 8 gave
  9.89% solve and 7.27% pipeline wall variation. Solve CPU at 10.27%
  was inconclusive. Keep all 216 batch and 144 grouped observations.
  Recalibrate before testing an optimization.
- Independent reviews exposed weak arithmetic tests, missing private
  labels and an incomplete child time check. Tests now catch pooling,
  incorrect ordering statistics, signed deviations, a fixed allocation
  sample and stages that together exceed the child budget. The initial
  integrated strict and private checks after strengthening the load
  field both failed at the last row (`machine load`, no timeout).
  The writers now supply the expected list before serialization.
  Both incomplete outputs remain rejected. Further independent probes
  exposed equal reference means masking dropped measurements. Varying
  the scale and rotating the nine blocks caught each substitution. The
  14 offline tests passed three times in 1.05, 0.93 and 0.96 seconds.
- A fresh reviewer confirmed the tests reject every choice of two
  reference subpairs, reuse of a block or launch order, a missing
  first block and pooling across blocks. The final live strict and
  reversed private comparisons each passed eight workloads and 144
  samples in 170 and 171 seconds including builds. These concurrent
  checks establish correctness only. The private candidate was a
  compiler comment in a disposable Git repository. Every private
  result retained the actual difference and failed strict eligibility.
- Benchmark tools, tests, review records and project navigation only.
  No new dependency or change to the installed programs, inference or
  historical trials. No repeat of the full Dune or long inference
  suites, remote CI, push or release. [Step 40.2](PLAN.md#phase-40--recursive-support)
  remains next. No optimization or speedup claimed.

### Step 40.2

- On `feature/project-fingerprints` from `bd0e174a7be0c6a6c3e7475959dea35a542e5ca3`,
  checked that the release inputs match `c409677`. The
  [private implementation](bench/performance/bound.ml) replaces only
  `Support.instantiate` in disposable builds. The source hash of the
  resulting Support module was
  `d81e80c2881f36813a352cf809b03af096d0063ac111a83403a19232169aebe7`
  in both the trial and suite copies. No change under the installed
  library, commands, historical reports or dependency set.
- [Protocol](bench/performance/ground-protocol.md) and
  [measurements, raw data and commands](bench/performance/ground.md).
  The direct client compared 27,660 observations per build and all
  three deliberate edits failed as expected. Restoring each passed.
  The public Support signature matched. Both native selection tests
  passed, including aliases, conflict and 65,535–65,537 printed bytes.
  The new native tests need two separately compiled clients. Initial
  generic discovery lacked those builds. Offline discovery now explains
  the separate command. All 17 offline tests and the explicit native
  run passed. A fresh `--checks-only` run reproduced the observations.
- In a clean export of the parent with that one substitution,
  `opam exec -- dune build --root . -j 3` passed (61 seconds) and
  `opam exec -- dune runtest --root . -j 3 --force` passed (165 seconds).
  This includes 20 support tests, 79 evidence tests, 78 command tests,
  409 CLI checks and 102,000 adversarial inputs. A forced copy-sandbox
  build of `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed (24 seconds). These include recorded alternatives. No live
  competitor, remote CI, separate long inference gates or release run
  for this benchmark-only step.
- Across 288 grid samples, classification remained complete at 32
  people and partial at 22 of 64. Path 16 remained refused. Each
  eligible record replayed across builds. Across 288 more grouped
  samples, all 18 paired blocks improved in solve and pipeline elapsed
  time, CPU and allocation. Recomputed the six metrics and margins
  separately from the raw rows. Path 8 removed 13,005 discarded
  renders, saving 51.68% of solve allocation and 47.59% of pipeline
  allocation. The paired median pipeline time fell 30.21% and 29.63%.
  The catalog timing differences changed direction. No catalog speed
  claim. The new compiler ID produced a different project fingerprint
  as required. Strict v1 rejected it. Keep this experiment private.
  No push or release. Next is [Step 40.3](PLAN.md#phase-40--recursive-support).

### Step 40.3

- On `feature/project-fingerprints` from `0a282d596bf37b5a52fde7972fff4d00305b9741`,
  froze the [protocol](bench/performance/rule-protocol.md) before the
  traversal comparisons. Added a private Python model, linked OCaml
  observer, runner, offline tests, two ordinary rule tests and the
  [results, recordings and commands](bench/performance/rule-oracle.md).
  Compared the parent and the disposable Step 40.2 prototype separately
  to `c409677`. Identical release inputs for the parent. The private
  project pin still differs. No strict integration or new speed claim.
- Each comparison covered 830 default completions per build, one refusal
  below each completion, exact and adjacent successes, successful
  recovery and 1,660 cross-build replays. Checked 6,705 bindings,
  138,614 condition reads, 10,982 applications and 12,008,884 evidence
  bytes per build. Repeats agreed on the full deterministic digest.
  Initial benchmark errors involved empty-list charges and reuse of
  a previous rule's price. Corrected both in the model, added regression
  cases and preserved the observations in the report.
- All [five isolated changes](bench/performance/rule-negative.jsonl)
  produced the predicted first mismatch and passed on restoration.
  A fresh `--mutations` run reproduced the file byte for byte. The
  original five support rule tests passed with the oldest parent and
  with missing reads dropped. Each failed the corresponding new test.
  Shifting the failure span from the predicate to offsets 0–1 still
  passed a presence check. Requiring the complete diagnostic caught
  it. All seven passed after restoration.
- A changed proof digest and a private run relabeled strict initially
  survived offline inspection. The reader now checks the frozen result
  and consistency with a separately calculated compiler identity.
  Independent reviewers demonstrated two additional gaps. Substituting
  the reference revision for a named candidate and exceeding the memory
  ceiling by one KiB could pass. Added checks for the two named files
  and both peak readings. Repeated the substitutions, confirmed
  rejection and reran both comparisons with the final reader. A fresh
  reviewer removed the upper bound in memory and confirmed that the
  new test failed for each affected build. Digests do not establish
  authorship.
- All 22 offline performance tests passed. Discovery reports a skip
  for the native selection class. Ran it separately with
  `opam exec -- python3 -IB bench/performance/test_ground.py --native`
  and both tests passed. Forced copy-sandbox builds of
  `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed. Dune refused one concurrent invocation while the suite was
  running. Retrying after it finished took 15 seconds.
- Ran the forced suite in a disposable export of the parent with the
  new rule tests. It passed before tightening the location assertion.
  With the final assertion and other builds running, the existing
  `test_safe` short compound comparison used 1.193 CPU seconds against
  a 1.000 second limit. This was the only failure. Three consecutive
  isolated runs of the unchanged executable's tests passed. Repeating
  `opam exec -- dune runtest --root . -j 3 --force` without other
  builds passed in 134 seconds, including 16 safety, 7 support rule,
  6 session integrity, 79 evidence, 78 command and 409 CLI checks plus
  102,000 adversarial inputs. The timing failure remains intermittent.
  No threshold change or conclusion about its underlying cause.
- No production, dependency or historical benchmark changes. No
  separate long inference gates, live competitors, remote CI, push
  or release for this test step. Next is [Step 40.4](PLAN.md#phase-40--recursive-support).

### Step 40.4

- On `feature/project-fingerprints` from
  `68dcb6f02933a32456e5515bf5dd905e8d00d9f5`, checked release inputs
  against `c409677`. Froze the [protocol](bench/performance/bindings-protocol.md)
  before the experiment. The [implementation](bench/performance/binding_slots.ml)
  is injected into `Support.saturate` in disposable builds. No installed
  code, signature, dependencies, historical recordings or work limits
  changed. [Report, raw files and commands](bench/performance/bindings.md).
- Built the reference, slots alone (`e03bae2`), two independent
  copies of the bound (`4b678e7`) and both together (`7b716f1`) with
  OCaml 4.14.5. Private IDs are reproducible fixture commits. All five
  Support signatures agreed. Both new builds matched the frozen 830
  selections, 53 existing evidence controls per build and the expected
  cross-replays, work, refusals, observer histories and recoveries.
  Both new project fingerprints differed as predicted. Strict checks
  rejected all three private variants.
- Each direct client on reference, slots and combined matched the
  parent traversal in 4,427 comparisons, with 4,388 error returns
  and two separate admission overflow checks. Ignoring role reversal,
  overcharging assignments and replacing constants independently
  failed the expected tests in the combined build. Each restoration
  passed. The two native selection tests from 40.2 also passed against
  each of the three variants, including the long reversed condition.
- In a disposable archive of the parent with the combined Support
  file (SHA-256 `cd1006763a0090c905d408d687655783c11a437e633220dab87138b846f670a9`),
  `opam exec -- dune build --root . -j 3` passed in 73 seconds.
  `opam exec -- dune runtest --root . -j 3 --force` passed in 176
  seconds including 7 rule, 6 session integrity, 79 evidence, 78
  command and 409 CLI checks and 102,000 adversarial inputs. Forced
  copy-sandbox builds of `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed in 50 seconds. No live competitors, separate long inference
  gates, remote CI, push or release for this private experiment.
- The measured portion ran in 307 seconds using the prepared builds.
  The direct sweep included 48 warmed observations and five arities.
  At 64 names and eight variables the plan retained 1,192 additional
  bytes excluding shared inputs. Its 2^48 potential assignments did
  not cause product-sized preparation. On path 8, all three profiles
  counted 4,608 visits and 12,941 rule fields. Assignment lists fell
  from 4,608 to 28. The 96 grid observations showed a 64-byte solve
  allocation increase on path 2, no material allocation or memory alert,
  unchanged path-16 refusal and the same 22 of 64 checked people.
- Across 288 grouped samples, adding slots to the bound reduced solve
  allocation by 21.81% and full pipeline allocation by 18.52%. The
  pipeline elapsed reductions were 8.85% and 9.40% with 7.64% control
  noise. Solve elapsed and CPU control deviations exceeded 10%, leaving
  both inconclusive. Recomputed the grid and six paired results directly
  from the raw records. Keep the prototype private. No capacity gain.
- Test review applied the plan's requirement to “keep evidence specific”.
  The first offline reader accepted a scan allocating less than its
  own setup and two seven-second batches within one 12-second child.
  Required the setup allocation and summed sequential CPU and wall
  durations per child. Changed only offline validation. Confirmed the
  original measurements and decisions still pass. Independent review
  found four omissions that the first tests allowed. Removing times
  for all but the old scan, omitting the arity child, ignoring combined
  counts or skipping paired proof checks now fails the relevant tests.
  Also falsified the allocation floor, crossing, profile and outcome
  checks individually. Restoring each passed. A fresh final reviewer
  found no further issue in those checks. Duration mutations sample
  three of six sweep processes plus the arity process. All six offline
  tests passed twice and with the other 22 offline performance tests.
  Discovery skips the separately run native class.
- Next is [Step 40.5](PLAN.md#phase-40--recursive-support). Preserve
  ordered observations and work when comparing indexed joins.

### Step 40.5

- On `feature/project-fingerprints` from
  `73beb22289f36854866a6fccb6612348a9017caf`, verified identical release
  inputs with `c409677`. Froze the [protocol](bench/performance/join-protocol.md)
  before implementing the private signed index. [Results, reasoning,
  commands and raw records](bench/performance/joins.md). Built the
  reference, two independent 40.4 control copies (`7b716f1`) and the
  new disposable fixture (`55036b3`). The latter IDs belong to the
  scratch repository. All four inferred Support signatures matched.
  The changed project ID failed strict v1 as expected.
- The index applies to unobserved closure for one binary condition or
  two joined edges. Public observers and session reuse retain full
  reads. Checked the projected charges and used the original scan
  before possible first failure. An initial control command indexed a
  Python Path as a dictionary and stopped before launching. Corrected
  the runner to join the directory and build name. No measured rows
  from that failed setup.
- Matched the 830 frozen comparisons, 272 additional signed and alias
  cases, process controls, 53 frozen records per build, expected-request
  replays and adjacent limits. On each build the direct tests matched
  the parent at 8,753 stops and completions including 4,893 refusals
  with partially updated databases. The 4,427 observer comparisons
  and two overflow controls also passed. Both 40.2 native selection
  tests passed against each private variant. Discarding sign, reversing
  mask order, dropping aliases and adding one to a debit each failed
  at the expected proof or work comparison. Removing the reserve
  gate changed the failure at 2,890 units. Restoring each passed.
- In a disposable archive of the parent with the indexed Support file
  (SHA-256 `2c096866d709b9229c9c69f066f6b8f838eddfbe4c062e796d1279fb125574a1`),
  `opam exec -- dune build --root . -j 3` passed in 58 seconds and
  `opam exec -- dune runtest --root . -j 3 --force` passed in 140
  seconds. This included 7 rule, 6 session integrity, 79 evidence,
  78 command, 409 CLI checks and 102,000 adversarial inputs. The
  forced copy-sandbox build of `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed in 34 seconds.
- Three profiles per graph per variant agreed with the frozen answers
  and an independent count of probes, key traversal, mask branches and
  visits. Path 8 changed from 4,608 to 168 visits and 8,473 to 49
  parent reads. The index scanned 260 keys, made 392 row updates and
  reached 2,320 bytes for one row table. Dense 8 retained 1,008 visits.
  The 72 rotating samples showed 16 extra bytes on the smallest solve
  and no allocation, live-heap or peak memory alert above 5%. Path 16
  still refused. People 64 still checked only 22 names.
- The grid and 288 grouped samples took 235 seconds after setup.
  Relative to 40.4, path-8 solve elapsed fell 90.44% and 90.45% across
  the two orders. Solve allocation fell 91.58% and complete pipeline
  allocation fell 74.60%. Full pipeline elapsed and CPU controls
  exceeded 10% noise. Keep both timing results inconclusive despite
  lower means in all 18 blocks. Recomputed the grid, profiles and six
  paired results from raw observations. Keep the join for private
  evaluation. No capacity change.
- The plan calls for “focused positive and adversarial tests”. The
  first reader accepted a one-byte row table and an altered mutation
  description. Independent review then demonstrated that an aligned
  but impossible 224-byte table still passed. An independent OCaml
  layout probe measured 38 empty words and nine per row through 32
  rows. Bound the reader to that locked layout for the measured grid.
  In-memory omissions of the layout check, edit check, row updates,
  grid outcomes and paired order or proofs all failed focused tests.
  Clean restoration passed. The six new offline tests passed twice
  and with all 28 earlier offline performance tests. Discovery skips
  the native class exercised separately above.
- No shipping code, signature, dependency or historical trial changes.
  No live competitors, separate long inference gates, remote CI, push
  or release in this private step. Next is [Step 40.6](PLAN.md#phase-40--recursive-support).

### Step 40.6

- From `d11eeb601a8db1df87f84e53c7f7d9c7207ac453` on
  `feature/project-fingerprints`, verified identical release inputs
  with `c409677`. Wrote the [protocol](bench/performance/delta-protocol.md)
  before implementation. [Results, raw records, reasoning and
  reproduction](bench/performance/delta.md). Built the reference,
  two independent copies of the 40.5 fixture (`55036b3`) and the
  40.6 fixture (`f8de670`) in disposable directories. Both private
  IDs refer to temporary Git objects. All Support signatures matched.
  The project ID changed. The reference pin still failed with
  `different_build`, blocking strict v1 integration.
- In the private build only, retain signed masks across synchronous
  rounds. A first canonical key marks the affected rows for the next
  pass. Old edges join new ones in either position and new pairs
  occur once. Ordinary lookups preserve later proof IDs. Keep all
  visits charged, all commit and stop checks ordered and all observed
  session reads including misses. No change to the cancellation-aware
  classical rule evaluator.
- Extended `test/test_session_integrity.ml` for a dormant join, late
  parent, terminal cycle, identity merge, split and withdrawal. Three
  reference runs passed before and three after adding the test. The
  first expected parent calculation ignored the second spelling after
  merging. The reference trace showed proof 15 for `longer` following
  proof 14 for `b`. Checked the newest eligible proof across both
  spellings. The first isolation attempt left unused fixture bindings
  and stopped at compilation. With only the required helpers, the test
  failed separately on ignoring cached misses, dropping old-left /
  new-right matches and selecting the oldest parent. Each restoration
  passed. All 719 accepted and 81 rejected random edits still matched.
- Ran `opam exec -- dune build --root . -j 3` (73 s) and
  `opam exec -- dune runtest --root . -j 3 --force` (159 s) in a parent
  archive with the new session test and private Support file
  (SHA-256 `4e82d151a647c7808a31be551d57c4892f9a8277c9b4df8bddfd33a089667e71`).
  Passed 7 session integrity, 7 support rule, 79 evidence, 78 command,
  409 CLI and 102,000 adversarial checks among the full suite. The
  forced copy-sandbox build of `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed in 37 s. The two earlier native selection tests passed against
  each private variant.
- During the suite the reference closure client exceeded 12 seconds.
  Preserved the [timeout and three isolated repeats](bench/performance/delta/preflight.jsonl).
  The identical binary finished all three under the same cap in 10.43,
  10.49 and 11.42 seconds. The complete comparison then passed on all
  three variants with 8,753 direct comparisons each, 8,691 refusals,
  4,893 partial databases, 4,427 observer comparisons and two overflow
  controls. No timed pairs were discarded or repeated.
- Matched 830 fixed and 272 supplemental cases and 64 additional
  combinations of arrival time, endpoint, sign, orientation and aliases.
  These included ordered evidence, reads, exact and adjacent funding,
  recovery and cross-replay. Checked CLI, engine and 53 frozen records.
  Six intentional errors in temporary builds changed evidence, charges
  or the first failure as predicted. All restored clients passed.
- Three profiles per variant per complete graph matched independent
  set calculations. The 40.6 path-8 solve visited 28 matches, processed
  43 keys, retained 49 parent reads and used a 672-byte row index.
  Work stayed at 6,166,650 and evidence at 38,704 bytes. Dense 8
  retained 504 applications and 255,531 evidence bytes. In 82 seconds,
  72 rotating and 288 grouped measurements showed no allocation or
  memory alert over 5%. The smallest solve added 64 bytes. Path 16
  refused and People 64 left 42 unchecked. Both launch orders saved
  15.78% in grouped path-8 solve allocation. The full pipeline saved
  4.26%, below threshold. All timing controls exceeded 10% variation.
  Keep the candidate privately for its solve allocation and structural
  savings. No speed or capacity claim.
- Applied the plan's “focused positive and adversarial tests” rule.
  An initial preflight passed an in-memory load tuple to the JSON
  reader and expected a different project metadata field order.
  Checked the actual serialized list and matched the harness order.
  The reader initially accepted extra diagnostic text and a simulated
  13-second child whose timed stages alone fit the cap. Now check
  the whole diagnostic and child time. In-memory omissions of the
  mutation description, target, process ceiling, structural counts,
  arrival digest, grid outcome or paired schedule failed focused tests
  and passed after restoration.
- Independent review showed that comparing allocation to the fixed
  reference could hide a regression against 40.5 without failing
  the tests. A second review showed the first synthetic means or a
  fixed sample could match the medians. Rotating asymmetric samples
  now check the baseline, strict 5% boundary, allocation, peak memory
  and retained words. A further review showed identical values could
  hide a swap between peak and retained memory. Each metric now has
  a different scale and crosses the cutoff separately. All eight
  deliberate changes to the comparison failed the focused test and
  passed after restoration. Recomputed
  the 24 grid summaries and six paired decisions directly from raw
  data. Using the specified order of floating-point operations gave
  identical control deviations.
- Final independent inspection confirmed that the comparison test
  distinguishes the three metrics. The eight new offline tests passed
  individually as a group and alongside the earlier 28. The native
  selection class skipped in that offline run was exercised separately
  above. The saved reader reproduced the complete measured summary.
- No shipping code, signature, dependency, public limit or historical
  trial edits. No live competitors, separate long inference gates,
  phase holdout, remote CI, push or release for this private step.
  Next is [Step 40.7](PLAN.md#phase-40--recursive-support).

### Step 40.7

- Closed the local Phase 40 review on `feature/project-fingerprints`
  from `996326df67ce412d0362929448f5bc041df0a68e`. Verified identical
  release inputs to `c409677`. No shipping code, dependency, public
  allowance or historical protocol or result changes. Kept the
  unrelated untracked HTML file separate. [Protocol](bench/performance/capacity-protocol.md)
  before measurement. [Results and reproduction](bench/performance/capacity.md).
- In disposable exports, built the reference twice, the 40.5 and
  40.6 prototypes, then the original traversal and 40.6 with only
  the two explicit work clamps raised to two billion. Kept both
  defaults at eight million. Matched the public Support signature.
  Changed compiler identities still invalidate a reference project
  pin in each private build. The temporary Git IDs in the data are
  reproducible fixture identifiers.
- Checked archived parent sources with only `lib/tfl/support.ml`
  replaced by the 40.6 prototype
  (`4e82d151a647c7808a31be551d57c4892f9a8277c9b4df8bddfd33a089667e71`).
  `opam exec -- dune build --root . -j 3` passed (78 s).
  `opam exec -- dune runtest --root . -j 3 --force` passed (240 s),
  including 7 support rule, 7 session integrity, 79 evidence, 78 command
  and 409 CLI checks, and 102,000 adversarial inputs. Forced copy-sandbox
  builds of `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed (50 s).
- In a second such export, the mass differential passed all 18 groups
  (884,000 cases, seed 400707, 1,304 s). The existing exceptions
  include 66 skipped quoted-comment sources and rendering exceptions.
  Of 20,000 arbitrary shapes, 83 were decided and 19,917 rejected
  identically. Dune forwarded a simultaneous oracle launch to the
  non-watch server, which refused the request before startup. That
  made the combined shell status nonzero. Ran the already built
  `_build/default/test/test_oracle.exe -n 20000` directly. All seven
  groups passed in 2,229 s at seed 20260704, including 85,731 rule
  steps, 1,805 relational proofs, 3,912 indirect refutations (242
  sampled) and all 3,642 two-object refutations exhaustively through
  size two. Both long runs ended before any comparison series.
- On the private 40.6 build, Phase 32 `bench/database.exe --records`
  with and without `--reference` gave identical 354,635-byte streams,
  including 1/3 coverage and the chain refusal. Installed with
  `dune install --prefix` to a fresh temporary prefix. The command,
  engine and editor checks from CI and the external
  [OCaml client](test/installed/consumer.ml) passed with that prefix.
  Built the reader at `v1.0.0` separately. It accepted all five small
  exported controls and rejected all seven dense-proof mutations.
  This exercised an installed build locally with development tools.
  No clean-container or remote CI claim.
- Separately repeated the ground (27,660), binding (4,427) and
  closure (8,753) controls on each original and 40.6 build, with
  identical results. The latter included 8,691 refusals with 4,893
  partial database updates. Both native selection tests passed.
- The complete [live run](bench/performance/capacity.py) took
  534 s. The 830, 272 and 64 prior selections and 21 new holdout
  cases agreed. Kept the pre-review seed, full compiler identities
  and deterministic results. The 72-sample grid and 288-sample paired
  test preserved work, wire bytes, partial results and refusals.
  Against the original, the checked path-8 pipeline used 89.61% less
  allocation and was 12.42× and 13.31× faster by paired medians.
  Solve elapsed and CPU failed the noise rule. These are local
  measurements of the private implementation.
- Of 123 larger samples, 72 with the normal ceiling refused during
  solve, 48 with extra work completed, and three solved but hit
  the evidence traversal ceiling on dense 32. The observed matrices
  matched, including that unverified case. No exported proof or
  replay there. The eleven larger verified cases passed the independent
  derivation, exact limits, replay and request checks. A separate
  instrumented build confirmed the fallbacks and node counts.
  Stopped four further expansions at preflight. Live SQLite matched
  the reachability projection on all 18 launches. The other Phase 37
  checks here were recorded comparisons.
- The people-64 peak exceeded 40.5 by 5.30%. Registered a
  [follow-up](bench/performance/capacity-memory-protocol.md) and used
  the earlier independent setup builds for all 72 observations
  (342 s). The first offline summary expected a paired index in a
  four-build group and stopped with `KeyError: 'pair'`. Mapped
  the existing group number into the shared reader and retained the
  original driver digest. All rows and timings are original. The
  increase repeated in the reverse order (+5.09%). No 5% increase
  against 39.1. Allocation was identical and the collection counts
  alone do not establish the cause. Keep 40.6 under review and
  investigate residency in 41.1.
- The [offline tests](bench/performance/test_capacity.py) cover
  earlier canonical records, adverse proofs and budgets, stops,
  holdout observations, order and memory controls. Initial probes
  exposed contradictory completion and timeout flags, including in
  a nested SQLite row, and unclassified truncation. Required
  unambiguous complete records. The first chain assertion addressed
  the rule list one level above the evidence, corrected against the
  actual serialized record. All 17 isolated in-memory mutations of
  the model, comparison and readers failed their focused tests and
  passed after restoration. This included accepting an older parent,
  prefix-only equality, missing child cost, wrong index or altered
  refusal, switched comparator and a non-strict 5% threshold.
- Fourteen new offline tests passed. Across the benchmark suites
  50 tests passed and the native selection class was skipped offline
  and exercised separately above. Both readers reproduced the saved
  summaries byte for byte. Checked the tables against the raw values.
  Independent cold review reproduced the paired ratios and noise,
  memory differences, comparison counts, answer matrices, timings and
  SQLite figures. It also confirmed seven deliberate faults failed
  their named tests with successful restoration.
- Updated the local code graph. No integration, promotion, remote
  change or release. Next is [Step 41.1](PLAN.md#phase-41--signed-catalogs-and-evidence).

### Step 40.7a

- Reviewed [Phase 40](PLAN.md#phase-40--recursive-support) at
  `16eb8197393318798deb27d5ad2d3385d3e40f9b`. Registered the
  [review](bench/performance/phase40-review-protocol.md) before
  measurement. Kept the fixed 39.1 reference, both private joins,
  normal limits, previous protocols, raw files and results.
  [Findings and reproduction](bench/performance/phase40-review.md).
- The first disposable session client omitted the existing
  `qcheck-core` test dependency required by the harness. Linked it
  in the scratch client before measurement. Ran release builds and
  comparisons in stages with the [driver](bench/performance/phase40_review.py).
  The review run took 263 s. No new package or shipping code change.
- Each private implementation matched the exhaustive saturation
  loop on 312 comparisons near 1,024 reasons including 296 refusals
  and 168 partially committed states. Instrumented builds counted
  6, 6, 3 and 0 indexed dispatches out of 12. In scratch 40.6
  builds changing `db.count<1024` to `db.count<1023` and separately
  `db.count>1024` to `db.count>1025` lost proofs at 1,023 and
  1,024 initial reasons. Both passed after restoration.
- The independent signed model and both native comparisons agreed
  on 64 cases at seed 400801, with 928 applications, 65,416 reads
  and 1,384,181 bytes of proofs per side. Each prototype and 39.1
  replayed each other's evidence against the intended requests. Both
  private versions rejected a 39.1 project pin. The two native
  selection and seven session integrity tests passed on both
  variants in three repeated runs. Each session run had 719
  accepted and 81 rejected edits.
- All 864 additional warmed children matched the reference.
  Step 40.6 improved solve elapsed and CPU on all three graphs.
  The full elapsed result was inconclusive on supervision and
  unconfirmed on delegation and routing. Zero cases cleared the
  required full-call rule, below the two needed. Prefer 40.5
  privately. Keep both prototypes for research. The 40.7 path-8
  result is cumulative through 40.6.
- The people-64 partial result and allocation agreed in 48 more
  diagnostics. The 40.5 collection schedule had changed. Registered
  [relocation controls](bench/performance/phase40-location-protocol.md).
  The second setup hit a read-only Dune destination. Preserved
  [the first launch and failure](bench/performance/phase40/location-stop.jsonl)
  and continued with fresh destinations for the other 35 launches
  in order. Both executable digests matched the diagnostic builds.
  Median peaks shifted more than 5% within each executable. The
  difference between builds ranged from −772 to +708 KiB by
  location. This can account for variation of the observed scale.
  It does not establish the cause of the prior alert. Carry balanced
  locations and collection counts into 41.1.
- In copies, six readers accepted a success with a timeout or error.
  They checked completion without excluding a simultaneous failure.
  Required unambiguous completion. A separate substitution kept
  work, proof and schedule intact but used another baseline.
  Substituting the 40.6 pairs into 40.7 changed the reported full
  allocation ratio from 0.1039 to 0.9574. The earlier 40.2, 40.4
  and 40.5 readers also accepted those pairs. Protected archived
  paired files at load, bound all seven original 40.7 files and
  added a write-once manifest to new capacity collections.
  The six original reports from 40.2, 40.4–7 and the 40.7 memory
  follow-up matched the parent readers byte for byte.
- The [new tests](bench/performance/test_phase40_review.py)
  independently derived all 24 decisions from launch positions.
  The first relocation test passed after removing the prefix digest
  check because appended whitespace created an invalid JSON line.
  Changed a valid timeout flag instead. The first residency test
  exceeded the individual anonymous maximum as well as breaking
  the sum. Changed the shared component alone. Repeated the targeted
  tests. Ten isolated reader mutations were caught, with each
  implementation restored and checked. These disabled completion,
  archive, old and fresh manifest, closure, rule observation,
  resident total, paired identity or retained launch checks, or
  removed the gain decision.
- Independent review confirmed the measurements and exposed five
  gaps. Parsed headers now identify copies even after whitespace
  or key order changes. An archived run manifest must match its
  original bytes. Reject intermediate failure fields and conflicting
  location headers. Require integral sampled component maxima no
  greater than peak sampled residency. Require the exact set of
  workloads and metrics even when the reader emits no decisions.
  Preserved the original study and location driver digests in the
  readers after the stricter status checks. Seven further isolated
  changes each failed their focused test and passed on restoration.
- Before the review, the seven benchmark suites ran 56 offline
  tests in 37.26 and 30.89 s. With the 12 new tests the eight
  suites ran 68 offline tests in 28.69 and 29.30 s. Both runs
  passed, with the native selection class skipped offline and
  exercised separately above. Simulated fresh manifests and a
  single uninterrupted location series using copies of existing
  measurements to check reader compatibility. These are offline
  tests only. An intermediate export accidentally left the parent
  `study.py` in place. All six altered study rows failed their
  rejection tests. A fresh export with the complete file list
  passed all 12 new tests and reproduced both new reports and
  both prior capacity reports exactly.
- A second independent pass confirmed the five repairs and found
  one further issue in the diagnostic reader. It could accept a
  component maximum larger than its sole observation. Two maxima
  that exceed the resident peak in sum cannot come from the same
  sample either. Added a minimum count check and a thirteenth test.
  Both individual mutations failed and restoration passed. A fresh
  reviewer compared the actual condition with 42,534 short cases
  drawn from enumerated histories of one to three observations,
  with no mismatch. The recorded runs have 1,147–1,304 observations
  per child. No measurement or timing decision changed.
- Final runs passed all 69 offline tests in 31.49 and 51.12 s
  with the native class again separate. The latter overlapped the
  local code graph update. The isolated export passed all 13 new
  tests and reproduced both new reports and both 40.7 reports.
  Both 40.1 calibration study summaries also matched the parent.
  No integration, push or release. Next is
  [Step 41.1](PLAN.md#phase-41--signed-catalogs-and-evidence).

### Step 41.1

- Started the [signed catalog investigation](PLAN.md#phase-41--signed-catalogs-and-evidence)
  on `feature/project-fingerprints` at
  `7f69ab06f429f9921f5b28d0856c226e15fb25c9`. Wrote the
  [protocol](bench/performance/signed-protocol.md) before collection.
  [Results and commands](bench/performance/signed.md).
- Built 39.1 and the immediate parent in separate equal-length
  directories using the locked OCaml 4.14.5 release profile.
  Verified identical release inputs, compiler stamp and project
  fingerprint. Both passed the 53 record checks, persistent engine
  and CLI failure, partial and recovery checks. Used the same
  controls on the separately [instrumented](bench/performance/signed_meter.ml)
  copy. It had a distinct compiler ID and project fingerprint
  beginning `b2c77d1b`. It rejected the original pin. No private
  joins or diagnostic code enter the shipping implementation.
- Ran the [driver](bench/performance/signed_scan.py) in stages.
  The [recording](bench/performance/signed.jsonl) took 287.67 s
  after setup, including 69 diagnostic and 192 timed observations.
  All 17 historical scale cases and six additional controls agreed
  with the predictions. All checked evidence matched the original,
  with bidirectional replay, wrong-request and low-budget tests.
  Tested the unknown predicate error separately. The two ordinary
  builds agreed with fresh ground calls on 399 thresholds and 1,312
  case/limit pairs each. No higher work ceiling. All four partial
  results retained the exact suffix.
- Each scan check and record replay repeated the scan, including
  attempted work on the first incomplete row. Search and source
  replay together took 95.64% and 98.21% of instrumented solve CPU
  for people 32 and 64. On conflict 64, signed compilation alone
  took 70.18% of CPU while both polarity searches were skipped.
  Counted materialized structures and measured allocation separately.
  At four balanced launch lengths people 64 retained 103,426 to
  103,455 words after collection. Full allocation was identical.
  Overall median peaks were 13,848 and 13,998 KiB. This control
  leaves the earlier comparison of private joins unresolved.
- Ran `opam exec -- dune runtest --root . --profile release -j 3 --force`
  on the named binding, signed terms, signed runtime and evidence
  tests in the parent export. All 26, 10, 9 and 79 checks passed.
  The initial offline truncation test exposed a lookup of machine
  load before identifying a missing final record. Required an exact
  completion record first and tested missing, truncated, contradictory
  and incomplete series. All seven [new tests](bench/performance/test_signed_scan.py)
  passed. All 76 offline benchmark tests passed with the native
  selection class skipped. Nine isolated reader mutations failed
  their focused tests and passed after restoration. One mutation
  selector initially omitted the value variable in a comprehension.
  Corrected the selector and reran the full mutation set.
- Independent review confirmed the counts, timing shares, matched
  peaks, historical digests and rejection of incomplete records.
  A test deleting the interrupted attempt left stale event counts.
  Recomputed the frequencies after altering the order. Even then
  a second structure-count check could mask the missing guard.
  Required the intended diagnostic for each rejection. Removing
  the requirement to attempt the first unfinished candidate now
  fails the test even when a later check still rejects the data.
  Disabling order checks also failed both the polarity and replay
  controls. Repeated all nine prior mutations and the corrected
  tests. An isolated export passed all seven new tests and reproduced
  the saved summary byte for byte.
- Fresh review confirmed the corrected interruption and replay
  checks. Final offline run passed all 76 tests. Updated the code
  graph. No changes to shipping code, dependencies, historical
  trials, limits, public interfaces or remote branches. No release
  or long inference run. Next is [Step 41.2](PLAN.md#phase-41--signed-catalogs-and-evidence).

## 2026-12-25

### Step 41.2

- Started at `8d9ea7b44b3ebb70b8f2125fd8a6f559cc086733` on
  `feature/project-fingerprints`. Defined the [protocol](bench/performance/shared-protocol.md)
  before collecting the [grid](bench/performance/shared.jsonl).
  [Findings, limitations and reproduction](bench/performance/shared.md).
- Exported 39.1 and the parent with identical release inputs.
  In a separate parent export the [generator](bench/performance/shared.py)
  retained the immutable signed compilation within one scan.
  It charges the same successful compilation cost at each candidate
  and executes the original compiler if the balance is insufficient.
  On conflict 256 the last candidate had 13,877 units for a 36,538-unit
  compilation, exhausted in that compiler and left 206 names unchecked.
  The discounted build intentionally paid one less. The fresh ground
  comparison rejected it at 18,672, one below the first row.
- All 23 cases matched 41.1, including 399 thresholds and 1,312
  case/limit outcomes per ordinary reference and prototype. All
  four partial outputs, first mentions, base charges, search and replay
  order, proofs and suffixes matched. On three builds the [extra client](bench/performance/shared_probe.ml)
  interleaved different, renamed and absent membership in both orders.
  Per build it checked 24 base refusals and 82 records at and below
  their verification budgets. All four comparison builds passed the
  frozen 53 and process checks. Reference and parent retained the
  project ID beginning `ba3643c9`. The prototype (`7d5a51b0`) and
  diagnostic copy (`b9340dff`) correctly refused the original pin.
- Compared the compiled `Runtime` interfaces with `cmp`. Parent and
  timed prototype matched the reference byte for byte. Only the
  instrumented copy differed. `ocamlobjinfo` showed changed imported
  interface digests and the generated Dune wrapper adds `Signed_meter`.
  Its source interface still matches. The timing comparisons exclude it.
- Ran `opam exec -- dune runtest --root . --profile release -j 3 --force`
  in the private prototype export on `test/test_bindings.exe`,
  `test/test_signed_terms.exe`, `test/test_signed_runtime.exe` and
  `test/test_evidence.exe`. Passed all 26, 10, 9 and 79 checks.
- The grid took 166.46 s after setup. Conflict 64 used one compilation
  and 64 reuses, saving 66.22% of scan allocation, 36.63% of full
  allocation and 396 live words per finished row. People 64 saved
  the same words per row but just 2.43% of scan allocation. It still
  completed 22 rows. Four small time alerts remain unresolved.
  Both initial timing comparisons were inconclusive due to control
  variation. Kept the data and separately registered a [grouped follow-up](bench/performance/shared-blocks.md)
  using 40.2's schedule and the same executable digests.
- The [follow-up](bench/performance/shared-blocks.jsonl) took
  250.25 s after setup. All 288 children and 288 cross-replays
  agreed. Full elapsed time fell by median paired reductions of
  41.28% and 45.09% with 6.82% calibration noise. Full CPU fell
  by 41.36% and 45.06%. Scan elapsed and CPU noise still exceeded
  10%, so their timing decisions stay inconclusive.
- Both offline reports reproduced byte for byte in an isolated
  export and all seven [new tests](bench/performance/test_shared.py)
  passed. The combined offline run reported 83 tests and one
  skipped native class. Ran both tests in that class separately
  with the actual 39.1 and 41.2 clients. Both passed.
  An isolated mutation exercise initially disabled all sample
  identity comparisons. A second guard still caught the Boolean
  pair number and changed the diagnostic. Narrowed that mutation
  to removing just the wire digest check. All nine mutations
  were detected by the focused tests.
- Updated the code graph. No shipping or dependency changes, historical
  edits, promotion, remote CI or long inference gates. Next is
  [Step 41.3](PLAN.md#phase-41--signed-catalogs-and-evidence).

### Step 41.3

- Started on `feature/project-fingerprints` at
  `3934e33a1fe90320ce055a426d482860d2f81970`. Wrote the
  [protocol](bench/performance/base-protocol.md) before measuring.
  [Report, limitations and commands](bench/performance/base.md).
  Retained 41.2's preparation in disposable builds and tried
  storing one immutable base search result and cost per compiled
  object. Only the base obligation may read it. An underfunded
  search takes the original path. Both assumption branches get
  fresh persistent premises without a saved result. Source checks
  and logical work are unchanged.
- Built 39.1 and the immediate parent, two 41.2 copies, the
  prototype and three separate internal capacity builds under
  locked OCaml 4.14.5. Verified matching release inputs for the
  two ordinary revisions and identical compiled `Runtime` and
  `Signed_terms` interfaces on all eight builds. Checked the 53
  frozen records, command and process results, actual IDs and
  foreign approval refusal. The strict prototype fingerprint starts
  with `5a4f428e` and differs from the reference.
- On the [grid](bench/performance/base/grid.jsonl) and
  [primary case](bench/performance/base/blocks.jsonl), all 23
  outcomes and proof bytes matched 41.1. Compared 399 thresholds
  and 1,312 limits per variant with fresh calls. All 376 finished
  rows in the prototype shared the base result, none in 41.2.
  All 16,746 tiny allowances per build agreed on work and proofs
  with opposite-query recovery. Checked 256 scans per build using
  independent one- and two-point interpretations. A deliberately
  wrong build using the base under denial failed recovery.
- On people 32 the 144 timed processes showed 23.84% lower
  allocation in the scan and 22.17% lower allocation through
  checked replay. All 18 paired trial blocks favored the prototype,
  but control noise exceeded 10% for elapsed and CPU time. No
  speed conclusion. Three small timing alerts remain open.
- The [internal trials](bench/performance/base/capacity.jsonl)
  allowed explicit 64 million work requests only for signed
  enumeration and its verification. People 64 and conflict 128
  completed in 22,183,355 and 10,232,257 units respectively.
  Equally funded builds agreed on the full bytes, old prefixes,
  last row transitions and cross-replay. Checked ground membership
  with an independent interpreter including 97 model checks on
  people 64. Strict builds still finished 22 and 99 rows, rejected
  private evidence and retained the original default.
- **Reject the prototype.** A separate [native client](bench/performance/base_identity.ml)
  checked the low-level compiled object as a hash-table key.
  Publishing the saved result mutates a field visible to OCaml
  structural equality and hashing. Two equal programs compared
  unequal after checking one. The one-fact lookup failed even with
  the original key. A clean rebuild using
  `opam exec -- python3 -IB bench/performance/test_base_search.py --identity`
  reproduced the [observation](bench/performance/base/identity.txt).
  The reference and 41.2 retained the key. Any future experiment
  should keep this state outside caller-held compiled values.
- Ran `opam exec -- dune runtest --root . --profile release -j 3 --force`
  on the private export's bindings, signed terms and runtime,
  evidence, model index, ground terms and runtime, and statements
  executables. All 150 checks passed. The Python run reported 90
  tests with the native selection class skipped. Its two tests
  passed separately against 39.1 and 41.3. All seven [new tests](bench/performance/test_base_search.py)
  passed in an isolated export and the offline summary matched
  byte for byte. Seven isolated reader mutations were detected.
  Updated the code graph. No shipping edits, historical revisions,
  public limit changes, new dependencies, long inference gates,
  push or release. Next is [Step 41.4](PLAN.md#phase-41--signed-catalogs-and-evidence).

### Step 41.4

- Started locally on `feature/project-fingerprints` at
  `73b6fcbd594b5250a8f4a2aae27e23c5a9589e50`. Froze the
  [protocol](bench/performance/replay-protocol.md) before collecting
  [data](bench/performance/replay.jsonl). See the [report](bench/performance/replay.md)
  for commands, results and limitations. Built the fixed 39.1 and
  parent independently with identical release inputs and compiled
  evidence interface. Added timing and counting only in two disposable
  builds. Generated codec, schema and evidence interface source matched
  on all four. Verified process controls, actual project IDs and refusal
  of foreign approvals. Both diagnostic IDs differ from the reference.
- Cross-replayed and re-exported the original, 52 frozen operations,
  seven generated 40.1 proofs and three additional conflict scans.
  Preserved the work refusal without evidence on path 16 and the
  incomplete suffixes on people 64 and conflict 128/256. Both directions
  accepted valid replacements in isolation and rejected them with the
  intended request. All 126 checks with the external request passed,
  including 24 replacements within an operation. Rejected stale proofs
  with recomputed request IDs, false proofs and false completion claims.
  Checked exact and adjacent byte and work limits, typed and wire
  traversal limits, refusal precedence and recovery. A fresh set of
  four exports repeated process and limit controls, 106 frozen audits,
  generated outcomes and bidirectional export and work checks.
- The [reader](bench/performance/replay_report.py) checked 630 samples
  across 63 proofs. In 25 frozen operations and ten generated cases the
  checker reconstructed and compared the full result. On people 64
  semantic verification took 96.59% of replay CPU including 0.22% for
  final equality. Counted 70 signed searches and 70 source checks.
  On conflict 128 proof reading took 52.62% of CPU. The largest codec
  allocation was 43,807,152 bytes reading conflict 256 evidence.
  No median allocation or peak increase crossed the 5% inspection
  threshold. Three ordinary samples per build do not support speed
  claims. Keep repeat work and codec intermediates separate.
- Ran `opam exec -- dune runtest --root . --profile release -j 3 --force`
  on the parent export for evidence, bindings, signed terms, runtime
  and derivations and the five support executables. All 154 checks
  passed. The performance suite reported 98 Python tests with one
  native class skipped. Both native selections passed separately on
  39.1 and the parent. All eight [new tests](bench/performance/test_replay.py)
  passed in an isolated export and the offline report matched byte
  for byte. Updated the code graph. No shipping edits, dependency
  changes, historical revisions, long inference gates, push or release.
  Next is [Step 41.5](PLAN.md#phase-41--signed-catalogs-and-evidence).

### Step 41.5

- Started on `feature/project-fingerprints` at
  `8ca542ff87133405d1c3c0e67a4a1bbce905a9d0`. Wrote the
  [protocol](bench/performance/checker-protocol.md) before measuring.
  See the [report](bench/performance/checker.md) for decisions, limits
  and commands. Built 39.1, the parent, a private checker and two
  diagnostic builds under the locked switch. Kept the producer and
  public interfaces intact. Verified the generated codec, schema,
  project identities, foreign approval refusal and process controls.
  The prototype's fingerprint starts with `2c798f03` and differs
  from the ordinary builds.
- The [prototype](bench/performance/checker_base.ml) saves one freshly
  verified base certificate and its exact debit order per signed
  reconstruction. A hit requires the same premises, equal vocabulary
  and certificate, no assumption, and a complete debit log. Five
  intentional guard omissions failed direct tests. The
  [control series](bench/performance/checker/controls.jsonl) matched
  53 frozen records, 64 interleaved small programs and all 23 signed
  results from 41.1, including four partial scans. Tested twelve
  adjacent allowances around the first repeated check and first row
  on consistent and inconsistent inputs. Rejected fourteen edited
  records before and after production. Across 23 signed traces
  371 hits left 29 direct base checks. All 598 searches and 196
  assumed checks remained. The ordered streams of 10,265,133 debit
  attempts matched. Observed no retained debit array after return.
- On the [primary blocks](bench/performance/checker/blocks.jsonl),
  replay CPU fell by 17.52% and 17.17% on people 32. Allocation
  fell by 9.88%. Replay wall time was inconclusive at 10.18%
  calibration noise. Full wall time fell by 12.18% and 10.79%.
  [Secondary observations](bench/performance/checker/grid.jsonl)
  flagged timing increases above 5% on 15 of 22 cases, including
  conflict 64 and people 128. The latter exceeded the 16,384-entry
  debit log and fell back to direct checks. These warnings remain
  unresolved. Keep this private and use the original checker going
  forward.
- Ran `opam exec -- dune runtest --root . --profile release -j 3 --force`
  on each ordinary export and the prototype for evidence, signed,
  binding, model index and support tests. All 160 checks passed on
  each, including [three new cases](bench/performance/checker_cases.ml)
  inserted in the disposable evidence suites to preserve the
  sources pinned by Step 41.4. The offline suite reported 109 tests
  with one native class skipped. Both selections passed separately.
  The [reader](bench/performance/checker_report.py) initially read
  load from a final sample on a truncated series. Check completion
  first and exercise missing, failed and malformed trailers.
- Independent review confirmed the primary numbers, warnings and
  trace totals. It found that fresh recordings could assign a
  diagnostic probe to the timed prototype by editing both header
  and sample labels. It also found that interruption before checksum
  creation could hide the incomplete-run diagnostic. Reproduced
  both cases. Reject reuse of an executable digest across compiler
  identities and check completion on disk before the checksum.
  All eleven [new tests](bench/performance/test_checker.py) passed
  in an isolated export and the offline summary matched byte for byte.
  A follow-up exchange of the two known probe digests preserved
  uniqueness. Bound archived executable identities to their compilers
  using the pinned controls. Independent recheck confirmed rejection
  of coordinated swaps in all three series. Offline checks cannot
  establish the provenance of previously unseen binaries. Updated
  the code graph. No installed code, earlier results, dependencies,
  public limits or approvals changed. No long inference gates, push
  or release. Next is [Step 41.6](PLAN.md#phase-41--signed-catalogs-and-evidence).

### Step 41.6

- Froze the [protocol](bench/performance/codec-protocol.md) at
  `ea9f537fb56a524360cb150d41872ce2a09d1f1d` on
  `feature/project-fingerprints`. The 39.1 and parent release
  inputs match. Compared the original, parent and a disposable
  [plain string reader](bench/performance/codec_string.ml).
  [Results and Phase 41 review](bench/performance/codec.md).
  No production source, public interface, dependency, approval,
  work limit or earlier experiment changed.
- On a clean parent export ran
  `opam exec -- dune build --root . -j 3 test/test_oracle.exe test/test_differential.exe`.
  Ran the native executables directly, with a 7,200 s cap apiece.
  `test_oracle.exe -n 20000` passed all seven groups (seed 20260704,
  2,043 s). This includes 85,731 rule steps, 1,805 relational proofs,
  3,912 indirect refutations (242 sampled) and all 3,642 two-object
  refutations exhaustively through size two. The categorical group
  reported 956 over cap. `test_differential.exe -mass -seed 410616`
  passed 18 groups and 884,000 cases against the frozen JavaScript
  in 1,346 s. The established deviations and rendering exemptions
  still apply, including 62 quoted-comment skips. Of 20,000 arbitrary
  shapes, 106 were decided and 19,894 rejected identically.
- `opam exec -- dune runtest --root . -j 3 --force` on the parent
  failed one of 16 safe contract checks. Repeated comparison of
  short compounds used 1.001 CPU seconds against a strict one-second
  cap. Three standalone runs of the same executable passed twice,
  then failed at 1.208 s. A separate diagnostic calling the four
  inputs six times each returned the expected work refusal in all
  24 calls (0.134–0.811 s CPU). No evidence of an incorrect answer.
  The cause of the intermittent CPU overrun remains open. No limit
  or test adjustment. The full forced suite with `-j 1` passed in
  385 s including 102,000 adversarial inputs, 79 evidence tests,
  78 command tests and 409 CLI checks. Forced copy-sandbox builds of
  `@examples/offline @bench/trials/recorded @bench/compare/verify`
  passed. All of these runs finished before timing.
- The [native comparisons](bench/performance/codec_trial.py)
  passed 160 focused release tests per build, including the extended
  evidence tests from 41.5. A second build from an isolated export
  reproduced the deterministic [controls](bench/performance/codec/controls.jsonl).
  These cover 65,973 string inputs per build, two deliberately
  omitted checks, 33 additional record checks, 53 frozen proofs,
  all 23 signed and eight 40.1 examples and 16 fresh cases at seed
  7727344739711397405. For the large finite example my initial
  existential guard made the truth assertion fail. Used the
  predeclared universal guard instead. The valid record was
  16,271,331 bytes. The [cumulative rule check](bench/performance/codec_rules.py)
  compared both later builds with 39.1 and the independent model
  on 1,254 cases including the Phase 40 holdout. Identical charges,
  ordered reports and 20,003,177 proof bytes, with cross-replay.
- On conflict 256 the [allocation probe](bench/performance/codec_probe.ml)
  attributed 26,836,528 of 43,807,120 decoder bytes to 27,287 plain
  strings. Across the [144 primary samples](bench/performance/codec/blocks.jsonl)
  the direct read reduced public replay allocation by 29.91% in both
  orders. Live words matched. Peak rose 2.13% and 2.34%. Timing was
  inconclusive at 10.67% wall and 10.62% CPU noise. No paired median
  regression above 5% in the [32 other observations](bench/performance/codec/grid.jsonl).
  Keep the experiment private. Its compiler identity changed and
  reference approvals returned `different_build`.
- The offline performance suite ran 122 tests with the native
  selection class skipped. Both native selections passed separately
  on the reference and prototype. All thirteen [new tests](bench/performance/test_codec.py)
  passed in an isolated export. Its offline report matched byte for byte.
- Independent review recalculated the primary results and secondary
  table, rechecked the earlier Phase 41 archives and regenerated the
  independent predictions for all 89 rule batches. It found two gaps
  in the [reader](bench/performance/codec_report.py) for fresh data.
  I reproduced both on copies. The observer hashes had only a format
  check. Swapping rule observers and recomputing the checksum passed.
  Bind their hashes to the executable role and compiler, including
  known archived images. The reader also accepted a negative heap
  change implying a starting heap above the process cap and impossible
  rule memory observations. Validate both heap readings against high
  water and enforce bounded integer peaks and whole or half-word
  medians. The retained data passed all new checks without changes.
- A fresh review caught two related cases. A trial without rule
  measurements still needs to recognize archived rule observers.
  A median of an odd count of integer observations cannot be a
  half word. Reproduced both with a coordinated swap and edits to
  batches of three and five. The reader now loads known identities
  in both modes and checks medians against batch size. A final
  independent check found all 45 substitutions of known observers
  into other roles rejected in each mode. Of 356 observations only
  the 348 from even batches accepted half words. The identity check
  distinguishes roles and compilers. The original and parent share
  a compiler identity. Updated the code graph. No push or release. Next is
  [Step 42.1](PLAN.md#phase-42--repeated-and-changed-requests).

### Step 41.6a

- Reviewed all six studies at `18c3171e05f18a58cc9988ad021ccc242c6cc20c`
  on `feature/project-fingerprints`. Froze the
  [follow-up protocol](bench/performance/phase41-review-protocol.md)
  before the new comparison. [Results and reproduction](bench/performance/phase41-review.md).
  No changes to the release, public limits, original recordings,
  protocols or measurement drivers. All six decisions stand.
- A clean export passed 157 focused native checks in each of three
  runs. `opam exec -- dune runtest --root . -j 3 --force` passed
  in 237 s including 16 safe contract tests, 102,000 adversarial
  inputs, 79 evidence tests and 409 CLI checks. Reused the
  [41.6 long runs](#step-416) of the seven oracle groups at 20,000
  and the 884,000 differential cases with their recorded exemptions.
  Verified matching release and test sources. No inference changes.
- Rebuilt six [native clients](bench/performance/phase41_review.py)
  under the same lock. Three passes agreed on every batch of the
  512 new catalogs. Both signs produced 2,048 rows per build and
  pass in total. The independent assignment model agreed with all
  four verdicts. Checked the 1,024 one-unit shortfalls, exact bytes,
  replay against external requests, edited charges, refusal and
  recovery. Repeated the 53 frozen records, limits, 65,973 token
  checks and 33 additional record checks per build. Reproduced the
  41.3 hash-table lookup failure and all private compiler changes.
  These builds share checker code. The independent model covers
  only the finite family in this experiment.
- The [CPU probe](bench/performance/phase41/costs.ml) returned
  the expected work refusal 96 times. No isolated probe crossed
  one second. Six concurrent probes crossed it, with a maximum
  of 1.044636 s. One host and one order do not establish causality.
  Left the assertion intact and recorded follow-up profiling in
  [the plan](PLAN.md#phase-41--signed-catalogs-and-evidence).
- Copies exposed inconsistent checks of executable roles, compiler
  identity and archived bytes, missing completion diagnostics,
  impossible memory values and invalid batch or timing data.
  Corrected the six offline readers with
  [shared checks](bench/performance/phase41_records.py). Historical
  and current reader hashes must form a consistent set. Hashes
  cannot authenticate previously unseen binaries. Regenerated all
  seven summaries before and after. Their sorted JSON matched byte
  for byte. Separate calculations confirmed the CPU shares and
  53 paired decisions, including inconclusive results.
- Independent reviewers found gaps in my first checks of reader
  versions, metric coverage, asymmetric predictions and sequential
  time. Reproduced them. Added checks through the report entry points,
  named metric sets and predictions, regenerated request digests
  and bounds on both clocks per operation. The revised tests caught
  the omissions in disposable copies. The [report](bench/performance/phase41-review.md#reporting-defects-and-checks)
  lists the mutations and the limits of this review.
- A fresh reviewer reproduced 31.662 ms of sequential work in a
  23.879 ms raw sample that the first repair still accepted. The
  raw path used the earlier per-clock sums. Added the per-stage
  check there too. One ongoing repeat picked up the new test
  before this repair and failed its six subcases, as did the
  focused test on the same inputs. The repaired readers rejected
  all six. Final independent review verified the original samples
  and confirmed failures when summing each clock separately or
  dropping the grouped batch multiplier.
- All 16 [new tests](bench/performance/test_phase41_review.py)
  passed in a clean export, including the pinned raw checksums.
  The offline suite skips the native selection class. Ran both
  of its tests separately against 39.1 for the other five builds.
  All passed.
  The original 122 offline tests passed three times.
  Repeated all 138 offline tests on the final code. All three
  runs passed (52.206, 43.953 and 46.099 s). Matched all six
  final native client files to their recorded hashes in every
  pass. Updated the code graph. Local review only. Next is
  [Step 42.1](PLAN.md#phase-42--repeated-and-changed-requests).

### Step 42.1

- At the user's request pushed the 16 committed steps and reviews
  through `6a69eaa8d5aa5c0b9e3dc0c2c10ce0610febe963` to
  `origin/feature/project-fingerprints`. Verified that exact remote
  SHA. Continued locally from the same tree. No merge, release or
  claim about remote CI.
- Froze the [protocol](bench/performance/history-protocol.md).
  The [trial](bench/performance/history_trial.py) compared 39.1
  and the parent under the same OCaml 4.14.5 release lock. Verified
  identical release inputs, project and process controls and 53 frozen
  records. Only a third disposable tree reported the actual index
  and rule-pass branches. Its compiler identity changed as predicted.
  Reference approval returned `different_build`. No production code,
  prior trial, public limit or dependency changed.
- [Results and commands](bench/performance/history.md). The graph
  generator initially left its edit out of the message. After fixing
  that, the independent location prediction counted relation declarations
  as premises. Checked declaration and premise locations separately.
  Preserved both [preflight failures](bench/performance/history/preflight.jsonl).
  The first offline reader also expected the 40.1 diagnostic fingerprint
  among the strict controls. Check this observer's fingerprint separately.
- The two complete passes (209.52 and 119.03 s) agreed across
  6,528 events, 63,068,935 proof bytes and 476,435,138 charged units
  in the first integrity scans. Checked all 512 approval cases,
  2,064 withdrawal endpoints, amended rules, reversals and all 40
  seeded graph cases. The [client](bench/performance/history_probe.ml)
  checked complete and partial reports, fresh failures, exact work,
  order, signs, stale snapshots and requests, cancellation in a
  supervised child, publication and recovery. The [reader](bench/performance/history_report.py)
  independently predicted all 60,637 rule-pass decisions including
  30,129 hits. Every immediate repeat hit.
- Independent review distinguished 8,432 reevaluations with earlier
  entries from 1,749 new passes after a changed read. The earlier
  projection also accepted an exchange of two identically spelled
  written occurrences. Verified this on the duplicate diamond example.
  The [additional replay](bench/performance/history_occurrences.py)
  checked all 33,392 serialized written links against their exact input
  IDs, text and spans. A fresh build reproduced the same 296 summaries.
  The new tests reject duplicate swaps and distinguish a shortened
  history from one that needs a new round. Corrected two test setups
  that had paired a changed domain with unchanged input, and a
  post-mismatch suffix with no prior history. Final independent
  review confirmed the counts, swapped links and reversal controls.
- Exact repeats used less allocation than compiled integrity checks.
  Added a [separate reverse control](bench/performance/history-reverse.md)
  after the original measurements to compare the same destination.
  All four edits allocated more than fresh runtime compilation plus
  checking. Elapsed medians varied by direction. No calibrated speed
  claim. In six 1,024-edit trials interleaving two clients, collected
  live words went from 19,065 to 19,125 with a sampled maximum of
  21,372. Only the current versions were retained.
- A clean release build passed 112 native checks across session,
  history, integrity, operation, embedding and evidence suites,
  including all 720 edit orders and 800 randomized edits. All 152
  offline performance tests passed in 52.318 s. Ran both tests in the
  skipped native selection class separately on the two strict builds.
  All 14 [new tests](bench/performance/test_history.py) passed in an
  isolated export and the report reproduced byte for byte. No inference
  changes or new long inference runs. Updated the code graph.
  Next is [Step 42.2](PLAN.md#phase-42--repeated-and-changed-requests).

### Step 42.2

- Froze the [protocol](bench/performance/suffix-protocol.md) against
  `2201bc0acb6feb04df990a67fdd97d3fdd0cb031` and 39.1. Compared their
  release inputs and built both with the release lock. In temporary
  exports only, retained later passes for revalidation when the ordered
  assignment IDs still matched after recomputation. Traced a second
  variant with a constant hash for all fired keys. Both changed the
  compiler ID and rejected the original project pin. Verified the
  process checks and 53 frozen records. No change to release inputs,
  dependencies, approved work limits or earlier experiments.
- A deliberately weakened count-only guard failed fresh evaluation.
  Swapping the sole Reader from a to b changed the assignment that must
  be skipped in round two even though the old read of b still matched.
  Both exact variants rejected reuse of that pass. Each passed the
  session history and integrity suites including all 720 edit orders,
  800 randomized edits and work stops.
- The [checks](bench/performance/suffix/checks.jsonl) took 143.92 s.
  All 296 application histories matched the frozen requests and full
  responses across four builds. Replayed original bytes with expected
  requests on the prototype. Checked independent clients, edits and
  reversals, stale snapshots, changed rules, identity merge and split,
  conflicts, location movement, cancellation and recovery. All 6,528
  first scans agreed with the independently predicted branches. Of
  8,432 saved later passes identified in 42.1, 3,072 were recovered.
  Only 200 still had body reads. Every immediate repeat hit.
- The [initial comparison](bench/performance/suffix/costs.jsonl)
  took 102.94 s. Allocation fell 0.16% to 2.91% per edit. All three
  edit clock calibrations exceeded 10% noise. Both builds had the
  same start, end and maximum live words over six 1,024-edit runs.
  Registered a [larger batch control](bench/performance/suffix-longer.md)
  using the same binaries and a single CPU.
  The [additional series](bench/performance/suffix/longer.jsonl)
  took 171.26 s. Removal was within the calibrated margin. Payment
  and duplicate timings remained inconclusive. Duplicates leaned
  slower in both experiments. No confirmed gain. Keep the original
  cache. [Results and reproduction](bench/performance/suffix.md).
- The clean release suites passed 112 checks for sessions, history,
  integrity, operations, embedding and evidence. The offline performance
  suite ran 168 tests in 61.318 s. Ran both tests in the skipped
  native selection class separately against each variant. All 16
  [new checks](bench/performance/test_suffix.py) passed in an isolated
  export and the report reproduced byte for byte. Updated the code
  graph. No inference changes or new long inference runs. Continued
  locally. Next is [Step 42.3](PLAN.md#phase-42--repeated-and-changed-requests).

### Step 42.3

- Froze the [phase checks](bench/performance/project-gates.md) and
  [project trial](bench/performance/project-protocol.md) at
  `895224b170570e30eeda90e4afb2ddf74f2c312f`. Verified release inputs
  against 39.1. Built both with the locked OCaml 4.14.5 toolchain
  plus three disposable variants for compiled program reuse and
  tracing. During client preparation, OCaml could not resolve the
  unqualified diagnostic field `kind` without a record type. Qualified
  it with `Source_file`. The CLI replay sample put `fingerprint` and
  `outcome` at the top level. Corrected the trial to read them there
  before recording. No product, dependency, limit or installation
  changes. Earlier protocols and recordings remain intact.
- [41 cases](bench/performance/project/checks.jsonl) took 15.76 s.
  Across five builds the 29 answers and 12 expected failures matched
  with each private project fingerprint predicted independently.
  Checked exact requests, proof bytes, paths, locations, error order,
  work and byte cutoffs, stale approvals, edits in place and recovery.
  The active opam package reported `dev` and its engine rejected
  `embed` as unknown. Retained the failure. A private installation
  from tag `v1.0.0` passed the roster example and the external OCaml
  consumer. Both strict engines and the reuse build passed the example.
  A separate export with the same reuse compiler ID passed 201 checks
  across 15 release suites for rules, modules, projects, imports,
  embedding, evidence and sessions.
- The [phase comparison](bench/performance/project/review.jsonl)
  took 269.86 s. Rechecked 53 frozen records, process controls,
  29 distinct baseline and signed cases, all 296 histories and 6,528
  events from 42.1, plus the 42.2 recordings offline. The holdout
  covered eight new projects across four verdicts and 40 distinct
  new edit histories. Of 320 additional graph questions, 313 had only
  support and seven had neither sign. Both strict builds and the
  fixture models agreed.
- The [measurements](bench/performance/project/costs.jsonl) took
  49.62 s for 648 launches after the long checks. On the middle
  project, six full compilations fell to four per checked answer.
  File reads, module parses and rule-field parses stayed the same.
  Allocation fell 7.22% to 17.30%
  across the seven projects. All wall and CPU comparisons exceeded
  the 10% calibration limit. Six projects exceeded the 5% retained
  heap margin. The largest went from 24,653 to 31,577 live words.
  The prototype also changed project IDs and refused the original
  pin. Keep the existing implementation. [Results and reproduction](bench/performance/project.md).
- On a clean parent export built the two long tests with
  `opam exec -- dune build --root . -j 3 test/test_oracle.exe test/test_differential.exe`.
  Both [runs](bench/performance/project/gates.json) exited 0.
  `test_oracle.exe -n 20000` took 2,877 s across seven groups.
  Checked 85,731 rule steps and 1,805 relational proofs. Of 3,912
  indirect refutations, 3,670 were exhaustive through size three
  and 242 sampled. All 3,642 two-object cases were exhaustive.
  The categorical check had 956 over cap. The passive guard excluded
  8,832 cases. `test_differential.exe -mass -seed 420423` took
  1,755 s for 884,000 trials across 18 groups with the established
  exceptions, including 46 quoted-comment skips. No new divergence.
- On another clean export, `opam exec -- dune runtest --root . -j 1 --force`
  ran for 759 s alongside both long checks. The short-compound test in
  `test_safe.ml` exceeded one CPU second at 1.052 s. This assertion
  precedes the result check and randomized tests. Retained that failure
  and registered [follow-up measurements](bench/performance/project-cpu.md).
  With the unmodified Phase 41 diagnostic, all 96 calls returned the
  expected work refusal. Three of 48 concurrent calls and one of 48
  isolated calls exceeded a second. The isolated executable passed
  all 16 checks. A separate copy setting the initial seed 390969926
  exceeded the same CPU limit at 1.021 s. The incremental Dune rerun
  without `--force` passed. All four runs completed the 102,000
  adversarial inputs. The CPU issue stays open with both limits intact.
- Independent review confirmed the counts and decision and identified
  two gaps. The original CLI check allowed changes outside selected
  fields, and unequal evidence after a same-path edit could reflect
  provenance alone. Registered [additional checks](bench/performance/project-cli.md)
  on the same builds. An initial direct question on the edited
  project exited 1 for open. Successful proof replay exits 0. The
  [recording](bench/performance/project/cli.jsonl) includes all 99
  command outputs and three edit histories in 1.44 s. Exit status,
  stdout and stderr matched exactly, including all 15 stale approvals.
  Every build returned yes, open, yes, yes before the edit, after it,
  on the held snapshot and after restoration. Work, fingerprints
  and checked proofs matched fresh counterparts. Negative tests
  truncate actual bytes because the 21 exported proofs have no
  trailing whitespace. Reordered fields, extra diagnostics and
  stale values for individual snapshot fields were also rejected.
- The offline performance suite ran 184 tests in 63.507 s and
  186 in 69.621 s with the two review additions. Ran both tests
  in the skipped native selection class separately against 39.1
  paired with the parent and with the prototype. All 18
  [new tests](bench/performance/test_project_trial.py) passed in an
  isolated export and the report reproduced byte for byte.
  A fresh native run of `project_cli.py` reproduced the 41 cases,
  all command responses and the 12 snapshot answers. Executable
  hashes differed between build directories. The recorded compiler
  identities and roster outcomes agreed. A second independent review
  confirmed both gaps covered and found no material issues. Updated
  the code graph. Local work only. Next is
  [Step 43.1](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.1

- Registered the [profile](bench/performance/regions-protocol.md)
  against `3abefa66627ff0a1930089e4983b13e88d5ddbac` and 39.1.
  The release inputs matched. Built both strict releases plus separate
  counter and timing observers using the OCaml 4.14.5 lock. Kept
  private instrumentation in temporary exports. The observers
  changed compiler IDs and rejected the original project approval.
  The 53 frozen records, pinned project and process controls passed.
  No product, dependency, installation, allowance or historical
  benchmark changes.
- The [checks](bench/performance/regions/check.jsonl) took 12.47 s.
  All four builds agreed over 50 cases and 49 distinct requests.
  There were 22 yes, 17 open, two no, two conflicts, six resource
  limits and one outside the fragment. Verified exact and adjacent
  budgets for both ask and verification, recovery, wrong requests,
  altered models, missing states and replay of the original records
  against supplied inputs. A second set of fresh builds reproduced
  every check row in 12.33 s of comparisons.
- The [independent checks](bench/performance/regions_oracle.py)
  covered every returned model and rebuilt the reachable states for
  each refutation. Exhausted 600,022 small populations over 16 distinct
  problems covering 24 cases, including parity, the all-false region
  and both exact denial branches. Matched the 15 Phase 37 scale rows.
  Rechecked all 216 triples at each of four historical revisions,
  including the saved optimal assignments or both infeasibility
  reports. That projection is specific to the original constraints.
- The [profiles](bench/performance/regions/profile.jsonl) took 13.90 s.
  Width 13 built 16,384 columns before finding a model on its second
  single-region attempt. Matrix generation took 99.73% of profiled CPU.
  Widths 14 and 15 stopped partway through the matrix. Widths 16 and
  32 refused before reserving any columns. The sharp six-credential
  bound reached 244 states. Search and checking each formed 15,616
  successors. At eight, search hit the work limit after 59,977
  successors. Repeating both premises 128 times kept 12 states but
  grew the record from 1,402 to 81,816 bytes.
- The [strict timing controls](bench/performance/regions/cost.jsonl)
  took 107.73 s over 1,800 fresh launches. Ask wall-time noise
  exceeded 10% in 42 cases. Registered and ran a separate
  [clock control](bench/performance/regions-clock.md). The empty
  wrapper added a median 2.295 microseconds and 392 bytes per call.
  No subtractions or speed claims. [Findings and reproduction](bench/performance/regions.md).
- A clean parent release export passed 153 checks across seven suites
  for numerical terms, models, rules, exact counts, comparisons,
  shares and evidence, including the 16,384 two-atom questions.
  The offline performance suite ran 201 tests in 56.443 s. Ran the
  two tests in its skipped native class separately against 39.1
  paired with each of the other three builds. All 15 [new tests](bench/performance/test_regions.py)
  passed on a clean export and reproduced the report byte for byte.
  Checked the five result tables against the recordings. Updated
  the code graph. No inference changes or new long inference runs.
  Next is [Step 43.2](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.2

- Registered the [lazy column trial](bench/performance/lazy-protocol.md)
  at `519f7321f596cda527cdedf40b7728c35f138987`. Built 39.1, the parent,
  the private prototype, an observer and two capacity copies from clean
  release exports. Matched the lock, frozen 53 records and process
  controls. All four private builds had different fingerprints and
  rejected the original approval. No public code, signature, allowance,
  dependency, installation or prior recording changed.
- The [prototype](bench/performance/lazy_columns.ml) tests a bounded
  prefix for an early model. It charges skipped columns by partitioning
  membership assignments per row, or abandons the attempt with the
  entire budget intact. Widths 12 and 13 completed two columns instead
  of 8,192 and 16,384 at identical work. Widths 14 and 15 fell back
  and stopped at the same unfinished columns. Widths 16 and 32 still
  refused the reservation. Verification always used the original path.
- The [checks](bench/performance/lazy/check.jsonl) took 75.85 s.
  All 50 previous cases matched byte for byte, including thresholds,
  records and diagnostics. Rechecked 600,022 populations and all
  closures. Enumerated all 256 assignments per signed singleton for
  256 patterns. Saw 16 hits and 240 fallbacks. A nested complement
  exhausted the partition allowance. Four finite comparison and share
  controls were open and rejected unrestricted domains. Checked
  51 explicit budgets including 41 refusals. The [report](bench/performance/lazy.md)
  clarifies the final branch setup charge in the frozen collector.
- In the separate 64-million-unit experiment both copies returned
  open at width 16 for 47,094,905 units. The same 5,311-byte record
  replayed under the ordinary limit in all four other builds.
  Verification took 7,305 units. The public cap stayed at eight million.
- The [original timings](bench/performance/lazy/cost.jsonl) took
  104.81 s over 828 launches. Both primary cases cut allocation and
  peak resident memory. Only width 13 cleared the wall-time rule.
  Width 12 exceeded the noise veto. Width 14 and tight six had
  adverse process observations. Registered a [larger-batch follow-up](bench/performance/lazy-repeat.md)
  before its [360 launches](bench/performance/lazy/repeat.jsonl)
  in 141.95 s. Both targets again ran faster in every pair but failed
  the timing noise rule. Tight six flagged verification and replay
  costs outside the shortcut. Keep the results separate and retain
  the existing solver.
- Parent and prototype each passed 153 checks in seven release suites
  for numerical terms, models, rules, exact counts, comparisons, shares
  and evidence. The offline performance suite ran 212 tests in 118.928 s.
  Ran both tests in its skipped native class separately against 39.1
  paired with each of the other five builds. All 11 [new tests](bench/performance/test_lazy.py)
  passed on a clean export and reproduced the report byte for byte.
  Checked all four data tables against the recordings.
  Six fresh builds reproduced all 360 deterministic check rows
  in 101.28 s of comparisons. Updated the code graph. No changes
  to existing inference behavior or new long inference runs.
  Next is [Step 43.3](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.3

- Registered the [state lookup protocol](bench/performance/states-protocol.md)
  against 39.1 and `bee45bf6c1672e9f3af4a53dbcf396e175cdd8c0`.
  Built the fixed and parent releases, a [private prototype](bench/performance/states_memo.ml),
  a variant forcing every vector into one slot and a separate observer.
  The 53 frozen records and process controls passed. Each private build
  changed the compiler fingerprint and rejected the original approval.
  No runtime, API, dependency, installation, work limit or previous
  recording changed.
- The [checks](bench/performance/states/check.jsonl) took 36.10 s.
  All 50 prior cases matched including proof bytes, work, replay
  thresholds and refusals. Revalidated the 600,022 small populations
  and closures. Eight additional questions reconstructed disjoint
  counterexamples in two bit steps. Corrected the new reader's order
  expectation after confirming that model conversion reverses the
  ascending mask list. Tested altered sizes, order, classes, requests
  and incomplete proofs. Retained the original recordings.
- No state expanded twice within a search. At tight six the queue
  still peaked at 158 states. Of 15,616 successor attempts per pass,
  12,284 avoided tree lookup during search and 14,454 during fresh
  automatic checking. The table retained up to 17,224 and 17,416
  additional bytes respectively. Search encountered 1,941 stale
  entries with 86 changed charges. Tested 18 neighboring allowances
  for hits, stale costs and verification. Checked ordered vectors,
  queue, work balances and reconstruction under forced collisions.
  At tight eight the same unfinished lookup exhausted the allowance.
- The [720 launches](bench/performance/states/cost.jsonl) took
  84.83 s. Checked ask at tight six allocated 59.3% fewer bytes.
  Each pair ran faster but wall calibration reached 16.99%.
  Registered a [larger-batch confirmation](bench/performance/states-repeat.md)
  before [360 more launches](bench/performance/states/repeat.jsonl)
  in 135.01 s. Separate verification cleared the timing rule there.
  Ask noise still reached 14.91%. Extra storage exceeded the state
  index at tight four. Keep the current solver.
  [Findings and reproduction](bench/performance/states.md).
- Parent, prototype and collision variant each passed 153 checks
  in seven native release suites, including all 9,216 bounded
  comparison questions. The offline performance suite ran 224 tests
  in 95.463 s. Both tests in the skipped native class passed separately
  against 39.1 paired with each of the other four builds. A clean
  export passed all 12 [new tests](bench/performance/test_states.py)
  and reproduced the report byte for byte. Checked all four tables.
  Five fresh builds reproduced all 76 deterministic check rows in
  42.26 s of comparisons. Updated the code graph. No changes to
  existing inference behavior or new long inference runs.
  Next is [Step 43.4](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.4

- Registered the [suite checks](bench/performance/profiles-gates.md)
  and [remaining profiles](bench/performance/profiles-protocol.md)
  on `3aa137b6e45fb1c6e3ff673713bf10c9631737ab` against 39.1.
  An initial compile of the counting observer required an explicit
  integer key type for its rank table. After the first JavaScript
  timeout, registered an [additional display measurement](bench/performance/profiles-control.md)
  before profiling. Preserved all predictions, attempts and limits.
- The [review](bench/performance/profiles/review.jsonl) matched 763
  previous rows in 187.40 s. The new holdout gave 12 entailed and
  12 open decisions with independently checked models and closures.
  Both strict builds and both observers passed all 53 frozen records.
  The observers changed compiler fingerprints and rejected the old
  project approval.
- All [102 checks](bench/performance/profiles/check.jsonl) passed in
  69.10 s including tour sections, conformance assertions and 54
  generated cases. The tour supplied 96 records from 52 operations
  plus seven refusals. The generated calls gave 47 records plus
  three resource and four fragment refusals. Four fresh builds
  reproduced every check. JavaScript returned 11 matching verdicts,
  one established numerical difference and two 12 s timeouts on
  chains of 16 and 32 links.
- Collected [408 observations and nine empty-span trials](bench/performance/profiles/profile.jsonl)
  in 44.35 s and [3,672 timed launches](bench/performance/profiles/cost.jsonl)
  in 751.14 s. The [report](bench/performance/profiles.md) identifies
  six costs across 18 individual cases. Prioritize finite rank
  expansion, cancellation display and saturation. Also test general
  count expansion, relevance replay allocation and synthetic search.
  Keep refusals and the noisy relevance CPU results separate.
  No release code, prior trial, dependency or installation changes.
- Clean parent exports passed the [full Dune suite and both long checks](bench/performance/profiles/gates.json).
  The suite took 466 s. All seven oracle groups at 20,000 iterations
  passed in 1,626 s. The mass differential run with seed 430434
  passed 18 groups in 1,012 s under the existing exceptions.
  The offline suite ran 240 tests in 71.675 s with the native
  class skipped. Its two tests passed separately against 39.1 paired
  with each of the other three builds.
- Independent review confirmed the six priorities and identified
  two gaps. The initial client took its final heap snapshot without
  forcing a collection. Both general count expansions shared one
  observer slot. Reproduced the collection distinction on OCaml
  4.14.5, corrected the description and registered a
  [separate protocol](bench/performance/profiles-supplement.md).
  An initial setup check stopped before measurement because binary
  hashes from another temporary root included different build paths.
  Used fresh exports with their own hashes and compiler checks.
- The [supplement](bench/performance/profiles/supplement.jsonl)
  took 50.15 s. All 612 full-collection probes returned to the warmed
  baseline after one call and release. The further 28 observations
  split the two general count passes. At bound 32 each performed
  1,141 transitions and charged 50,264 units. The original recordings
  and screen stand. Repeated the offline suite with 241 tests in
  75.835 s and the same native skip. A clean export passed all
  17 focused tests and reproduced the extended report byte for byte.
  Verified all 13 table rows against the measurements. Updated the
  code graph. Phase 43 remains open for six private trials. Next is
  [Step 43.5](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.5

- Registered the [rank protocol](bench/performance/ranks-protocol.md)
  against 39.1 and `e81af97a`. Built a [private evaluator](bench/performance/ranks_view.ml)
  that reads coordinates by rank and constructs only returned models.
  Supplied models still use original reconstruction and indexing.
  Closed sides run a fresh scan with the same evaluator. Checked
  that shared logic against the parent and a separate Python decoder.
- Before measurement the first observer failed to compile because
  a sequence ended the search branch at a unit-valued marker. Bound
  the marker locally. The refusal probe then exposed an attempt to
  iterate absent witness ranks. Require an empty visit stream when
  capacity stops the request. Both size-four controls stopped before
  visiting any interpretation.
- All five builds passed the process controls and 53 frozen records
  each. The parent and prototype each passed 139 native tests in
  seven suites. The [checks](bench/performance/ranks/check.jsonl)
  took 15.47 s. All nine responses and three tour sections matched
  43.4. Compared every debit and visit in order and independently
  checked 1,182 obligations over 394 interpretations at sizes one
  and two. First ranks and exhaustion agreed through size three.
  All seven successes passed the budget, recovery, wrong-request
  and nine damaged-evidence controls.
- [81 heap probes](bench/performance/ranks/live.jsonl) took 7.52 s.
  Held deltas matched and every released result returned to the
  warmed baseline. The [initial series](bench/performance/ranks/cost.jsonl)
  took 75.21 s for 648 launches. Registered [larger batches](bench/performance/ranks-repeat.md)
  before the [second series](bench/performance/ranks/repeat.jsonl)
  of 648 launches in 317.40 s. Retained both series.
- At size three, full constructions per checked ask fell from 9,238
  to four for visits and from 65,686 to four for counted relations.
  Allocation fell 63.72% and 59.19% respectively. The [report](bench/performance/ranks.md)
  records the small adverse cases. Wall calibration noise remained
  above 10% on both targets at 15.21% and 10.86%. The changed compiler
  fingerprint also rejected the old approval. Keep the release solver.
  No release, installation, dependency or earlier trial changes.
- A negative test after collection exposed a type error when the
  reader received a success string in place of a budget refusal.
  Require a refusal object with a nonempty diagnostic. Pinned all
  four original files, checked the revised reader and reproduced the
  same report. Five fresh builds repeated every deterministic check.
  The offline suite ran 258 tests in 79.252 s with the native class
  skipped. Its two tests passed separately against 39.1 paired with
  each of the other four builds. Verified all 19 table rows against
  the data. A clean export passed 17 focused tests and reproduced the
  report byte for byte.
- Compared inferred interfaces with `ocamlc -i`. The timed prototype
  retained all 18 `Finite` value types but changed declaration order.
  Both trace builds specialized helper types. Independent review
  repeated the 17 focused tests and checked the refusal handling,
  four archives and decision. No blocking findings. The independent
  decoder covers only the two example vocabularies. Updated the code
  graph. Next is [Step 43.6](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.6

- Registered the [comparison](bench/performance/cancel-protocol.md)
  against 39.1 and `391fa9e`. In disposable builds the [candidate](bench/performance/cancel_skip.ml)
  skips descendants when a nonzero coefficient has no remaining
  occurrence. It charges their complete tree size up to the remaining
  shared budget. No release, prior experiment, dependency or installation
  changes.
- The first observer build needed an explicit integer type for
  its mutable debit log. The parent safety suite exceeded the 12 s
  child cap. Both isolated reruns timed out during nesting generation
  after passing the 16 unit checks. Preserved [all three stops](bench/performance/cancel/safe-probes.jsonl)
  and registered a [separate standalone limit](bench/performance/cancel-safety.md).
  Both parent and candidate passed 151 unit checks and 102,000
  generated safety cases each. The comparison kept its 12 s cap.
- All five inferred `Decide` interfaces were identical. All five
  builds passed process controls and 53 frozen records apiece. The
  [checks](bench/performance/cancel/check.jsonl) took 28.65 s.
  Independent predictions matched both observers on 10,897 direct
  searches. The 17 arguments matched in verdict, ordered literals,
  exported bytes and replay. Checked the ordered debit streams,
  adjacent budgets, 54 proof alterations, changed requests and
  recovery. At the production cap only the solution at 499,999
  appeared. Both builds withheld the solutions at 500,000 and
  500,001. The observers confirmed their positions at adjacent caps.
- [90 heap probes](bench/performance/cancel/live.jsonl) took 15.47 s.
  Held deltas agreed and the released answers returned to baseline.
  The [first 720 launches](bench/performance/cancel/cost.jsonl)
  took 302.14 s. Noise exceeded 10% for all nine primary wall
  comparisons, triggering the registered [216-launch confirmation](bench/performance/cancel/repeat.jsonl)
  in 465.82 s. All nine were still inconclusive. Both series qualified
  on allocation for solving, checking and replay at 8, 16 and 32 links.
- At 16 and 32 links two executed nodes accounted for 500,000 logical
  visits. The [report](bench/performance/cancel.md) also records
  higher allocation on one-link asks and checks and repeated-path
  asks. Those regressions and the changed compiler fingerprint each
  rule out adoption. Keep the release solver.
- The offline suite ran 278 tests in 112.771 s with the native
  class skipped. Its two tests passed separately against 39.1 paired
  with each other build. A clean export passed all 20 focused tests
  and reproduced the report byte for byte. Five fresh builds repeated
  the deterministic checks. Verified the 54 table rows from raw data.
- Separately ran `tfl replay --json` on all 17 originals and their
  54 mutations. The three uninstrumented builds agreed on exit codes
  and exact output. In case order, original then mutations, the SHA-256
  of each build's concatenated stdout was
  `008b70dde156b59e623650197f561e8e6befa93cf7a0c971505805fd6759c0d0`.
- Independent review confirmed the decisions and flagged the need
  to distinguish the extra heap snapshot from retention. Verified
  and documented the 9.19% increase before collection on `wild-1`
  and the identical post-collection deltas. Labeled the smaller
  case table as ask measurements. Updated the code graph. Next is
  [Step 43.7](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.7

- Registered the [donation experiment](bench/performance/pairs-protocol.md)
  against 39.1 and `45cbc0e`. A [private guard](bench/performance/pairs_guard.ml)
  skips empty donor lists and single readings absent from prepared
  targets, after charging. It keeps uncached traversal, both
  directions, Add and the duplicate check. No release, dependency,
  installation or earlier study changes.
- In preflight the new Python client expected a literal backslash
  and `n` after the JSON success string. The OCaml client wrote a
  newline. Compared the reply and the byte constant directly,
  corrected the comparison before recording and exercised both
  clients across all 14 legacy records. The retained heap client
  emits OCaml warning 5 while keeping the solver closure live.
- All five builds agreed on the inferred `Derive` interface, passed
  process controls and replayed and re-exported 53 frozen records
  apiece. Parent and candidate each passed 189 native tests in
  five suites. The [recording](bench/performance/pairs/check.jsonl)
  took 28.42 s. Ordered streams agreed on 47 restricted searches
  and 42 end-to-end cases including all 26 conformance assertions.
  Checked first hits, parents, signed targets, aliases, streaming,
  line, size and work boundaries and same-process recovery.
  All four abstentions remained unknown. The distributed case
  refused at 8,000,000 units without evidence.
- The evidence clients rejected changed requests and 38 record
  alterations. Separately, `tfl replay --json` on 14 originals
  and those alterations returned identical statuses and bytes on
  the three uninstrumented builds. In case order, original then
  alterations, SHA-256 of each concatenated stdout was
  `5a78abb777af7b47e89b0c4ece86b9f5cc2eeee2dff795c2260b3da821a84420`.
- The [216 heap probes](bench/performance/pairs/live.jsonl) took
  21.45 s. Held deltas matched and released deltas were zero after
  collection. The [first 1,728 launches](bench/performance/pairs/cost.jsonl)
  took 221.31 s. All seven primary wall comparisons exceeded the
  noise ceiling, as did all seven on the [216-launch repeat](bench/performance/pairs/repeat.jsonl)
  in 139.99 s. All seven allocation comparisons passed twice.
- On zero and eight distractors the bounded misses allocated
  13.79% and 38.92% less per ask. Total process time with two
  distractors rose 11.54% in one order against an 8.67% margin.
  The [report](bench/performance/pairs.md) retains that alert, higher
  pre-collection snapshots and the changed project fingerprint.
  Keep the release solver.
- The offline suite ran 297 tests in 101.768 s with one native
  class skipped. Its two tests passed separately on 39.1 paired
  with each of the other builds. A clean export passed the 19
  focused tests and reproduced the report byte for byte.
  Independent review reproduced the 52 table rows, negative control
  counts and process alert. Ordered streams require recollection
  to compare directly. The archive keeps summaries and digests.
- A separate fresh reproduction stopped in the parent native suite
  before collecting records. `_build/default/test/test_relational.exe`
  exceeded 12 seconds while other checks ran. That executable had
  the same SHA-256 as the original passing parent binary,
  `a8830400c7afe009fc166024c33556c2f70d2cbd0c2180d5fe7efa56d16ef948`.
  Two isolated runs took 10.242 and 10.351 s, each passing 32 tests
  and checking 135,900 satisfying models. Cause unconfirmed.
  A further five fresh builds with the same limits passed all
  process controls and native tests, then reproduced the complete
  deterministic body in 27.00 s. Updated the code graph. Next is
  [Step 43.8](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.8

- Registered the [comparison](bench/performance/transitions-protocol.md)
  against 39.1 and `d507dcf`. The [private prototype](bench/performance/transitions_cache.ml)
  reuses vectors at the same depth with the same child and complete
  input counts. It discards the 128-slot table after every expansion.
  No API, installation, release, dependency or earlier study changes.
- Two preflight repairs preceded collection. The tracing script
  looked for `counters` at a call site using `counts`. Matched the
  original call and parsed all generated variants. Removing either
  of two identical adjacent proof layers produced the same mutation
  at every original bound. Check each proposed edit changes the
  evidence, then count distinct records per request. Added regression
  tests for the call sites and duplicate alterations.
- Five builds agreed on the public counted interface and passed
  process controls with 53 frozen records each. Parent and candidate
  each passed 110 native tests including 9,604 binary comparisons.
  The [deterministic recording](bench/performance/transitions/check.jsonl)
  took 10.79 s. Direct enumeration of 377 ordered matrices confirmed
  324 questions and 1,116 witness trees. The 19 named cases agreed
  on answers, charged work, ordered expansion events, layers and
  witnesses. Checked separate reconstruction, exception bounds,
  exact counts, negations, conflicting premises, wrong roles, the
  bit cutoff, adjacent budgets and same-process recovery.
- All 16 records survived cross-replay. Checked wrong external
  requests and 131 altered records. Independently ran
  `tfl replay --json` on each original then its alterations in
  case order. The three uninstrumented builds agreed on statuses
  and bytes. SHA-256 of each build's concatenated stdout was
  `1af60d2195e6534db02c450759e06bc77b1446f3450ea148a349bd4c3742099e`.
- [108 heap probes](bench/performance/transitions/live.jsonl) took
  6.57 s. Held deltas matched and released deltas returned to zero.
  The [36 split profiles](bench/performance/transitions/split.jsonl)
  took 2.71 s. At 32 the cache avoided 808 of 1,141 constructions
  per expansion, keeping 5,562 vector comparisons and 50,264 units.
  Search and automatic reconstruction each saved 33,336 bytes.
- The [864 launches](bench/performance/transitions/cost.jsonl) took
  64.13 s. All six primary wall comparisons were inconclusive,
  triggering a [144-launch repeat](bench/performance/transitions/repeat.jsonl)
  in 22.52 s. Only ask and check allocation at 32 qualified twice.
  The [report](bench/performance/transitions.md) retains the small
  ask regressions, process and replay alerts, higher pre-collection
  snapshot and changed compiler identity. Keep the release solver.
- The offline suite ran 315 tests in 102.628 s with one native class
  skipped. Its two tests passed separately on 39.1 with each other
  build. A clean export passed all 18 focused tests and reproduced
  the report byte for byte. Five fresh builds reproduced the complete
  deterministic body in 9.92 s. Verified all 50 table rows.
- Independent review confirmed both preflight repairs, matrix
  checks, 131 distinct alterations and all six alerts. Corrected
  double rounding of a process-time change in the report prose.
  Ordered events require recollection for direct comparison.
  Updated the code graph. Next is
  [Step 43.9](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.9

- Registered the [comparison](bench/performance/flags-protocol.md)
  against 39.1 and `b4f5e9c`. The [private prototype](bench/performance/flags_compact.ml)
  uses a fresh byte array per classification with the conclusion in
  slot zero. Replay validates paths first and recomputes all flags,
  missing indices and defects. No release, dependency, installation
  or earlier study changes.
- Two preflight script insertions wrote literal backslash-n pairs in
  the observer source. Corrected the escaping, checked the generated
  lines and type-checked all three generated variants with the existing
  Yojson package. The offline test covers both insertion points.
- Five builds passed process controls and 53 frozen records each
  against the same public relevance interface. Parent and candidate
  passed 18 relevance and 79 evidence tests apiece. The [31-case run](bench/performance/flags/check.jsonl)
  took 24.73 s. Independent enumeration matched all 1,475 returned
  proofs across requests, defects, coverage and first uses. Ordered
  charges matched. Eight copies gave an unresolved prefix at 256
  and complete irrelevance at 1,024. The branching case exhausted
  8,000,000 units. Kept proof, premise and language refusals separate.
- Checked every returned proof individually with adjacent work
  limits, six valid alternatives outside reported prefixes and 593
  rejected single-proof mutations across cases. Checked stale requests,
  altered proof caps, report limits, recovery and byte-exact replay.
  Separately ran `tfl replay --json` on 26 originals and 215 mutations.
  All three uninstrumented builds agreed on exit statuses and bytes.
  In case order, original then mutations, SHA-256 of each build's
  concatenated stdout was
  `1875b2cec5457aaae7530081008c28dd5af1ab62bcfc73d4690344eb0c99fcf6`.
- [81 retention probes](bench/performance/flags/live.jsonl) took
  5.29 s. Held deltas matched, released deltas returned to zero.
  [24 split profiles](bench/performance/flags/split.jsonl) took
  6.68 s with 16,384 proofs per stage. At four and eight copies
  classification saved 50,048 and 82,368 bytes per checked list.
  Path allocation stayed identical.
- The [648 launches](bench/performance/flags/cost.jsonl) took 68.02 s.
  All six primary wall comparisons were inconclusive. The [144-launch
  repeat](bench/performance/flags/repeat.jsonl) took 63.65 s with the
  same decisions. Every primary analysis pair favored the candidate.
  Allocation qualified twice on analysis and check. Serialized replay
  saved only 2.13% and 1.63%. The [report](bench/performance/flags.md)
  includes adverse times, a larger pre-collection heap snapshot and
  the changed compiler fingerprint. Keep the release solver.
- The offline suite ran 334 tests in 139.380 s with a native class
  skipped. Its two tests passed separately against 39.1 paired with
  each other build. A clean export passed 19 focused tests and
  reproduced the report byte for byte. Five fresh builds reproduced
  the deterministic body in 29.27 s. Verified all 41 table rows.
- Independent review confirmed the observer repair, compact bounds,
  path enumeration and measurement decisions. It also recomputed
  preparation costs for all 26 reports and standalone cutoffs for
  all 1,475 proofs. The archive retains event digests and counts.
  Raw streams require recollection. Updated the code graph. Next is
  [Step 43.10](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.10

- Registered the [comparison](bench/performance/triples-protocol.md)
  against 39.1 and `f749f57`. [The private loop](bench/performance/triples_guard.ml)
  collects the remaining equal charges after a rejected pair when
  they fit. Near exhaustion it runs the ordinary tail. Only temporary
  builds changed the synthetic procedure or selected a profile in
  the earlier client. No release, dependency or prior trial changes.
- In preflight, both expanded event streams ended with (27,27,27)
  on the late miss, but the candidate summary still reported the
  first substitution of its final group. Updated the summary to
  advance through the last expanded slot. Added terminal group tests
  for 2, 3, 27 and 64 premises, plus changed counts, order, amounts
  and balances. Rechecked the miss and budget exhaustion before
  collecting any series.
- Five builds passed process checks and 53 frozen records each.
  Identical public synthetic interface. Parent and candidate passed
  19 synthetic and 79 evidence tests each. The [94 requests](bench/performance/triples/check.jsonl)
  took 46.85 s. Matched 67 proofs, 24 open misses, two resource
  refusals and one profile refusal. All six role orders passed in
  all eight profiles. Matched expanded debits, replay and the first
  unpaid slot, including 15 extra limits around rejected pairs.
  At 24 distractions the late success visited 700 of 18,198 slots
  and the miss visited 755 of 19,683. Work stayed exact.
- Both observers checked adjacent budgets and recovery, and rejected
  stale requests, 1,730 individual proof edits and 712 altered
  records. Separately checked `tfl replay --json` on all 91 originals
  and 712 mutations. All three uninstrumented builds agreed on bytes
  and exits. In case order, original then mutations, SHA-256 of each
  build's concatenated stdout was
  `319890d3d1423aa9a7d320cb397851b8c57d526a64f0d1e6f0a022bb6b900b1b`.
- The [108 retention samples](bench/performance/triples/live.jsonl)
  took 5.69 s. Held deltas matched and released deltas were zero.
  [864 launches](bench/performance/triples/cost.jsonl) took 69.38 s.
  The [144-launch repeat](bench/performance/triples/repeat.jsonl)
  took 23.52 s. All six primary allocation comparisons qualified
  twice. The repeat saved 63.27% and 66.19% on checking, 40.95%
  and 46.66% on serialized replay. All primary wall times favored
  the candidate in every pair but noise exceeded 10% twice.
  [Results](bench/performance/triples.md) include small adverse
  costs and the compiler fingerprint change. Keep the release solver.
- As an additional command-line check, ran all 91 originals on
  the same three builds at work minus one, exact work and work
  plus one with `tfl replay --json --max-work`. All 273 responses
  matched per build, with resource refusals only below the cutoff.
  In case and ascending limit order each stdout stream hashed to
  `140eba9b541e8769f143530f8c659ba9436e81a32de37ec696fe9f7992cd7ce4`.
  Recomputed all 67 direct verification cutoffs from statement
  lengths, role lookups, canonical weights, world trials and both
  participation scans where applicable.
- The offline suite ran 350 tests in 159.927 s with one native
  class skipped. Its two tests passed separately on 39.1 paired
  with each of the four other builds. Five fresh builds reproduced
  the entire deterministic body in 50.62 s after rebuilding and
  rerunning native suites. A clean export passed the 16 focused
  tests and reproduced the report byte for byte. Verified all
  42 published table rows.
- Recomputed 159 stage decisions directly from the raw pairs.
  Independent review verified terminal groups for sizes 2 through
  64, reproduced all 16 refusal trace digests and checked the
  measured results. Clarified which builds contained tracing.
  Updated the code graph. The required fresh holdout and cumulative
  review have their own pass before Phase 44, [Step 43.11](PLAN.md#phase-43--numerical-and-other-procedures).

### Step 43.11

- Registered the [long checks](bench/performance/phase43-gates.md)
  and [cumulative comparison](bench/performance/phase43-protocol.md)
  against 39.1 and `2071ef3e46422fec601557df37210891c905f988`.
  Compared release inputs, frozen JavaScript and maintained gate
  sources at each of the ten commits in order. Both integrated
  exports passed process controls and 53 frozen records. Their
  example project fingerprints matched. No solver, dependency,
  installation or prior trial changes.
- Preflight applied a whole-row digest to 43.4. Its published digest
  covers the answer map and standalone tour outputs. Reproduced the
  original value, used the earlier validator and tested the map,
  tour and changed output. The original timeout data remains pinned
  by the full archive digest.
- The [first holdout](bench/performance/phase43/stopped.jsonl)
  stopped at request 42. The new checker confused input positions
  with the extracted proof's renumbered parent lines. Verified
  `Derive.extract` against both identical outputs, corrected the
  checker and tested both source orders, gaps, wrong dependencies
  and altered evidence. Registered a [new seed](bench/performance/phase43-recheck.md)
  before reevaluation. Kept every original prediction and response.
- The [original set](bench/performance/phase43/holdout.jsonl)
  took 7.45 s. Its first 42 results reproduced the stopped prefix.
  [Reconfirmation](bench/performance/phase43/recheck.jsonl) took
  7.46 s. All 144 distinct cases matched, including open and
  conflicting results, partial relevance and underived synthetic
  conclusions. Neither set overlapped earlier named or count inputs.
- The [1,108-row comparison](bench/performance/phase43/review.jsonl)
  took 313.86 s. Matched the 787 earlier rows and 317 named jobs,
  both standalone tour outputs and three direct batches. The latter
  covered 1,558 default-cap cancellations, 47 restricted boards and
  324 small relation pairs. Each build rejected 1,213 serialized
  edits across 171 records. A second clean pair reproduced all
  deterministic rows byte for byte in 354.52 s, 7.05 s and 5.77 s
  for the comparison and the two sets respectively.
- Revalidated the original studies with their own readers. All
  eight prototype compilers changed identity. Preserve the strict
  build and the public limits. Keep the wider private capacity
  experiment separate. The existing offline suite ran 350 tests
  in 159.792 s with one native class skipped. Both tests in that
  class passed separately on the strict builds.
- The [local gates](bench/performance/phase43/gates.json) passed on
  clean exports. `opam exec -- dune runtest --root . -j 1` took
  610 s with 102 summaries. Ran `test_oracle.exe -n 20000` with
  default seed 20260704 in 2,269 s and `test_differential.exe -mass
  -seed 431143` in 1,430 s. All seven oracle and 18 differential
  groups passed. See the [review](bench/performance/phase43.md)
  for bounds, sampling, normalization and exclusions.
- After the gates, the [diagnostic batches](bench/performance/phase43/cost.jsonl)
  took 5.78 s. All 144 measurements agreed on allocation by stage
  between the two builds. All 96 separate retention checks returned
  to baseline. The 48 credential snapshots measured held results
  only. No new speed decision.
- `python3 -IB bench/performance/test_phase43_review.py` passed
  13 tests. Verified the eight study rows and report links. A
  clean export passed the tests and reproduced the JSON report
  byte for byte. Updated the code graph.
- Independent review found no blocking issues. The reviewer checked
  the ten source comparisons, the original 43.4 digest, all 42
  saved results and both parent orders across 16 substitution
  proofs. They verified the comparison rows, distinct requests,
  diagnostic ranges, eight study examples and archived gate counts,
  and ran the 13 tests. The independent review relied on saved
  measurements and gate outputs. The second pair of clean builds
  was checked separately by the author.
- [Step 44.1](PLAN.md#phase-44--whole-application-costs-and-final-comparison)
  is next. Local review only. No push, release or remote CI.

### Step 43.11a

- Registered the [review](bench/performance/phase43-audit-protocol.md)
  against `1f13e2b1a921927698be2642c4085782d1a62ee9`. Verified
  release inputs, the test tree and JavaScript against 43.10,
  which ran the [43.11 gates](bench/performance/phase43/gates.json).
  Reused those results. No change to installed code, public limits,
  dependencies, protocols, original records or earlier decisions.
- Ran all 177 Phase 43 tests before repairs in 33.938, 33.075 and
  52.564 s. All three runs passed. The existing retention client
  emitted the OCaml warning about an ignored partial application
  while linking. The warning did not prevent the native comparison.
- Rebuilt the strict reference, integrated 43.11 and all eight
  uninstrumented prototypes in separate locked exports. The
  [three passes](bench/performance/phase43-audit/comparison.jsonl)
  took 43.07, 47.02 and 51.23 s. Compared 216 distinct requests
  on ten builds each time. All 6,480 responses agreed. The 72
  additional predictions matched, including underived synthetic
  conclusions and incomplete relevance reports.
  These are variations on existing families.
- [Recounted](bench/performance/phase43_recount.py) all 14,724
  cost observations and the two profiling studies. Matched 1,851
  controls, 18 separate capacity comparisons and all 1,670 public-limit
  candidate metrics with 17 possible regressions and 990 inconclusive
  decisions. A test initially expected one outlier to change the
  eighth of nine deviations. Confirmed that two are needed in the
  chosen series of equal controls and tested both sides.
- The gate reader accepted missing exception output, incorrect skip
  counts, an omitted QCheck summary and impossible durations. It
  compared only the earlier assertions and successful groups.
  Bound fixed-seed outcomes and durations to the pinned comparison,
  allowing clock changes. Isolated mutations showed that a whitespace
  edit stopped at envelope validation and the recorded duration
  masked the individual process cap. Added independent tests of
  the exact answer digest and the cap. Corrected an initial test
  probe that skipped class setup and reran through unittest.
- Reassigned the wider numerical client in fresh copies of all
  four cumulative files. The reader passed them because the known
  image set stopped at Phase 41. [Shared checks](bench/performance/phase43_roles.py)
  now bind known paths and compilers for the Phase 43 readers and
  distinguish historical and updated source sets. All 57 original
  reassignment probes failed before repair and now reject the
  changed inputs. Fixed an import-order error exposed by running
  the new test file in isolation.
- Independent review found an omitted timing client, a way auxiliary
  data could hide conflicting assignments, and a literal header
  comparison that misclassified reformatted copies as fresh runs.
  Reproduced each, checked both directions and also rejected
  previously unseen hashes assigned inconsistent roles across files.
  All 345 distinct Phase 43 image hashes are accounted for. Added
  a positive test for varied printed group times. The reviewer
  recomputed the decisions and replayed the collector in memory,
  verifying all 6,480 calls. The [instructions](bench/performance/phase43-audit.md)
  save a transcript for failures before recording starts.
- A second review reproduced the role checks and found a rounding
  issue. Subtracting half a printed unit for every group gave
  impossible negative times to groups displayed as zero. Using
  only the oracle total also lost the enclosing process limit.
  Reproduced three impossible runs. Sum nonnegative lower bounds
  and retain both upper bounds. Isolated mutations of either rule
  now fail. The positive examples allow ordinary clock variations.
- Compared the outputs of all eleven original readers with a
  separate export of the pre-review commit. Each JSON report matched
  byte for byte. A clean export passed the 16 cumulative review tests
  and 13 follow-up tests, and reproduced the cumulative report,
  comparison and recalculated measurements. Checked the eight
  comparison rows against the raw counts and verified the links.
- Final independent review checked 4,788 combinations against
  inclusive rounding bounds. We deliberately allow equality at
  the half-unit endpoints across different clocks, even when
  rounding a particular exact tie would select the adjacent number.
- The completed performance suite passed 381 tests across 30
  modules in 178.392 s, including both native selections on the
  two strict builds. Refreshed the code graph. Keep the solver
  and limits. Continue with [Step 44.1](PLAN.md#phase-44--whole-application-costs-and-final-comparison).
  Local only. No push, release or remote CI.

### Step 44.1

- Froze the [protocol](bench/performance/traversal-protocol.md) before
  collection. The fixed reference `c409677` and parent `7fae2a5`
  have the same library, commands and five selected test sources.
  The cache wording in the protocol refers to the code present
  during 42.3. History places the single-document cache in the
  Phase 35 follow-up `7a9f6ac`. Step 42.3 measured project builds.
- Counted UTF-8 validation, line counting and splitting, decoding,
  length and position scans, line preprocessing and editor visits
  in two disposable exports. Confirmed repeated full decoding on
  each target before the [index trial](bench/performance/traversal_sparse.ml).
  The OCaml compiler initially rejected the new counter table's
  unconstrained key type. Specified string keys and integer totals.
  After building just that client, confirmed the observer was the
  only scratch tree without the server and built all five binaries.
- The [collector](bench/performance/traversal.py) rebuilt all five
  copies from Git with the locked OCaml 4.14.5 release profile.
  Each strict copy passed 12 source-file, 26 program, 71 notation,
  6 formatter and 30 editor tests and two 10,000-case notation
  properties. The property seeds are recorded separately from the
  deterministic trial. All five matched on 7,613 position values,
  9,050 cursors and 124 stdio messages. Checked refusal, recovery,
  error order, idempotence, CLI, engine, project pins and 53 frozen
  evidence replays. Only the counter builds changed compiler identity.
- Kept all 2,304 measurements in the [recording](bench/performance/traversal/samples.jsonl).
  The two 48 KiB comment cases cleared both targets, with 97.38%
  and 88.54% less allocation. The four-edit sample had 31.77%
  calibration noise on peak memory. Thirteen timed workloads
  qualified for the one fourfold repeat. Twenty-three timing
  decisions remained inconclusive, including both tiny cases.
  [Keep the index private](bench/performance/traversal.md).
- Added eight offline tests, including a separate reconstruction
  of all 160 first-pass and repeat decisions, mutations of answers,
  counters, timing envelopes and executable assignments, and exact
  reproduction of the [report](bench/performance/traversal/report.json).
  Passed all 62 tests across the baseline, ground, bindings,
  project trial, Phase 43 audit and traversal modules. Checked the
  linked files and anchors and refreshed the local code graph.
  No release, inference, limit, dependency or historical study changes.
  No long inference gates required for this isolated interface work.
  Continue with [Step 44.2](PLAN.md#phase-44--whole-application-costs-and-final-comparison).
  Local only, no push, release or remote CI.

### Step 44.2

- Froze the [protocol](bench/performance/boundary-protocol.md) and
  compared `c409677`, parent `8840a32` and a private
  [writer](bench/performance/boundary_writer.ml). The original
  normalizes every string and allocates a separate Yojson buffer
  for every scalar. Tried encoding directly into the private
  reply buffer when the conservative bound fits. Kept fallback
  encoding, final length checks, framing and publication in place.
- Preflight showed the empty engine's wait4 peak equalling the
  Python driver's high water at all three driver sizes. Documented
  the failed method and its replacement before pairing. Used
  process VmHWM or a separate same-output run under GNU time.
- Each locked release build passed 14 operation tests, 409 engine
  checks, 78 command tests, four embedding tests and 30 editor tests.
  Matched the 40.1 CLI, engine, project pin and 53 frozen evidence
  controls. Verified ordered scalar and statement bytes, adjacent
  bounds through the 32 MiB cap, rejection and recovery, cancellation
  after rendering, and all nine paused pipe cases.
- Retained all [1,584 measurements](bench/performance/boundary/samples.jsonl)
  and [90 decisions](bench/performance/boundary/report.json).
  Allocation fell 70.51% and 81.30% on the two target serializers.
  All 44 timing controls were inconclusive. Four peak memory
  comparisons flagged increases, including the persistent engine.
  There was no evidence of a build-specific cost to tune.
- Froze a [diagnostic follow-up](bench/performance/boundary-memory-protocol.md)
  and collected [162 separate observations](bench/performance/boundary/memory.jsonl).
  At 32 large engine requests the median peak rose from 14,024 to
  15,380 KiB. The trial renderer collected less often with nearly
  identical live words after collection. This does not establish
  cause. [Keep the writer experimental](bench/performance/boundary.md).
- All 42 tests across baseline, ground, bindings, traversal and
  boundary modules passed. The 11 new tests include a separate
  reconstruction of paired decisions and peak medians. Reproduced
  both reports byte for byte. No changes to the release, compiler,
  inference, dependencies, public limits or historical studies.
  No long inference runs needed for this isolated interface trial.
  Next is [Step 44.3](PLAN.md#phase-44--whole-application-costs-and-final-comparison).
  Local only, no push, release or remote CI.

### Step 44.3

- Froze the [integration protocol](bench/performance/integration-protocol.md).
  Compared clean locked Linux exports of `c409677` and `f4440d1`.
  The release inputs agree. No strict optimization survived earlier
  trials, so there is no isolated contribution to measure. Kept
  recorded checks, native comparisons and live alternatives separate.
- Both builds passed CLI, engine, approval, 53 frozen record,
  project pin and 29 cumulative controls. Both passed
  `@bench/trials/recorded`, `@bench/compare/verify`, planner, model,
  operation, engine and command suites. All four Phase 32 streams
  matched at 354,635 bytes. The first collector compared different
  documented replay labels. Preserved the stop and checked each full
  plan against its own expected text before repeating all seven pairs.
- All 74 historical Logibra scale cells reproduced the 60 complete
  answers, four partial prefixes and ten work refusals. The 60 new
  requests completed. Compared raw replies and cross-replayed the
  124 available proofs per build with their requests. Verified 6,528
  historical and 640 new history observations. Six heap runs ended
  at 19,126 live words. See [measurements and limits](bench/performance/integration.md).
- Ran all twelve original cases and the Phase 37 scale grid live
  on both exports. Repeated stronger baselines, 38 policy cases,
  24 historical holdouts, six explanations and both 256-mask payment
  populations on the reviewed export. The [memory-limited follow-up](bench/performance/integration-limits.md)
  reproduced the results of drivers that only enforced timeouts.
  Retained all nine SQLite timeouts. The dense 128-node workload
  finished in all six [separate repeats](bench/performance/integration/repeat.jsonl).
  Overlapping studies and host load preclude a speed decision.
- The first stress schedule reset every 1,000 controls, losing one
  interrupt per client. Kept that recording, counted across blocks,
  checked exact totals and repeated both builds. Each completed 7,750
  exchanges, including 750 timeouts, 500 rejected edits and 500
  interrupts. All follow-ups matched. Workers were reaped, all 48
  samples had three descriptors and all six supervisor-loss cases
  reached EOF with the worker collected.
- `python3 -IB` ran 73 tests across integration, baseline, ground,
  bindings, history, signed scan, traversal and boundary. Reconstructed
  the [report](bench/performance/integration/report.json) byte for byte.
  Updated the local code graph. No release, public limit, dependency,
  historical study or inference change. Final long gates, installation
  and independent phase review remain in 44.4. Next is [44.3a](PLAN.md#phase-44--whole-application-costs-and-final-comparison)
  on the editor index. Local only, no push or remote CI.

### Step 44.3a

- Froze the [editor recheck](bench/performance/editor-recheck-protocol.md).
  Built locked exports of `c409677`, parent `4a5256b` and the exact
  44.1 private editor on that parent. All three matched the prior
  editor hashes for their roles. Each passed 145 source, program,
  notation, formatter and editor tests plus two notation properties.
  Verified the CLI, engine, project pin, project record and 53 frozen
  replays. No compiler, dependency or inference changes.
- Reproduced all 19 earlier answers and the 124-response transcript.
  Added two seeded documents and eight independent position cases.
  The combined checks covered 11,515 positions and 13,730 cursors.
  Retained [1,512 measurements](bench/performance/editor-recheck/calls.jsonl)
  across both starting orders with the original thresholds.
- The 32-sequence edit batches narrowed peak RSS calibration noise
  from the 44.1 result of 31.77% to 1.80%. The trial used 27.37%
  fewer allocated bytes and raised peak memory 9.22% and 9.20%.
  Its six major collections per sample compare with 11 or 12 in the
  controls. This association does not establish causation. Small
  inspections remained unresolved even at eightfold batch lengths.
- All 72 [real server runs](bench/performance/editor-recheck/sessions.jsonl)
  and their separate heap observers matched 578 responses apiece,
  including ordered errors, invalidation, repair and reopen at the
  same URI and version. Peak memory stayed within the margin on
  that workload. All 18,432 live samples were recorded. The final
  closed heap matched the first closed heap in every session.
- The [decision](bench/performance/editor-recheck.md) ends the private
  index experiment. No candidate retained. No release or historical
  trial changes. Ran 61 offline tests across baseline, ground, bindings,
  traversal, boundary, integration and editor recheck. The nine new
  tests include a separate reconstruction of all 116 decisions.
  Reproduced the 44.1 and 44.3a reports byte for byte. Updated the
  code graph. Final long gates and independent phase review remain
  in 44.4. Next is [44.3b](PLAN.md#phase-44--whole-application-costs-and-final-comparison).
  Local only, no release, push or remote CI.

### Step 44.3b

- Froze the [UTF-8 protocol](bench/performance/utf8-protocol.md).
  Compared locked exports of `c409677`, parent `f957a08` and the
  parent with a single early return for valid strings. Kept the
  original malformed-byte path and Yojson scalar rendering. Each
  build passed 14 operation, 409 CLI boundary, 78 command, four
  embedding and 30 editor protocol checks. Compared process and
  project records, compiler identity and 53 frozen replays per build.
- Repeated the 44.2 byte, signed work, evidence, 32 MiB output,
  interruption and recovery checks. All nine paused pipes filled
  to 4,096 bytes and recovered. Compared 526 generated strings
  with Python's independent UTF-8 decoding on all three builds,
  including nested duplicate keys and adjacent output limits.
  Checked a late invalid byte, genuine replacement text, source
  locations and follow-up replies.
- Recorded [1,584 original](bench/performance/utf8/primary.jsonl)
  and [1,224 additional](bench/performance/utf8/lengths.jsonl)
  measurements across both launch orders. The tiny and large
  serializers allocated 16.59% and 18.39% less and both cleared
  the wall criterion. Peak resident memory rose 5.93% and 6.01%
  for two large engine requests and 18.87% and 18.77% for the
  JSON REPL. Keep the release writer. No trial retained.
- [648 separate engine observations](bench/performance/utf8/heap.jsonl)
  all ended with 14,629 live words after collection. Lower cumulative
  allocation and equal retained heaps do not rule out higher peaks.
  The [report](bench/performance/utf8.md) details five adverse
  decisions and the unresolved controls, with reproduction commands.
- Ran 74 offline tests with `python3 -IB` across baseline, ground,
  bindings, traversal, boundary, integration, editor recheck and
  UTF-8. The 13 new tests include independent pairing and scoring
  of 179 decisions. Reproduced both historical 44.2 reports and
  the new report byte for byte. Updated the code graph. No change
  to product code, limits, dependencies or prior trials. Next is
  [44.3c](PLAN.md#phase-44--whole-application-costs-and-final-comparison).
  Long gates and independent phase review remain in 44.4.
  Local only, no release, push or remote CI.

### Step 44.3c

- Froze the [integration repeat protocol](bench/performance/reintegration-protocol.md)
  and two new seeds before measuring. The locked exports of `c409677`
  and `a35c6dc` have identical release inputs. Neither 44.3a nor
  44.3b qualified. Both reproduced the recorded checks, five suites,
  compiler and project controls, 53 frozen replays and 29 cumulative
  cases. Repeated all ten Phase 32 cases, both plans and seven
  alternating pairs per export. All four record streams matched.
- Matched all 134 prior native results and cross-replayed the 124
  available records per build. Each live grid reproduced 60 complete,
  four partial and ten refused cases. All 45 Z3 projections per
  build completed. SQLite timed out on all six dense 256-node runs.
  All six 128-node grid runs and six isolated repeats finished,
  with more headroom than expected. Preserved the earlier timeouts.
- Repeated the twelve original comparison cases on both builds and
  the stronger baselines, policy, trust, holdout and payment trials
  on the parent. Repeated all three additional memory-limited
  groups. The restricted complete methods each found 37 violations
  across 62 edits. These studies and history measurements overlapped.
  The grids, Phase 32, stress and isolated SQLite runs were separate.
  No speed claim between releases.
- All 7,168 prior history observations matched. Added 60 complete
  native cases and 640 graph observations from 80 new histories.
  Checked the earlier and both new editor and Unicode transcripts
  on real clients. Each build completed 7,750 stress exchanges,
  including 750 timeouts, 500 rejected edits and 500 interrupts.
  The 48 descriptor samples and six supervisor-loss checks passed.
- The initial freshness test counted 72 distinct grid requests
  against all 132 prior inputs. Counted the 30 mixed and 30 holdout
  requests separately and checked disjointness against the union.
  No measurements changed. Ran 107 offline tests with `python3 -IB`
  across eleven suites. The 12 new tests include changed evidence,
  stop schedules, replies and archive checks. Reproduced the 44.3,
  44.3a, 44.3b and [44.3c reports](bench/performance/reintegration.md)
  byte for byte. Updated the code graph.
- No product, dependency, public limit or earlier trial changes.
  [44.4](PLAN.md#phase-44--whole-application-costs-and-final-comparison)
  is next with the final seed, long gates, installation and independent
  review. Local only, no release, push or remote CI.

### Step 44.4

- Froze the [final comparison](bench/performance/confirmation-protocol.md)
  and [gate schedule](bench/performance/confirmation-gates.md) before
  collecting results. The six Phase 44 revisions through `9517464`
  match the fixed `c409677` release inputs. The integration linker
  also builds a metrics client from `bench/database.ml`, omitted
  by the package manifest. Initial setup stopped before sampling.
  Exported the exact committed file on each side for the clean run.
- Rebuilt v1.0.0 at `45080b7` with its published archive checksum.
  All six packaged executables matched between 39.1 and two copies
  of the parent. Both parent archives were identical. Clean offline
  Ubuntu and host comparison checks passed on all three revisions,
  including install, tutorial, 96 tour records, 52 frozen records
  and removal. The external OCaml consumer ran against each prefix.
  All nine project replay pairs accepted the intended question and
  rejected a different one. Both later clients rejected stale pins.
- Reproduced 1,108 cumulative rows including 1,213 rejected evidence
  edits per build. Matched 216 previous questions and the predictions
  for 144 new ones. Checked 254 native cases with 240 complete, four
  partial and ten refused. Replayed the available records on the
  other build. Matched 7,808 earlier history observations and added
  640 new observations across 80 histories. Checked five editor and
  five engine sessions per build. Reproduced the reports for 44.3,
  44.3a, 44.3b and 44.3c byte for byte.
- [Clean gates](bench/performance/confirmation/gates.json) passed.
  One-job Dune suite 927 s, oracle 2,793 s with seven groups of
  20,000 iterations, mass differential 1,890 s with 18 groups and
  884,000 generated cases. Seeded coverage, sampling and exclusions
  reproduced the Phase 43 counts. Full suite success here does not
  close the previously observed one-second CPU risk.
- After the heavy checks, ran 576 measured children in two orders
  from four identical stripped probe images and 504 cross-replays.
  All work, outcomes and record identities matched. For each reference,
  all 96 timing comparisons were inconclusive. The 44 allocation
  measures and eight live-word counts matched exactly. Peak medians
  stayed inside the margin on all eight workloads. Independently
  regrouped and checked all 312 decisions. The [engineering report](bench/performance/confirmation.md)
  records the costs, capacity limits, rejected experiments and
  minimum contract decisions for any later work.
- Ran 444 existing performance tests across 36 suites in 373 seconds
  with the native selections enabled. Added 14 offline tests. A
  synthetic 100 ms child passed separate clock sums despite requiring
  at least 129.28 ms. Applied the existing Phase 41 sequential check
  in the new reader. Twelve isolated reader mutations each failed
  the intended test and passed after restoration. No historical
  results, product sources, dependencies or public limits changed.
- Independent review reproduced all 312 decisions, the paired
  medians, ranges and improving-pair counts. It distinguished direct
  editor peaks from server peaks and the extra enumeration cap
  from the compulsory size-four check. The reviewer also found
  that the clean-install negative test left its temporary file
  damaged. Omitting comparison-mode validation still passed that
  test. Restoring the file between cases made removal of either
  mode fail separately. Four narrower omissions for just the tag
  or just the reference still passed. The test now substitutes each
  archive separately in each mode. All six single omissions failed.
  The corrected tests and report passed again.
- Updated the code graph. This concludes Phase 44 and Milestone XI
  locally. Keep the current release. No next step, push, remote CI
  or publication is scheduled by this milestone.

### Step 44.4a

- [Reviewed Milestone XI](bench/performance/reliability.md) at
  `308e0cf` under the [local protocol](bench/performance/reliability-protocol.md).
  A fresh reviewer independently recomputed the 312 timing and
  memory decisions, regrouped 1,152 earlier observations and found
  an omitted rule shape. The private 40.5 join discards the first
  edge's variable names and assumes it binds two variables. With
  `Direct(x,x)` followed by `Spare(y,z)`, that can quietly lose
  support. Step 40.6 shares that path.
- Compared the models and six disposable builds on 72 requests
  apiece. Release and 40.4 matched. Each original join returned four
  wrong answers and four internal errors. Declining indexing on a
  repeated first variable restored all 72 comparisons per copy,
  including charged work, proof identity and cross-replay. Withdraw
  the recommendation to start with 40.5. Preserved original code
  and recordings. Added separate notices linking the earlier reports.
- Three unchanged `test_safe.exe` runs failed the short compound
  CPU check at 1.051, 1.118 and 1.169 seconds. Each passed all six
  generated groups and 15 other fixed checks. All three runs of
  `test_resource_limits.exe` passed. The separate 72-search crossover
  gave 72 correct work refusals and 26 CPU overruns on the last two
  inputs. No positive evidence of thermal throttling within measured
  blocks. Host load was high and a quiet host was unavailable.
- [Stack diagnostics](bench/performance/reliability-stacks.md)
  implicated term printing. Review found 80 visible nested frames
  missed by the exact rule-name matcher. [Repeated the profile](bench/performance/reliability-closures.md)
  counting anonymous functions and retained both runs. Neither rule
  met the attribution threshold. Profile repeated printed keys
  before considering a kernel change. Keep the one-second check.
- All historical timing decisions remained inconclusive even with
  doubled candidate costs. Clean synthetic controls gave the expected
  decisions. In 90 native launches the allocation measure detected
  12 and 20 calls against 16. Time controls exceeded 33% noise.
  Keep the thresholds. No estimate for an isolated machine.
- The 44.4 reader accepted reversed CPU samples, a swapped image
  role, excessive CPU time and a series shorter than its constituent
  processes on fresh input. Added checks for those classes. Cold
  review of 44.4a found further provenance, duration, contradictory
  success, offline sensor discovery and test gaps. Fixed and repeated
  the negative checks. Eight initial reader mutations and four that
  survived the first tests now fail their targets. Final independent
  review confirmed the repairs.
- `python3 -IB` passed 109 tests across ten performance suites,
  including 12 new ones. Reproduced the 44.4 and 44.4a reports byte
  for byte. Updated the code graph. Reused 44.4's long inference gates.
  No changes to the product, maintained OCaml tests, limits, prior
  raw results or dependencies. Local review only. No push or release.

### Step 44.4b

- [Investigated the short compound failures](bench/performance/short-search.md)
  from `b4eead2` in disposable builds. Two launches agreed on all
  counts. Each of inputs 3 and 4 visited 1,833,086 atoms and printed
  466,997 wide-compound sort keys with only 407 distinct spellings.
- Rejected the structural cache. Input 2 slowed 18.03–34.04% despite
  lower allocation. In replay, even with free replacement strings,
  table lookup cost more than printing on this input. The replay
  probe's initial counter parsed outside the intended OCaml branch.
  Bound the unit expression explicitly before collecting the data.
- A separate bounded writer reduced paired median CPU on inputs
  3 and 4 by 28.27–36.55% and allocation by 37.09%. All 72 hard
  pairs favored it over A, 71 over B. No material adverse control.
  All 864 calls across both experiments returned the precise work
  refusal within one CPU second, including both unmodified controls.
  Host load differed from 44.4a. Package throttle counters rose in
  22 writer triplets. Keep the earlier failures open.
- Each prototype matched 1,655,816 bytes of board traces, 35,168
  direct observations and the inferred public signature. Five
  mutations were detected. Both passed notation, inference,
  conformance, resource and three safety runs each. Release clients
  matched on 53 frozen records per build. Correctly changed project
  fingerprints and rejected foreign approvals in both directions.
- Rechecked 40.2 alone on 72 new rule cases against both models,
  the release and cross-replay. Ordered answers, step counts,
  charges and evidence agreed. Each build passed 27,660 direct
  comparisons. The old timing result remains specific to path 8.
- Fixed a new reporting error. Subtracting one from a rounded
  ratio let an exact 5% tie clear the gate. Use exact fractions
  for decisions and test both signs at the floor and wider margins.
  Review also identified reversed CPU samples, impossible readings,
  swapped images, contradictory statuses and missed replay or test
  failures in fresh runs. Added checks for these cases.
- GNU time could exit on timeout with a live child. Reproduced
  with a short sleeper, isolated the process group and checked
  termination plus two successful launches. No recorded timeout.
  Pinned the development profile and confirmed all six binary
  digests. Added support for CPU ranges. A clean export with the
  new files passed 52 tests across five performance suites and
  reproduced the 44.4, 44.4a and 44.4b reports byte for byte.
  Final independent review passed all nine focused tests and
  confirmed the timing, allocation, refusal and grounding results.
  Updated the code graph. Reused 44.4's long gates for the release.
  No changes to the installed implementation, maintained OCaml
  tests, thresholds, older results or dependencies. No push or
  publication. Integration and new compiler IDs remain separate.

### Step 44.4c

- With approval for new compiler fingerprints and fresh project
  review, [integrated two changes](bench/performance/adoption.md)
  from `51e45c2`. All 118 former stamp inputs remain, with four
  new ones. The stamp algorithm, approval checks and evidence
  schema remain the same. No automatic approval or migration.
- First moved the shared canonicalization and binary rule bodies
  into private modules. The writer reuses immutable atom spellings
  during saturation. Checked the writer alone before adding the
  Step 40.2 bound in `Support.instantiate`. The original printer
  remains the fallback for uncertain sizes, work and diagnostics.
  Neither rejected join nor the structural cache was integrated.
- Added two inference tests and one support test. Both stages matched
  the original four public signatures and 1,655,816 trace bytes.
  Each writer passed 35,168 spelling comparisons. Each build passed
  27,660 direct rendering comparisons. The installed consumer passed.
  All eight workloads and 53 frozen records per build agreed.
  In 902 rule cases the original and intermediate builds each agreed
  with the final one, including all 12,868,914 evidence bytes.
- Corrected two mistakes in the new collector before timing. The
  spelling and grounding counts shared a field name. Reran both
  clients with distinct fields. Human replay includes a verified
  record length and fingerprint. Check the entire line. Compared
  full project responses and counted 18 accepted pins, 36 refusals
  for foreign compilers and 18 for the other project. Repeated the
  controls on fresh builds. The binary hashes of the release probes
  varied with build paths. Their machine code sections matched.
- Locked clean exports passed Dune in 409 s, the seven oracle groups
  in 1,424 s and all 884,000 differential cases in 881 s. Same
  coverage, exclusions and normalization counts as the fixed-seed
  reference. Dune truncated the standing differential output.
  Captured all 18 groups separately with seed 205133555 in 122 s.
  The writer-only safety test and the full suite each passed the
  original ceiling and all 102,000 generated safety inputs.
- The combined build reduced paired median CPU by 29.36–30.11%
  on the two hardest searches and allocated 37.68% fewer bytes.
  The additional grounding check cut warmed path 8 CPU by
  27.55–28.14% against the writer alone and allocation by 47.59%.
  All 288 searches refused at the original work limit. No build
  exceeded one second here. Keep the earlier failures open.
  Peak search memory was inconclusive. Capacity limits still apply.
- A clean export reproduced the 44.4b and 44.4c reports byte for
  byte and passed 482 offline tests across 40 suites, including five
  new recording checks. Independent review matched all 11 source and
  test hashes, the compiler stamp, 61 rule-model batches and the
  timing decisions. Clarified the combined CPU range separately from
  the writer-only result. Updated the code graph and project guide.
  No new dependency, push, CI claim, release or saved pin change.

### Step 44.4d

- [Broadened the local check](bench/performance/rollout.md) of
  `fcdbdfc` against `51e45c2`. Froze the protocol before collecting.
  Built identical archives including all six packaged executables
  from two disposable exports. The installed OCaml consumer,
  offline Ubuntu container and host distribution comparisons passed.
  The packaged command replayed the approved 41,322-byte proof and
  rejected the old approval and wrong request with distinct errors.
- Reproduced all 800 historical application rows with the integrated
  build. Five editor sessions, five engine sessions, 240 complete
  native cases, four partial cases, ten work refusals and 536 edit
  histories with 8,448 observations matched. The current and old
  builds also repeated the 53 frozen evidence checks.
- Measured 432 grid samples. All 378 available records passed
  cross-replay and negative request and work checks. Path 8 and
  cycle 8 each used 30–40% less CPU in both orders. Path 4 and
  dense 8 saved allocation but lacked repeatable CPU evidence.
  Neither catalog size showed a material gain. Path 16 still
  refused and the 64-person result remained partial.
- Three safety and three resource runs passed. All 648 fixed
  searches refused at the original limit. The largest integrated
  observation was 665 ms CPU, compared with 968 ms across the
  controls. With a worker on the sibling thread both hard searches
  used 30–35% less CPU. Other conditions were noisier. Keep the
  earlier overruns open. No new timing assertion.
- Reused the 44.4c long gates for the exact integrated revision.
  No production, dependency, limit or approval changes. The
  disposable archives retain the builder's existing version label.
  No release, promotion or remote CI claim.
- A clean export reproduced the 44.4c and 44.4d reports byte for
  byte. All 487 offline tests across 41 suites passed. Independent
  review reproduced the application records, grid outcomes, search
  refusals and timing decisions. Clarified the redundant client
  digests and the busy sibling CPU at placement. Updated the graph.

## 2026-12-26

### Step 45.1

- Registered the [Northstar protocol](bench/northstar/protocol.md)
  and [task matrix](bench/northstar/tasks.csv) at the reviewed plan
  in `522d0e6`, using compiler `631163e`. Step 37.12 recovered all
  reasons with shared Python analysis. Compare replacing just the
  review work in a ZEN workflow, then measure adding a second check
  separately. Keep discovery and one-path explanations separate from
  a complete review of both revisions.
- Assigned 384 reviews and 32 discovery contracts per applicable
  method in each of two final sets. Keep refusals and timeouts in
  the assigned totals. Require gains on both edits of a family in
  both sets or a calibrated time saving at full coverage. These are
  predeclared technical criteria for a fictional distributor.
- Checked the matrix with `python3 -IB` and the standard CSV reader.
  All 15 rows have distinct task and split keys. The method lists
  cover 11 methods. Counts match the family sizes and the timing
  sample adds no reviews. Recounted the illustrative scores as 3/4
  for answers and one proof, 2/4 for complete reviews. Checked
  boundary examples for coverage, paired timings and noise. Verified
  29 local links and both revision IDs. `git diff --check` passed.
- Design only. No cases generated, trials run or runtime changes.
  Next is the independent dispatch calculation in Step 45.2.

### Step 45.2

- Generated the [dispatch fixture](bench/northstar/fixtures/dispatch.jsonl)
  from the [brief](PLAN.md#one-business-and-a-concrete-test) after
  registration in `71bbe76`. Ran `python3 -ESB bench/northstar/dispatch_oracle.py`
  under a 12-second timeout and 768 MiB address-space cap on Linux
  x86-64, Intel i5-8350U, Python 3.12.3. Reference construction took
  0.52 seconds and peaked at 11,540 KiB resident memory. These are
  setup observations. No candidate ran.
- [Results](bench/northstar/dispatch.md) cover 1,536 versioned orders
  and 786,432 starting order and destination pairs. Counts matched
  all predictions. Each revision changed eight states, two dispatch
  permissions and the reasons alone for another 24 orders. A separate
  exploratory count found 120 orders per revision with unchanged
  states and reasons but different minimal ways to reverse the action.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  regenerated the same 326,834 bytes. Nine tests passed. A calculation
  using explicit sufficient routes and combinations of blockers agreed
  on every field. The checks detected a dropped signature, missing
  alternatives on both sides and ineffective or nonminimal edits.
  Updated the code graph. No inference or protocol changes.
- Next is Step 45.3, the initial departmental policies.

### Step 45.3

- Authored the [January 2025 snapshot](bench/northstar/policies/2025-01/README.md)
  for all six departments. The 100 source rows use 71 report fields
  and answer seven questions. The [dependency map](bench/northstar/policies/2025-01/dependencies.csv)
  records six stages and 128 possible links, 81 across owners.
  Checked 25 combinations of amount and date intervals. Every row
  can fire and reach a decision under the same conditions.
- Hand-traced [NS-1042](bench/northstar/fixtures/order_1042.json).
  Checked the [30 expected hits](bench/northstar/fixtures/order_1042_expected.json)
  and all non-hits. A hold opposes payment and dispatch despite two
  credit routes. The stock purchase retains independent authorization.
  Removing the hold clears both disputes without affecting the purchase.
- A synthetic change exposed a gap in the initial map check. Raising
  FI02 to 7,501 cents left its MA01 route unusable even though both
  rows could fire separately. Propagated feasible intervals backward
  from the questions as well as forward. Tests cover incompatible
  dates and amounts, missing observations, wrong signs, cycles,
  disconnected rows and omitted or spurious hits.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed. A fresh build directory with caching disabled repeated all
  10 policy checks and nine dispatch checks and reproduced the map
  and dispatch answers. No candidate execution or inference changes.
  Next is Step 45.4, the original GoRules ZEN execution.

### Step 45.4 design

- Froze [source controls](bench/northstar/zen-controls.md) after
  `ffcebf4`. The [expected cases](bench/northstar/zen_cases.py) cover
  all 1,536 dispatch inputs and 62 January orders, including both
  sides of every internal cutoff. Checked the hand predictions against
  the authored rows and the independent dispatch reference.
- A separate three-table probe on synthetic weather flags confirmed
  that the pinned ZEN wheel can combine earlier hit lists and accept
  two comparisons on one numeric field. No Northstar graph executed
  before this registration. No change to the Phase 45 scoring protocol.

### Step 45.4

- After `0d23f29`, ran the four [ZEN graphs](bench/northstar/zen.md)
  against 1,598 registered requests using the pinned optional
  `zen-engine==2.1.8` in an isolated Python 3.12.3 environment.
  The wheel was absent from the local cache. Installed it in a
  temporary directory. No project dependencies changed.
- `collect_zen.py` ran once under `timeout -k 1s 12s` and
  `prlimit --as=805306368`. All requests finished. Saved the exact
  graph documents, requests, native traces and [environment](bench/northstar/zen_run/environment.json).
  Peak resident memory was 30,220 KiB. These are source checks only.
- All [4,457 hits](bench/northstar/zen_run/summary.json) agreed with
  the predeclared cases. Checked credit and dispatch on every public
  mask. The 62 January orders covered all 100 rows, the hand trace,
  lifting the hold and both sides of the amount and date cutoffs.
  January remains a sample. No competitive or timing verdict.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in a fresh build directory with caching disabled. All 27 tests
  passed, including eight new controls for graph, request and trace
  integrity. Recounted every hit from the final native outputs.
  Next is Step 45.5, the monthly revision history.

### Step 45.5 design

- After `6e206bd`, registered the [ledger](bench/northstar/history-ledger.md),
  15 dated amendments and [reference predicates](bench/northstar/history_reference.py)
  before executing the revision history. Preserve January as the base.
  Use its undated rules throughout the year and keep explicit date guards.
- Checked catalog size, amendment IDs and [assignment generation](bench/northstar/history_cases.py)
  with Python 3.12.3. Eleven groups each have 16 distinct orders. Keep
  13 extra controls on three days separate from the registered sample.
  No fault generation, engine execution or scoring in this registration.

### Step 45.5

- After `8ca0472`, reconstructed [twelve monthly policies](bench/northstar/history.md)
  from January and [15 changes](bench/northstar/policies/changes.csv).
  The snapshots have 100–103 distinct rules and possible bindings per
  order, 252–267 source fields and six-rule chains. Each rule has a
  feasible path to a question within its effective month. Ran every
  graph whole. No partitioning. Logibra translation remains in 45.8.
- Ran `collect_history.py` once with the Step 45.4 optional GoRules
  ZEN 2.1.8 environment under `timeout -k 1s 12s` and
  `prlimit --as=805306368`. All 469 calls completed, peak resident
  memory 48,480 KiB. Saved the [graphs](bench/northstar/history_run/graphs.jsonl),
  [records](bench/northstar/history_run/records.jsonl) and
  [environment](bench/northstar/history_run/environment.json). Checked
  the full native JSON after factoring repeated trace values.
- `check_history.py` matched all 16,964 hits and all seven decisions
  against January and the separately written amendment predicates.
  All 39 calendar selections matched explicit versions. Only the
  February control changed when varying the day within one version.
- Recounted the [results](bench/northstar/history_run/summary.json)
  directly from final outputs. Matching rows changed on 25 of 176
  sampled pairs, with no state or permission changes. The 13 separate
  effective-day controls showed 11 permission changes, one switch of
  freight routes and one equivalent checklist. Sampling cannot certify
  preservation. No faults generated or competitors scored.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed, also in a fresh build directory with caching disabled. All 38
  tests passed, including 11 new checks for date selection, guard
  boundaries, scope, stale requests, invalid amendments and altered traces.
  Next is Step 45.6, preparing the change challenge.

### Step 45.6 design

- Registered [development contracts and selection](bench/northstar/challenge-ledger.md)
  after `9391931`, before generating edits or executing the challenge.
  The eight discovery families require 16 pairs of 576 orders. Three
  separate review pairs cover 192 orders. Preserve whole snapshots and
  keep labels, witnesses and review data out of discovery inputs.
- Reserved distinct schedules and rule structures for the two final
  sets. Their seed commit does not exist yet. Keep the maintenance
  request separate. No changes to the protocol or historical trials.

### Step 45.6 initial recording and activation check

- Under `28b9a01` recorded discovery first and review second, then
  checked both against the [business predicates](bench/northstar/challenge_reference.py).
  All 18,816 native executions agreed. Eight contracts held over their
  grids and eight had counterexamples. In 192 reviews there were four
  permission changes, 16 state changes and another 24 changes to reasons.
- Inspected matching consumers on the maximal masks. Two domains
  exercise only one department's use of each shared intermediate.
  The [addendum](bench/northstar/challenge-controls.md) records why,
  freezes two additional controls and strengthens the final admission
  check before any new run. Preserve both initial sets and denominators.
- `opam exec -- dune build @bench/northstar/challenge --sandbox=copy --force`
  passed all 11 checks. The first negative test substituted six empty
  tables for an already empty result. Corrected the test to add a
  spurious match and require each substitution to change the record.
  No original execution or expected result changed.

### Step 45.6

- Completed the [change challenge](bench/northstar/challenge.md) and
  two separately registered checks after `16aae58`. Preserved the
  original [answer tables](bench/northstar/challenge_run/answers.jsonl)
  and all initial attempts. No duplicate among 21 normalized pairs.
- Ran `collect_challenge.py` with the pinned optional ZEN 2.1.8 wheel,
  `timeout -k 1s 1800s` and `prlimit --as=805306368`. All pairs
  completed under their individual 12-second deadlines. Checked whole
  graphs, every table result and separately written business predicates.
  The 18,816 initial calls had 162,332 matches. The 256 additional
  calls had 2,265 matches.
- Recounted 450 violating orders across eight of the 16 discovery
  pairs by independent set operations on native outcomes. One pair
  gained six permissions and lost six. The other eight contracts held
  only on their grids. The [diagnostics](bench/northstar/challenge_run/controls/summary.json)
  confirmed active sharing of sale and quote results in both versions,
  outside the original 192 reviews. Keep these criteria for final
  cases. No held-out or maintenance inputs generated.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed, also in a fresh build directory with caching disabled. All 50
  tests passed, including 12 challenge tests. No core behavior or
  dependency changes. Next is Step 45.7, the Python baseline.

### Step 45.7 design

- Registered the [Python comparison](bench/northstar/python-protocol.md)
  after `4808577`. Separate discovery inputs, source confirmation and
  grading. Keep the diagnostic controls outside the review denominator.
  No candidate run before this registration.
- The optional wheels were unavailable as a complete offline set.
  Installed the existing ZEN 2.1.8, Hypothesis 6.178.0 and
  sortedcontainers 2.4.0 pins in a temporary Python 3.12.3 environment.
  No core dependency changes.

### Step 45.7 initial recording

- After `c752ba6` ran `collect_python.py` once on the pinned local
  environment. Completed discovery before review. All 77 batches
  finished including 154 child executions. `grade_python.py` checked
  the [attempts](bench/northstar/python_run/attempts.jsonl), source
  traces and [results](bench/northstar/python_run/summary.json).
  Fixed tests found one of eight violating pairs, property tests six
  and exact Python all eight. No false preservation or false alarms.
- A negative probe changed only the top-level shipping verdict from
  violation to preservation. The independent grader rejected it.
  The standalone receipt scan checked the source rows, decision per
  order, coverage and replayed witnesses but skipped the top-level
  contract verdict. Preserve the run and original measurements. Extend
  that scan and check the saved results offline. Do not retime or
  replace attempts after seeing their labels.

### Step 45.7 receipt review

- After `86c1687`, recomputed the first violating position and verdict
  independently from checked signs, using all subsets for the rewrite
  obligation. A separate negative test exposed an ignored third entry
  in the grader's arrays for reasons, additions and withdrawals. Compare
  complete arrays. Rechecked the original results. All 62 Northstar
  tests passed in a fresh build directory with caching disabled.
- Independent review confirmed these checks and found that an in-memory
  one-draw replacement could pass as an inconclusive property run.
  The check allowed 1–64 draws without checking their exact sequence.
  All 18 saved runs contain 64 draws.
- The [first draw-only replay](bench/northstar/property-replay-initial.json)
  matched 13 of 18 recorded sequences. It batched draws in one process
  and read explicit guards only. In isolated probes the three mismatched
  development seeds reproduced. Both shipping strategies in the actual
  trial include 1 cent beside the implicit zero floor. The initial replay
  omitted it. Freeze this diagnostic before matching the original
  one-process-per-pair isolation and implicit bounds in the verifier.
  Require exact draw order and multiplicity. Keep the original candidate
  results and do not run any policy again for this check.

### Step 45.7

- Established the [Python baseline](bench/northstar/python.md). In
  development, fixed examples found 1/8 violations, Hypothesis found
  6/8 and full Python enumeration found 8/8 and established preservation
  on the other eight grids. All 90 development witness orders and 15
  shipping confirmations replayed in both source graphs. No false
  alarms or false preservation. A clean sample remained inconclusive.
- Both review paths agreed with all 192 development reviews, 128
  separate diagnostic orders and 1,024 public dispatch comparisons.
  Direct Python reproduced all 176 history pairs. Checked shipping
  labels for 80,008 orders in each of three versions and the guard
  partition against 120 native reference calls.
- The [isolated draw replay](bench/northstar/property-replay-isolated.json)
  matched 14/18 samples. The pinned Hypothesis provider draws from
  local module constants. Probes confirmed that loading the original
  search literals reproduced the missing sequences. The [draw verifier](bench/northstar/replay_samples.py)
  then reproduced all 1,152 draws without evaluating policies. Bound
  the checker to their [ordered digests](bench/northstar/property-draws.json)
  and tested short, reordered, substituted and differently seeded samples.
- A fresh reviewer independently checked all 18 property assignments
  and confirmed rejection of 54 altered samples, including truncations,
  reversals and repeated-record substitutions.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in the working build and a fresh directory with caching disabled.
  All 63 tests passed. Rechecked the original artifacts from `86c1687`.
  The original timing excludes subsequent checker improvements. No
  kernel changes, final cases or Logibra results. Step 45.8 is next.

### Step 45.8 registration

- Registered [direct Logibra evaluation](bench/northstar/logibra-protocol.md)
  before candidate runs. Checked the public named support, evidence
  and replay operations and the exact 45.7 search. The compiler sources
  and Dune project match `631163e`. The 35 public and development
  batches use the original limits. No hybrid or reserved inputs.

### Step 45.8 adapter

- Added a private OCaml driver and Python translation, archive,
  collection and replay programs. Extended the two exact-search
  verdict branches to include `logibra`. Reused the Python search,
  explanation and edit operations and the separate table scan.
- `timeout 600s opam exec -- dune build bench/northstar/support_driver.exe`
  and the forced `@bench/northstar/python-baseline` check passed.
  All 11 adapter tests passed on synthetic inputs. A separate six-row
  policy exercised timed collection, replay and witness confirmation.
  A one-unit allowance stopped both asking and replay. The next normal
  call succeeded in each case. Freeze the adapter before collection.

### Step 45.8

- Collected [35 batches](bench/northstar/logibra_run/attempts.jsonl)
  once with the [registered limits](bench/northstar/logibra-protocol.md),
  [adapter](bench/northstar/logibra_worker.py) at `1b78d3f` and the
  existing optional ZEN pin. Sealed all 37 raw files in `95b4fb2`
  before grading. [Results and reproduction](bench/northstar/logibra.md)
  include timings, translations, shared host work and limitations.
- All 16 development discovery producers finished and all 16 fresh
  checks timed out. 9,302 of 18,432 versioned proofs replayed within
  the deadline. Both versions of every first violation were among
  them. ZEN confirmed all 37 discovery witnesses and five shipping
  witnesses on both sides. The other 19 batches completed in time.
- The first offline scoring draft treated every discovery timeout as
  a miss on a violating pair and marked all 16 pairs inconclusive.
  That aggregated by final process status alone, losing the confirmed
  partial detections required by the original [scoring rule](bench/northstar/protocol.md#scoring).
  Count the eight confirmed violations separately from completion.
  Zero misses, eight inconclusive compliant pairs, zero complete
  discovery checks. Added four scoring regressions. The recorded
  statuses, measurements and evidence are intact. No candidate rerun.
- All 21,024 proofs replayed offline. All source row matches and
  signed intermediate checks agreed. Offline grading matched all 192
  development reviews, 128 controls, 1,024 dispatch comparisons and
  176 sampled history pairs. The [summary](bench/northstar/logibra_run/summary.json)
  separates timed outcomes from offline checks.
- A fresh reviewer checked all 35 recordings, replayed 155 selected
  proofs, confirmed all 84 source witness traces and verified the
  corrected scoring. An altered reason or action reversal passed the
  timed scan and failed offline grading. Independent verification of
  these lists within budget remains open for the later evidence study.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in a fresh build directory with `--cache=disabled`. All 78
  tests passed and the offline summary reproduced. No compiler or
  release changes. No withheld inputs. Step 45.9 is next.

### Step 45.9 registration

- Registered [symbolic change search](bench/northstar/symbolic-protocol.md)
  on the 16 development and two shipping pairs. The optional benchmark
  environment has CPython 3.12.3, Z3 5.5.0 from `z3-solver==5.5.0.0`
  and `zen-engine==2.1.8`. A toy integer query returned both satisfiable
  and unsatisfiable results with work statistics. No new dependency.
- Compare both permission inclusions, each sign and state, the intended
  scope, reasons alone and the contract. Seal the recordings before
  comparing with finite reference tables. Keep the solver's replay
  separate from the independent business checks.

### Step 45.9 adapter

- Built the signed [formulas](bench/northstar/symbolic.py), model
  extraction, traced confirmations, timed collector and fresh replay
  under `bench/northstar/`. Reuse the exact source reader and ZEN
  trace checks. Save the SMT-LIB assertions and named assumptions.
- In a synthetic replay test the same formulas in a reused Z3 context
  had equivalent disjunctions in a different order. Six successive
  constructions after releasing expression objects yielded six text
  fingerprints. Three fresh processes agreed. Isolated each translation
  in its own Z3 context. Kept strict byte comparison. Six consecutive
  builds now match and the two targeted replay checks passed.
- All nine optional tests passed within the memory limit on synthetic
  policies. A one-unit Z3 work allowance produced unknown with reason
  `canceled`. Preserve that separately from an explicit timeout.
  Freeze these programs before measuring any assigned pair.

### Step 45.9

- Collected the [symbolic search](bench/northstar/symbolic.md) once
  using the adapter at `9faea4c`. Committed all 20 original files
  including [attempts](bench/northstar/symbolic_run/attempts.jsonl)
  in `692f1f6` before grading. No rerun of candidate discovery.
- [Exhaustive grading](bench/northstar/symbolic_run/summary.json) matched
  154 positive and 98 negative answers over 9,216 development comparisons
  and 160,016 shipping comparisons. ZEN confirmed 71 distinct orders
  within pairs in both versions, including distinguishing subsets.
  All 18 batches finished. Eight development violations and one
  shipping violation, zero misses or false alarms. Preservation applies
  only to the encoded obligations and finite domains.
- Development took 14.43 s for Z3 and 6.69 s for indexed Python.
  Direct Logibra found the same violations but all 16 discovery checks
  stopped during replay. Different outputs and checks limit inference
  from these single runs. Keep the simpler Python baseline for these
  grids. The hybrid comparison and final cases remain open.
- The first grading draft skipped interrupted batches before examining
  confirmed orders. A simulated stop lost the director counterexample.
  A later gain also exposed the shipping bypass after an inconclusive
  contract query. Grade every complete confirmation in an interrupted
  prefix. Withhold preservation. No original attempt was interrupted.
- Independent review reproduced all 252 event counts and checked the
  traces. On synthetic time limits of 20, 100 and 2,000 ms Z3 reported
  `canceled`, also seen on early work exhaustion. Retain this reason
  and distinguish a measured deadline from early cancellation. A fresh
  review confirmed the boundary and six interrupted cases. It also
  caught a changed attempt label overriding conclusive results. Check
  solver stops against both recorded searches and replays. A final
  independent review confirmed that unsupported stop labels fail and
  genuine producer or replay stops survive the check.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in a fresh directory with caching disabled and again after
  the last scoring control. All 86 offline tests and nine optional
  adapter tests passed. Replayed all 252 answers from saved assertions.
  The final summary reproduced byte for byte. No new packages, compiler
  changes, final cases or maintenance inputs. Step 45.10 is next.

### Step 45.10 registration

- Registered the [graph design and predictions](bench/northstar/graph-protocol.md)
  for all 35 public graphs. Match shared paths to forks at the same
  width. Remove the sole report on every ring. Check every signed pair
  and the complete set of immediate grounds separately.
- Compare indexed Python with native named support under the existing
  budgets. No ZEN execution or claim about ZEN. Reserve the same inputs
  for the additional systems in Step 45.11.

### Step 45.10 adapters

- Added [35 frozen assignments](bench/northstar/graph-inputs.jsonl),
  an indexed worklist with a finite certificate, a private native
  selection driver and independent Boolean matrix reference. Retain
  one pair of signs per binding, stable report IDs, every enabled
  delegation and every unrelated application. Always replay against
  the supplied graph. The collector has no reference import.
- `opam exec -- dune build @bench/northstar/graph-controls --sandbox=copy --force`
  reproduced the inputs and passed seven tests on unassigned controls.
  These include a disputed return path, a closed but unfounded cycle,
  opposition alone, missing applications, changed signs, bindings and
  requests, a short work limit and cold subprocess checks. Freeze before
  measuring the registered assignments.

### Step 45.10

- Ran [delegation](bench/northstar/graphs.md) once with the adapters
  at `c793597`. Committed the [70 attempts](bench/northstar/graph_run/attempts.jsonl),
  environment and 62 receipts in `52a70a8` before grading. All
  [registered predictions](bench/northstar/graph-protocol.md) matched
  the separate finite closure. No change to the compiler or limits.
- [Grading](bench/northstar/graph_run/summary.json) checked both signs
  for 15,729 pairs and 799 immediate delegations in Python. Logibra
  matched 2,443 pairs and 221 delegations across 27 graphs. It reached
  the work limit during selection on depth, branching, shared paths and
  started rings at sizes 16 and 32. No answer for those eight. All five
  rings without a starting fact produced neither sign in both methods.
- On the matched 27, cold elapsed time was 4.893 s for Python and
  5.555 s for Logibra. The receipts used 13,658 and 1,418,699 bytes
  respectively. Keep Python for this finite workload. The native
  artifact includes more proof detail. No test here of minimal report
  sets, steady-state throughput or ZEN policies.
- A changed stop label caused a missing-field exception in the draft
  grader. Validate the stop stage first. Independent review confirmed
  all 70 real outcomes and found that changing both labels together
  could mask a native work refusal. Reproduced on copies. Derive stops
  from the driver diagnostic, phase timings and work, host exceptions
  or child exits. Added controls for substitutions, internal errors,
  process exits and deadlines. A fresh review rejected all 902 paired
  relabelings tested and confirmed the eight original refusals.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed after the final controls in a fresh build directory with caching
  disabled. All 100 offline tests passed, including 14 new controls.
  The graph inputs and summary reproduced byte for byte. Checked the
  report links, refreshed the code graph and kept previous observations
  intact. No new packages. Step 45.11 is next.

### Step 45.11 registration

- Registered [recursive SQLite and SWI-Prolog](bench/northstar/alternatives-protocol.md)
  against the frozen Step 45.10 inputs, signed predictions and evidence
  checks. Keep diagnostic tracing off the measured path.
- CPython 3.12.3 supplies SQLite 3.45.1. Neither Prolog nor Soufflé was
  on the search path. Verified the Ubuntu SWI-Prolog core package against
  the archive checksum and unpacked it in a temporary directory. The
  executable needs the unpacked library directory on the loader path.
  Confirmed version 9.0.4 and the trace library there. No system install.

### Step 45.11 adapters

- Added a [recursive SQL query and shared conversion](bench/northstar/graph_alternatives.py)
  and a [tabled predicate](bench/northstar/delegation.pl). Reused the
  cold process harness, graph order, certificate checker and matrix
  calculation. Keep each engine's returned rows in the raw log.
- The unpacked core lacks the library-wide autoload index. An initial
  synthetic run could not resolve `maplist/2`. Loading `library(apply)`
  explicitly demonstrated the expected five facts and six applications.
  Added the explicit import. Both the traced query and ordinary worker
  succeeded on that control.
- Five tests passed with both engines, including empty and opposed
  cycles, a duplicate report and deliberately incorrect relations.
  `opam exec -- dune build @bench/northstar/alternative-controls @bench/northstar/graphs --sandbox=copy --force`
  passed all 19 offline controls and reproduced the previous graph
  summary. Freeze these adapters before collection.

### Step 45.11

- Collected [SQLite and SWI-Prolog](bench/northstar/alternatives.md)
  on the same 35 graphs with `c406a12`. Committed all 70 original
  [attempts](bench/northstar/alternatives_run/attempts.jsonl), certificates,
  environment and [trace control](bench/northstar/alternatives_run/trace.json)
  in `3cd95d9` before grading. No reruns or changes to Step 45.10 data.
- [Both methods](bench/northstar/alternatives_run/summary.json) matched
  every signed result on 15,729 pairs, 799 immediate applications,
  194 reports and 62 auxiliary outputs. Each produced the same compact
  certificates as indexed Python after conversion. All 35 graphs took
  7.436 s for SQLite and 7.868 s for Prolog. On the 27 shared completions
  the totals were 5.745 s and 6.066 s, against 4.893 s for Python and
  5.555 s for Logibra in the earlier collection. Cold process costs
  limit inference. Keep indexed Python for these inputs.
- The first trace reader cleared a parent after one edge exit. The
  control has two consecutive outgoing edges under one authority.
  Retain the parent for that run of exits. Recovered all six immediate
  applications. The trace format alone supplies no general certificate.
  A simulated timeout also exposed timing aggregation reading a missing
  producer. Sum internal stages over completions, retain stops in total
  costs and exclude unattempted units from medians. Added regression
  controls. Independent review confirmed both fixes, the signed results
  and costs. Full reconstruction of minimal reasons remains open.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in a fresh directory with caching disabled. All 109 offline
  tests passed. Both graph summaries reproduced byte for byte. Checked
  local report links and command syntax and refreshed the code graph.
  No new core dependencies or inference changes. Step 45.12 is next.

### Step 45.12 registration

- Registered the [reason comparison](bench/northstar/reasons-protocol.md).
  Use all dispatch masks, the three development reviews, two separate
  controls and the 35 graph assignments. Compare one proof, actual
  native links from all roots and reconstruction from every application
  against independently established report sets. Retain prior stops.
- The existing evidence stores parent IDs. The Python, ZEN, SQLite
  and Prolog receipts identify matching rules or edges. Construct
  their single witness in host code. No new engine run for scoring,
  policy edits, final cases or intervention analysis.

### Step 45.12 extraction

- Added [shared reconstruction](bench/northstar/reasons.py), source
  row and proof readers for policies and graphs, and a bounded offline
  collector. Keep the actual cited IDs separate from the family of
  reasons available for each signed prerequisite. Report every unmet
  condition on the upstream policy rows. Test the metadata rename in
  the indexed reader without modifying the registered sources.
- `opam exec -- dune build @bench/northstar/reason-controls --sandbox=copy --force`
  passed eight controls. They exercise actual native proof bytes,
  duplicate occurrences, invalid references, blocked requirements,
  late alternatives, shared conjuncts, context alone, a cycle and
  work exhaustion. Freeze before processing the recorded population.

### Step 45.12

- Ran `python3 -ESB collect_reasons.py reason_run` in `bench/northstar`
  with `cd9cc9d` and sealed the [2,211 readings](bench/northstar/reason_run/records.jsonl)
  and [measurements](bench/northstar/reason_run/environment.json) in
  `4cb3295` before grading. The extraction timers summed to 3.545 s.
  These are additional offline costs. Kept every prior outcome intact.
- [Results](bench/northstar/reasons.md) and [scores](bench/northstar/reason_run/summary.json).
  One proof per present sign recovered 1,296 of 1,744 dispatch reasons.
  Following all final native roots via their cited IDs recovered 1,704.
  All applications together recovered 1,744 from each policy method.
  The indexed row rename preserved all 512 results. With 35 graphs,
  Python, SQLite and SWI-Prolog recovered all 1,045 reasons each.
  Logibra recovered all 541 available across its 27 completions. Eight
  work refusals remain unscored for reasons. Citations alone missed
  171 on those 27, including downstream duplicates of both signs.
- All 528 development reasons and 352 control reasons were available
  through the shared calculation. Native citations alone hid eight of
  the 24 development changes to reasons with the same signed state.
  For replenishment order 21 the mandate no longer cleared 5,000 cents.
  The cited delegation still did. Keep all grounded instances for review.
  No demonstrated gain in recovery over the other completed records.
- A separate recursive walk of the policy IDs reproduced the cited
  sets. Every full policy family matched the previous indexed outputs.
  Direct traversal per start agreed on all available graph reasons.
  `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in a fresh directory with caching disabled. All 121 tests
  passed, including 12 new controls. The readings and scores reproduced
  byte for byte. Updated the code graph. No core or dependency change.
  Step 45.13 is next.

### Step 45.13 registration

- [Registered the edit check](bench/northstar/edits-protocol.md) before
  new execution. Keep the three public versions, three development
  pairs and two activation controls separate. Re-execute all 2,176
  distinct versioned inputs in ZEN and compare every permitted minimal
  change with the earlier references and saved reviews.
- Also check what happens if a reviewer tries to eliminate a sign
  by blocking only the paths cited in the native evidence. Preserve
  the distinction between changing one sign and reversing permission.
  No new release behavior, reserved inputs or comparative timing.

### Step 45.13 source search

- Freeze [collection](bench/northstar/collect_edits.py) and
  [subset search](bench/northstar/edits.py). Use the existing closed
  graph reader to exclude order-dependent expressions. Supply fresh
  reports for every destination. Compare each successful edit with
  all proper subsets for all five effects together.
- `opam exec -- dune build @bench/northstar/edit-controls --sandbox=copy --force`
  passed six controls including all 256 two-report action tables,
  the read-only bit, unequal solution sizes, a smaller successful
  subset below unsuccessful immediate predecessors and work refusal.
  A separate unassigned two-row graph exercised the optional ZEN
  child and returned all 64 inputs and 64 searches including a mixed
  reversal. No assigned version run yet.

### Step 45.13 source recordings

- Ran `python -EB collect_edits.py edit_run` in `bench/northstar`
  using the earlier optional ZEN 2.1.8 environment and collector
  `927655d`. All [13 cold children](bench/northstar/edit_run/attempts.jsonl)
  completed once within budget. The [host record](bench/northstar/edit_run/environment.json)
  reports 4,578,627,425 ns overall. The largest child used 31,904 KiB
  peak resident memory. No retries or limit changes.
- Checked assignment digests, file sizes and record counts. Seal the
  2,176 requests and responses and 2,176 searches before grading.

### Step 45.13

- [Results](bench/northstar/edits.md) and [scores](bench/northstar/edit_run/summary.json).
  [Checked](bench/northstar/check_edits.py) each source request,
  intermediate hit list and signed output. Verified admissibility,
  effect, all proper subsets and coverage of every successful
  destination. All 806,912 candidates and 2,410,776 subset comparisons
  were within budget. All five lists agreed with the independent
  answers and the saved Python, ZEN with Python and Logibra reviews.
  Those reviews shared their earlier Python edit search.
- Reversal required mixed edits on 1,044 public inputs, 66 development
  inputs and 45 activation controls. The fixed sixth report prevented
  any reversal on 192 development and 128 control inputs. A separate
  enumeration by combinations of report IDs reproduced every list
  and checked both explanations for these counts.
- Blocking every cited proof would still leave support on 48 of 592
  proposed public withdrawals across 40 inputs. For development the
  corresponding count was 24 of 256, for controls 12 of 176. Using all
  grounded applications recovered the exact withdrawals in every case.
  These proposals simulate reviewer choices. No held-out comparison
  or independently authorized business request was tested.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed 133 tests in a fresh build directory with caching disabled.
  Added an explicit expected collector revision for fresh reproductions
  and a rejection test, keeping the archived default pinned. The
  `@bench/northstar/edit-records` target passed all 13 new controls.
  Rechecked `@bench/northstar/verify` in the same isolated build,
  now 134 tests in total. The summary reproduced byte for byte.
  Updated the code graph. No core or dependency changes. Step 45.14
  is next.

### Step 45.14 registration

- [Registered the external review check](bench/northstar/external-protocol.md).
  The existing native replay rebuilds expected inputs with the producer's
  translation. Read original collect tables with an independent reader
  and check complete reviews without the producer or reference answers.
- Nine paired public challenges per current method, plus intact reviews
  and replay of old evidence against its own request after an update.
  The remaining two condition omissions and hybrid methods are in 45.15.
  Keep prior results and limits. No reserved cases or runtime changes.

### Step 45.14 checker freeze

- Added the [standalone table check](bench/northstar/review_source.py),
  [proof reader](bench/northstar/review_native.py), [native replay
  adapter](bench/northstar/review_replay.ml) and [bounded collection](bench/northstar/collect_external.py).
  The fresh process gets original requests separately from projected
  saved reviews. No answer tables or producer imports in the checker.
- The first unassigned proof control failed at input comparison. The
  reader treated the entire occurrence list as written facts. The
  actual wire contained eight declarations followed by three written
  facts. Check all occurrence IDs before consuming the fact suffix.
  Added checks changing both declaration and fact IDs. Both focused
  tests and all nine `@bench/northstar/external-controls` tests passed
  with the copy sandbox. A fresh process also accepted the unassigned
  example in both native modes. Freeze before the 96 assigned units.

### Step 45.14 observations

- Built `bench/northstar/review_replay.exe` with Dune. Ran
  `opam exec -- python3 -ESB bench/northstar/collect_external.py bench/northstar/external_run _build/default/bench/northstar/review_replay.exe`
  at `6fd17e4`. [Host, limits and executable](bench/northstar/external_run/environment.json).
  Sealed the [attempts](bench/northstar/external_run/attempts.jsonl)
  before grading. The ordered schedule reconciled to 96 completed
  units with 2,195 checker responses per method. No retry. Completion
  here counts returned results, including rejections.

### Step 45.14

- [Report](bench/northstar/external.md) and [scores](bench/northstar/external_run/summary.json).
  The [grader](bench/northstar/grade_external.py) regenerated inputs
  from the original assignments, separate ZEN requests and frozen
  artifacts. All input digests, outcomes, subset counts and available
  native work counts reproduced. The checker imports only its two
  readers and the Python standard library. The native verifier shares
  Logibra's implementation. No claim about external authorization.
- For each workflow, 2,176 intact reviews, nine control records and
  the old original after the revision passed. All nine false claims
  failed at their expected layers. The Python receipts have no explicit
  proof links. Their corresponding challenges used order and row
  claims. All five intact proofs for other requests replayed internally.
  All five failed expected replay. The other four failed both modes.
  Removing D01 left a valid route through D02 and D03. Both native
  replay and the source check caught the incomplete record.
- Total time across the 13 intact batches was 2.095 s for indexed
  Python, 2.236 s for ZEN with Python and 12.960 s for Logibra,
  including 4.493 s for expected replay. These are additional checks
  of saved claims with different proof obligations. Retain the original
  discovery timeouts and reserve the hybrid comparison for 45.15.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed 148 tests with caching disabled in a new build directory.
  After scoring, added one unscored synthetic test substituting an
  unused translated condition with identical assignment tag and hits.
  The fresh proof passed embedded replay and failed the translation
  and expected-request checks. All ten `@bench/northstar/external-controls`
  tests and the five scoring tests passed. Rechecked the cumulative
  target in that isolated build, now 149 tests. Refreshed the code
  graph. No core, dependency or evidence format changes. Step 45.15
  is next.

### Step 45.15 registration

- [Registered the matched ZEN comparison](bench/northstar/hybrid-protocol.md).
  Give both reviewers identical fresh trace bytes. Substitute signed
  Logibra applications for indexed derivation, then separately add a
  fresh proof check to the completed baseline. Charge shared work once.
- Complete the remaining evidence pairs by dropping Director on the
  waiver route in translation only. Predict unchanged behavior on
  order 15 and unintended permission on 23. Check even unused rows.
  Keep earlier results and do not derive withheld cases.

### Step 45.15 matched review freeze

- Added the [three derivation paths](bench/northstar/hybrid_worker.py),
  [fresh checks](bench/northstar/hybrid_check.py), deterministic
  [assignments](bench/northstar/hybrid_cases.py) and [collector](bench/northstar/collect_hybrid.py).
  The added check compares new native evidence to the completed
  baseline, reusing its trace validation and full explanation.
- The first unassigned test setup treated a temporary path string as
  a directory object. The waiver control then expected an omitted
  application diagnosis where an extra D02 lacked its required parent.
  Corrected both tests. A pre-launch timeout counted planned processes
  even when none started. Count actual workers and reported children,
  and test zero child and artifact counts on exhausted budget.
- All six stages ran on a separate 64-order synthetic graph. Both
  focused controls and all four tests in `@bench/northstar/hybrid-controls`
  passed with the copy sandbox. Freeze before the assigned runs.

### Step 45.15 recordings

- Built `support_driver.exe` and `review_replay.exe` with Dune and
  ran `collect_hybrid.py` in the optional ZEN 2.1.8 environment
  at `92d323a`. [Host and limits](bench/northstar/hybrid_run/environment.json).
  Recorded the [ordered stages](bench/northstar/hybrid_run/attempts.jsonl)
  and [evidence checks](bench/northstar/hybrid_run/evidence.jsonl)
  before scoring.
- Reconciled 52 scheduled stages on 13 versions, two altered-model
  fixture builds and 56 evidence units. All returned results, with
  no repeated executions or raised limits. The 54 trace and review
  files total 17,605,417 bytes. Retain them with individual measures.

### Step 45.15

- [Report](bench/northstar/hybrid.md) and [scores](bench/northstar/hybrid_run/summary.json).
  All three ZEN workflows completed 1,024 public, 192 development
  and 128 separate control comparisons correctly. Independent subsets
  and both earlier direct results agreed. A separate byte comparison
  matched all 2,176 independently issued proof pairs.
- The 13 shared trace batches took 7.692 s. Including that cost once
  per workflow, ZEN with indexed Python took 15.369 s, substitution
  33.706 s and addition 35.871 s. The removed indexed calls took
  0.051 s. The add-on cost 20.502 s and caught no errors missed by
  the complete baseline on the eleven public challenges. Keep
  timing descriptive until the reserved comparisons and noise checks.
- All five methods passed their eleven controls and rejected all
  eleven challenged claims. Dropping Director left every receipt field
  unchanged on order 15 and wrongly permitted 23. Both proofs passed
  embedded replay and failed replay for the original expected inputs.
  The indexed reviewer needed an explicit comparison of eligible
  bodies to detect the omission on 15. The earlier receipts alone
  lack that field. No change to the earlier trial scores.
- An initial trace test edited an object shared across restored nodes
  and triggered the input check first. Isolated the second table's
  copy and checked that exact handoff.
- Independent review found that the grader checked only the sum of
  worker times and skipped accounting for stops. This allowed a
  completed zero-duration worker to pass.
  Check individual times, shared charges, deadlines, process counts
  and outcomes for stages and evidence. A follow-up probe showed a
  partial replay or solver failure could still lose its native child.
  Count it when the worker reports a reply. A worker killed before
  reporting still gives only a lower bound. Added tests for both
  cases and for stops before launch. No recorded attempt was affected.
- All twelve scoring tests passed. A fresh reviewer checked 75 cases
  involving partial results and interrupted workers. The offline
  grader reproduced the summary byte for byte after the corrections.
  `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed with caching disabled. The fresh build and the rerun of
  the revised scoring suite covered 165 tests across 21 suites.
  Checked all 24 report and protocol links and updated the code graph.
  No changes to the runtime, dependencies or released formats.
  Step 45.16 is next. Neither reserved set has been generated here.

### Step 45.16 registration

- [Execution and scoring](bench/northstar/reserved-protocol.md) before
  observations. No exact freeze subject found. The compiler sources
  match `631163e`. Verified all four optional pins in an existing
  local benchmark environment. No new dependency. Preserve the two
  discovery sets before generating reviews, and both review sets
  before reference collection. Rehearse on disclosed pairs first.

### Step 45.16 rehearsal

- Extended the existing workers to accept independently reproduced
  draw schedules and run both direct reviewers without ZEN traces.
  Existing defaults and stored results remain intact. Use the first
  freeze for live selection and replay its saved revision offline.
  Both versions share a deadline. Keep raw costs of prerequisites
  separate to avoid double charging. Record even stopped prefixes.
- Ran `collect_reserved.py rehearse` and `grade_reserved.py` on
  the first development discovery and review pairs. All five reviewers
  completed 64/64. Python and Z3 checked the compliant contract.
  Both samples abstained. Logibra timed out during checking after
  103/1,152 replays, with no preservation credit. Independently
  reconstructed all four other methods on 16 development searches,
  plus the native rewrite breach with both witness orders replayed.
- The earlier cumulative `@bench/northstar/verify` passed all 165
  tests in a fresh copy sandbox with caching disabled. All eight new
  `@bench/northstar/reserved-controls` tests passed. Regraded both
  rehearsal tasks. No final selection or maintenance case generated.

### Step 45.16 discovery recordings

- Recorded the first implementation freeze `136902c1792679f455734e4c8e71b93bc541268a`
  before selection. Ran `collect_reserved.py discovery` in the pinned
  optional environment. Counted 32 inputs and 160 attempt records
  per set, 164 files each. Seal both sets before drawing reviews.
  No label construction, grading or retry.

### Step 45.16 review recordings

- After `c2bfa2c` ran `collect_reserved.py review` using the same
  first freeze and local binaries. Six pairs and 72 stage attempts
  per set, 75 files each. Retain all 144 stages. Both initial review
  sets precede reference execution and scoring. No retries.

### Step 45.16 reference recordings

- After `6049da3` ran `collect_reserved.py reference`. All 97
  fingerprints distinct including the 21 earlier pairs. Both sets
  retained 36,864 discovery and 768 review executions each. All
  76 reference batches finished. Checked file lengths and hashes.
  Seal these original graph results before checking the predicates.

### Step 45.16

- [Results and reproduction](bench/northstar/reserved.md),
  [first violating orders](bench/northstar/reserved-examples.md).
  Ran the frozen `grade_reserved.py` offline for each task and set.
  All five reviewers passed all 128 orders per family on each set,
  including reasons, additions, withdrawals and reversals. No gain
  in coverage. Single-pass costs favor Python. No paired timing
  verdict. The maintenance change remains reserved.
- All 64 discovery pairs and 768 reviews were supported and resolved
  by the references. The common populations equal the full ones.
  No invalid witnesses, false alarms or false preservation. Fixed
  examples found 2/16 and 1/16 violations, Hypothesis 11/16 and 12/16.
  Python and Z3 settled every grid. Logibra found 16/16 breaches per
  set but timed out during fresh checking on 32/32 per set. The producer
  confirmed every breach on both originals. The timed native checker
  replayed 33,166/73,728 proofs, reaching both versions of the first
  breach 12/16 times per set. Count partial detections and zero
  completed preservation claims. Keep the original scores.
- Separately recounted both signs from ZEN row IDs, checked the
  eight contracts and recalculated every review subset and editable
  destination. Matched 28 permission changes, 62 signed state changes
  and 170 additional reason changes. Checked every saved review
  application list, all 32 linked violation coordinates and 111 links.
  The [registration](bench/northstar/reserved-protocol.md) and raw
  sets remain intact. This synthetic test shares authorship and known
  recipes. It cannot establish customer demand or general equivalence.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed with the isolated build directory and caching disabled.
  The fresh run and final incremental checks covered 173 tests in 22
  suites. All four summaries matched byte for byte. Verified the
  Python sources against `136902c` and raw data against `55d6ade`.
  Updated the code graph. JSONL recordings are verified through Dune
  directly. No changes to the compiler, package, dependencies or
  released evidence. Step 45.17 is next.

## 2026-12-27

### Step 45.17 registration

- Registered the [one-order comparison](bench/northstar/timing-protocol.md)
  before collection. The 45.16 timer measured batches. Use its frozen
  components and a new private clock for individual requests. Charge
  fresh indexed edit search to both methods and independent serialized
  checks to each. Retain the original selection, caps, self comparisons
  and decision thresholds. Keep earlier scores and maintenance separate.

### Step 45.17 timing harness

- Rehearsed all six paths on smaller synthetic graphs, including
  fresh native replay, external source checks and a warm repeat.
  Six protocol tests passed. Reconstructed 1,296 sequences per final
  set from the source references alone. Both native binaries match
  the 45.16 hashes. Freeze the collector and paired rule before the
  registered run. Use the same build, ZEN 2.1.8 and Python 3.12.3.

### Step 45.17 recordings

- Ran the serial collector once at `5eaf434`. Recorded 1,296
  sequences in each reserved set and 60 public sequences. Kept
  assignment bytes, observations, factored artifacts and environment
  records together before inspecting the results or scoring.

### Step 45.17

- [End-to-end costs](bench/northstar/timing.md) and
  [summary](bench/northstar/timing_run/summary.json). Preserved the
  original 45.16 batches and results. Selected 48 orders from original
  ZEN row IDs alone. All 5,184 timed calls and 2,592 excluded warm-ups
  completed with correct receipts and independent checks. No timeouts.
  The 31 other editable destinations are evaluated anew with Python
  in both workflows. Each checker reconstructs all 64 states per side.
- No reason to switch from indexed Python on these requests. Logibra
  won 0/9 cold and 0/9 warm rounds in each family on each set.
  Cold paired totals took 15.7–19.5% longer. Warm totals took
  90.2–113.3% longer, beyond every calibrated margin. The registered
  rule withholds the timing verdict. A separate calculation grouped
  consecutive raw pairs and reproduced all 12 medians, margins,
  win counts and slowdown decisions. These single-host measurements
  say nothing about demand for the additional proof.
- All ten public size cases matched untraced ZEN. The two Logibra
  paths stopped in the first ask at 200 and 400 rules in the chain
  series. Retained four work refusals and eight dependent skips.
  Both completed at 400 with unrelated growth. The 400-rule chain
  took 5.185 s with ZEN and Python, including 4.179 s packing and
  checking traces. No limit changes or benchmark optimizations.
- Sealed raw results at `f967a26`. Restored the per-call bytes from
  139 stored payloads and rechecked all 152 distinct successful
  assignment and payload combinations. Native evidence and full
  claims matched the batch records. An adversarial skip test exposed
  an elapsed-time lookup before skip validation in the new grader.
  Validate the required measurement first. The focused test passed.
  Checked all 16 paired and scale table rows against the JSON.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed in a fresh build directory with caching disabled. All 182 tests
  in 24 suites passed. The timing summary and the four earlier reserved
  summaries matched byte for byte. Confirmed the timer files match
  `5eaf434`, the recorded data match `f967a26` and the previous
  reserved data and compiler match `bd2a37c`. Updated the code graph.
  No change to public behavior, dependencies or release artifacts.
  Step 45.18 is next. The maintenance change remains reserved.

### Step 45.18 registration

- The ledger reserved a cross-owner slot. The freeze contains no
  concrete maintenance request or generator for that slot. Registered
  [one new July pilot](bench/northstar/maintenance-protocol.md) before
  making the policy change or measuring it. The same author knows the
  earlier results. Keep that exposure explicit. Verified the old Python
  and native source files and policy data against `136902c`. Both
  executables match the 45.16 review hashes.

### Step 45.18 amendment and controls

- Added a versioned two-row input and common additive source loader.
  The old April snapshot has 100 rules. The fork has 102. All old
  rows compare equal and the July dispatch control uses the same old
  graph as held-out dispatch index zero. The two question domains are
  distinct from the 97 previous assignments. Intentional repetitions
  within each question vary only the boundary day and price.
- `python3 -ESB test_maintenance.py` passed five design checks before
  collection. The separate business predicates predict twelve new
  supports, five permissions gained, 36 cases with changed reasons
  alone relative to the signs, and no lost permissions. Retain the
  pinned reviewers, 45.16 collection routine and deadlines.

### Step 45.18 recordings

- Collected the common amendment once at `c4ecf0c`. Recorded all ten
  assignments, 120 review stages, the historical replay and binding
  challenges and ten independent source runs. Retain the raw files
  before reading or scoring outcomes.

### Step 45.18

- [Maintenance results](bench/northstar/maintenance.md) and
  [summary](bench/northstar/maintenance_run/summary.json). Each of the
  five frozen workflows checked 640/640 comparisons. Both graphs ran
  separately for all 1,280 versioned inputs. All 120 production stages
  completed. Maximum charged pair time was 4.576 seconds of 12.
  No timeouts, refusals, disagreements or incomplete explanations.
- Two shared source rows plus their header and a 21-line additive
  loader sufficed. No per-method code changes or new dependencies.
  A further 646 lines in seven files cover the study and regression
  checks. Dune integration added 36 lines and removed one. No manual
  translation of the pilot was needed by any method. The independent
  business predicate restates it for testing. No productivity inference.
- Five orders gained permission. Seven more gained support but remained
  opposed. Another 36 changed reasons without changing signs, 36 more
  changed possible edits without changing reasons, and 44 more changed
  fired rows alone. Of 84 orders with different minimal edits, 55 had
  different ways to reverse permission. Recounted the differences
  directly from all four complete receipt streams and checked all five
  application lists. MA19 fired 96 times, FI17 only 64.
- Each workflow checked all 64 archived old-side records from held-out
  dispatch index zero. Regenerated old claims matched. All ten stale
  challenges failed the assignment check with the old labels retained.
  Six native proofs passed embedded replay and failed expected-request
  replay. Preserved the original inputs, recorded stops and results.
  The common change demonstrates no maintenance advantage here.
- `opam exec -- dune build @bench/northstar/verify --sandbox=copy --force`
  passed with caching disabled in a fresh build directory. Repeated
  after adding the disjoint difference counts and a focused test.
  All 192 tests in 26 suites passed in the final run. Compared the
  maintenance, timing and four reserved summaries byte for byte.
  Confirmed the old policies, reviewers and compiler against `136902c`
  and the raw maintenance files against `6c0afa0`. Updated the code
  graph. No public API or release changes. Step 45.19 is next.

### Step 45.19

- Committed the [offline reconstruction design](bench/northstar/study-protocol.md)
  at `a969025` against `4bfcac6`. The original forced Northstar
  verification passed 192 tests in 26 suites in an empty build
  directory. All 19 regenerated component grades matched their
  retained files byte for byte.
- Added an [archive check](bench/northstar/reproduce.py) covering
  23 named inputs and 1,136 files in 18 trees, including 25 environment
  records. Matched the [pins](bench/northstar/study-pins.json) against
  all 1,159 Git blobs from the starting revision. On a disposable
  copy, swapped the two review environments, removed the maintenance
  replay and appended an extra scale attempt in separate checks.
  Each failed in the expected directory. These pins rely on a trusted
  checkout. They cannot authenticate a collector or clock.
- Added a [reader](bench/northstar/study.py) and [17 tests](bench/northstar/test_study.py).
  The reader joins rebuilt grades to all 15 matrix rows, checks
  regenerated assignments, recounts the reserved groups and reapplies
  the timing rule. A method swap can leave success rates identical
  even after regrouping. The pinned component bytes detect that case.
  A completed sample can be inconclusive. A timed-out search can
  contain a source-confirmed breach. The [report](bench/northstar/study.md)
  and [JSON](bench/northstar/study.json) retain both distinctions.
- Recounted directly from raw attempts without the grader imports.
  Both sets had 72 completed review stages and 32 Logibra discovery
  timeouts apiece. All 5,184 measured calls and 2,592 warm-ups
  completed. The per-round sums yielded the same median reductions,
  self-comparison margins and wins. Warm slowdowns withheld all three
  timing verdicts. Confirmed the eight graph refusals, four scale
  refusals, eight dependent unattempted calls and 120 completed
  maintenance stages. The original negative results stand.
- Built `bench/northstar/study.actual.json` and
  `bench/northstar/study.actual.md` before saving either study output.
  Then `python3 -ESB bench/northstar/reproduce.py` passed all 209 tests
  in 27 suites, both archive comparisons and the byte comparisons
  in a second fresh Dune directory with caching disabled. Checked
  report links and updated the code graph. No new dependencies,
  compiler changes, benchmark collections or release changes.
  Clean-checkout reproduction with optional tools, independent review
  and the phase decision remain for Step 45.20.

### Step 45.20

- Registered the [repeat and decision checks](bench/northstar/replication-protocol.md)
  at `a6ad633` before collecting new observations. In a clean clone
  of `558f553`, `python3 -ESB bench/northstar/reproduce.py` passed
  209 tests in 27 suites and reproduced all 19 historical grades,
  the JSON and the report byte for byte. Checked the compiler against
  `631163e`. A cross-device clone required `--no-hardlinks`. Installed
  the pinned optional tools in temporary storage when the local
  cache was insufficient. Neither setup issue involved a trial retry.
- Repeated discovery, review and reference at `136902c`, sealing
  both sets in `ddbea78`, `7fa1ef3` and `c6c89de` respectively.
  Ran the timer at `5eaf434` (`69f20cc`), the pilot at `c4ecf0c`
  (`b8e9cb3`) and earlier collectors at the final comparison freeze
  (`bf884df`). Kept 1,100 new [files](bench/northstar/replication/)
  including 24 environment records and all stops. The draws and
  assigned requests matched. These are repetitions of known inputs.
- Fresh executables differed in debug data and build IDs. Comparison
  copies of all three matched after stripping only those sections.
  Used unmodified executables throughout. The maintenance collector
  requires exact historical hashes, so it used the locally retained
  originals. Offline verification works with rebuilt drivers. The
  [reproduction notes](bench/northstar/replication.md) give the
  commands and distinguish earlier inputs held fixed from new runs.
- Independent review reconstructed the signed outcomes, minimal
  reasons and edits from policy rows and ZEN hits, applied the eight
  contracts to 36,864 paired inputs and recounted the timing rounds,
  graph refusals, evidence challenges and maintenance results.
  All five methods again checked 768/768 reviews and 640/640 pilot
  comparisons. Permission changed in 28 reviews. Another 34 changed
  signed state and 170 more changed reasons alone.
- Exhaustive Python and Z3 again settled all 64 finite searches.
  Logibra found the same 32 violations, including 31 partial
  detections. It finished three expansion searches just before the
  12 s cap, up from zero. The other 61 stopped during checking.
  Timely native replay for first breaches rose from 24 to 32.
  The separate development set had two new completions. No reserved
  review or maintenance outcome changed.
- Recounted 5,184 measurements and 2,592 warm-ups per run, including
  both self-comparisons. Verified all 12 repeated medians, margins
  and win counts from raw rows. ZEN with Logibra won 0/54 cold and
  0/54 warm rounds in each run. All three timing verdicts remain
  withheld for warm slowdown. The load differed. The measurements
  do not identify the cause of the changes in absolute times.
- The original reader checks the pinned matrix even where changed
  units multiply to the same total. Four in-memory changes disabling
  original reader checks each caused the relevant test to fail.
  Independent review also showed that a failed warm-up could coexist
  with a hypothetical timing win. No warm-up failed. The new
  [reader](bench/northstar/replicate.py) checks every call and the
  failure ledger, original and repeated eligibility and coverage.
  Replaced nine inherited historical control pairs with the repeated
  pairs when combining grades. Reported individual first-breach
  replay changes so opposite movements cannot cancel.
- Review caught group-only counts displayed as zero on individual
  cases. Restricted case output to observed fields and added a
  regression test. Also distinguished unchanged business results
  from the changed eligible rules for order 15. A fresh reviewer
  checked 430 method and case combinations against the corrected
  output. All 14 [tests](bench/northstar/test_replicate.py) passed.
  Disabling matrix verification or forcing a favorable verdict in
  memory caused each of six selected tests to fail as expected.
- `opam exec -- dune build` and `opam exec -- dune test --force`
  passed. The `@examples/offline`, `@bench/trials/recorded` and
  `@bench/compare/verify` targets each passed separately with
  `--sandbox=copy --force`. Two offline passes of `replicate.py` with
  separately built drivers produced identical bytes for all 19
  grades. Regenerated the corrected [summary](bench/northstar/replication.json)
  from both sets and compared it byte for byte. Rechecked the timing
  table and links and refreshed the code graph. No changes to
  inference, package dependencies, frozen graders, limits or original
  observations.
- The [decision](bench/northstar/decision.md) is to retain GoRules ZEN with
  indexed Python for these disputes and exhaustive Python for these
  finite grids. Stop this adoption effort. No human or customer
  outcome follows from synthetic cases. No further planned step,
  promotion to `main` or release.

### Phase 45 review

- Reviewed the Northstar comparison at `092ef02` on `next` after both
  [CI jobs](https://github.com/kserrec/logibra/actions/runs/52184014518)
  passed. The [review](bench/northstar/phase-review.md) gives the
  scope, results and limitations. No new live collections, package
  dependencies, inference changes or alterations to archived results.
- `python3 -ESB bench/northstar/phase_review.py` rebuilt both signed
  states from ZEN hits and source conclusions, enumerated minimal
  reasons and applied all eight change contracts without importing
  the generators or graders. Confirmed all 64 labels, counts and
  first breaches. The twelve review pairs had eight distinct state
  patterns up to permutation of editable reports. Four scheduled
  rewrites gave the same states. Kept every assignment.
- The timing sample contained no orders with the sixth report present
  and none of the 80 with alternative support reasons before the edit.
  Checked the sample separately against the claims in the four direct
  and matched receipt streams. After observing those omissions,
  recounted the full batches. ZEN with Python took less time in all
  12 per run. The single-order comparison kept its direction by run
  order and also for warm production alone. On each discovery grid
  native production alone exceeded the full Python cost.
- The historical replay field uses the progress captured as the
  checker stopped. The collector records CPU time without individual
  wall timestamps. Clarified the decision and reproduction notes.
  Checked both archives and matched inputs three more times, including
  all 1,100 repeat files and 24 repeat environment records. The
  progress covered both proofs for 24 and 32 first breaches.
- [Targeted changes](bench/northstar/phase-review.md#what-the-tests-caught)
  to the checks in memory confirmed that source, proof, grade and
  timing tests detected the selected faults. Two gaps concerned the
  [reserved search](bench/northstar/reserved_search.py). A confirmed
  breach could receive full completion credit after a stopped check
  in a simulated regression. Moving the two-proof cutoff by one
  either way also escaped. No archived breach sits at either boundary.
  The existing grader was correct.
- Three baseline runs of `python3 -ESB bench/northstar/reproduce.py`
  each passed 209 tests in 27 suites with identical original grades and
  reports (271.34 s, 266.25 s, 269.52 s). The separate command
  `python3 -ESB bench/northstar/test_replicate.py` passed 14 tests
  in each pass. The [expanded tests](bench/northstar/test_reserved.py)
  caught false completion credit and both replay boundary changes.
  Confirmed the clean controls after each change. All nine passed
  under `opam exec -- dune build @bench/northstar/reserved-controls --sandbox=copy --force`.
- A fresh reviewer independently confirmed the tests and identified
  pooling across sets in a draft sensitivity table. The original
  timing protocol requires separation. Split the audit by collection,
  set, family and first workflow. Checked all 72 resulting medians
  and the reported ranges against a second calculation using exact
  ratios. Three runs of the revised review produced identical output.
  The original grading and timing decision remain intact.
- The final clean reconstruction passed 210 tests in 27 suites,
  including the new replay boundary test, and the 14 repeat tests
  passed separately. All 19 historical grades and both study reports
  matched. The fresh reviewer checked the revised tables, confirmed
  the decision and reported no remaining material findings. Updated
  the code graph and checked the local report links.

The following separate pre-change run timed each test process including
startup. The names omit `test_` and `.py`. All 223 tests passed. Other
builds were running on this host. These times describe test cost only.

| Suite | Tests | Seconds | Suite | Tests | Seconds |
|---|---:|---:|---|---:|---:|
| policy_map | 10 | 0.208 | zen | 8 | 0.713 |
| history | 11 | 1.333 | challenge | 12 | 2.571 |
| python | 13 | 1.334 | logibra | 11 | 1.007 |
| logibra_score | 4 | 0.439 | symbolic_records | 8 | 3.162 |
| graphs | 7 | 1.337 | graph_score | 7 | 0.487 |
| alternatives | 5 | 1.386 | alternative_score | 4 | 0.268 |
| reasons | 8 | 0.307 | reason_score | 4 | 0.274 |
| edits | 6 | 0.292 | edit_score | 7 | 0.456 |
| external | 10 | 0.388 | external_score | 5 | 2.010 |
| hybrid | 4 | 0.773 | hybrid_score | 12 | 0.805 |
| reserved | 8 | 1.512 | timing | 6 | 0.381 |
| timing_records | 3 | 0.340 | maintenance | 5 | 8.749 |
| maintenance_records | 5 | 2.405 | dispatch | 9 | 0.599 |
| study | 17 | 8.346 | replicate | 14 | 1.109 |

### Step 46.1

- On 2026-12-27 pushed the Phase 45 review at `257c8cb` to `next`.
  Verified the remote revision and both [CI jobs](https://github.com/kserrec/logibra/actions/runs/52193481017).
  The nine reserved controls and fourteen replication tests passed
  locally. The regenerated review matched the recorded digest.
  Started `feature/phase-46-certificate-review` from that revision.
- Registered [Phase 46](PLAN.md#phase-46--checking-a-complete-answer-from-another-rule-engine)
  at `eea0935` before the probe. Compared published requirements,
  a proposed application, provenance tools and existing verified
  Datalog checking. The [case and sources](bench/certificates/README.md)
  distinguish a recipient's retained request from an independently
  implemented check of a complete answer. No external engine was run.
- Built the existing `bench/northstar/support_driver.exe` and
  `bench/northstar/review_replay.exe` with `opam exec -- dune build`.
  Three runs of `python3 -ESB bench/certificates/request_probe.py`
  agreed on all six controls. C retained positive support, X had
  neither sign, and replay against the original request rejected
  both edited inputs and the other question. A one-unit limit left
  both modes unfinished. No language, package or driver changes.
- Step 46.2 will test whether ordinary traversal or a separately
  checked derivation and closure already suffice for the finite
  graph. There is no adoption recommendation from this example.

### Step 46.2

- Recorded the [protocol](bench/certificates/protocol.md) at `ad72024`
  before running either ordinary solution. Kept the implementation,
  tests, [counts](bench/certificates/results.json) and [six timed
  passes](bench/certificates/timings.json) in `bench/certificates/`.
  No new dependencies or changes to Logibra or the earlier controls.
- [Both recipients](bench/certificates/comparison.md) matched the
  simple-path reference on all 12,288 candidate sets and all actual
  producer outputs. The parent checker agreed on each of 75,264
  individual proofs. All 65 fixed controls and 1,250 smaller work
  allowances behaved as expected. The direct format saved 32,256
  bytes across 1,536 records. Batch timing ranges overlapped.
- Ran `python3 -ESB bench/certificates/compare.py`. The shell wrapper
  tried to assign zsh's read-only `status` after saving the first
  complete report. Kept that report. A separate run exited successfully
  and matched the file byte for byte. Ran `compare.py --time` separately.
  All six `test_compare.py` cross-checks passed. Rebuilt the two
  Northstar drivers and repeated the six `request_probe.py` controls.
- Take direct traversal to the Step 46.3 decision and independent review.
  This checks one graph rule on a retained finite input. No customer
  demand or need for a Logibra integration was established.

### Step 46.3

- Applied the stop rule from `ad72024` to the [Phase 46 decision](bench/certificates/decision.md).
  Both ordinary methods sufficed. Prefer direct traversal for this
  finite graph. No adapter, new dependency, language change or new
  phase. Preserved the Step 46.1 probe, protocol, recipients and
  original Step 46.2 measurements.
- Independently recomputed the reachable sets as intersections of
  closed sets and enumerated valid parent records by depth. Confirmed
  the aggregate counts, size histograms and work totals. Checked
  [batch timings](bench/certificates/timings.json) against the report.
- The original missing-parent case also used an absent edge. In an
  isolated copy, omitting `p in links` still passed six tests and
  reproduced every parent result but raised `KeyError` for an unlisted
  parent with a real edge. Added one paired [regression test](bench/certificates/test_compare.py)
  for four such edges. It caught all four failures in the altered
  copy. Nine other isolated changes were caught by existing checks.
  The unmodified checker passed after each trial.
- Ran the [reproduction checks](bench/certificates/comparison.md#reproduce)
  before and after adding the test. Elapsed seconds include startup.
  Both comparison runs in each round matched `results.json` byte for
  byte. Rebuilt the two private drivers before each round and verified
  the six [ground controls](bench/certificates/request_probe.py) three
  times per round. No new timing samples were added.

| Check | Before | After |
|---|---|---|
| `test_compare.py` | 6 passed in 0.107, 0.112 | 7 passed in 0.104, 0.111 |
| `compare.py` | 6.825, 6.649 | 6.813, 6.800 |
| `request_probe.py` | 0.105, 0.091, 0.094 | 0.088, 0.087, 0.092 |

A fresh reviewer independently confirmed the recommendation and found
no material issues. They repeated the tests and comparisons twice and
the probe three times. Their transitive closure and rank counts agreed
with the archived results. In separate trials the new test detected
exceptions, incorrect acceptance and incorrect rejection for all four
pairs. Neither review executed external tools or collected new speed
measurements for the decision.

The local `opam exec -- dune build` and `opam exec -- dune test --force`
passed. The `@examples/offline`, `@bench/trials/recorded` and
`@bench/compare/verify` builds also passed separately with
`--sandbox=copy --force`. Checked local links and updated the code graph.

### Release 1.1.0

- Prepared the requested Ubuntu 24.04 x86-64 release on `next` from
  `90f96fb` after both branches passed CI. The last runtime change is
  `fcdbdfc`. Its [long checks](bench/performance/adoption/gates.json)
  cover the same inference and test sources. This release changes the
  package version, guides, builder and installation checks. No language,
  proof format or dependency changes.
- Verified the published 1.0.0 archive against its recorded SHA-256.
  The family example has a different fingerprint with the current
  compiler. The [upgrade guide](release/README.md#upgrading-from-100)
  explains why old project approvals must be reviewed individually.
- Built the pre-release source at `90f96fb`. Its installation check
  passed. On the same family project, reducing the work limit from
  8,000,000 to 7,999,999 left the unguarded proof identical. The new
  installed-command checks require the original fingerprint to work
  with its matching budget and reject the changed budget before any
  output. In isolated trials, dropping the guard from question, export
  or replay separately failed the check each time. The intact controls
  passed between trials. Both opam files passed lint.
- Independent review showed that comparing command output inside
  `test` discarded a failing exit status. A wrapper printed the real
  `yes` and returned 2. Both the guarded and unguarded checks had
  accepted that response. Capturing each answer separately now makes
  the script fail with status 2 in both trials. Intact commands still
  passed. All 74 pinned package versions matched the release switch.

### Release 1.1.0 publication

- Published [Term Logibra 1.1.0](https://github.com/kserrec/logibra/releases/tag/v1.1.0)
  on 28 December 2026. The tested revision on `next` was promoted to
  `main` and tagged `v1.1.0` at `22d735c9fed669ee241704894923f22dd82ab98b`.
  Both CI jobs passed on [next](https://github.com/kserrec/logibra/actions/runs/52341074553),
  [main](https://github.com/kserrec/logibra/actions/runs/52342502772)
  and [the tag](https://github.com/kserrec/logibra/actions/runs/52342503426).
- Verified the independent review correction to both exit checks.
  A clean source export passed opam lint, the locked version check,
  `dune build`, `dune test --force`, the offline examples, recorded
  trials and comparative evidence checks. An external OCaml project
  linked against a temporary installation and passed. All eleven source
  hashes in the Step 44.4c gate record matched. The long oracle and
  differential results were reused for the identical inference and
  test sources.
- Each of two local builds and the two builds in each of the three
  CI runs produced the same Ubuntu 24.04 x86-64 archive. Its SHA-256 is
  `db135e07346928a3fb34cdb6e3fcc0889de4396ca69b5a5e47ea851fcb3116b5`.
  The six packaged executables matched the build of `90f96fb` byte
  for byte. Confirmed the release notes and the 1.0.0 archive digest.
- The published 1.0.0 and new 1.1.0 commands each replayed 96 tour
  records and 52 frozen records from the other version. Both accepted
  the same 41,322-byte project proof. The new guarded commands rejected
  the old fingerprint. Changing only a declared roster row retained
  the proof but stopped all three guarded operations. Restoring the
  original bytes restored the match. The packaged guide example passed.
- Downloaded the public archive and checksum and compared both with
  the tested files byte for byte. Verified `BUILD.json` and all 165
  internal hashes. Before and after publication, a disposable offline
  Ubuntu container without the toolchain passed installation, command
  discovery, engine and editor startup, the tutorial, project controls,
  all 148 replays and uninstall. The host check additionally passed
  the recorded comparisons. This publication record stays on `next`.
