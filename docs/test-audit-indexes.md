# Phase 32 review of rule plans and indexed replay

## Scope

Reviewed the Term Logibra changes from `17ecaae` through `22752d1`.
Read the changed rule engine, ground and signed replay implementations
and interfaces, the database benchmark and both new test suites
closely. Traced the rule schedule, binding products, source admission,
certificate dispatch and installed consumer. Checked the changed Dune
entries and documentation against those paths. The generated knowledge
graph was outside the correctness review.

[CLAUDE.md](../CLAUDE.md) calls for tests that protect against “a wrong
verdict, hidden incompleteness, changed proof, unsafe input,
nondeterministic build, or interface drift.” Here the important
distinction is between a false certificate, an exhausted verification
budget and a valid proof of a negative answer.

## Proof integrity

The engine constructs a fresh checker after each round's consistency
check. Only a model with the same list of unary premises can reuse the
index. A tuple changes only the edges. Adding a unary condition requires
direct replay. A refutation still uses its source tree. A plan has no
role as caller-supplied proof.

A separate OCaml consumer altered one field at a time on 12 original
certificates. The four cases ran in acyclic, recursive and incremental
modes. They covered aliases and two producers, contradictory premises,
a converse edge rule with a compound fact and a question with no rules.
Changes included removing names, duplicating owners, invalid indices,
altering tuples and keys, replacing a refutation, switching the two
directions, changing rounds and deleting applications. Both verifiers
returned false on all 1,262 altered certificates. The evidence checker
returned `Invalid` on each. Valid proofs still passed at their measured
verification cost. One unit less gave matching resource diagnostics.

A separate saved-record check used the chain, diamond and cycle.
For every change it kept the request and its identifier intact.
It changed tuple coordinates and orientation, rows, answer signs,
assignment indices, parents, alternatives, the profile or a round,
including substituting a previous round's model. All 837 altered
records returned `Invalid` with the original expected request. Each
original replayed and exported identically before and after the
changes. These finite checks do not enumerate every legal rule program
or every possible certificate.

## Testing the tests

Each temporary change ran separately in a source copy. Each run rebuilt
the affected tests, ran them, restored the original file and reran the
same tests before the next change. A detection required a successful
build followed by a failing test. The polarity change initially caused
a generic exception when the index rejected a valid witness. The model
test now names that rejection explicitly. The mutation sample covered
the [model index](../test/test_model_index.ml), [rule plans](../test/test_rule_plan.ml),
[engine](../test/test_rule_engine.ml) and [recursion](../test/test_rule_recursion.ml).
Other related suites were run without mutations.

| Deliberate changes | Detected before adding tests | Changes tried |
|---|---:|---:|
| Ignore tuple validation, reuse premises after a unary assumption or skip final or intermediate replay | 4 | 4 |
| Skip model validation on reuse, lose witness or polarity, mischarge a visit, skip compound validation or allow an extra row | 6 | 6 |
| Change strategy, totals, stable positions, component or variable order, budget handling or goal validation | 7 | 7 |
| Accept invalid reference proofs, unchecked final answers or unsupported unary evidence | 0 | 3 |
| Omit a required alternative, accept extra rounds or ignore verification limits | 0 | 3 |
| Miscount empty, constant or wide bindings or reverse stable inputs | 0 | 4 |
| Add a unit to the shared preparation cost after refactoring | 0 | 1 |
| Ignore either proof direction or its refutation result in ground replay | 0 | 4 |

The original focused suites caught 17 of the first 27 changes. After
the refactor, a 28th change exposed the shared accounting gap.
Independent review prompted four more checks. The first version of
the new test swapped both proof directions. Rejecting the first could
hide an unchecked second direction. With a declared object and class
but no fact linking them, an invalid refutation on only one side
could turn an open question into a positive or negative answer if
that check were removed. The real verifiers rejected both changes.
The revised test changes one side at a time and caught all four
additional mutations. The final combined run detected all 32 changes
and restored the original source files. The six focused suites passed three times
before the review (36 test groups in 1.08–2.11 seconds per run) and
three times afterward (39 groups in 1.00–1.13 seconds per run).

The earlier checks exercised the reference verifier only on valid
proofs. Existing rejection cases used the default checker. The plan
tests used nonempty products with one stable input per rule. They
could miss an incorrect count or reversed list. Comparing two paths
also cannot detect a shared accounting error.

The new tests exercise both verifiers, replay corrupted evidence
through the typed evidence API, and require valid recovery at the exact
verification boundary. The planner must distinguish zero bindings
from the one binding of a constant rule, preserve the positions of
multiple stable inputs, and count a representable large product
without enumerating it. The model tests pin the preparation and
visiting costs independently, including repeated premises and
multibyte names.

## Cost of the index

