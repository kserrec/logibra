# Phase 7 review

Reviewed the work from `54d24b7` through `fb5a999` on 2026-12-20.
The starting inventory had 113 paths, including six generated graph files.

## Coverage

- Traced the statement table, binary compiler, search, countermodels,
  proof replay, scoped references, polyadic operations, finite
  interpretation and query substitution. Followed the shared guards,
  the printer and the inference comparison that reached its CPU limit.
- Sampled the surrounding signed and ground operations, declaration and
  catalog handling, program parsing, command dispatch, related tests and
  examples. Checked their integration through installed operations.
  The earlier [signed](test-audit-signed.md), [declaration](test-audit-declarations.md),
  [binding](test-audit-bindings.md) and [ground](test-audit-ground.md)
  reviews cover those individual steps.
- Used the roadmap, history and language documents for contracts. The
  generated graph is navigation data. The frozen engine supplied the
  compatibility comparison. This pass did not re-audit the translation
  client, private material, dotenv files or the separate environment
  fixture suite. Later roadmap work stays unstarted.

## Correctness

An argument exceeding 4,096 term occurrences used to report an
8,000,000-unit inference search. Structural checks raised the exception
reserved for spent search work. The same mistake affected the number of
points, branch depth, expanded tuple bytes and three statement-table
bounds. Each now names the resource that ran out and preserves the
`Resource_limit` class. A lowered work budget still reports the actual
allowance. [Boundary tests](../test/test_resource_limits.ml) include
32 and 33 disjoint witnesses, both sides of the term cap, and a
substitution that fits the aggregate limit but exceeds the single-source
limit. The numerical limits and decision rules are unchanged.

[The independent model check](../test/test_relation_census.ml) addresses
a risk of replaying a proof with the same rules used to produce it.
The premise `-(-a*)+b*` forces every individual to be a or b. Explicit
identity or difference then forces one or two individuals. Up to
renumbering there are 8 and 1,024 assignments respectively to one class
and two ordered binary relations. The test assigns the bits directly,
evaluates the written examples with separate predicates and checks both
sides of each answer. It also reads each returned model in its own
numbering, including the model for the premises alone.

