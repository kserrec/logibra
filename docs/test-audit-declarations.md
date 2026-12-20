# Test audit of single-file declarations

Term Logibra · 2026-12-20 · Step 17.3

This review covers the file compiler, its evidence and the two command
interfaces. The [project standard](../CLAUDE.md#engineering-principles)
requires tests to protect “a wrong verdict, hidden incompleteness,
changed proof, unsafe input, nondeterministic build, or interface drift.”
The [semantic standard](../CLAUDE.md#semantic-and-correctness-bar)
requires “their own independent semantics and tests” for new features.
The [overnight review](test-audit-2026-12-20.md) covers the wider tiers.

## Three gaps in the first run

Twenty-eight of 31 deliberate faults failed a focused test on the
first attempt. Each of these three survived. The ordinary build
passed the stronger checks before the mutations were repeated.

| Change in the isolated copy | Why it passed | What now detects it |
|---|---|---|
| Drop the initial zero check in the arity parser. | 01 also violates the minimum count. | Reject 02 and 00023. Their numeric values alone are valid. |
| Visit the predicate in an embedded proposition as an excluded name position. | Nested relation tests still checked the head and the existing name case used a subject. | Record a primed subject and starred predicate in the bracket. Declare the same object later and require both mention IDs. |
| Suppress the unsafe-character diagnostic for the first token of a directive. | The scanner still refused the name as an unclosed quote. Both errors are lexical. | Require the exact offending range for an escape, a C1 control and a bidi override, including indentation and non-ASCII text. |

The [declaration tests](../test/test_declarations.ml) now detect all
three. Each experiment changed one product behavior in a separate
source copy, restored the original file, checked the hashes of all
target files and reran the passing control. The final run caught
all 31 faults with all 31 recovery checks passing.

## Scope of the checks

- The declaration suite caught 25 changes. The other 22 altered
  name admission, role suffixes, arity bounds, field separation,
  trailing fields, duplicate and conflict checks, forward references,
  repeated diagnostics, namespaces, term meaning, object mentions,
  query validation, entry counting, source text and arity coordinates.
- The [reference suite](../test/test_atomic_reference.ml) detected a
  changed object quantity. It checks the actual compiled formulas
  before comparing two routes through an independent interpreter.
- The [engine suite](../test/test_cli.ml) detected loss of the premise
  ID, a term mislabeled as an object and extension metadata leaking
  into an ordinary response.
- The [command suite](../test/test_tfl_command.ml) detected publication
  of the old table after reload and incorrect human declaration counts.
- Runtime, source-file and core conformance tests were read and rerun.
  No mutation targeted those three suites in this review.

## Repeated runs

The seven suites gave the same results three times before strengthening
the assertions, in 9.9, 9.1 and 9.0 seconds. Each run included eight
declaration, 15 reference, 29 runtime, 12 source-file and 26 conformance
groups, 105 engine checks and 34 command groups. No test was removed.
After the additions the same seven suites passed three times in
11.4, 11.7 and 10.0 seconds. A separate process was running the
large differential comparison during these measurements.
