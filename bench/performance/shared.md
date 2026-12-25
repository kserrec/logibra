# Term Logibra Step 41.2 · One signed compilation per catalog scan

[Protocol](shared-protocol.md) · [Data](shared.jsonl) ·
[Timing follow-up](shared-blocks.md) · [Grouped data](shared-blocks.jsonl) ·
[Checks](../../LOG.md#step-412)

**Keep this as the private comparison for 41.3.** On the globally
inconsistent 64-name catalog the trial cut scan allocation by 66.22%
and full round-trip allocation by 36.63%. On alternating people 64
it reduced the retained heap but saved only 2.43% of scan allocation.
The 22 completed answers still left 42 names unchecked. A different
compiler fingerprint blocks strict integration.

## Scope and accounting

The [generator](shared.py) edits only the signed module of
[runtime.ml](../../lib/tfl/runtime.ml) in a disposable export. The
first successful compilation produces a vocabulary and immutable
premises. Keep these for the duration of that call and measure the
decrease in its work balance before reserving sources. Reuse them for
a candidate only when its own balance covers that same cost.

[Compilation](../../lib/tfl/signed_terms.ml) traverses the same fixed
input with [positive additive charges](../../lib/tfl/derive.ml).
After the first success there is no new input to validate and no
intermediate cancellation poll. Each prefix therefore fits whenever
the total fits. The prototype charges that total in one debit at the
same stage, skipping a zero cost. When the total would exceed the
available work, it invokes the original compiler, including all
individual debits and the original first failure. This argument
depends on those properties of the current compiler.

The template reservation, ground claim, parsing, source reservation,
base and polarity searches, evidence construction and source replay
still execute. Standalone ground calls always prepare afresh.
No cached answer, assumption or mutable solver state crosses rows.
Checking an enumeration and replaying it each start their own scan.
The public OCaml interface and wire format are identical. Physical
identity of the immutable vocabulary lists now differs. The checks
compare values, references to sources and exact serialized bytes.

## Correctness

The fixed reference at `c409677` and parent at `8d9ea7b` have identical
release inputs. The parent, reference and private build agreed byte
for byte on all 23 [original cases](signed.md). Against both the
reference and prototype, fresh consistency and ground results predicted
399 thresholds and 1,312 case/limit outcomes per build. They cover
the complete binding records, first mentions, reports, proof choice,
base cost, reservations, limit, work and exact ordered suffix. A
disposable one-unit discount was caught at 18,672 on the polarity case.
The first row costs 18,673 including the base and reservation.

[Interleaved checks](shared_probe.ml) ran four programs forward and
back in one process per build. Reversing two membership facts flipped
both verdicts. Renaming the objects and repeating a mention retained
the expected order. A declared object without membership stayed open.
A missing predicate produced its original name error. At 106 limits
per build including the reverse sequence, 24 exhausted before the base
and 82 returned records. Each record survived serialization, replay
at its effective limit and re-export, and failed one unit below it.
Enumeration replay reruns the same decision procedure. These checks
are independent of the scan loop only where they use standalone calls.

The instrumented copy reproduced each canonical record and repeated
the same ordered operations during check and replay. Export performed
no scan. Per scan, the counts below include any interrupted attempt.
Cells count newly built vocabulary list cells. The other tracked
structures, including owners and source replay arrays, matched 41.1.

| Case | Finished / catalog | Compilations before → after | Reuses | Vocabulary cells before → after | Work | Bytes |
|---|---:|---:|---:|---:|---:|---:|
| People 32 | 32 / 32 | 33 → 1 | 32 | 1,122 → 34 | 3,649,376 | 226,160 |
| People 64 | 22 / 64 | 24 → 1 | 23 | 1,584 → 66 | 8,000,000 | 303,522 |
| People 128 | 6 / 128 | 8 → 1 | 7 | 1,040 → 130 | 8,000,000 | 199,349 |
| Conflict 32 | 32 / 32 | 33 → 1 | 32 | 1,122 → 34 | 785,873 | 218,463 |
| Conflict 64 | 64 / 64 | 65 → 1 | 64 | 4,290 → 66 | 2,742,801 | 783,616 |
| Conflict 128 | 99 / 128 | 101 → 1 | 100 | 13,130 → 130 | 8,000,000 | 2,325,540 |
| Conflict 256 | 50 / 256 | 52 → 2 | 50 | 13,158 → 258 | 8,000,000 | 2,380,581 |

The 100th conflict 128 candidate paid 18,362 for preparation and
stopped in source reservation. On conflict 256, a completed compilation
cost 36,538. The final candidate had 13,877 left at compilation.
It entered the fallback and exhausted that balance. Neither attempt
earned an extra row. The people 64 and 128 scans still stopped in
negative replay and positive search respectively.

## Retention and small cases

Four alternating pairs per case, one warmed scan per process. Medians
below divide the whole scan by finished rows, including the base and
the uncompleted attempt. These are descriptive averages. The heap
column measures the change in OCaml live words across full collections
with the program retained and then the result held as well. It includes
measurement bookkeeping. Input occurrence lists were shared in both
versions. Every finished vocabulary now shares the base list.

| Case | CPU ms per row, before → after | Allocated bytes per row | Added live words per row |
|---|---:|---:|---:|
| People 32 | 2.542 → 2.440 | 1,282,647 → 1,231,130 | 1,021 → 817 |
| People 64 | 10.567 → 10.578 | 4,763,358 → 4,647,793 | 1,963 → 1,567 |
| People 128 | 42.012 → 42.554 | 18,953,105 → 18,672,653 | 4,077 → 3,297 |
| Conflict 32 | 0.078 → 0.023 | 86,947 → 34,566 | 290 → 86 |
| Conflict 64 | 0.156 → 0.037 | 168,228 → 56,821 | 481 → 85 |
| Conflict 128 | 0.374 → 0.064 | 345,953 → 102,253 | 866 → 86 |
| Conflict 256 | 1.204 → 0.164 | 722,231 → 203,051 | 1,658 → 110 |

On both 64-name scans the saving was 396 live words per finished
row. People 64 saved 8,712 words in total and conflict 64 saved
25,344. With no rows, both empty controls retained the same number
of words and allocated 88 additional bytes. There is no denominator
for a per-row estimate on an empty result.

Four small controls crossed the 5% alert threshold. Median scan CPU
rose from 38.5 to 41.5 microseconds on the unnamed consistent case,
71 to 79.5 on people 1, and 273.5 to 287.5 on people 4. The first two
also flagged elapsed time. The absent case flagged total process time
(10.35 to 11.09 ms) while its own median scan CPU fell. Each pair of
ranges overlapped. Small-sample overhead remains unresolved. No such
alert occurred at sizes 8 or above or on the balanced full run.

At all four launch lengths on people 64 the same binary per side ran
in both orders. Median full allocation fell from 326,575,920 to
318,948,648 bytes, with 3 major and 153 minor collections on the
prototype versus 3–4 major and 156–157 minor on the reference. Live
words including the surrounding pipeline ranged from 103,426–103,455
and 94,714–94,743 respectively. Median process peaks were 13,968 and
13,520 KiB. Median full CPU was 715.47 and 696.39 ms. These eight
pairs leave the [earlier peak alert](phase40-review.md) open.

## Conflict 64 timing

The first two series each had nine control and nine trial pairs.
All 18 trial pairs had lower scan and full CPU. The worse control
deviation was 55.47% for scan CPU and 29.72% for full CPU, over
the 10% ceiling. Timing is inconclusive in those series. The
allocation comparisons cleared the 5% margin in both orders with
zero calibration deviation. Scan allocation dropped from 10,766,584
to 3,636,560 bytes and full allocation from 58,390,672 to 37,000,600.
The saving repeats at check and replay. Export allocation was identical.
Whole-pipeline live words dropped from 151,693 to 126,349. Median
paired process peak reductions of 3.8% and 4.0% missed the margin.

The [second protocol](shared-blocks.md) used the same binaries and
the existing Step 40.2 schedule. In each order, nine blocks paired
the reference with the parent for calibration and with the prototype
for comparison. Each comparison used four pairs of fresh children
with six warmed calls per stage. There were 288 children and 288
opposite-build replays. The grouped recording's fixture row is the 41.1
reference for comparison. The limit sweep ran in the first study.

The table shows median block values in each order. Each block value
is the mean of four per-call measurements. Percentages in parentheses
are the median reductions within paired blocks. Every trial block
improved on these measures. The two scan timing controls still exceeded
10% noise. Only the **full round trip** cleared the timing rule. It
includes source compilation, solving, checking, exporting, then
replaying with the expected request.

| Metric | First order, reference → shared | Reverse order, reference → shared | Control noise | Decision |
|---|---:|---:|---:|---|
| Scan elapsed ms | 11.80 → 2.39 (79.08%) | 10.68 → 2.33 (78.19%) | 11.06% | Inconclusive |
| Scan CPU ms | 11.75 → 2.39 (79.09%) | 10.64 → 2.32 (78.16%) | 10.72% | Inconclusive |
| Scan MB | 10.77 → 3.64 (66.22%) | 10.77 → 3.64 (66.22%) | 0% | Gain |
| Full elapsed ms | 62.45 → 36.55 (41.28%) | 58.26 → 33.12 (45.09%) | 6.82% | Gain |
| Full CPU ms | 62.44 → 36.44 (41.36%) | 58.02 → 33.02 (45.06%) | 6.77% | Gain |
| Full MB | 58.39 → 37.00 (36.63%) | 58.39 → 37.00 (36.63%) | 0% | Gain |

At batch six, median block peaks dropped from 23,473 to 21,660 KiB
and 23,454 to 21,693 KiB. This probe holds multiple results. Its
post-collection live words matched the first study. Keep the two
process peak measurements separate. These are local measurements on
one contradictory catalog. There is no latency guarantee or speed
claim for consistent catalogs.

## What remains private

All four builds passed 53 frozen evidence records and the process
checks, including resource failure, partial results, recovery, and
wrong-request and low-work replay. The timed build's compiled
`Runtime` interface was byte-identical to the reference and parent.
The diagnostic build adds `Signed_meter` to Dune's generated module
list. Its compiled interface differs. Only the ordinary builds
contributed to the paired timing comparisons.

The project fingerprint started with `ba3643c9` for the reference
and parent, `7d5a51b0` for the prototype and `b9340dff` for the
diagnostic build. Foreign pins were refused even with equivalent
proofs. No change enters the installed library. Moving this result
into production would require an explicit decision on accurate
compiler-specific IDs and the remaining compatibility gates.

The conflicting catalog closes on its base. A consistent catalog
still performs both polarity searches and their replays. Reusing the
immutable premises removes little of that cost. For 41.3 compare
against this implementation and keep the original fresh ground
controls. The strongest evidence for using this change is on
catalogs where inconsistent premises end the search early.

## Reproduction

From the repository root with Python 3.12, check the saved
recordings and obtain per-case distributions and both timing decisions.

```sh
python3 -IB bench/performance/test_shared.py
python3 -IB bench/performance/shared_report.py bench/performance/shared.jsonl
python3 -IB bench/performance/shared_report.py --blocks bench/performance/shared-blocks.jsonl
```

For a fresh comparison use local Git history, Linux procfs and the
locked OCaml 4.14.5 switch. The recorded host used Python 3.12.3,
Linux 6.17 and an Intel i5-8350U. Run each command without other
builds. The archived runs used the same disposable trees with the
driver functions invoked in stages. The commands below rebuild each
series from the pinned revisions. Keep each output with its SHA-256
sidecar. A failed collection leaves its partial file.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/shared.py "$work/grid.jsonl"
opam exec -- python3 -IB bench/performance/shared_blocks.py "$work/blocks.jsonl"
```

The [reader](shared_report.py) checks the recorded proofs by digest,
reconstructs the expected charges and copy counts from 41.1 and
verifies sample identity, order, timing bounds and completion. The
digests detect drift in the archived runs. Only fresh execution
checks the solver and the actual records. No timing threshold runs
in the test suite.
