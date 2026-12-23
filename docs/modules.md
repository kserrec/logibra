# Modules and imports in Term Logibra

The `modules-0.1` host language links a finite set of UTF-8 `.tfl` files
for the [named rule engine](rules.md). Use an absolute project root
and a relative entry path. Single-file programs, commands and JSON
retain their existing grammar. Project manifests and commands are
separate work in Phase 27.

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
resource diagnostic without a partial answer.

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

The descriptor-relative loader requires POSIX `openat`, directory opens
and no-follow support. It rejects unsupported platforms. Each relative
path has at most 4,096 bytes before and after normalization and at most
128 normalized components. Loading does not lock files against concurrent
edits. The snapshot records the bytes actually read.
