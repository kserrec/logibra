# Architecture

This document maps the Term Logibra codebase for a developer taking ownership: the
components, how they layer, and the paths a request travels from input to
verdict. It complements — does not repeat — the normative contracts:

- [`README.md`](README.md) — what Logibra is, how to build and run it.
- [`PLAN.md`](PLAN.md) — the authoritative roadmap and current phase.
- [`docs/ordinary-tfl.md`](docs/ordinary-tfl.md) — source readings, current
  operation guarantees and admission criteria for new profiles.
- [`docs/core-language.md`](docs/core-language.md) — the normative `core-0.1`
  language reference; [`docs/port-spec.md`](docs/port-spec.md) is its mechanics
  appendix.
- [`docs/runtime-api.md`](docs/runtime-api.md) — the `Tfl.Runtime` API and
  `logibra-runtime-0.1` JSON-lines contract.
- [`docs/command-line.md`](docs/command-line.md) — the `.tfl` file, human `tfl`
  command, REPL, and exit-status contract.
- [`docs/engine-surface.md`](docs/engine-surface.md) — the failure taxonomy and
  the total `Tfl.Safe` API.
- [`SECURITY.md`](SECURITY.md) — trust boundaries and hostile-input limits.

## What Logibra is, in one paragraph

Logibra is a proof-producing logic programming language based on **Term Functor
Logic (TFL)** — a term logic written in a plus/minus notation where, for
example, `−Man+Mortal` reads "every man is mortal". A TFL *program* states
facts, classifications, exclusions, and relations; a *query* asks what those
statements support. The legacy ground query returns `yes`, `no` or
`unknown`, with a method and completeness record. It stops at the first
proof and returns at most one supporting claim. An inconsistent program
can therefore support unrelated conclusions. The [checked atomic operation](docs/database-answers.md)
checks for conflicts before giving ordinary answers. The implementation is OCaml.
A frozen JavaScript engine under `engine/` is kept only as a regression oracle
(see "The frozen reference" below).

The guiding constraint, from the README and CLAUDE.md: **never quietly turn TFL
into a differently spelled Prolog or Datalog.** Every extension must have its
own defined semantics, preserve existing verdicts, and name its contribution in
proof output.

## The shape of the system

Two installed executables sit on top of one library:

- **`tfl`** (`bin/tfl_command.ml`) — the human command line with `check`, `query`, `ask`,
  `describe`, `render`, and an interactive `repl`, over UTF-8 `.tfl` files, with
  caret-marked source diagnostics. Add `--json` for a stable machine record.
- **`logibra-engine`** (`bin/tfl_cli.ml`) — a long-lived JSON-lines process: one request
  object per line of stdin, one reply object per line of stdout. This is the
  stable local process boundary for future embedding clients; Phase 34 defines those
  clients instead of assuming a packaging language in advance.

Both link the **`tfl` library** (`lib/tfl/`), the language kernel, plus small
support libraries in `bin/` for JSON encoding and terminal editing. A separate
**`tfl_verify`** library (`lib/verify/`) is a thin pipeline-facing wrapper used
by the `check` JSON command.

Nothing in the shipped executables makes a network call or spawns a process. The current
opam source package selects Dune, `yojson`, `digestif` and `eqaf` beyond the compiler and OCaml base
libraries. Phase 38 separately requires precompiled end-user release artifacts whose users
do not need to install OCaml, opam, or Dune.

## The kernel: `lib/tfl/` module by module

The modules are grouped by responsibility, starting with the data types.
Numbers in parentheses refer to the original port steps.

**Data and positions (leaves, no engine dependencies)**

- **`ast.ml`** — the abstract syntax tree for the plus/minus notation: signs
  (`Plus | Minus | Wild`), terms (`Atom`, `Neg`, `Compound`, `Rel`, `PropTerm`),
  and propositions. The AST stores a sign variant; typographic-vs-ASCII spelling
  is the printer's job, not the tree's.
