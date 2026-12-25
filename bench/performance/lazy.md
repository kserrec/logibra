# Step 43.2 · Finding an early model without building the whole matrix

[Protocol](lazy-protocol.md) · [Prototype](lazy_columns.ml) · [Builds](lazy_builds.py)
· [Collector](lazy_trial.py) · [Validation](lazy_report.py) · [Work log](../../LOG.md#step-432)

**Keep the prototype private.** On the open 13-credential question
the solver needed only two of 16,384 columns. Checked ask time fell
from 23.51 / 26.74 ms to 0.070 / 0.068 ms in the two launch orders.
Allocation fell from 3,472,752 to 78,744 bytes per ask. This shortcut
helps when a single region supplies an early witness. It does nothing
to prove a tight upper bound. The original timing rule failed to
confirm both targets, and the project fingerprint changed.

## Why returning early is sound here

In the [applicant example](regions.md#two-questions-about-the-same-applicants),
each credential has at most one exception. The empty population
satisfies the premises and the query. A single applicant with no
credentials satisfies the premises and falsifies the query. The answer
is open. The [original solver](../../lib/tfl/counting_decision.ml)
builds one column per possible membership pattern before testing
whether one pattern alone can witness the denial.

1. Keep the empty model first. Below 256 masks or on a failed shift
   or reservation guard, run the original solver. Otherwise try the
   first 16 masks in the original order using the same coefficients
   and [single-column test](../../lib/tfl/region_automaton.ml). An
   accepted column gives the same mask and multiplicity because each
   previous test failed and later columns have no influence on it.
2. Reconstruct the full cost. Rows here are pure functions of membership
   answers. For each row, execute on a partial assignment. Split at
   the first unknown atom. The two children exhaust disjoint halves
   of the remaining masks. On a completed path every extension makes
   identical observations, including repeated lookups, signs, byte
   lengths and short circuits. By induction the sum of complete path
   costs times multiplicities equals the full membership charge.
   Only this total can be regrouped. The order of witness choice and
   of the original solver on failure remains significant.
3. Limit the trial. Prefix fuel is at most the smaller of the reservation
   and remaining allowance after reservation. The partition permits at
   most min(4,096, masks / 2) charged visits per row across retries.
   Check remaining work by division before multiplying. Commit the
   reservation, all membership costs and all attempted single tests
   together only when they fit. Every charge is nonnegative, so the
   original execution could have reached that witness. Later conversion,
   subsequent branches and checking can still refuse.
4. On a miss or insufficient fuel, discard the attempt. The untouched
   budget enters the original dense path, including its first failing
   debit. No pruning based on an unsuccessful prefix, no inference
   about unseen regions, no change to closure search or verification.
   A failed trial does extra physical work. Neither the general worst
   case nor the public work ceiling improves.

The proof depends on these specific row implementations, including
[comparison](../../lib/tfl/counting_decision.ml) and
[share](../../lib/tfl/proportions.ml) rows. A future coefficient with
side effects or unmetered expensive work would require fresh review.

## What the checks established

The [checks](lazy/check.jsonl) compared the fixed 39.1 build, parent
`519f7321`, private variant and separate counter build. All 50 earlier
cases matched the [43.1 records](regions/check.jsonl) byte for byte,
including every proof, diagnostic, work total and verification threshold.
The independent population and reachable-state checks ran again.
The checker used the original columns wherever a closure required them.
No result on the 43.1 grid changed category.

| Credentials | Original completed | Trial prefix completed | Dense fallback completed | Partition leaves visited | Result |
|---:|---:|---:|---:|---:|---|
| 8 | 512 | 2 | 0 | 34 | open |
| 10 | 2,048 | 2 | 0 | 42 | open |
| 12 | 8,192 | 2 | 0 | 50 | open |
| 13 | 16,384 | 2 | 0 | 54 | open |
| 14 | 22,885 | 2 | 22,885 | 33 | work limit |
| 15 | 11,468 | 2 | 11,468 | 9 | work limit |
| 16 and 32 | 0 | 0 | 0 | 0 | reservation refused |
| 8, tight | 512 | 16 | 512 | 0 | search limit |

At 14 and 15 the next dense column started but did not finish.
Traces stop at the end of the first ask. In the raw data P and S count
prefix visits and completions, M, V and C count dense attempts, visits
and completions, H and D count hits and fallbacks, L counts partition
leaves reached and F counts visit-cap stops. Verification is separate.
An empty verifier map means checking began without generating columns.
Null means checking never started.

| Width | Reservation first fits | Matrix complete | First witness affordable | Checked answer | Verify only | Proof record bytes |
|---:|---:|---:|---:|---:|---:|---:|
| 12 | 529,123 | 2,275,543 | 2,275,647 | 2,276,641 | 5,533 | 4,151 |
| 13 | 1,119,340 | 4,883,040 | 4,883,152 | 4,884,215 | 5,976 | 4,441 |

Across 51 explicit allowances there were 41 refusals and ten open
answers. The [client](regions_probe.ml) also checks adjacent work
limits and retries. One unit below the witness the trial fell back.
At the witness it skipped the suffix but still refused until the
full checked cost was available. In the frozen collector's `limits`
calculation, the term 16 + n + 4m is setup of the last, empty query
branch (8 + n for branches and 8 + 4m for rows). The comment there
mislabels it as model conversion. The denial's conversion is already
in the measured model stage. The boundary arithmetic and observed
cutoffs agree.

For each of 256 signed eight-class singleton cases the Python reader
enumerates all 256 assignments. Each has exactly one match. The first
16 patterns hit, the other 240 fell back. The nested complement has
54 matching patterns, including mask zero. Its pricing attempt hit
the visit cap and the dense path returned the same all-false witness.
The [extra client](lazy_extra.ml) also checked finite comparisons,
shares including a denominator of one billion, and Peterson's majority.
All four returned both models, replayed, refused one unit short and
rejected the unrestricted domain. These are fixture-specific checks.
Native replay still shares the library's translation and arithmetic.

## Original timing comparison

[Raw costs](lazy/cost.jsonl) contain 792 ordinary-budget launches
and 36 separate capacity launches. Each ordinary case has two orders
of nine pairs for calibration and two for the actual comparison. The
table gives median checked milliseconds per ask for each order, the
larger calibration noise estimate, and allocated bytes per ask.
The [decision rule](README.md) vetoes timing conclusions above 10%
noise even if all 18 pairs improved.

| Case | Parent ms | Private ms | Noise | Parent → private bytes | Outcome |
|---|---:|---:|---:|---:|---|
| bound 1 | 0.028 / 0.031 | 0.030 / 0.031 | 23.51% | 29,044 → 29,044 | open |
| width 8 | 0.516 / 0.502 | 0.053 / 0.054 | 17.14% | 127,688 → 50,496 | open |
| width 12 | 11.351 / 11.458 | 0.061 / 0.058 | 14.67% | 1,698,456 → 72,912 | open |
| width 13 | 23.510 / 26.739 | 0.070 / 0.068 | 8.06% | 3,472,752 → 78,744 | open |
| width 14 | 35.559 / 34.790 | 37.145 / 36.592 | 9.25% | 5,081,360 → 5,094,136 | work limit |
| width 15 | 19.677 / 18.353 | 19.603 / 19.921 | 16.81% | 3,064,656 → 3,071,960 | work limit |
| width 16 | 0.046 / 0.048 | 0.046 / 0.044 | 21.78% | 62,216 → 62,216 | reservation refused |
| tight 6 | 13.654 / 13.051 | 13.927 / 15.153 | 14.80% | 2,645,984 → 2,645,984 | yes |
| tight 8 | 31.170 / 31.258 | 34.392 / 32.031 | 14.24% | 5,873,744 → 5,880,416 | search limit |
| repeat 128 | 1.887 / 1.717 | 1.699 / 1.682 | 36.04% | 1,215,984 → 1,215,984 | yes |
| parity | 0.308 / 0.319 | 0.315 / 0.305 | 17.25% | 129,256 → 129,256 | no |

At widths 12 and 13 all 18 pairs improved on wall time, allocation
and peak resident memory. Peak process medians in KiB fell from
11,792 / 11,740 to 7,600 / 7,596 at 12 and from 13,076 / 13,136
to 7,328 / 7,340 at 13. These include the warmed client, batches and
proof operations. After a full collection the private client retained
five extra live words on every ordinary-budget case. Only width 13
passed both primary metrics. Width 14 flagged CPU (+6.36%) and total
process time (+7.37%) in the first order. Tight six flagged process
time (+8.30%) in the second order even though it never uses the prefix.
These are paired median changes. Process time includes launch, warm-up,
other operations and output, and cannot isolate the cause.

## Larger batches

The [predeclared follow-up](lazy-repeat.md) raised only the batch
sizes on five cases. These [360 launches](lazy/repeat.jsonl) have
their own calibration. They leave the original decision intact.

| Case | Batch | Parent ms | Private ms | Noise | Ask wall decision |
|---|---:|---:|---:|---:|---|
| width 12 | 24 | 12.904 / 13.793 | 0.093 / 0.110 | 15.83% | inconclusive |
| width 13 | 12 | 26.083 / 27.570 | 0.090 / 0.093 | 10.76% | inconclusive |
| width 14 | 8 | 36.361 / 38.182 | 40.475 / 42.542 | 17.67% | inconclusive |
| tight 6 | 6 | 14.666 / 14.588 | 14.776 / 15.938 | 7.62% | no confirmed gain |
| tight 8 | 8 | 41.937 / 43.284 | 43.791 / 45.268 | 15.42% | inconclusive |

Both primary cases again used less memory and ran faster in all
18 pairs. Neither cleared the time noise veto this time. Width 14
was slower in 17 pairs. The earlier process flags remain unresolved.
At tight six both replay orders flagged wall (+10.77% / +10.57%) and
CPU (+9.82% / +9.51%). Separate verification also flagged wall
(+12.89%) and CPU (+11.42%) in the second order. These paths never
call the shortcut. The experiment cannot distinguish a build effect
from host variation there. The adverse observations still count
against adoption. No pooling, timing subtraction or further attempts.

## Private capacity only

In two additional builds the default stayed at eight million. Only
`Numerical.Exact.ask` could be given up to 64 million units. Under
the default both refused 16 credentials. All four ordinary builds
still refused even when asked for the higher limit. At 64 million
the two experimental builds returned the same open answer, work
(47,094,905), record (5,311 bytes) and verification threshold
(7,305). Every ordinary build replayed and re-exported it against a
separately constructed request under its ordinary limit.

Without calibration, dense and lazy medians were 267.79 / 267.37
and 0.098 / 0.103 ms. Allocation was 30,487,936 and 96,120 bytes.
Peak resident medians were 35,748 / 35,732 and 7,352 / 7,344 KiB.
No strict or general capacity conclusion follows. In particular,
the shortcut retains the initial reservation and the full work price.

## Compatibility and reproduction

All builds passed the frozen evidence and process controls. The
project fingerprint changed from
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`
to `sha256:782825bab072aeca7159b7fc259b0d78820f45c347cdda96c8917d60355169ea`
for the ordinary-budget prototype. Each private compiler rejected
the old project approval. Integration would require accepting accurate
per-compiler fingerprints and retaining rejection of foreign approvals.
Keep the existing solver, checks and limits. For tight bounds investigate
successor formation and checking separately in 43.3.

The first two commands are offline. The last rebuilds all six copies
and collects both timing studies in one fresh directory. Use a full
checkout with both revisions, Linux, Python 3.12 and the locked OCaml
4.14.5 switch. Run the [original collector](lazy_trial.py) instead of
`lazy_repeat.py` for just the original experiment.

```sh
python3 -IB bench/performance/test_lazy.py
python3 -IB bench/performance/lazy_report.py bench/performance/lazy
opam exec -- python3 -IB bench/performance/lazy_repeat.py /tmp/logibra-432
```

The reader validates the recordings and reports per-order ranges,
medians and calibration for ask, verify, evidence check, export and
replay, including CPU, wall time, allocation, live words and peak
resident memory. Refusals have ask timings only. The archived headers
record versions, hashes and environment. Hashes check consistency
with the retained experiment. They cannot authenticate a fresh binary.
