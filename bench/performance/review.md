# Term Logibra performance baseline review

[Protocol](review-protocol.md) · [Original results](baseline.md) ·
[Allocation and batches](study.jsonl) · [Grouped pairs](blocks.jsonl)

**Decision.** Proceed to a private test of the ground-key size bound
in Step 40.2. Two independent measurement techniques put rendering at
about half the allocation on path 8. The timing controls only support
some comparisons. There is no measured optimization here.

## What the checks catch

[CLAUDE.md](../../CLAUDE.md) says “Tests protect concrete threats”
and “Never rewrite negative results or historical documents to improve
the new project narrative.” This review covers the harness at
`f00d902` and its saved trials. The installed library, commands, older
trials and original calibration recordings are unchanged.

**Confirmed gap.** The old summary correctly rejected a missing or
reordered pair. It accepted a work count of zero for path 8, success
on the refused path 16, a replacement proof digest, a negative wall
time and a comparison with no build or process controls. The old live
driver checked the actual answers. The reader trusted those decisions
after serialization. Comparing two recordings alone would miss the
same incorrect claim on both sides.

[report.py](report.py) now binds deterministic outcomes, including
partial coverage, inputs, work, bytes and proof and result digests,
to the original baseline using a fixed checksum. It checks the
layout, revision and lock agreement, control results, timing and
collection fields, order, sample counts and elapsed time. The first
three new test groups produced 15 failures against the historical
reader. Additional probes caught Boolean false accepted as exit zero
and a total elapsed time shorter than the samples. Both are now
rejected. An incomplete or failed comparison cannot support a ratio.

Independent review found that deleting both private labels could make
the first revision of the reader treat a diagnostic run as strict.
New recordings require a comparison mode and the candidate compiler
stamp in separate rows. The reader derives the expected project ID
from that stamp and checks the mode against it. The old layout is
accepted only with the original harness digests. The reader also
rejects fractional profile byte counts, blank allocation larger than
render allocation, impossible CPU totals and malformed host fields.

These checks cannot establish that someone really ran the benchmark
or detect every fabricated but plausible timing. Only a live rerun
compares actual proof bytes, matches independently supplied requests
and checks the OCaml verifier. Two copies of Logibra share verifier
logic. The small independent predicates check answer states and order.

**Live controls.** [mutations.py](mutations.py) rebuilds only separate
temporary exports. It exercises the same observation function as the
paired runner directly. This prevents an earlier compiler fingerprint
mismatch from taking credit for detecting a semantic error. Each edit is
restored and the same check passes again before another edit.

| Isolated change | Workload | Detection |
|---|---|---|
| Reverse parent order while keeping the result | Path 4 | Exact wire comparison |
| Reverse projected groups | Cycle 4 | Ordered expected pairs |
| Subtract one from the reported work | People 32 | Recorded cost |
| Lose the location span on refusal | Path 16 | Exact diagnostic comparison |
| Reverse the unchecked tail | People 64 | Full remaining catalog in order |
| Change only the compiler source by adding a comment | Family | Strict identity fails, private comparison checks both approval directions |
| Change the reported project profile | Family | Project response differs outside the predicted IDs |

All seven controls passed three times, including restoration. The
earlier five offline tests also passed three times. The pair-order
control was independently challenged. The tests of historical round
counts and low replay work were read and rerun. No test was removed.

**Arithmetic controls.** The initial tests for the new studies checked
record order but missed a calculation using only the first pair of
each group. Independent review showed it would change the path-8
solve wall deviation from 9.89% to 11.49%, reversing the timing
decision. Using the maximum instead of the eighth value would give
21.90%. The [tests](test_baseline.py) now check a hand-computed 6%
deviation with unequal subpairs, one and two outliers, and a 30%
median from unequal sample sizes. In separate in-memory trials the
tests caught both calculation changes, a median fixed at zero, a
removed sample minimum and acceptance of unresolved stacks. Each
test passed again on restoration.

A second review found that uniform test blocks hid pooling across all
nine observations. That would have reduced the path-8 solve margin to
5%. Using signed differences would have made four inconclusive dense
graph timings appear usable. Varying the deviations in both directions
and permuting the three allocation samples exposed both shortcuts and
selection of a fixed sample. The tests also catch using the eighth value
as the median, repeating the first block and dropping the child limit.
Another reviewer showed that using half the reference measurements
could still pass because the two halves had the same mean. The test
now varies the reference scale by block and launch order, uses unequal
halves and rotates each block through the deciding position.
Two sequential 7.2-second stages had passed the study reader's
individual 12-second checks. Both readers now enforce the total.

**Live validation.** After tightening the load check, two integration
runs reached the last row and failed. Python returned a tuple before
serialization where the reader required a JSON list. Both writers now
build that row with a list. The offline test exercises this check
before serialization. The two failed runs are excluded from timing
decisions, as are all concurrent integration checks.
Fresh strict and private runs each completed all eight cases and
144 samples. The final independent test review confirmed that even
using any two of the four reference subpairs fails the test. Both
original recordings yield the same summaries as at `f00d902`.

## Allocation

