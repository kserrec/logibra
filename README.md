# Term Logibra

Logibra is an in-development, proof-producing logic programming language based on Term
Functor Logic (TFL), implemented in OCaml.

[Run the offline examples](examples/README.md) from a built checkout.
Start with the question of whether Ada kept the same book she chose.

```sh
opam exec -- dune exec examples/tour.exe -- scope
```

The [complete offline check](examples/README.md#run-the-offline-checks)
also exercises imports, sessions, saved answers and proof replay.

The project is being rebuilt around the language that was already hiding inside the former
TFL-Verify research system. The existing engine can parse TFL, decide supported fragments,
run multi-line programs, answer ground proposition and term queries, check consistency,
compare propositions for equivalence, and return proofs or certificates. The new work is to
turn that kernel into a complete language product: `.tfl` files, a human command line, a
REPL, answer variables, a defined rule and recursion layer, modules, diagnostics,
provenance, debugging, data interfaces, editor support, packaging, and real application
comparisons.

**Current status.** Phases 1 through 5 shipped as development features. The inherited core has a
[normative language reference](docs/core-language.md), a 26-case executable conformance
corpus, and a [total public runtime](docs/runtime-api.md) that compiles whole programs and
exposes the operations through OCaml and JSON-lines interfaces. The installable
[`tfl` command](docs/command-line.md) now checks UTF-8 `.tfl` files, runs ground and term
queries, renders propositions, and keeps one compiled file available in an interactive
shell with query, description, consistency, equivalence, and safe reload operations. Tokens,
compiled statements, file-backed entries, and query failures now carry half-open Unicode
code-point spans; human diagnostics show the offending source and caret range, while JSON
retains the same structured span and failure class.

[Format a source file](docs/command-line.md#format) or check unsaved
edits with the optional [language server](docs/editor.md).

[Import typed CSV or JSON records](docs/data-import.md) and keep a
compiled session in OCaml or over the [versioned JSON protocol](docs/embedding.md).
The [roster example](examples/import_roster.py) follows a verified
membership proof back to the original row and field.

Phase 6 addressed [known inference errors](PLAN.md#findings-at-the-review-commit).
The [source and capability table](docs/ordinary-tfl.md) records the
meaning and limits of each operation. The level-zero categorical checker now
[checks joint assignments](docs/core-language.md#81-atomic-categorical-pz-decision)
when several witnesses must choose among the same named individuals.
It reports a resource error if the search exceeds its work limit.
The legacy ground query stops at the first proof. A contradiction can
support an unrelated conclusion. On the level-zero unary subset, use
[`tfl ask`](docs/database-answers.md) to check consistency first.
It returns a conflict on inconsistent premises and keeps both sides'
evidence for a consistent program. Every atom must occur in the program.
Machine output includes the source statements used as premises.
OCaml callers can [check the evidence](docs/database-answers.md#replaying-an-atomic-answer)
against a fresh compilation. For intersections and complements, use
[`signed-ask`](docs/command-line.md#signed-class-commands). The signed
commands also check whole programs for contradictions and compare two
propositions under the same class interpretation.
Programs can also [declare names](docs/declarations.md) before asserting
anything about them. With `@object Ada*` and `@term Reader` on separate
lines, asking `±Ada*+Reader` gives `open`. Adding `±Ada*−Reader` gives `no`.
The [typed ground operation](docs/runtime-api.md#named-ground-relations)
also checks fixed binary facts, aliases, explicit negative tuples and
[queries over several conditions](docs/filters.md).

[Save and replay an answer](docs/evidence.md) with `tfl evidence` and
`tfl replay`. A full record contains all source text, including comments.
The reader can check it on its own or require the original question and file.

Phase 7 adds [explicit OCaml operations](docs/ordinary-tfl.md#explicit-ocaml-operations)
for compound statements, quantified relations and local references.
The [reader argument](docs/scoped-proterms.md#reader-argument) shows
why Ada must have kept a book she chose even when no book can be named.
For giving, [query fixed participants](docs/polyadic.md#fixed-tuples)
or [specify a finite universe](docs/finite-universe.md). The result
records which interpretation applies. These operations are library APIs.
See the [roadmap](PLAN.md) for the limits and remaining work.
The former regulatory-verification product and proposed human study remain retired.

## When does a name supply a witness?

In ordinary TFL, `±a*+Reader` establishes `+Reader+Reader`. Under
the explicit [free-term policy](docs/existence.md#free-terms), add
`±a*+X` to establish that a counts as an existing witness. With
only the first premise the question stays open. The same
[OCaml interface](docs/runtime-api.md#alternative-existence-policies)
can require an inhabited class throughout a model or attach that
requirement to a single statement. Existing files and commands
keep the ordinary meaning.

## What do counts add?

If all but 11 M are P and at least 30 S are M, at least 19 S are P.
The [counted statements](docs/numerical-terms.md) of Murphree's
Numerical Term Logic derive that number with a proof that can be checked.
A question the rules cannot settle is reported as not derived, which is
different from a model showing that it fails. This is an OCaml interface.

For an [exact answer](docs/exact-counting.md#asking-and-replaying),
`Tfl.Numerical.Exact.ask` checks what holds in all models. If at most
two applicants lack a badge and at most three lack a diploma, at most
five lack one or both. The rules leave that inference unresolved.
The exact operation proves five and returns a countermodel at four.

Published systems disagree about quantities. “+3S+P” is at least three
for Murphree and more than three for Szabolcsi. “All S are P”
gives “most S are P” for Peterson, who presupposes that S exists, and
not for the others. The [comparison](docs/quantities.md) lists the
differences, and each request selects its system. “Many” has no
default value. For finite models, [Tfl.Szabolcsi.Exact](docs/exact-counting.md#comparing-two-counts)
decides counts and comparisons. [Tfl.Proportions.Exact](docs/exact-counting.md#asking-about-fractions)
decides fractions and Peterson's quantities. All three exact operations
return evidence you can check against the original question and premises.

[Numerical relations](docs/numerical-relations.md#general-decisions)
let you count teachers, books and students in one statement. If a
teacher gave exactly two books to at least one student each, did
some teacher give three or more? The answer is open in general.
There might be another teacher. On a domain of two individuals
there cannot be three distinct books. The OCaml guide compares
both decisions with a checked derivation.

[Modal TFL](docs/modal-tfl.md) distinguishes “in every possible world
some student passes” from “one student passes in every possible world”.
Ada could pass in one world and Ben in the other. The OCaml
[proof example](docs/modal-tfl.md#running-and-replaying-a-proof)
shows how to check a proof or a countermodel for a supported argument.

[Relevance TFL](docs/relevance.md#checking-an-argument) asks which
premises a proof actually uses. Give the same premise twice and
either copy may help prove the conclusion. Does any single proof
use both? The OCaml example shows how to check this and how to tell
when a limited search leaves the question open.

[Synthetic TFL](docs/synthetic-tfl.md#running-and-replaying-the-example)
combines counting, modality and premise use. Suppose at least five
people qualify for a rule with at most two exceptions. How many
must satisfy the rule in a single possible world? The OCaml example
proves a lower bound of three and traces all six branches of the
proof back to their premises.

The [Moss example](docs/moss.md#try-an-argument) translates a question
into TFL and checks the evidence. Every giraffe is taller than every
gnu. Some gnu is taller than every lion, and some lion is taller than
a zebra. Must every giraffe be taller than some zebra? Run the example
to see what changes when you declare that the relation is transitive.

```bash
opam exec -- dune exec examples/moss.exe
```

## Follow a proof across files

The [reading club](docs/modules.md) declares Ada in one file, derives
membership in a second and checks eligibility in a third. Run the example
to see the rules and source lines behind the answer and replay the
evidence after reloading the project.

```bash
opam exec -- dune exec examples/reading_club.exe
```

Check the [project manifest](docs/projects.md) or print the linked program
and its fingerprint from this checkout.

```bash
opam exec -- dune exec tfl -- check examples/reading_club/logibra.json
opam exec -- dune exec tfl -- build --json examples/reading_club/logibra.json
```

In OCaml, `Tfl.Modules.build` returns the checked snapshot for questions
and proof replay. Single-file commands continue to ignore nearby manifests.

## Ask which named people are Readers

In the development checkout, run the [offline example](examples/readers.tfl).

```bash
opam exec -- dune exec tfl -- signed-find examples/readers.tfl '±?who+Reader'
```

Ada is a Reader, Ben is explicitly excluded, and Cal's membership
is open. The existential statement supplies no fourth name. The
[walkthrough](docs/command-line.md#named-query-example) shows how
to check non-Staff Readers, inspect each proof or countermodel and
tell which names remain unchecked after a limit.
Use [`why` and `why-not`](docs/explanations.md) to follow each binding
back to its premises, inspect rule applications or see how choosing
one book and keeping another changes the answer.

```bash
opam exec -- dune exec tfl -- why-not examples/readers.tfl '±?who+Reader'
```

## Test a program

Run [versioned assertions](docs/program-tests.md) against a separate
file of facts. This example checks the three named answers, consistency,
an unsupported question and a deliberately limited search.

```sh
opam exec -- dune exec tfl -- test examples/readers.tfl examples/readers.test.jsonl
```

The [saved reader example](docs/program-tests.md#answer-and-evidence-snapshots)
also checks that each answer still has the same verifiable evidence.

## Which non-staff readers read a named book?

Run the [reading-list example](docs/filters.md#run-the-example) from the checkout.

```bash
opam exec -- dune exec examples/reading_list.exe
```

It checks all nine assignments of reader and book. Keeping only the
reader column returns Ada once. The evidence retains Blue and Gold
and shows which facts support each answer.

## Inspect a disputed fact

Use [the support command](docs/command-line.md#support) on the
[disputed example](examples/disputed.tfl). These queries deliberately
exit with status 5.

```bash
opam exec -- dune exec tfl -- support examples/disputed.tfl '±a*+Reader'
opam exec -- dune exec tfl -- support examples/disputed.tfl '{"constraints":[["±?who+Reader","±?who−Reader"]]}'
```

The first prints `both`. Lines 1 and 4 support the question and line 2
opposes it. The second reports one violation at a. Under this operation
Book(b) still has support and Book(a) has neither sign. Classical `ask`
reports the premise conflict even for the unrelated book question.

The [named rule API](docs/rules.md) also supports recursive rules,
including reachability through cycles. Rules are separate inputs.
Inspect [the rule plan](docs/rules.md#inspecting-a-rule-plan) to see
which rules run together and how many assignments each can try.
Use [the support profile](docs/support.md) when you need to retain
independent proofs for disputed facts.

## What TFL is intended to provide

TFL programs state classifications, exclusions, facts, relations, and rules. Queries ask
what those statements support. The language is open-world: failure to prove something is
not automatically proof that it is false. Results will distinguish positive support,
negative support, support for both sides, lack of support for either side, and an incomplete
search. Supported answers will retain their formal proof and source provenance.

The project will not quietly turn TFL into a differently spelled Prolog or Datalog. Any
query-variable or recursive-rule layer must have defined semantics, must preserve existing
core behavior, and must identify its contribution in proof output. Practical value is also
not assumed: the roadmap ends with concrete comparative applications that record where TFL
is uniquely useful, merely competitive, or worse.

## Compare programs

The [comparative trials](bench/trials/README.md) run the same changes
against Racket Datalog for classification and recursive routes, and
against an integer optimizer for an applicant eligibility bound.
The report includes input sizes, checks, explanations and timings.
You can [verify the recorded comparisons](bench/trials/README.md)
without installing the other tools.

The [extended assessment](bench/compare/README.md) covers business-rule
changes, explanations, implementation effort and scale. It includes
stronger alternatives, unsuccessful runs and offline evidence checks.

## Existing correctness evidence

The [historical comparison](docs/differential-report.md) tested the OCaml kernel
against the frozen JavaScript reference on 884,000 generated inputs plus the
reference corpus. Its categorical core is also checked against a finite-model
oracle and a 62-case literature audit, and its total guarded API has survived 102,000
adversarial inputs.

Those results are strong evidence for the implementation behavior they cover, not a claim
of formal verification. The shared oracle does not model TFL quantity levels, relational
search is incomplete and may return `Unknown`, and the numerical layer can certify some
valid arguments but cannot decide invalidity in general. These limits remain explicit in
the new language contract.

## Current installation status

Logibra has not published a versioned end-user release yet. The current package is a
source/development package installed through an opam switch, so working on this checkout
requires opam, OCaml, and Dune. That is not the version-1 distribution contract: the release
roadmap requires precompiled `tfl` and `logibra-engine` commands that do not require an end user to
install OCaml, opam, Dune, or another language toolchain first.

## Build and test from source

The project requires [opam](https://opam.ocaml.org/) with OCaml 4.14.5. The supported
compiler range is the security-fixed 4.14 line (`>=4.14.5` and `<5.0`). Node 18 or newer
is required only for development-time differential tests against the frozen JavaScript
reference.

If you need a dedicated switch, create it once and activate it in your shell.
The switch name is a local label. The locked compiler is OCaml 4.14.5.

```bash
opam switch create logibra-4.14.4 ocaml-base-compiler.4.14.5
eval "$(opam env --switch=logibra-4.14.4 --set-switch)"
```

From the repository root, build and test in the selected switch.

```bash
opam install . --deps-only --with-test --locked
opam exec -- dune build
opam exec -- dune test
```

`--with-test` deliberately installs the larger offline test and retained legacy-translation
development graph. A normal Logibra package installation selects no Lwt, Cohttp, TLS, or
Mirage Crypto dependency; the shipped `tfl` and `logibra-engine` commands have no network client.

To install this checkout into the selected opam switch, then place that switch's command
directory on the current shell's `PATH`:

```bash
opam pin add logibra . --kind=path --no-action --yes
opam install logibra --locked --yes
eval "$(opam env)"
type -a tfl
tfl --help
logibra-engine --help
```

The first two commands are the current prerelease source-install mechanism. After the
environment activation, `tfl` and `logibra-engine` are the actual installed command names;
`opam exec --` and `dune exec` are development-environment launchers, not parts of either
public command name. Other tools also install a command called `tfl`. If multiple
paths appear, use `"$(opam var bin)/tfl"` to select this switch's command directly.
[Operational safety](docs/operational-safety.md) lists resource limits
and how to set a deadline or cancel a command, engine request or OCaml call.

For clients of the previous engine, see the [runtime migration](docs/runtime-api.md#upgrading-the-engine).

Save a program such as this as `knowledge.tfl`:

```text
±Socrates*+Man
−Man+Mortal
```

The human command works from any directory after installation:

```bash
tfl check knowledge.tfl
tfl ask knowledge.tfl '±Socrates*+Mortal'
tfl signed-ask knowledge.tfl '±Socrates*+(+Man+Mortal)'
tfl query knowledge.tfl '±Socrates*+Mortal'
tfl describe knowledge.tfl 'Socrates*'
tfl render '−Man+Mortal'
tfl repl knowledge.tfl
```

`ask` and `signed-ask` exit 0 for yes, 1 for no or open, and 5 for conflict. See
[input failures and other statuses](docs/command-line.md#exit-statuses).
Add `--json` to a one-shot command to request a stable `tfl-cli-0.1` machine record.
`tfl repl --json FILE.tfl` instead emits a `tfl-repl-0.1` JSON-lines session stream. The
separate `logibra-engine` executable remains the long-lived JSON-lines engine boundary. For example:

```bash
printf '%s\n' '{"cmd":"query","program":"+-Socrates*+Man\n-Man+Mortal","query":"+-Socrates*+Mortal"}' | logibra-engine
printf '%s\n' '{"cmd":"ask","program":"+-Socrates*+Man\n-Man+Mortal","query":"+-Socrates*+Mortal"}' | logibra-engine
```

## Repository layout

- `ARCHITECTURE.md` — the codebase map for a new owner: the kernel modules, how
  they layer, and the paths a query takes from input to verdict.
- `PLAN.md` — the authoritative language roadmap and acceptance checks.
- `docs/core-language.md` — the normative `core-0.1` syntax, semantics, result, and limits
  reference; `docs/port-spec.md` is its detailed mechanics appendix.
- `docs/runtime-api.md` — the total OCaml runtime and `logibra-runtime-0.1` JSON contract.
- `docs/command-line.md` — `.tfl` file, human command, REPL, JSON/session mode,
  diagnostic-location, and exit-status contracts.
- `data/conformance/core-0.1.json` — language-neutral normative examples checked by the
  test suite.
- `lib/tfl/` — syntax, inference, program, rendering, and safety kernel.
- `lib/verify/` — the current proof-trace verification API, retained as a foundation.
- `bin/` — the current JSON-lines process boundary.
- `test/` — unit, core conformance, literature, oracle, differential, and robustness
  suites.
- `engine/` — the frozen JavaScript reference inherited from the original implementation.
- `HOROS-PHASE-5-HANDS-ON.html` — a bookmark for the archived Phase 5 guide.
  Its examples use the historical command and package names. Use this README for installation.
- `translate/`, `router/`, `bench/`, `analysis/`, and much of `data/` and `docs/` — legacy
  research artifacts. They remain for provenance but are not active product tracks.

The project is MIT licensed.
