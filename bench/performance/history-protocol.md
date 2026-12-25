# Term Logibra Step 42.1 · Replaying application histories

Freeze before collection at `6a69eaa8d5aa5c0b9e3dc0c2c10ce0610febe963`.
Use [the compatibility rules](README.md), the [40.3 model](rule-protocol.md)
and the [37.12 oracle](../compare/dispute_protocol.md). Rebuild the
39.1 reference and this step's parent separately with the release lock.
Require the same compiler, project, process and frozen proof controls.
Use an additional disposable copy of the parent to log cache branches.
Expect a different compiler and rejection of the old project approval
only in that copy. Require byte equality with both ordinary clients.
No change to the release, work prices, caches or historical studies.

## Predictions and checks

* Interleave two clients at each of 256 masks, starting at revisions
  1 and 2. Expect 18/15 support only, 58/59 opposition only, 6/5 both
  and 174/177 neither. Four lose support. The Director amendment can
  remove a reason without removing support. Change rules on the same
  source and change back. The embedding snapshot covers the source
  and API version. Different rules must still fail replay.
* Withdraw every present observation individually and execute every
  additional minimal cut from the independent subset oracle. Reverse
  the edits. Check intermediate states too. Use the two explicit
  signs as separate integrity constraints. Check actual bindings,
  every ordered step, newest eligible parent, written occurrence,
  code point location and signed answer. Recover every minimal reason
  using all fired alternatives and compare its cuts with the oracle.
  A parent chain alone need not contain all the alternatives.
* Repeat the five 40.3 graph families at seeds 40031–40038. Remove
  and restore an edge or identity, add a duplicate and retract it,
  and move source with a Unicode comment. Include malformed edits,
  independence of retained clients and changed locations at equal
  logical state. Require the independent ordered derivations, both
  signs of Reach over every pair and the ground embedding answer.
* Compare a fresh compilation, a compiled program with a fresh
  evaluation, the versioned session and its repeat. Check exact,
  one above, one below and one unit of work, partial suffix, refusal
  and recovery. Check embedding edits, evidence, request-bound replay,
  changed query, stale snapshot and cross-build re-export. Exercise
  supervised cancellation after creating a candidate before publication,
  then recover. Reject changed explanations even at an unchanged verdict.
* Record actual initial-index and rule-pass decisions. Distinguish
  first evaluation, changed domain, changed rule, changed reads and
  discarded suffix. Hits must preserve work. Expect every pass on
  an immediate repeat to hit. The embedding support path does not
  use the integrity cache. Use two full deterministic passes.
  Stop on any disagreement. Preserve incomplete output.

## Cost observations

Use two representative targets, the disputed payment and the 40031
diamond. Measure fresh compile plus integrity, compiled integrity,
cached integrity, edit plus integrity, invalid edit, embedding ask,
proof export including generation, and replay separately. Nine fresh
processes per target per strict build with alternating build order.
Warm up once before batches of 16 payment or four graph calls. Record
per-call monotonic elapsed and CPU milliseconds, allocation, work,
wire lengths, peak process memory and collected live words. Compare
results outside timed intervals. Describe medians and ranges, with
throughput from the reciprocal of median elapsed. No speed decision
or claim across revisions. Reserve a calibrated comparison for 42.2.

For retained heap, alternate two clients through 512 seeded toggles
(seed 42001) and the exact reverse 512 edits. Keep only current
versions. Check fresh results on every edit. Sample live words after
full collections every 64 edits including both endpoints. Repeat three
times per strict build. Distinguish retained heap from total allocation
and process peak. Report observations without a leak or tail claim.

Use Python 3.12, locked OCaml 4.14.5, Linux, the default 8,000,000 work
limit, 768 MiB address space and 12 seconds per native invocation,
600 seconds per build and 900 seconds per recorded series after setup.
Split deterministic batches by mask or graph if necessary. Preserve
the record of a stop before retrying. Store raw measurements, compact
input and output hashes and reproducible generators. No timing gate
in offline tests.