The original probe surrounded each render with counters and subtracted
blank calls. The new [OCaml client](probe.ml) samples allocation stacks
in the unmodified library during ten compiled solves. Each sampled word
counts at most once under `Rule_syntax.render`. The tests compare the
warm-up answer to every measured answer and cross-replay the exported
proof in the second process.

| Input | Render samples / total per process | Stack estimate | Original estimate |
|---|---:|---:|---:|
| Path 8 | 14,993 / 29,181 | 51.38% | 51.68% |
| Cycle 8 | 16,509 / 32,270 | 51.16% | 51.05% |
| Dense 8 | 4,218 / 11,618 | 36.31% | 36.86% |

All three estimates fell within the registered three percentage points.
No sampled stack lacked all names. The three fresh processes for each
case gave identical counts. Treat these as one sample pattern per case,
without a threefold increase in independent evidence. A 64-frame stack,
sampling and inlining can affect attribution. Neither method establishes
a latency saving or how much allocation can safely be removed.

## Timing decisions

The [batch study](study.py) used 216 separate timed processes. The
second study used 144. Both used the locked native release profile,
eight available logical CPUs and identical sources on the same Linux
host. One-minute load averages went from 4.27 to 3.89 and from 3.22 to
2.50 respectively. These are observations on a shared machine.
Per series we take the absolute relative difference within each of
nine pairs. The table gives the **larger eighth-smallest difference**
of two series with opposite initial order. Lower means less noise.
Raw CPU, allocation and collection observations accompany the wall
times. Neither comparison changes the work allowance.

| Workload | Original → larger batch | Solve wall variation | Full pipeline wall variation |
|---|---|---:|---:|
| Path 2 | 32 → 256 | 38.53% → 22.22% | 24.34% → 21.38% |
| Path 8 | 1 → 6 | 44.97% → 23.77% | 27.49% → 14.20% |
| Dense 8 | 1 → 6 | 29.68% → 20.61% | 16.73% → 17.13% |

Larger batches helped five of six measures. All remained inconclusive
under the 10% ceiling. CPU deviations were similar to elapsed deviations.
Waiting off CPU alone cannot account for that pattern. These observations
do not separate CPU frequency, contention and other system effects.

For the path-8 follow-up each observation averaged four six-call batches
per side in the order AB BA BA AB, reversed on alternate observations.
This keeps both sides equally represented early and late. Each entry
below gives the median and eighth deviation in percent. Different host
load could also explain some of the improvement.

| Path 8 | First order | Reversed order | Margin on this run |
|---|---:|---:|---:|
| Solve wall | 4.68 / 9.89 | 2.96 / 7.48 | 9.89% |
| Solve CPU | 4.91 / 10.27 | 2.75 / 6.84 | Inconclusive |
| Full wall | 0.98 / 7.27 | 2.54 / 4.63 | 7.27% |
| Full CPU | 1.15 / 7.12 | 2.47 / 4.58 | 7.12% |

Do not transfer those margins to a different run or method. For 40.2
recalibrate alongside the candidate using the same grouped schedule.
Use [the review rule](review-protocol.md#timing-controls), including
the 5% floor, 10% ceiling and both directions of launch. A null margin
in the study is inconclusive. The original single-series margins in
`report.py` remain descriptions of the old protocol. They cannot clear
a new performance decision. No timing threshold runs as a CI test.

## Compiler compatibility

[identity.py](identity.py) independently computes the documented framing
over the declared compiler inputs and the two modules of the fixed family
example. On a compiler-only change the true fingerprint must change.
The strict comparison still stops. No caller's approval carries forward.
In the explicit private mode the driver predicts the exact new response
from the independently calculated IDs. It checks each build's own pin,
rejects the other build's pin for asking, exporting and replaying, and
requires identical proof bytes, logical IDs and all other response bytes.
Every workload in the summary carries `strict_v1: false` and the
difference. This mode is diagnostic only. It has no installation path
and grants no exception to the strict contract.

The minimum policy decision before shipping such an edit is whether to
allow correct compiler-specific build IDs across versions while keeping
old pins invalid on changed compilers. No such change was made.

## Reproduce

From the checkout with Python 3.12 and the locked opam switch, check
the saved data and mutation controls with

```sh
python3 -IB bench/performance/test_baseline.py
python3 -IB bench/performance/study.py bench/performance/study.jsonl
python3 -IB bench/performance/study.py --blocks bench/performance/blocks.jsonl
opam exec -- python3 -IB bench/performance/mutations.py
```

To take fresh measurements, use new paths for each run.

```sh
opam exec -- python3 -IB bench/performance/study.py --measure /tmp/logibra-batches.jsonl
opam exec -- python3 -IB bench/performance/study.py --measure --blocks /tmp/logibra-blocks.jsonl
opam exec -- python3 -IB bench/performance/run.py /tmp/logibra-strict
python3 -IB bench/performance/report.py /tmp/logibra-strict/raw.jsonl
```

To measure a **committed private compiler prototype** at HEAD, add
`--private-compiler` to the runner command. That mode requires a real
change in compiler identity. Running the strict command remains the
test for eligibility. The historical fixture and both timing studies
are offline and need no service or new library.
