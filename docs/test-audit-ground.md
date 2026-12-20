# Test audit of fixed binary decisions

Term Logibra · 2026-12-20 · Steps 7B.1–7B.3a

The [project standard](../CLAUDE.md#semantic-and-correctness-bar)
requires “independent semantics and tests” for new features. The
[engineering rules](../CLAUDE.md#engineering-principles) single out
“a wrong verdict, hidden incompleteness, changed proof, unsafe input,
nondeterministic build, or interface drift”. The earlier
[whole-project audit](test-audit-2026-12-20.md) covers the wider tiers.

## Eight demonstrated gaps

Twenty of 28 individual changes to the decision and runtime passed
the build and failed a focused test. The following eight still passed
their tests on the first run.

| Deliberate change | Why it passed and what the new assertion requires |
|---|---|
| Skip the recursive proof check. | The tree shape was checked. Now an invalid child beneath a complete split must fail. |
| Ignore surplus children. | Missing and reordered branches were tested. Now a third branch on a binary split must fail too. |
| Drop the opposite-sign requirement. | Same-line citations used children, which independently caused rejection. Now test an empty split citing one fact twice. |
| Label every source tuple negative. | Keys and spans remained correct. Now check both premise and query signs, including a negative question. |
| Charge one unit for the whole question. | The cost test used the resulting total as its own control. Now padding must add the separate source and occurrence charges. |
| Ignore the compact question. | The original text still matched. Now replace only the compact spelling by the unmarked reversal. |
| Ignore the goal occurrence. | Changing the request also changed its role evidence. Now change only the occurrence ID on the report. |
| Skip verification when issuing an answer. | A valid search result passed standalone replay. Now subtract the separately measured search from the issue budget. Exactly the balance must suffice for verification, one less must fail. |

## Checks and scope

The [decision tests](../test/test_ground_terms.ml) also caught changes
to role decoding, suffix admission, conversion, polarity, alias clashes,
branch coverage and order, model coordinates, table comparison, denial
and symbol lookup. The [runtime tests](../test/test_ground_runtime.ml)
caught changes to multiline and indented locations, source, relation
and declaration binding, verdict replay, work bounds and declaration
validation. Read and repeated the [independent census](../test/ground_reference.ml)
without mutating it. Each experiment used an isolated source copy,
restored and compared file hashes and reran the passing control.
No tests were deleted or weakened.

The reference, decision and runtime suites passed 4, 5 and 6 groups
respectively on each run. Together they took 1.0, 0.6 and 0.6 seconds
before strengthening and 1.1, 0.8 and 0.7 afterwards. They use no
clock assertions or external services.

All 28 changes failed the intended suite on the final run. All 28
hash-checked restorations passed their controls.

## Follow-up from independent review

Five further experiments isolated checks that could be removed while
the adjacent assertions still passed. A forged empty split cited R
and T on the same names. A model for the base was reused against the
denial of its own edge. An invalid unary proof replaced a split child.
A correct tuple table was paired with a duplicate unary ID. Finally,
restricting object quantities to wild excluded a licensed reading.
Added individual rejection checks for the first four and independent
positive comparisons for the last. All five changes now fail. All
five restored controls passed. The final 4, 6 and 6 groups passed
three times in 0.7, 0.3 and 0.3 seconds.
