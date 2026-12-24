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
proof order, names and work. At least one workload must improve on
repeated paired runs. Timing is a local observation, never a test
threshold.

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
Use `--records` to compare the output bytes across builds.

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
