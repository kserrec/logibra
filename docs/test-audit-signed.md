# Test audit of signed evidence

Term Logibra · Step 7A.3a · 2026-12-20

The [project standard](../CLAUDE.md#engineering-principles) says “Tests
protect concrete threats: a wrong verdict, hidden incompleteness, changed
proof, unsafe input, nondeterministic build, or interface drift. Do not
add coverage filler.” The [semantic standard](../CLAUDE.md#semantic-and-correctness-bar)
adds “New features require their own independent semantics and tests.”

## What escaped

The first pass on [the signed runtime tests](../test/test_signed_runtime.ml)
caught 19 of 23 injected faults. The following four exposed gaps. All
were introduced separately in an isolated copy. The unmodified code
passed the stronger tests. No product repair or test removal was needed.

1. **Repeated assignment.** Dropping `value id = None` in
   [local proof replay](../lib/tfl/signed_replay.ml) allowed an already
   assigned atom to split again. The original example also had a bad
   leaf. The new proof repeats a choice on the true path and cites a
   valid failure on both children. Only the split itself is invalid.
2. **Conflict proof.** Returning true unconditionally for `Inconsistent`
   in signed answer replay passed. Checking the standalone consistency
   record did not guard a conflict embedded in a question. Now a fake
   point and a conflict transplanted to a consistent program both fail.
3. **Checking before release.** Changing `if not (verify result)` to
   `if false && not (verify result)` in [the runtime](../lib/tfl/runtime.ml)
   skipped verification without failing the original tests. The old
   exhaustion check used the reported total as its own reference. With
   40 fixed names, the new test times neither operation. It measures the
   work charged by search and by checking the result separately, and
   requires the report to cover both. Observed 72,157 and 32,196 units,
   plus 25,484 for setup.
4. **Shared allowance.** Replacing the supplied budget at entry to
   `Signed_replay.answer` with a fresh one at the same initial limit
   escaped the old exhaustion test. The new case allows exactly the
   measured semantic verification cost above. Setup consumes some of it,
   so a shared allowance must run short. A fresh request still succeeds.
   If the weights change, recheck that setup alone still fits within the
   measured semantic verification cost.

All 23 faults failed on the final pass. All 23 restored controls passed
after checking the original file hashes.

## Other controls

The 19 first-pass detections comprised the following changes.

- **Local proof** — close with unowned names false, use another point's
  witness, select the wrong point, or omit either truth branch.
- **Identification** — allow a missing or surplus owner, accept a wrong
  owner number or bypass the proof that separation is impossible.
- **Model** — permit double or absent singleton denotation, accept a
  repeated positive ID, omit the base model or reverse the required truth.
- **Report** — skip the profile, input or goal comparison, skip reverse
  disagreement, or remove the upper bound on reported work.

All mutations targeted the signed runtime suite. The [search](../test/test_signed_terms.ml)
and [independent reference](../test/test_boolean_reference.ml) suites were
read and rerun. Their own fault injections are recorded in
[Step 7A.3](../LOG.md#step-7a3) and [Step 7A.2](../LOG.md#step-7a2).
The [whole-suite audit](test-audit-2026-12-20.md) covers the earlier tiers.

| Focused suite | Before, wall seconds | After, wall seconds |
|---|---|---|
| Signed runtime, 8 then 9 groups | 0.21 / 0.20 / 0.20 | 0.29 / 0.26 / 0.23 |
| Signed decisions, 8 groups | 0.41 / 0.43 / 0.42 | 0.49 / 0.56 / 0.52 |
| Boolean reference, 7 groups | 0.68 / 0.34 / 0.32 | 0.42 / 0.44 / 0.35 |

These runs use deterministic local formulas, no network or real user
configuration. No flakiness, misplaced assertion, vacuous test or redundant
same-layer test was established beyond the weaknesses described above.
The [verification record](../LOG.md#step-7a3a) distinguishes additional
generated comparisons and integration checks from this focused review.
