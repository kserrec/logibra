# Phase 11 review and test audit

Baseline `dc0b56b`. The [project rules](../CLAUDE.md#semantic-and-correctness-bar)
say “New features require their own independent semantics and tests.”
The [engineering principles](../CLAUDE.md#engineering-principles) add
“Public operations are total and bounded” and “Do not add coverage filler.”

## Scope and result

The close read covered the [automaton](../lib/tfl/region_automaton.ml),
[branch compiler and replay](../lib/tfl/counting_decision.ml),
[certificate](../lib/tfl/exact_counting.ml), the new operations in
[Numerical](../lib/tfl/numerical.ml), [Szabolcsi](../lib/tfl/szabolcsi.ml)
and [Proportions](../lib/tfl/proportions.ml), their interfaces, the
[contract](exact-counting.md) and all three exact suites. The review
followed the shared readers, class normalization, model counting,
answer policy and work limits where these paths use them. It skimmed
the build and documentation changes and earlier review records. The
older rule searches, generated graph, CLI and unrelated suites were
outside this pass.

No wrong production answer or accepted false certificate was found.
The defects found were gaps in the tests. Changes are confined to the
tests, review record and regenerated knowledge graph.

## Independent checks

Search and replay both reduce columns, construct possible digit sums
and halve residual bounds. Agreement between them alone cannot detect
the same mistake in both. The following checks used temporary OCaml
drivers against the compiled library.

- **Arithmetic.** The driver enumerated two inequalities in three nonnegative
  integer variables with every coefficient and right side from −2
  through 2. A third inequality limited the sum to three.
  Enumerating all 20 triples independently gave 300,381 feasible and
  90,244 impossible systems. The solver agreed on all 390,625.
  The driver checked each returned population and replayed each refutation.
  Enumerating subsets of the retained columns gave the same digit sums.
  All 1,032,625 tested transitions satisfied
  `2 × next + sum ≤ bound < 2 × (next + 1) + sum` in every coordinate.
- **Arguments.** A seeded sample (seed 111222) used two or three
  premises, signed predicates and nested intersections over A, B and C.
  With an explicit bound of three on the domain, every one of 5,000
  Murphree and 5,000 Szabolcsi count answers agreed with all 165
  possible region populations per argument.
- **Fractions.** The same driver checked 2,000 questions per system,
  using two fifths for Peterson's “many”. It enumerated populations
  through size five. Models on both sides established 502 open answers
  for Szabolcsi and 159 for Peterson. For the other completed questions
  this was a search for counterexamples. No sampled model contradicted
  a decision. All 2,000 Szabolcsi calls completed, as did 1,974 Peterson
  calls. The other 26 reached the work limit. Across the four samples
  the driver directly checked 14,633 returned models.
- **Untrusted evidence.** Replay rejected all 4,095 proper subsets of
  the twelve-state proof for the five-exception bound. It also refused
  cycles in the state list, a vector, regions, class names and premise
  occurrences. The original proof still verified.

**Capacity sample.** Give each class exactly one member, make the
first two disjoint and ask for the first class's stated size. Two
classes took 11,830 units and three took 478,190. Four through ten and
sixteen reached the default work ceiling, even though two people suffice
for all those instances. Median CPU times over five local calls were
0.11 ms, 2.56 ms and 37.15 ms at two, three and four classes. This
measures one family. A limit supplies no logical answer.

## Which faults did the tests catch?

Each deliberate fault changed one expression in an isolated copy.
The driver ran the relevant tests, including the exhaustive loops for
any fault that survived the smaller cases. After each fault it restored
the original bytes, checked them and reran the focused control.
The baseline caught **31 of 48** faults. After the revised tests
caught all 48, an independent reviewer found two additional faults the
tests would miss. The final run caught **50 of 50**. These counts
refer to the exact suites.

The original failures included incorrect rounding of negative bounds,
unsound column deletion, dropping all multi-region digits, losing high
bits, omitting the start state or transitions, accepting an unordered
proof, forgetting the second span, changing tie handling, ignoring a
required instance, accepting a false model and checking consistency
against the question. The four exhaustive loops and the focused tests
were read in full. The fault sample targeted the solver and replay
contracts. It did not independently falsify every parser refusal,
timing printout or reference count.

The following 17 faults survived the original tests. Each now fails
on a concrete example in [exact counts](../test/test_exact_counts.ml)
or [exact shares](../test/test_exact_shares.ml).

| Faults | Deliberate change | What exposes it |
|---:|---|---|
| 1 | Allow at most two regions to contribute a one bit in any digit | Three disjoint singletons must all have odd sizes. Their union requires three people, with a fourth outside it optional. |
| 1 | Refuse reconstruction above one billion | Two disjoint regions need sizes one trillion and one. |
| 1 | Accept an empty proof of conflict | A consistent exact count cannot be declared inconsistent without evidence. |
| 3 | Skip the lower, upper or both state bounds | Duplicate a closed set at −1 or +1 on a coordinate forced to zero. The union is still closed, isolating the range check. |
| 1 | Permit short vectors | A nonempty short vector must be rejected before array comparison can raise an internal error. |
| 1 | Refuse a total equal to the largest OCaml integer | One region and two regions can both reach that total exactly. One more is refused. |
| 1 | Compare fractions by multiplying machine integers | At one half and one sixteenth exactly one product overflows, reversing the comparison in opposite directions. |
| 3 | Replace the supplied numerator with one in the evidence or reading, or fix “many” at one third | Under a two-fifths threshold exactly a third is few. Two fifths qualifies as many, and the certificate keeps the original pair. |
| 2 | Charge one unit or a flat 32 for a model name | A valid alternative model repeats a 2,048-byte name in 128 distinct regions. Only the compact model fits 100,000 units. |
| 2 | Charge one unit per state read or per ordered-set comparison | A closed interval of 2,350 vectors shares 127 leading coordinates. The shorter reachable proof still fits after the limit. |
| 1 | Give automatic replay a fresh budget | At 4,000 units the five-exception proof verifies separately but the combined request must stop. |

The independent review extended two checks. Both deliberate faults
passed before the extensions and failed after them.

1. Using `(d−1)/d` for “almost all” ignores the numerator of “many”.
   With two fifths as the context, exactly two thirds qualifies and
   exactly three fifths does not. The same test now checks “few” and
   “many” at and below two fifths.
2. Adding the initial magnitude and the sum of absolute coefficients
   instead of taking their maximum would widen the permitted range.
   In the [majority proof](exact-counting.md#two-majorities-of-the-same-class)
   the first coordinate has limit two. Extending the closed set to −2
   is valid. A further extension to −3 is still closed but invalid.

A second independent reviewer checked all six threshold cases and every
transition in both extended sets, and confirmed the replay results.

## Suite health

OCaml 4.14.5 on the local machine. Wall times in seconds are observations.
The tests assert logical outcomes and deterministic work limits. They
make no timing assertions. Both runs used the executables directly,
without Dune's cached test results.

| Exact suite | Baseline groups | Baseline times | Final groups | Final times |
|---|---:|---|---:|---|
| [Counts](../test/test_exact_counts.ml) | 10 | 1.51, 1.28 | 13 | 2.11, 1.70 |
| [Comparisons](../test/test_exact_comparisons.ml) | 4 | 0.88, 0.95 | 4 | 1.22, 1.12 |
| [Shares](../test/test_exact_shares.ml) | 11 | 0.16, 0.19 | 13 | 0.23, 0.23 |

The final runs overlapped the isolated fault experiments. The other
five suites also passed twice. Answer policy ran 4 groups (0.01, 0.01 s),
numerical models 7 (0.02, 0.02 s), numerical rules 22 (5.80, 5.71 s),
Szabolcsi counts 8 (1.37, 1.43 s) and proportions 10 (4.36, 3.92 s).
All 81 groups passed both times. No intermittent result, vacuous test
or duplicate requiring removal was established. No test was deleted.
