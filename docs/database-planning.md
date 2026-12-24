# Measuring database queries

## Workloads and acceptance

Use the [Phase 19 reader facts](../examples/readers.tfl), the
[Phase 20 relation test](../test/test_relation_query.ml), the
[Phase 21 reading list](../examples/library.tfl) and the
[Phase 24 paths](../test/test_rule_recursion.ml). Measure compilation
separately from the operations on a compiled program. Measure rule
requests end to end, including compilation and every new round.

Require three named reader verdicts in order, 25 ordered pairs, nine
assignments in the join, and a proved path in the chain, diamond and
cycle. Check that a limited reader scan leaves an unchecked suffix
and a tiny rule allowance withholds the result. Replay every completed
or partial record. Keep the original evaluator as a control under the
same work allowances. Require identical saved evidence, including
proof order and names. Compare reported work separately. At least
one workload must improve on repeated paired runs. Timing is a local
observation, never a test threshold.

## Baseline

From a checkout, run the offline driver on the local OCaml switch.

```sh
opam exec -- dune exec bench/database.exe
```

Measured on an Intel Core i5-8350U at 1.70 GHz with eight logical
processors, Linux 6.17.0-35-generic x86-64, OCaml 4.14.5. Each row
shows median elapsed milliseconds per call over eleven batches, after
a checked warmup. Batches contain 100 compilations or ground questions,
50 reader scans, five pair scans or joins, or one rule call. Collection
between batches, evidence export and a separate replay are outside the
timer. Work counts include the checks performed by the operation.
Bytes measure the complete canonical evidence record, including inputs.

| Workload | Source bytes | Result | Work units | Record bytes | Baseline ms |
|---|---:|---|---:|---:|---:|
| Compile library | 95 | 3 names | — | — | 0.0439 |
| Library join | 95 | 9/9, 2 supported | 463506 | 86667 | 3.4740 |
| Readers | 68 | 3/3 | 39320 | 6019 | 0.2190 |
| Readers at 20,000 | 68 | 1/3 | 20000 | 3447 | 0.0997 |
| Converse ground question | 71 | yes | 19930 | 3535 | 0.1218 |
| Ordered pairs | 71 | 25/25 | 526618 | 99056 | 3.5486 |
| Chain | 125 | 6 paths | 919868 | 44088 | 11.0240 |
| Diamond | 141 | 5 paths | 824714 | 40170 | 10.1750 |
| Cycle | 141 | 16 paths | 1471481 | 71469 | 20.4260 |
| Chain at one unit | 125 | resource limit | — | — | 0.0029 |

Compilation exposes no inference work count. A refused request has
no successful report or record. All other budgets default to 8,000,000.
The rule calls use the existing incremental schedule with two path
rules. The driver checks the verdict and the number of derived keys.
Use `--records` to compare the output bytes across builds. Each line
contains the workload, its status and the saved evidence when present.
The rule report's total work appears in the timing table, outside
the saved proof. Run `opam exec -- dune runtest bench` to compare
the indexed and direct records without a timing threshold.

The cycle was slowest. In a separate instrumented copy, 100 cycle
requests took 2.135 seconds. Ground verification accounted for 1.129
seconds, including 0.886 in signed replay and 0.226 in tuple checks.
Solving took 0.752 seconds. Those timings include instrumentation.
The first optimization targets signed replay, where each point
repeats symbol lookups on the same premises within a rule round.

## Replaying a rule round

The [model checker](../lib/tfl/signed_replay.ml) resolves both atomic
operands of a simple premise to their integer positions in the current
vocabulary. The key includes the singular flag. The index retains
polarity, the requirement for a witness, premise order and the work
cost of reading both names. Compound operands still use the original
term trees. The first check pays for preparation before building the
tables. Each reuse incurs the same deterministic charges, including
the visit to each point up to the first decisive one.

The [ground checker](../lib/tfl/ground_terms.ml) builds this index
while checking the round's initial model and binds it to that problem.
An extra tuple changes the edge list only. An added unary assumption
changes the premise list and goes through direct replay. Refutations
also use the original checker. The tuple check still interprets each
coordinate from its source role. No lookup supplies a verdict. Every
new round checks its own premises and model.

To compare the two paths, run these from the repository root.

```sh
opam exec -- dune exec bench/database.exe -- --reference
opam exec -- dune exec bench/database.exe
```

The same rule schedule ran in both calls. Seven pairs alternated
which path ran first. The table gives the median of the seven batch
medians in milliseconds. The indexed path was faster in all seven
pairs for each example.

| Workload | Direct replay | Indexed replay | Time reduction |
|---|---:|---:|---:|
| Chain | 11.5428 | 7.3390 | 36.4% |
| Diamond | 10.1209 | 6.9971 | 30.9% |
| Cycle | 21.3418 | 13.6459 | 36.1% |

The complete `--records` streams for the original build, the new
`--reference` control and the default build matched byte for byte
(354,635 bytes each). The eight saved records, partial coverage,
work counts and one refusal were unchanged. No general speed claim
follows for other machines, rule shapes or ordinary ground calls.

## Reading the plan

```sh
opam exec -- dune exec bench/database.exe -- --plan
```

```text
incremental-rules-0.1, indexed atoms, 4 names, 80 initial assignments, 16949 planning units
Component 1  rule 1  order ?x ?y  assignments 16  stable inputs 1
Component 2  rule 2  order ?x ?m ?y  assignments 64  stable inputs 2
```

The first rule copies each edge into Path. Four choices for each
endpoint give 16 possible assignments. The second rule extends a path
through a middle point. Its three variables give 64 assignments.
Neither rule writes Edge. An unsuccessful Edge check at input 1 of
the first rule or input 2 of the second stays unsuccessful. A Path
check can change after another round. Use `--plan --reference` to see
the same schedule with source replay. The [OCaml API](rules.md#inspecting-a-rule-plan)
returns the full typed plan for a caller's own program.

## Comparisons at the same budget

The [generated tests](../test/test_rule_plan.ml) enumerate the 16
directed graphs on two names, including loops, and the 16 combinations
of positive and negative membership for two names. Each runs under
the acyclic, recursive and incremental modes. The acyclic graph case
uses just the edge-copying rule. Recursive cases also extend paths.
An independent endpoint calculation checks reachability. The membership
cases check whether a contradiction anywhere withholds the answer.

| Allowance per evaluator | Both completed | Both refused for work |
|---|---:|---:|
| Default 8,000,000 | 96 | 0 |
| Exact completed cost | 96 | 0 |
| One short | 0 | 96 |
| Half the completed cost | 0 | 96 |
| One unit | 0 | 96 |

For the default allowance the two paths generated identical canonical
evidence bytes and work counts. At the exact allowance the whole report
equaled the default report. Refusals matched including their diagnostics.

A separate installation check compared Phase 31 to Phase 32 on all
64 directed graphs without loops on three names. Each used a converse
seed rule and one extra set of premises chosen by the graph number
modulo four (equality, inequality, a negative edge, or a compound
predicate with an inclusion). Both recursive modes ran at three limits.

| Work allowance | Both completed | Both refused for work |
|---|---:|---:|
| 100,000 | 16 | 112 |
| 400,000 | 45 | 83 |
| 8,000,000 | 128 | 0 |

The two 3,574,402-byte outputs matched, including work and canonical
proofs on success and diagnostic locations and messages on refusal.
These tests cover the stated finite families. Larger graphs and arbitrary
rule mixtures have no exhaustive comparison here. The separate
[model tests](../test/test_model_index.ml) compare the checkers directly
on valid and malformed models, including compound predicates, Unicode,
negative facts and missing or duplicated owners.
