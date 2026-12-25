# Term Logibra Step 41.5 · Checking repeated signed bases

[Protocol](checker-protocol.md) · [Controls](checker/controls.jsonl) ·
[Primary blocks](checker/blocks.jsonl) · [Other workloads](checker/grid.jsonl)
· [Tests](test_checker.py) · [Log](../../LOG.md#step-415)

**Keep this as a private experiment.** On people 32 the prototype
cut replay CPU by 17.52% and 17.17% in the two launch orders. Replay
allocation fell by 9.88%. Replay wall time was inconclusive. The
full path from compilation through replay took 12.18% and 10.79%
less wall time. Every proof byte and observed charge sequence matched.

There are three reasons to stop short of adopting this implementation.
Fifteen secondary workloads triggered timing warnings. The largest
alternating case paid for recording the base and then had to fall
back to fresh checks. The private build also changes the compiler
identity. Keep the existing implementation for subsequent trials.
The most useful follow-up on this idea would test a compact charge
representation and whether the overhead can be avoided for short
or non-repeating proofs, with fresh calibration on the adverse cases.

## Primary case

People 32 is the largest complete alternating scan on the original grid.
It returns 32 rows in 3,649,376 work units, exporting 226,160 bytes.
The [144 observations](checker/blocks.jsonl) came from fresh processes
in two series of nine blocks. Within each block we compared reference
against parent and reference against prototype, reversing which pair
went first and alternating the order ABBA or BAAB. We averaged the
two readings per side in each comparison before taking paired ratios.
Every call followed a warm-up. The timings exclude startup and use
uninstrumented release builds.

The table shows **median percentage reductions** from the reference.
Negative numbers indicate increases. Noise is the worse of the two
eighth-smallest absolute relative deviations on the reference/parent
pairs. The decision margin was the greater of noise and 5%, with no
timing decision above 10% noise. Every gain below had nine of nine
improving blocks in each order.

| Measure | First order | Reverse order | Noise | Decision |
|---|---:|---:|---:|---|
| Typed check wall time | 12.59 | 17.59 | 7.48 | Gain |
| Typed check CPU | 13.59 | 18.04 | 5.70 | Gain |
| Typed check allocation | 10.76 | 10.76 | 0.00 | Gain |
| Replay wall time | 18.24 | 17.24 | 10.18 | Inconclusive |
| Replay CPU | 17.52 | 17.17 | 7.78 | Gain |
| Replay allocation | 9.88 | 9.88 | 0.00 | Gain |
| Full wall time | 12.18 | 10.79 | 5.14 | Gain |
| Full CPU | 9.92 | 10.52 | 5.23 | Gain |
| Full allocation | 6.94 | 6.94 | 0.00 | Gain |
| Live words | −0.31 | −0.31 | 0.00 | Within margin |
| Process peak | −4.74 | −4.33 | 1.07 | Within margin |

The full path compiles the source, solves, checks the typed result,
exports and replays with a held request. Both verification calls start
fresh. Median replay allocation fell from 46,407,480 to 41,823,632
bytes. The same saving appeared twice on the full path, from
132,024,832 to 122,857,136 bytes. Peak residency covered the whole
process. Live words were measured after a full collection at the end
of the probe. Neither is a measurement of just the charge log.
The machine had eight available logical CPUs and the one-minute
load average rose from 8.01 to 9.36 during the primary series.
Comparisons apply to paired runs here. Do not infer changes in
speed from absolute timings across different steps.

## Where the trade-off changes

The [secondary grid](checker/grid.jsonl) has two opposite pairs per
case except for eight pairs on people 64. These are descriptive
medians. Each row below gives the reference and prototype separately.

| Input | Replay CPU in ms | Replay allocation in bytes | Process peak in KiB |
|---|---:|---:|---:|
| Unnamed | 0.120 / 0.101 | 39,920 / 40,464 | 7,144 / 7,184 |
| Empty conflict | 0.164 / 0.183 | 53,840 / 54,504 | 7,208 / 7,184 |
| People 2 | 0.456 / 0.621 | 191,328 / 188,320 | 7,674 / 7,688 |
| People 16 | 28.061 / 26.200 | 7,956,760 / 7,331,936 | 10,054 / 10,056 |
| People 64 | 589.317 / 482.937 | 111,989,336 / 99,552,776 | 13,996 / 14,414 |
| People 128 | 684.311 / 719.509 | 118,851,608 / 119,129,656 | 12,722 / 12,754 |
| Conflict 64 | 69.922 / 77.560 | 26,340,536 / 25,530,312 | 16,510 / 15,546 |
| Conflict 128 | 231.212 / 236.709 | 79,069,424 / 76,653,368 | 27,074 / 27,116 |
| Conflict 256 | 267.924 / 260.222 | 82,073,960 / 79,699,496 | 32,210 / 28,750 |

On people 64, across matched launch path lengths 24, 33, 128
and 256 bytes, median full-path collections fell from 157 minor
and four major to 144 minor and three major. Process peak rose by
418 KiB overall. The difference varied by location. On people 128
the log overflowed. The same direct checks ran on both builds.
The prototype allocated an extra 278,048 bytes on replay and had
one more major collection at the median over the full path.
On the two cases without named candidates there were no hits and
a small allocation cost. On global conflicts a base check can fail
quickly, leaving little source work to save.

The 5% secondary warnings were all timing-related. Replay CPU rose
past that threshold on empty conflict, people 1, 2 and 128, and
every conflict size from 2 through 64. Check or full time also
flagged aliases, polarity, clash, people 16 and conflict 1. For
example, replay CPU on conflict 64 rose by 10.92% and on people
128 by 5.14%. These small series cannot distinguish a regression
from run variability. They also cannot establish that the risk
is negligible. The reader exposes every flag and range, including
cases where different stages moved in opposite directions.

## Precisely what was reused

[Step 41.4](replay.md) found that verifying a decoded signed catalog
usually dominated replay CPU on the alternating people cases.
[Evidence_check](../../lib/tfl/evidence_check.ml) reconstructs
the result from the request. Each candidate in that reconstruction
independently searches for a model or refutation of the same premises
and checks it on the original source trees. It may also search and
check under the two opposing assumptions. The proposed optimization
targets the repeated **source checks of the unassumed base**.

The [driver](checker_trial.py) builds a private version of the
signed scanner inside the checker. It extracts the relevant functions
from the pinned runtime and source interpreter and uses public
accessors for the program. This permits an experiment confined to
verification with no new public entry point. The cost of adapting the
program and any differences in compiled code are included. Duplicating
that logic would carry a maintenance cost in a shipped implementation.

1. Recompute the base and validate it directly on the sources. Save
   its result and sequence of charges only after successful validation.
   The [entry](checker_base.ml) belongs to this reconstruction alone.
   It never gets attached to a caller's object, the failure mode in
   [41.3](base.md).
2. For each newly computed certificate, require no assumption, the
   very same premise list, structurally equal vocabulary including
   indices, and equality of the complete model or refutation. Replay
   the individual debits with the ordinary budget function. On a
   mismatch use fresh source verification. Always check assumed
   obligations afresh.
3. Keep the complete result comparison with the submitted evidence.
   The checker never obtains its key, proof of the base, or prices
   from that submission. It can do less work internally even for an
   invalid submission, which must still fail at the final comparison.

The charge log grows from 32 to at most 16,384 integer slots.
That bounds the final backing array at 128 KiB of payload on this
machine. Array growth also allocates intermediate storage. If the
base takes more charges than fit, every repeated check uses the
ordinary interpreter. The public work and evidence ceilings stand.

## Checks before timing

The reference at `c4096776`, parent at `8ca542ff` and private
prototype produced identical records and answers for the 23
[signed controls](signed-protocol.md). Every wire agreed with
the 41.1 digest. Each build checked a peer's record with its own
expected request and re-exported the exact bytes. They agreed on
the original, all 52 frozen operations, adjacent work and byte
limits, hard traversal limits, process results and error precedence.
The same 64 small programs as 41.3 matched the two-point interpreter
for both signs, interleaved in both orders.

The [diagnostic builds](checker_meter.ml) traced one verification of
each record before a producer call in the process. A debit is an
ordered triple of budget limit, remaining work before the call and
requested amount, encoded as three little-endian 32-bit integers.
The trace includes attempted debits at exhaustion and nested budgets.
Counts and SHA-256 digests matched on all 23 scans, totaling
10,265,133 calls on each side. Adding the debits would double count
nested budgets. The counts are event totals, never units of CPU time.

| Case | Direct base checks before → after | Assumption checks on both | Source term visits before → after | Replayed charges | Typed wire visits |
|---|---:|---:|---:|---:|---:|
| People 32 | 33 → 1 | 64 | 174,208 → 106,624 | 70,688 | 16,286 |
| People 64 | 24 → 1 | 46 | 494,387 → 303,027 | 195,799 | 22,129 |
| People 128 | 7 → 7 | 12 | 530,700 → 530,700 | 0 | 13,505 |
| Conflict 64 | 65 → 1 | 0 | 260 → 4 | 576 | 31,797 |
| Conflict 128 | 100 → 1 | 0 | 400 → 4 | 891 | 93,916 |
| Conflict 256 | 51 → 1 | 0 | 204 → 4 | 450 | 94,938 |

Across the grid, 371 hits left 29 direct base checks, 598 searches
and 196 assumed checks. The latter two counts matched the reference.
Direct visits to model points fell from 9,342 to 6,490 and refutation
steps from 1,358 to 242. The typed reader and expected-request traversal
still visited 292,782 nodes. These counters exclude the cost of
comparing the keys. The [raw controls](checker/controls.jsonl) also
record visits on unfinished rows. People 64 completed 22 rows and
started a 23rd repeated check. People 128 completed six and fell back
to fresh checks. Conflict 128 and 256 completed 99 and 50 rows.
All remaining names stayed unchecked. A weak reference to the backing
array was clear after a full collection on return in each diagnostic
test. This checks reachability at that point, without measuring
temporary peak usage.

### Attempts to falsify the result

- With consistent premises the repeated check began at 18,120 units
  and the first row finished at 18,673. With inconsistent premises
  these values were 15,757 and 15,809. At each boundary and one unit
  on either side both traces agreed, including failure partway through
  the charges. Underfunded verification with a larger saved request
  was refused. The [client](checker_probe.ml) also compared 23
  consecutive positive limits on a one-fact base. Removing each of
  the five key conditions in turn failed a distinct control.
- Three additional [native tests](checker_cases.ml) ran in disposable
  copies of `test/test_evidence.ml`. This preserves the source bytes
  pinned by 41.4. They cover self-referential and missing parents,
  changed bindings, repeated and changed proofs, work fields, opposed
  assumptions, stale requests and recovery.
- Fourteen wire edits across polarity, conflict and dense recursive
  support were rejected before and after production in the same
  process. They included an older parent, dropped dependency, swapped
  candidates, mismatched assumption and incorrect work. Separate
  diagnostic replays reached the same debit sequence for the wrong
  proof as for the valid one. A different legitimate request remained
  valid in isolation and was rejected by an external request check.

The checker and producer use the same underlying signed calculus.
An independent call provides isolation from producer state. It
cannot exclude a shared error in the calculus. The small-model
controls check verdicts for their narrow fragment only.

## Compatibility and reproduction

The ordinary release inputs matched. Compiled interfaces for runtime,
signed terms, signed replay and evidence were byte-identical on the
three uninstrumented builds. Codec and schema bytes matched on all
five. The prototype changed the project fingerprint from `ba3643c9…`
to `2c798f03…`. Foreign approvals were refused. Integration would
at minimum require a decision allowing accurate compiler-specific
identities with the existing pin checks intact.

The recorded series used Linux procfs, Intel i5-8350U, Python 3.12.3
and locked OCaml 4.14.5. The [reader](checker_report.py) checks
recording and source digests, build identity, order, exact controls,
trace comparisons and timing decisions. Its output includes per-case
work, status, bytes, counts, stage distributions and collection counts.
It checks completion before looking for the checksum. The saved
series have distinct executable images. The reader rejects a digest
assigned to two compilers and detects exchanges of known images
against the pinned controls, even when sample labels follow the swap.
New builds can have path-dependent hashes. An offline reader cannot
authenticate an unseen executable or prove that a claimed run occurred.

From the repository root, verify the saved series offline.

```sh
python3 -IB bench/performance/test_checker.py
python3 -IB bench/performance/checker_report.py bench/performance/checker
```

To collect a fresh series use Linux, the locked switch and Git history.
The recorded run used the same preparation, native suites and
collection functions in stages. Keep partial files on failure.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/checker_trial.py "$work/checker"
```
