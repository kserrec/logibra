# Test audit of signed evidence

Term Logibra · Steps 7A.3a, 7A.3b and 7A.4 · 2026-12-20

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

## Command audit

The [engine tests](../test/test_cli.ml) and [file and session tests](../test/test_tfl_command.ml)
caught 16 of 23 deliberate changes on the first pass. The test comparing
a file or REPL result with the typed serializer checks transport parity.
A serializer error can affect both sides equally. The engine tests need
independent expectations for what a client receives.

| Change that escaped | Consequence | Additional check |
|---|---|---|
| At a join emit the child trees in reverse order while keeping the owners in order, or add one to every joining point | A complete-looking proof can apply to another individual. | Decode every event and independently verify the proof against the original program, including the owner assigned in each branch. |
| Send every input ID as zero, or reverse the input array | Premise citations lose their meanings. | Check the ordered IDs, original text and Unicode positions across two lines. |
| Erase the goal text, or return null for the displayed query | A consumer loses either the original statement or the parsed question. | Compare a padded goal with its exact original text, span and printed proposition. |
| Exchange forward and reverse summaries in the terminal | A one-way implication appears to hold in the wrong direction. | Compare inclusion in an intersection with inclusion in one component and check both displayed outcomes. |

The first run already detected changes to the nested schema, local
case order, owner IDs, omitted children, reverse result, requirement for
two closures, denial, consistency evidence, command selection, operation
name, partial replies on refusal, conflict status, file location,
comparison exit, argument count and command availability. A trial that
failed compilation because it left a handler unused was excluded and
repeated with a compilable change to dispatch.

All 23 changes failed the strengthened tests. A fresh review then
identified a real premise cited too early. The first version checked
that citations belonged to the branch. It accepted a substitution of
`Fails 1` for every local proof at a join. It also accepted a redundant
split on an already assigned atom. Both corruptions can leave the
shape of the tree valid while breaking its reasoning.

The test now decodes the entire proof from the process reply and
calls [the signed verifier](../lib/tfl/signed_replay.ml) on it with
the original input. Both additional faults fail the replay assertion.
The final run caught all 25 alterations.
Each alteration was made alone in a separate source copy. After testing
each change, the driver restored the source, verified its hash and reran
the passing control. The command baseline ran three times in 3.5, 3.1
and 3.1 seconds. The final 102 engine checks and 33 command tests passed
in 3.5, 3.5 and 3.8 seconds. The timings
include concurrent verification work. No test was removed. This pass
did not alter the solver or repeat the typed mutations above.

## Direct derivation audit

The [direct proof tests](../test/test_signed_derivation.ml) initially
caught 16 of 25 deliberate changes. Nine gaps came from tests that
could fail on a different condition first. Each correction keeps the
claimed conclusion true and varies the reason given for it.

| Changes that escaped | Discriminating case |
|---|---|
| Drop the affirmative-predicate requirement on either parent of `Add`. | Keep a minus **inside** the claimed intersection. The conclusion then follows, but this rule application requires a prior obversion. |
| Allow a general term on either side of an identity, or accept a reflexive exchange. | Address the exact atom the invalid substitution would replace. Preserve the original universal quantity when substituting a general term. Check an unchanged statement against an attempted exchange of a name with itself. |
| Allow the current line or any later line as a parent. | Use reflexivity as the host and the desired identity itself as the supposed justification. Test both a loop of length one and a two-line cycle. |
| Stop charging for parent reads, or give rule replay a fresh allowance. | A chain of 100 obversions and two final steps costs 13,457 units for answer replay and step preparation and 16,761 for the derivation. Require refusal at 27,000 and success at 34,000. |

Other changes already failed the suite. They removed subject agreement,
reusability, polarity, complement handling, identity quality, ancestry,
final goal or intermediate conclusion checks, answer replay, the
positive verdict requirement or the limits on line count and total bytes.
The strengthened suite caught all 25. Each experiment changed one
condition in a separate source copy, verified the restored file hash and
reran the passing control. A first test for a general right-hand term
still failed on quantity because a wild subject became a particular.
Using the same universal quantity on both sides isolated the intended check.

The direct, typed, decision and reference suites passed together three
times before the changes (0.9, 0.4 and 0.5 seconds) and three times
afterward (0.9, 0.6 and 0.7 seconds). The new suite runs deterministically
with no network or files. The other three suites were rerun as controls.
No persistent product change or test removal resulted from the audit.

Fresh review identified three more changes that passed the suite.
Without the path or deletion bounds in `Simp`, an absent position
could leave the proposition unchanged. Earlier tests expected a
different result, masking the error. Both checks now use the original
statement as the claimed result. Parsing a malformed step on a rejected
report also passed. The same malformed claim now requires a syntax
failure for a valid yes report and immediate rejection for altered
evidence, conflict or a negative answer. The final pass caught all
28 changes with passing restored controls.
