# Term Logibra policy protocol

## Population and semantics

One ZEN input node, one collect decision table, one output. Exact JDM
shape as emitted by `fixtures.py`. Cents 0 through 10000 inclusive and
three independent flags (member, promo, approved). Tests are conjunctions
of optional lower-inclusive or upper-exclusive amount and Boolean equalities.
Collect all matching row IDs with effect allow or deny. State 0 = neither,
1 = allow, 2 = deny, 3 = both. Only 1 grants the benefit. Neither means
absence of a matching rule. Both is a dispute. Reject first-hit, other
graphs, expressions, duplicate IDs, nulls, malformed or missing fields.
Do not infer a rule default. This is a binary authorization to grant a
benefit or a quoted price, never general price computation.

## Generated contrasts

For each family let B be its old conjunction and F the additional flag.
Use the exact tables and formulas in `fixtures.py`. Seven paired changes
per family. Generate a violation when the corresponding stated condition
fails. The original and new row effects determine acceptance A and C.

| Edit | New support | Declared contract | Violates |
|---|---|---|---|
| split | B partitioned on F | same state | no |
| restrict | B and F | C implies A | no |
| expand | B or F | A implies C | no |
| boundary | B with threshold one cent lower | same state | yes |
| missing | B and F | A implies C | yes |
| exception | B plus denial on F | unchanged outside F | no |
| spill | B plus unconditional denial | unchanged outside F | yes |

Shipping also has a manual two-row restriction to members or promo
holders and its buggy variant removing the threshold on the second row.
No newly accepted cases are permitted. Approval has an extra pair
requiring a member condition instead of approval. Expect gains and losses
and a violation of preservation. Total 38 pairs, 17 violations.

Enumerate all 80,008 assignments using hand predicates independently of
the row data. For finite complete implementations seek witnesses for
gains, losses, changed state, and violation. Guard truth is constant
between consecutive cut points. A cover with every flag combination at
the start of every cell suffices on this grammar. Include both adjacent
values for differential translation checks, and rerun every witness in
both unmodified source documents. Compare exact source row IDs when
provided. Optimize Z3 for satisfiability, no preferred witness. No
specific counterexample is supplied. Logibra does closure on translated
case facts. The host, not a native TFL operation, constructs the finite
cover and searches for differences.

Test baselines use the same source engine. Fixed regression examples
use amounts 0, 2500, 7500 and 10000 at all flags false and all true.
Property testing uses Hypothesis (seed 3708 plus pair index), 64 generated
examples without a database or shrinking. No discovery is inconclusive
for these two arms. Report missed violations separately from conclusive
false negatives, plus false alarms, inconclusives, validated witnesses
and elapsed time. One full scan per arm per pair. ZEN parsing, translation
checks, independent truth generation and final witness validation are
separate from search timings. Treat measured search costs as descriptive.
Predeclared families are synthetic stress cases, not a prevalence sample.
No claim outside this finite universe. No native Logibra arithmetic on
amounts is assumed.