The [signed replay code](../lib/tfl/signed_replay.ml) shares the
preparation charge between both paths. Direct replay now counts the
premises once. Index construction maps an array instead of building an
intermediate list. The independent predicate checks and their order are
preserved. The change reduced allocation by 184 bytes for a 12-premise
index and by eight bytes for a one-premise index here.

A scratch consumer timed nine alternating pairs using OCaml process
CPU time and `Gc.allocated_bytes`. Each sample began after a major
collection. For each group of checks the direct path interpreted
the source each time. The indexed path built and validated one index,
then reused it for the remaining checks. The one-name premises were
`±a*+A`, twelve distinct `±a*+Ai` facts, or twelve `±a*+(+Ai−Bi)`
facts with numeric suffixes. The consumer checked equal remaining work.
Figures below are median total bytes allocated per group rounded to
the nearest byte. Peak memory was outside the measurement.

| Premises | Checks | Direct | Indexed before | Indexed after |
|---|---:|---:|---:|---:|
| One atom pair | 1 | 896 | 968 | 960 |
| One atom pair | 8 | 7,000 | 4,440 | 4,432 |
| Twelve atom pairs | 1 | 6,408 | 6,128 | 5,944 |
| Twelve atom pairs | 8 | 51,096 | 30,936 | 30,752 |
| Twelve compounds | 1 | 8,136 | 8,528 | 8,344 |
| Twelve compounds | 8 | 64,920 | 54,168 | 53,984 |

A single compound check still costs more to set up. With the reviewed
build it took 33.60 versus 32.62 microseconds at the median. Eight
atomic checks with twelve premises took 51.10 versus 144.08 microseconds.
End-to-end rule calls with zero rules, one rule or compound premises
showed no consistent timing advantage. Other checks were using the
machine. Timing is specific to these runs. The [original paired
benchmarks](database-planning.md#replaying-a-rule-round) cover recursion.

## Installation and compatibility

The four OCaml interfaces for rule syntax, the rule engine, ground
terms and signed replay had identical compiled interface identifiers.
The original, direct and indexed benchmark outputs matched byte for
byte (354,635 bytes each). The external installed consumer, both
executables, project build and all seven reader snapshot cases passed.
The reading club project compiled to the same program. As documented
for [project identity](projects.md), changing a compiler source changed
the compiler identifier and build fingerprint. The installed prefix
contained 399 files, two public executables and no test or benchmark
executables.

## Verification and limits

The OCaml model checker ran 20,000 iterations per group. All seven
groups passed in 2,512.84 seconds. It checked 85,731 rule steps,
1,805 relational derivations and 21,127 passive equivalences. Of
3,912 indirect refutations, 3,670 were exhaustive through size three
and 242 sampled. All 3,642 two-object refutations were exhaustive
through size two. Neither group refused a case.

The comparison with the frozen JavaScript implementation passed all
18 groups at seed 322026 (884,000 generated cases in 1,688.40 seconds).
The 604-string corpus produced 2,374 checks with zero disagreements.
The harness retained its documented exceptions. In particular, 54
program sources were skipped for quoted comments. Random rendering
checks exempted 63,730 proposition readings, 38,647 term readings
and 133 proof explanations. The harness compared 36,503, 61,442
and 23,949 respectively byte for byte. These gates exercise inherited
logic. The certificate checks above exercise the Phase 32 paths.

The frozen JavaScript implementation also passed 201 unit tests
and its six model groups at 20,000 iterations per group. The two
commands took 6,674.37 seconds together. The model checks included
84,548 rule steps and 3,503 indirect refutations.

### Existing comparison deadline

Two full baseline runs used the original product and tests. The first
passed in 258.91 seconds. During concurrent extended checks and builds
the second exceeded the one-second CPU limit on a [fixed argument
comparison](../test/test_safe.ml), using 1.024 seconds. Three immediate
reruns of that executable also exceeded the limit (1.053, 1.177 and
1.043 seconds). In a separate measurement, all four examples returned
the expected work refusal on three repetitions each. Six of those
twelve calls exceeded one second (1.124–1.260 CPU seconds).

With fewer jobs running, the same twelve direct calls took 0.118–0.776
CPU seconds. The safety executable was byte-identical after the
refactor. It passed three consecutive runs with the JavaScript model
check still running. A forced run of the updated full suite with one
Dune worker passed in 259.45 seconds. The original threshold and work
budget remain in force. The association with load does not identify
the exact cause or guarantee a bound on other machines. See the
[previous timing investigation](test-audit-evidence.md#legacy-argument-timing).

After the extended checks ended, three calls per example took
0.071–0.406 CPU seconds on the original installation and 0.068–0.389
on the reviewed one. All 24 returned the expected work refusal.
Two forced runs with two Dune workers passed in 117.32 and 118.17
seconds, including the independent proof direction tests and all 16
safety checks. The second included the clearer witness diagnostic.
