# Modules and imports in Term Logibra

The `modules-0.1` host language links a finite set of UTF-8 `.tfl` files
for the [named rule engine](rules.md). Use an absolute project root
and a relative entry path. Single-file programs, commands and JSON
retain their existing grammar. The [project manifest](projects.md)
records these choices for `tfl check`, `tfl build` and `Tfl.Modules.build`.

## A reading club

In `people.tfl` write

```text
@module People positive-rules-0.1
@export object Ada*
@export object Ben*
@export term Reader
@term Staff
±Ada*+Staff
−Staff+Reader
```

In `club/members.tfl` write

```text
@module Members positive-rules-0.1
@import People "../people.tfl"
@export term Member
@rule ±?who+People.Reader => ±?who+Member
```

In `club/main.tfl` write

```text
@module Main positive-rules-0.1
@import People "../people.tfl"
@import Members "members.tfl"
@term Eligible
@rule ±?who+Members.Member & ±?who+People.Reader => ±?who+Eligible
```

Ask `±People.Ada*+Eligible` in the entry module. Staff implies Reader,
the Members rule establishes membership and the Main rule establishes
eligibility. Both rules bind their own `?who`. For Ben the answer is
open. One model assigns both names to Ada. Another assigns Ben to a
second individual outside all four classes. This reasoning does not
presuppose that the names denote different individuals.

## File and graph contract

- Each nonempty source line after [core](core-language.md) comment
  removal and trimming is one construct. The first construct must be
  `@module Name profile`. Zero or more `@import Name "path.tfl"` lines
  follow it before any declarations, claims or rules. Directive fields
  require whitespace. Identities match `[A-Za-z][A-Za-z0-9_]*` exactly,
  case-sensitive. The requested and declared identities must agree.
- Use `acyclic-rules-0.1` or `positive-rules-0.1` throughout the graph.
  Require an exact match on every edge, including imports with no rules.
  Both use [named relations](named-relations.md) and signed level-zero
  classes. The first requires the acyclic admission checks, the second
  permits positive recursion. Neither admits another published calculus
  implicitly. Check the combined premises, rules and question.
- Resolve the entry from the root and each import from the importing
  file's directory. Paths use slash separators and a literal lowercase
  `.tfl` suffix. Normalize `.` and `..` lexically. Reject traversal above
  the root, absolute paths, empty components, backslashes, control
  characters and dotenv names. The root is caller-selected and trusted.
  Open components relative to directory descriptors, refusing symlinks
  beneath the root and nonregular sources. Never scan a directory or
  consult a search path, working directory or implicit extension.
- One normalized root-relative path has one module identity. Different
  reachable paths claiming the same identity are an error. Two direct
  imports using the same qualifier are ambiguous if paths differ and
  duplicates otherwise. Multiple routes through different modules to
  the same file share one instance. Reject cycles including self-imports.
  Visit dependencies depth first in written order, emit each once before
  its importer and preserve source order within each file.
- Report missing or inaccessible targets at the import with the target
  path, and syntax, profile, identity and binding errors in the original
  files. Spans are half-open Unicode code-point positions. Return one
  diagnostic and withhold the entire snapshot on failure.

## Names and rules

Declare each local symbol once, anywhere in the body. The private
forms are `@object Ada*`, `@term Reader` and `@relation Reads 2`.
For a public declaration write `@export object Ada*`,
`@export term Reader` or `@export relation Reads 2`. These have the
[declaration](declarations.md) semantics, including the reflexive
premises and fixed references. Only binary relations are admitted.
Terms and relation bases have separate namespaces. No implicit
declarations, aliases, wildcard imports or re-exports.

A bare or quoted name resolves locally. A direct import exposes only its
exports, written with a single dot and no intervening space, for example
`People.Ada*`, `People."book club"` or `Books.Reads₂₁`. A dot *inside*
quotes is part of a local name. The linked atom text is the owner's
identity, a dot and the normalized token text. Preserve the star bit
and final primes. This encoding is injective because the owner contains
no dot. Relation roles are interpreted on the base at arity two.
Unqualified words cannot capture imports. Ask in entry scope.

Each file contributes all its premises and rules to one theory. Privacy
limits source references. Private facts can imply exported facts and
private objects participate in the shared catalog. Proofs can expose
both. A rule occupies one line, beginning with `@rule`, followed by
one or more body fields separated by `&`, then `=>` and one head.
Separators inside quoted tokens are literal. Each field uses the
[named rule grammar](rules.md). Variables are local to a single rule,
including across files. A head cannot use a binding from another rule.
Ordinary statements and ground questions have no rule variables.

## Bounds and acceptance

