# Test audit · quantities

Term Logibra test audit of the Phase 9 and 10 suites, baseline commit
`2584d04`. The audited tests are
[numerical models](../test/test_numerical_models.ml),
[numerical rules](../test/test_numerical_rules.ml),
[Szabolcsi's counts](../test/test_szabolcsi.ml) and
[proportions](../test/test_proportions.ml). They cover
[class terms](../lib/tfl/class_terms.ml), [the count engine](../lib/tfl/counts.ml),
[Murphree's reading](../lib/tfl/numerical.ml), [Szabolcsi's reading](../lib/tfl/szabolcsi.ml)
and [proportions](../lib/tfl/proportions.ml).

The [project standard](../CLAUDE.md#engineering-principles) says “Tests
protect concrete threats: a wrong verdict, hidden incompleteness, changed
proof, unsafe input, nondeterministic build, or interface drift. Do not
add coverage filler.” The [semantic standard](../CLAUDE.md#semantic-and-correctness-bar)
adds “New features require their own independent semantics and tests.”

## Baseline

Each suite passed twice with the same counts: 7, 22, 8 and 10 groups, in
0.2, 3.8, 1.0 and 2.8 seconds. No suite read the home directory,
network or clock except the CPU timers described below.

## Method

Each fault was one edit in a separate copy of the library and the four
suites. The unmodified copy passed as a control in every batch.

- The 42 faults of the [Phase 10 review](../LOG.md#phase-10-follow-up-review)
  were rerun. All 42 were still caught. The same four survivors remain.
  Two are equivalent, one changes the charge for a name only, and one
  removes a condition that the remaining rules already imply.
- A second batch of 35 faults targeted code the first had not touched:
  denial values, the checker's conflict, entailment, `Within`, `Source`
  and `Simplify` tests, open answers, charges, range guards, the readings
  of each system and model validation. 26 were caught at once.

## Findings

Every finding below was a fault that all four suites passed. No product
bug was found. Each new test fails under its fault and passes on the
unmodified code. No test was removed or weakened.

1. **Conflicts the count checker should refuse.** A minimum equal to a
   maximum was accepted as a conflict, as was a maximum membership of an
   unrelated class. The cold review found a third: a maximum of another
   pair that shares one class. Forged conflicts for all three are now
   refused, beside valid controls.
2. **A tighter maximum through `Within`.** At most five S does not give at
   most four S that are P. The tests now require the exact value in both
   directions.
3. **Uncharged inclusion lines.** Without the charge for scanning compared
   pairs, 30,000 repeated lines took 6 seconds to refuse instead of 0.04.
   A thousand repeats now exceed the default budget only when the charge
   is present, so the test needs no timer.
4. **Uncharged classes in the proportion checker.** Without walking the
   classes of a line, a shared class nested 40 deep did not finish in
   20 seconds. At depth 22 the faulty checker answers and the correct one
   refuses.
5. **Proportion conflicts and open answers.** “All S are non-S” was
   accepted as a conflict, though it only says S is empty. An open answer
   carrying valid lines was accepted. Both are now refused.
6. **Documented capacity.** Nothing checked the chain sizes stated in
   [numerical terms](numerical-terms.md) and [quantities](quantities.md).
   The measured limits are 92 for Murphree, 42 Szabolcsi comparisons, 69
   Szabolcsi universals and 36 under Peterson. All agree with the docs.
   Each suite now derives a chain below the stated size and refuses one well
   above it.

## Survivors

Two faults survive and cannot make a proof wrong.

- Removing the range check on an inclusion's total. Every input value is
  at most 10^18, so the sum cannot wrap, and every later rule discards a
  value beyond that range.
- Removing a search condition on a step's classes. A step it would allow
  either repeats a bound or follows a conflict that has already closed,
  and the checker replays every answer.

The cold review also noted that charging only the subject of a
proportion line survives. Work stays bounded, so it cannot accept a
false proof or escape the budget.

## Health

The additions cost about 0.7 seconds across three suites. The two charge
tests use the work budget, not timers, so they do not depend on machine
speed. A cold review applied every fault separately, confirmed that the
new lines are the ones that fail, and checked that each test's controls
pass on the unmodified code.
