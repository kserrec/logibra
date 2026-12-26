# Step 44.3a · Recheck the 44.1 position index

Freeze before building. See [44.1](traversal-protocol.md) and the
[compatibility matrix](README.md). Keep its original inputs, negative
results and interpretation. No compiler, release, threshold, tuning or
collection-setting changes. Use the fixed 40.1 tree
c40967762ce6521812d541b01451adf4bebf254a, parent
4a5256b7135c4fbb9adbb989eb472be272f27402 and the exact 44.1 private
editor built on that parent. Require identical library and binary
sources across the two controls and check all three editor hashes
against the 44.1 reader. Use the same locked release settings, five
suites, CLI, project, frozen replay and process checks. Keep the
historical byte-visit observers out of the timed builds.

**Reason to repeat.** On the archived four-replacement batch, dense
builds finishing two major collections peaked near 13 MiB and those
finishing three near 17 MiB. That association does not identify the
cause. Check if longer runs narrow peak variability. Predict lower
allocation and wall time for both long targets, no meaningful change
for small inputs and no higher peak or retained heap on edits.
Resolve the control even if the conclusion is to stop.

## Fixtures and budgets

* Reuse all 19 cases in their original order, inputs and timed actions.
  Multiply tiny and Unicode batches by eight, 1023 through 1025 by two,
  edits and errors by four, invalid and format by eight, over and
  completion by four, stable by 64. Leave the other seven cases at
  their original lengths. This is one new series with increased
  batching, no selective timing retries. Reuse the unmodified 44.1
  measurement client, checks before and after the loop, peak VmHWM,
  retained live words, allocation, CPU, monotonic wall time and GC
  counts. Reconcile every original untimed answer against the archive.
* Seed 44301 plus the ASCII suffix "a" as a string for development.
  Derive a new input seed from the first eight SHA-256 bytes of
  ASCII "logibra-editor-recheck-" followed by the full parent,
  big endian. Reserve the final confirmation seed. Generate 256 and
  4,096 mixed-scalar comments from letters, accents, combining marks
  and emoji. Time warm hover below the threshold (4,096 calls) and
  definition on the long input (512 calls). Check exact declared and
  statement ranges. Use fresh mixed-line strings near multiples of
  128 for the independent UTF-16 position and cursor oracle. Retain
  the original position checks and 124 framed responses.
* Exercise the actual server through one 32-cycle connection per
  measured child. Each cycle opens, edits, ignores a stale edit,
  rejects an incremental change, accepts a syntactically invalid
  full change, repairs, closes, reads after close, reopens the same
  URI and version with different text and closes again. Exercise
  the small and long inputs, alternating definitions, hover, a
  surrogate interior, exact spans and ordered diagnostics. Compare
  all bytes with the fixed server and independently check framing,
  request IDs, publication versions, empty results and state changes.
  Measure whole-process peak (GNU time with a native parent), wall
  and CPU including transport and startup. Separately observe live
  words after full collection in a copy of that same server after
  dispatch at open, replacement, invalidation, syntax errors, repair,
  close, reopen and close. Require its output to match the real server.
  Record first, last and largest values per checkpoint, compare maxima
  across paired runs. Forced collections cannot describe natural RSS.
* Run each measurement series serially on one allowed Linux CPU,
  selected once at the start of that series by greatest idle tick
  fraction over three seconds (lowest index on ties). Include raw
  idle samples, load, affinity and host information. Allow 768 MiB
  and 12 seconds per measured child, 600 seconds per build, 900 seconds
  per study (preparation, native calls, server runs). Preserve every
  failure and incomplete file. Editor actions have no proof or logical
  work charge.

## Decision

Use the exact original alternating schedule for every case, two
opposite starting orders of nine pairs for fixed vs parent and parent
vs trial. Apply study.calibration and ground_report.decision to each
metric separately. A control above 10% is inconclusive. Otherwise
use the larger of 5% and the worst eighth of nine absolute paired
deviations. Flag a median increase above that margin in either order.
For gains require a median reduction beyond it and at least eight
improvements out of nine in both orders. Reuse traversal_report.verdict
on all native metrics without a retry. Require gains for wall and
allocation on both 44.1 targets, no unresolved or adverse results on
any control, no unexpected behavior and no growth in the final closed
heap beyond the calibrated margin relative to the first closed sample.
Apply the same adverse and noise gates to server wall, CPU, peak and
live maxima per checkpoint. Keep the trial private and end this line
if any gate fails. A clean result only permits a separate integration
and reprofile against both controls. No speed assertions in CI.