Limit a graph to 128 files, 1,024 import edges, 1,048,576 total bytes,
10,000 physical lines and 65,536 bytes per line. Apply the existing
1,024 program entry and 1,024 rule field limits, byte and nesting
limits to linked inputs as well. The load, each question and each
replay have separate bounded work allowances. Exhaustion yields a
resource diagnostic without a partial answer. The remaining load
allowance limits how many bytes can reach the UTF-8 decoder. Rule
fields consume the shared field and byte allowances as names are
qualified. A limit can therefore take precedence over an error
farther into the input.

For the example, require two completed questions, one refused reference
to `People.Staff`, three rule scans per completed question and one copy
of People. Compare the results to explicitly written single-file
premises and rules. Check the two derivations and their original files,
the two distinct bindings, source edits and forged proof data. Repeat
from an unrelated working directory with conflicting ambient files.
Require identical evidence. Measure work, proof size and elapsed time
separately. Refuse a short budget and retry.

## Loading a snapshot

`Tfl.Modules.load ~root ~entry ()` returns an immutable snapshot or a
`Source_file.diagnostic`. `Modules.files` lists each module identity
and normalized path once, in link order. `Modules.profile` returns the
shared rule profile. A new load reads fresh input. An existing snapshot
performs no further file reads.

The descriptor-relative loader requires POSIX `openat`, directory opens,
no-follow support and positional reads. At the exact byte limit it
uses `pread` to check for another byte without advancing the descriptor.
It rejects unsupported platforms. Each relative path has at most
4,096 bytes before and after normalization and at most
128 normalized components. Loading does not lock files against concurrent
edits. The snapshot records the bytes actually read.

## Questions and replay

Run the [reading club](../examples/reading_club.ml) from the checkout.

```bash
opam exec -- dune exec examples/reading_club.exe
```

The example loads the three files above, asks both questions and
replays each answer after a fresh load. It prints the originating rule
and object declaration for each binding, then demonstrates the
private-name refusal. The example escapes control characters for
display. The evidence retains the original bytes.
To use the example from a different directory,
pass the absolute path to the reading_club source directory as the
executable's only argument.

Here is a minimal OCaml caller. Supply an absolute directory containing
`people.tfl` and `club/`. The question is a single ground expression in
entry scope, on one line of at most 65,536 bytes. Within that limit,
malformed UTF-8 takes precedence over the single-line check. A valid
multiline string gets a syntax diagnostic at the first newline.

```ocaml
let eligibility root =
  let module M = Tfl.Modules in
  let ( let* ) = Result.bind in
  let load () = M.load ~root ~entry:"club/main.tfl" () in
  let goal = "±People.Ada*+Eligible" in
  let* project = load () in
  let* report = M.ask project goal in
  let* fresh = load () in
  let* verified = M.verify fresh goal report.evidence in
  Ok (Tfl.Answer_policy.verdict report.evidence.proof.answer, verified)
```

The [OCaml interface](../lib/tfl/modules.mli) returns the original
[rule certificate](rules.md#asking-and-checking) and its source
information together. An answer can be yes, no, open or conflict.
A diagnostic is a separate outcome. Load, ask and verify each accept
`~max_work` up to eight million units. Ask and verify also accept
the rule engine's `~cancelled` callback.

- `provenance.sources` includes **the full contents of every reachable
  file**, including comments and private material. Treat evidence with
  the same care as the project itself. Paths in evidence are relative
  to the project root. The question carries the entry module identity
  and the path `<query>`.
- `premises` and `rules` correspond to the one-based numbers in the
  proof. A declaration records its exact name span and its premise
  number when it has one. Each rule retains its body fields and head.
- `groundings` identifies each application by round, rule and assignment.
  A binding points to the original object declaration's premise. A
  first producer receives the next premise number, starting just after
  the original premises. An alternative producer gets no new number.
  In this example membership is premise 9 and eligibility is premise 10.
  Both applications bind the variable to premise 1, Ada's declaration.
- In a round, only the earlier rounds' additions are available. For
  binary facts, `tuples` gives the original tuple premise numbers.
  Include previously added binary conclusions when looking up the
  auxiliary singleton constraints of the [ground checker](named-relations.md).
  These follow all active premises in tuple order. Branch assumptions
  and query assumptions are local to the checked obligation.

Replay rechecks the rule certificate against the linked snapshot
without repeating inference search. It reconstructs and compares the
source records including exact file bytes, paths, question, bindings
and spans. A valid load with changed comments can therefore make
verification return `Ok false`. A missing dependency during reload
returns a file diagnostic. Replay against the old snapshot continues
to check the old project.