- **`source.ml`** *(has `.mli`)* — source positions and spans shared by the
  parser, compiler, runtime, and interfaces. Offsets and columns count **Unicode
  code points, never UTF-8 bytes**; spans are half-open (`start_pos` included,
  `end_pos` is the first position after the construct).

**Notation (1.3)**

- **`notation.ml`** — the tokenizer, parser, and printer. `tokenize` runs first
  and on its own, so a failure there is *lexical* by construction; the parser
  then consumes the token array, so its failures are *syntactic*. The printer
  produces the canonical spelling. Divergences from the JS reference are the
  recorded port-language decisions (ASCII-only bare-name letters; code-point
  error positions).

**Inference core (1.4–1.6)**

- **`infer.ml`** — canonical form (equality up to commutativity, associativity,
  double negation, and wild quantity), fragment validation, identity keys, node
  counts, the contradictory `EN` and immediate inferences (obversion `IN`, contraposition, the
  `It` tautology), and net-sign occurrence analysis. Canonical form is
  level-less: quantity levels live only on raw propositions.
- **`rules.ml`** — the mediate rewrite rules: term substitution at an occurrence
  path, `DON` (dictum de omni), `Simp`, and `Add`. Every result is canonical.
- **`relational.ml`** — the relational layer: orientations, the passive
  transformation with its symmetry guard, and pronominalization (Skolemization
  for indirect proof).

**Search and decision (1.5, 1.8)**

- **`derive.ml`** — proof search. `saturate` is the shared forward-chaining core:
  it seeds a board with facts and tautologies, applies unary and binary
  rules with line thresholds and a formula size cap, and extracts ancestry
  into a proof. Line order
  is deterministic. The differential harness compares whole proofs and
  checks intentional witness-scope differences separately. Search uses a work budget measured in
  term-node visits (`consume_work` / `Work_limit_exceeded`) so a wide-compound
  input cannot make candidate construction run unbounded between lines.
- **`decide.ml`** — the argument checker. A nonzero level anywhere first
  selects the numerical procedure, which can certify validity and abstain.
  For level-zero atomic arguments the P/Z closure checks for a clash or
  a model, joining witnesses to possible owners of names when necessary.
  Other arguments go through direct and indirect derivation, first for
  the goal and then for its denial. All four attempts share a work budget.

**Programs and rendering (1.7, 1.9)**

- **`program.ml`** — whole programs and their operations: `parse_program`, the
  `?` term query (`query_term_detailed`) and proposition query (`query_prop`),
  program consistency, the `?=` equivalence comparison, and the one-world
  statement model. This is where multi-line facts become an answerable program.
- **`atomic.ml`** records the compiled vocabulary for `ask`, checks
  admission and rechecks each P/Z model on the original formulas.
  **`answer_policy.ml`** orders the consistency and polarity checks,
  retains their evidence and classifies the result.