The permanent seeded sample runs 3,072 solver comparisons. A separate
full product of those example lists covered 3,888 scoped arguments in
both the tableau and finite procedures and 3,456 triples in both the
binary and conditional procedures. A further check used three distinct
names covering the domain, one class and one relation. It checked all
1,331 triples from eleven examples against 4,096 assignments. All
16,019 comparisons agreed without a resource refusal. This only
establishes agreement for those examples and sizes. Larger domains still
depend on the [finite bound argument](quantified-relations.md#finite-bound).

## Test audit

[The project rules](../CLAUDE.md) say “Tests protect concrete threats”
and “New features require their own independent semantics and tests.”
Each experiment changed one behavior in an isolated source copy. The
runner required exactly one target, restored the file, compared hashes
and reran the focused test before the next experiment. The faults below
are deliberate changes to the implementation. A surviving fault showed
a gap in the test that was run.

| Faults exercised | First result | Protection |
|---|---|---|
| Drop source comparisons in four verifiers, or compare only the meaning and span in two | 6 survived | Replay the exact source first, then change the premise or the goal separately, keeping the same span |
| Ignore the split rule, owner key, point bounds, extra or missing owners, sort before checking, discard unknown owners, or reject every premise-free two-owner report | 8 survived | Replay the valid report and challenge the branch label and owner list independently |
| Admit one relation at two arities | 1 survived | Reject both source orders even with an empty tuple set |
| Change a universal shared object to an existential, lose the sign on a self-reference, or change finite universal evaluation | 3 survived | Independent truth and witness checks |
| Stop validating a name as soon as it requires quotes | 1 survived | Check malformed suffixes after ASCII and multibyte prefixes, including their exact positions |
| Skip closed finite replay, late universal obligations, projection reversal, statement row identity, the visit limit or part of a shared matrix. Alter the conditional guard or edge direction, or hide every role | 9 caught | Existing focused tests and the new limit tests |
| Eight seeded spot checks of roles, tuple ownership, statement models and mask eligibility, late universals, statement polarity, projection and binder escape | 8 caught | Ground, statement, binary, polyadic and scoped tests |

The tests retained every existing assertion. Fresh reviews prompted the
same-span examples, separate checks for reordered and extra owners, and
the positive control for two owners. The independent evaluator and the
installation check have separate purposes. The latter compiles a
[consumer](../test/installed/consumer.ml) outside the checkout with
only `logibra.tfl` declared. Hiding the isolated installation made
that build fail with a missing library. The consumer exercises all
operations in `Runtime.Signed` and `Runtime.Ground`, statement and
relational reasoning, projections and finite evaluation.

## Resource use and security

- A binary branch repeatedly measured and indexed the name list, then
  searched assigned owners linearly. At a fixed one-million-unit budget,
  a local 1,800-name case took 4.525 CPU seconds. Keeping the unassigned
  suffix and indexing owners brought the same refusal to 0.034 seconds.
  Replay validates the ordered owner list before indexing it. This is
  local library hardening. There is no public network endpoint.
- Three intermediate suite runs under concurrent load hit the existing
  one-second assertion for short compound comparisons. Direct repetitions
  crossed the threshold in 8/8 baseline and 4/8 reviewed runs. The
  refusal itself was correct. Of 3,276 CPU samples, 1,948 included
  `Notation.is_bare_name`. Repeated printing decoded each name into
  a fresh array and copied strings for empty suffixes. Printing now
  validates all code points once and omits the empty copies. Allocation
  on the first argument fell from 557.51 to 205.76 MiB per call.
  Twelve subsequent calls took 0.555–0.594 CPU seconds apiece. The
  one-second assertion remains in force. Times describe this host.
- Original and revised printer results matched byte for byte on 75,548
  inputs, including every two-byte string, 10,000 generated byte strings
  and 12 explicit cases. Outcomes included the exact parse error or the
  printed terms, singular suffixes and levels.
- The credential-pattern scan across 175 commits found one notation
  example. The [security log](../SECURITY.md#audit-history) records
  the scope. All 74 installed versions in the test switch matched the
  lock. None matched the affected ranges in the 42-entry
  [OCaml security advisory snapshot](https://github.com/ocaml/security-advisories).
  The upstream advisory directory identifiers matched the earlier
  snapshot. The CI token remains read-only and both actions are pinned.
  No new package is required.

## Refactoring and compatibility

String and scoped arguments share the loop that reserves query bytes
and reads premises in order. Binary and higher-arity bindings share a
ground-source size check. Finite projections keep their separate
diagnostics. Search and replay retain independent model checks.
The comparison matched 786 serialized outcome fingerprints and 50
additional input-boundary results. The documented operations and proof
formats are preserved. Direct users of the low-level modules should
note the internal `Binary_tableau.state` representation change and the
removal of the misleading `Binary_form.limit` helper.

## Verification

OCaml 4.14.5 and Dune 3.25.0 ran in a separate development switch.
Each suite run forced the permitted executables. The initial runs had
57 OCaml executables. Adding `test_resource_limits` and
`test_relation_census` brought the count to 59. The environment fixture
suite `test_env` was excluded each time. The JavaScript unit suite
had 201 passing tests on each completed run.

| Build | OCaml elapsed seconds | JavaScript elapsed seconds |
|---|---|---|
| Original | 106.5, 113.0, 159.7 | 52.6, 67.3, 94.9 |
| Before printer correction | 232.1, 208.3, 319.4 | Stopped at the OCaml timing failure |
| Final | 296.5, 205.9, 224.3 | 142.6, 108.5, 105.3 |

Concurrent workloads varied. These times record the runs and should
not be interpreted as a benchmark. In a separate alternating check of
unchanged binaries under load, the short-compound CPU assertion failed
in 12 of 12 original and 10 of 12 intermediate safety-suite runs.
The final safety executable passed 12 of 12 further runs. All 36
deliberate changes on the final build produced a test failure and all
36 restored controls passed.

The temporary installation matched the earlier outputs for 198 file
commands, 16 interactive sessions and 108 engine requests. The additional
installed checks covered 26 signed cases across three interfaces, 665
malformed signed requests with recovery, 432 named-query requests and
650 declaration requests. The external OCaml consumer passed locally.
The hosted CI workflow itself was not run.

Two mass comparisons with the frozen engine passed all 18 groups,
884,000 generated cases each, at seeds 176734127 and 377959688.
Each made 2,374 corpus checks on 604 distinct strings with zero
disagreements. The harness still checks the five documented singleton
differences and their controls separately. The final run replayed two
generated witness-scope differences and confirmed four joint singleton
proofs. It took 1,573.4 seconds including the build.

Both OCaml oracle runs passed all seven groups at 20,000 iterations
each. The final run took 2,177.8 seconds in the oracle. It checked
85,731 rule steps, 1,805 relational proofs, 21,127 passive equivalences
and 3,912 indirect refutations. Of the latter, 242 used sampling.
The categorical check exceeded its full enumeration cap in 956 cases
and still checked through size four. The two-object suite checked all
3,642 refutations exhaustively through size two. No oracle group
reported a failure.

The frozen JavaScript oracle completed six groups at 20,000 iterations
each with zero failures. It checked 84,548 rule steps, 1,452 relational
proofs, 20,705 passive equivalences, 3,503 indirect refutations and
83,584 statement evaluations. The frozen engine sources were unchanged.