- **`atomic_replay.ml`** checks supplied refutations with implication
  reachability and checks model rows against the source formulas.
  [Replay](docs/database-answers.md#replaying-an-atomic-answer) uses
  the compiled occurrence list and its own budget.
- **`signed_terms.ml`** decides [Boolean unary constraints](docs/signed-terms.md)
  by partial assignment at each required individual and joins of name
  owners. The two directions of class equivalence share the vocabulary.
  **`signed_replay.ml`** checks models and case trees directly on the
  original syntax. `Tfl.Runtime.Signed` verifies each report before
  returning it and accepts reports for separate replay.
- **`existence_syntax.ml`** validates the [existence policies](docs/existence.md)
  and evaluates a supplied structure using the shared coordinate index.
  **`existence.ml`** generates ground obligations for each policy,
  replays all required branches and checks returned models on the
  original statements. The [public API](lib/tfl/existence.mli) requires
  a policy on every request.
- **`class_terms.ml`** holds the classes, intersections and region
  models shared by the [quantity systems](docs/quantities.md).
  **`counts.ml`** keeps the strongest bound for each pair of classes and
  for each compared difference, extracts the lines needed for an
  outcome and checks them without searching. **`numerical.ml`** and
  **`szabolcsi.ml`** only read [Murphree's](docs/numerical-terms.md) and
  Szabolcsi's statements into those bounds. **`proportions.ml`** has its
  own lines for shares, since a fraction of one class is no bound on
  another, and serves both Szabolcsi's fractions and Peterson.
- **`counting_decision.ml`** turns the checked numerical argument into
  [integer inequalities](docs/exact-counting.md#deciding-the-region-counts)
  for each consistency and entailment check. **`region_automaton.ml`**
  reads the counts in binary. The [evidence](lib/tfl/exact_counting.ml)
  gives region populations or closed sets of residual bounds. Replay
  recounts the original classes or checks every possible next digit.
- **`counted.ml`** reads [numerical relations](docs/numerical-relations.md)
  with the core tokenizer, term parser and polyadic role checks.
  **`counted_finite.ml`** uses the finite interpretation and rank
  enumeration to count participants in binding order.
  **`counted_rules.ml`** checks a chain of local transformations.
  **`counted_general.ml`** decides aligned blocks over arbitrary
  domains by keeping the possible joint truth values for each
  choice of class sizes. Each operation has its own evidence.
- **`modal.ml`** preserves the scope of necessity and possibility
  through reading, printing and denial. **`modal_tableau.ml`** checks
  [selected inferences](docs/modal-tfl.md#supported-mixtures) by
  expanding the premises and the denied goal on separate paths.
  Replay checks world and individual labels on each path.
  **`modal_model.ml`** evaluates the original claims directly in a
  supplied finite model and checks countermodels from open paths.
- **`relevance.ml`** checks [relevance](docs/relevance.md) for flat
  categorical arguments or statement labels. Each proof records
  the individual or valuation and the two source positions that
  close each branch. Replay checks those positions before judging
  premise use across the proof. A countermodel is checked directly
  against the original claims. Reports distinguish a limited search
  from exhaustion of the supported proofs.
- **`synthetic.ml`** implements the [eight synthetic profiles](docs/synthetic-tfl.md).
  Claim scope determines which occurrences can share a world. Counting
  and relevance use the same assignment of premise roles. Direct
  verification reconstructs those roles and all closure pairs,
  including the two object positions in the relational rule.
- **`moss.ml`** checks the [Moss source grammar](docs/moss.md),
  preserves the original argument and reads the generated TFL back
  through **`binary.ml`**. It selects oldest-first witness search
  in **`binary_tableau.ml`**. Declared comparisons add transitive
  closure and disable the ordinary small-model cutoff. Proof replay
  reconstructs those choices. Models must also pass direct evaluation
  of the source and a separate check of transitivity.
- **`render.ml`** — deterministic English readings of terms, propositions, and
  proofs. This module defines the English output, correcting several readings
  in the frozen reference. Verdicts are independent of the wording.

**The two public boundaries**

- **`safe.ml`** — the **total** public surface (`Tfl.Safe`). Everything hostile
  enters here: these functions never raise, always return a structured failure,
  and never run unboundedly. `guard` wraps every post-parse engine call and maps
  what the engine *should not* raise — `Infer.Engine_error` →
  `outside_fragment`, `Derive.Work_limit_exceeded` → `resource_limit`,
  everything else → `internal` — onto the failure taxonomy in
  `docs/engine-surface.md`. Failure *class* comes from *where* the exception was
  raised, never from message text.
- **`runtime.ml`** *(has `.mli`)* — the stable production API (`Tfl.Runtime`).
  It compiles a whole program, guards engine calls through `Safe.guard`
  and exposes the method and completeness of each logical result.
  Queries can lack support. An atomic consistency result can rely on
  an internal model without returning it. See the
  [evidence table](docs/ordinary-tfl.md#procedures-and-guarantees).

**File loading**

- **`source_file.ml`** *(has `.mli`)* — the `.tfl` loader and its diagnostics.
  It enforces the `.tfl` suffix, opens the path non-blocking and close-on-exec,
  verifies the target is a regular file **both before and after opening** (the
  second check closes the type-check/open race for a swapped FIFO or device),
  reads to the program-source byte cap, validates UTF-8, and compiles through
  `Runtime.compile`, carrying source spans into every diagnostic.

- **[`modules.ml`](lib/tfl/modules.ml)** exposes immutable
  [multi-file snapshots](docs/modules.md) and checks rule evidence
  with the original source records. `module_graph.ml` and the POSIX
  `module_open.c` binding resolve only explicit imports beneath the
  project root. `module_link.ml` qualifies visible names and maps
  diagnostics back into their written fields. Queries and replay
  share `Rule_engine.evaluate` with the single-program rule API.
- **[`project_manifest.ml`](lib/tfl/project_manifest.ml)** checks the
  [project contract](docs/projects.md) with locations on the original JSON.
  [`project_build.ml`](lib/tfl/project_build.ml) uses the same root descriptor
  for the manifest, module graph and declared data. It hashes the checked
  source bytes, binary data and build options with the compiler identity
  generated by [`compiler_stamp.ml`](tools/compiler_stamp.ml).

## The executables: `bin/`

- **`tfl_cli.ml`** (`logibra-engine`) — reads one request line at a time with a byte cap
  applied *before* JSON parsing (so an oversized line is refused without
  allocating it), dispatches the `cmd` field to a command table, and **never
  crashes or exits non-zero on bad input** — every failure is a JSON reply. An
  oversized line is drained so the stream stays synchronized for the next
  request.
- **`tfl_command.ml`** (`tfl`) — the human command. It escapes terminal control
  characters, bidirectional marks, and zero-width formatting in every
  interpolated field (paths, names, English), so a hostile filename cannot clear
  the terminal or forge a diagnostic line. Renders both human text (with caret
  ranges) and, under `--json`, a `tfl-cli-0.1` record.
- **`command_status.ml`** / **`runtime_json.ml`** (library `tfl_cli_support`) —
  shared exit-status mapping and JSON encoders for runtime records, used by both
  executables.
- **`repl_input.ml`** (library `tfl_repl_support`) — the REPL's optional
  in-memory line editor with history, kept private to the human command so the
  `logibra-engine` process boundary never acquires an interactive-terminal component. It
  falls back to a bounded plain reader on pipes and dumb terminals.

## `lib/verify/`

- **`tfl_verify.ml`** — one call, `check ~premises ~conclusion` on plain
  strings, returning one total result record and JSON in both directions. It is
  the surface the `check` command and the legacy translation pipeline use. It
  preserves the **`Unknown` ≠ `Invalid`** contract: `Invalid` is exact and comes
  only from a level-0 P/Z countermodel. `Unknown` covers incomplete proof
  search and numerical abstention.

## Key flows

### 1. `tfl query knowledge.tfl '±Socrates*+Mortal'`

1. `tfl_command.main` parses argv, extracts `--json`, dispatches to `run_query`.
2. `Source_file.load` opens and validates the file (suffix, regular-file checks,
   byte cap, UTF-8), then `Runtime.compile` turns the text into a
   `Runtime.program` with per-statement source spans.
3. `Runtime.query program source` parses the query proposition through
   `Safe.parse_located`, then runs `Program.query_prop`, which calls
   `Decide.check_argument`. For this level-zero atomic query P/Z looks for
   an inconsistency with the denial. If that fails, the program checks
   the opposite direction with the remaining budget.
4. `Runtime` wraps the result with a verdict, method name, completeness, and
   any supporting evidence. `tfl_command` prints it as human text (with `Render`'s English)
   or a `tfl-cli-0.1` JSON record, and exits with the status code for the
   verdict.

### 2. `{"cmd":"query","program":"…","query":"…"}` through `logibra-engine`

`tfl_cli` reads the bounded request line, parses JSON, looks up `query` in its
command table, and calls the same `Runtime.query`. The difference from flow 1 is
only the boundary: input is a JSON field rather than a file, output is a single
JSON reply, and a malformed line becomes an `error` reply instead of a crash.
Both interfaces use the same decision procedure for the same inputs.

### 3. The hostile-input path

Any untrusted proposition or program reaches the engine only through `Tfl.Safe`
or `Tfl.Runtime`, never the low-level modules directly. `Safe.guard` /
`Runtime`'s internal guards convert every engine refusal into a typed failure
(`lexical`, `syntactic`, `outside_fragment`, `resource_limit`, `internal`) with
a source span. The size, nesting, premise-count, and work budgets that bound
this path are listed in `SECURITY.md`.

## The frozen reference and correctness gates

`engine/` holds the original JavaScript engine. **It is frozen**: production
OCaml never executes it, and no new language feature is added there. It exists
so the OCaml port can be checked against it:

- **Differential gate** (`test/test_differential.ml`) — 884,000 generated inputs
  plus the reference corpus, comparing whole verdicts and proofs against the JS
  engine through a Node shim. Run with `-mass`. Add `-seed N` using the
  printed seed to replay a generated run.
- **Oracle gate** (`test/test_oracle.ml`, `engine/oracle.js`) — the categorical
  core against a finite-model oracle, plus rule-step, relational, passive,
  indirect-proof, and statement-model fuzz suites. Run with `-n 20000`.
- **Exhaustive unary reference** (`test/atomic_reference.ml`) checks
  level-zero arguments and consistency independently of both engines.
  It enumerates through the [proved bound](docs/core-language.md#small-model-bound-for-unary-literals)
  or reports a refusal. Run `test/test_atomic_reference.exe` for its literal
  controls and `test/test_boolean_reference.exe` for signed intersections,
  whole-term complements and the compound rules.
- **Conformance** (`test/test_conformance.ml`) — the language-neutral
  `data/conformance/core-0.1.json` corpus.
- **Robustness** (`test/test_safe.ml`) — the total `Safe` API under adversarial
  input and the work/size caps.
- **Process boundaries** (`test/test_cli.ml`, `test/test_tfl_command.ml`) — the
  `logibra-engine` and `tfl` executables driven as real processes.

A changed verdict is never silent: it requires an explicit language decision,
documentation, focused regressions, and both long gates (see CLAUDE.md's
semantic bar).

## Decisions and constraints worth knowing

- **The frozen JS engine is a regression reference.** A semantic counterexample
  takes precedence over agreement. Document and test each intentional divergence.
  `Render` defines the English readings.
- **`Unknown` is a first-class result, not a failure.** Relational search is
  incomplete, and the numerical layer cannot decide invalidity in general; both
  return `Unknown` rather than a wrong verdict.
- **The low-level modules do not promise hostile-input isolation.** Bounds live
  at the `Safe` / `Runtime` / `source_file` / CLI boundaries; trusted OCaml
  callers may use the kernel directly.
- **Code-point positions, not bytes.** Diagnostic locations count Unicode code
  points; they equal the JS reference's UTF-16 indices on all BMP input, which
  is all the differential corpus generates.
- **The `Cohttp`/`Lwt`/TLS graph is test-and-development only.** It exists for
  the retained legacy OpenRouter translation client under `translate/` and is
  excluded from a normal install by CI.

## Legacy and provenance

`translate/`, `router/`, `bench/`, `analysis/`, and much of `data/` and `docs/`
are artifacts of the former regulatory-verification research system. They are
retained for provenance — `LOG.md` records why — and are **not** selectable
work. `$next` and the active roadmap live entirely in `PLAN.md`.

The root `HOROS-PHASE-5-HANDS-ON.html` symlink preserves existing bookmarks
and browser progress for the archived Phase 5 guide. Its command examples reflect
the original snapshot. Use the [README](README.md) for current commands.

## Where things stand

Phases 1–5 are complete (the language kernel, the total runtime, the `.tfl`
file and human command, the interactive shell, and source-span diagnostics).
Phase 6 addresses known inference errors and defines the first semantic contract.
See [the roadmap](PLAN.md) for the current step and execution order.
