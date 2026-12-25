# Step 42.2 · Which rule passes survive an edit?

[Protocol](suffix-protocol.md) · [Private builds](suffix_trial.py)
· [Timed client](suffix_probe.ml) · [Reader](suffix_report.py)
· [Work log](../../LOG.md#step-422)

**Keep the current cache.** The private variant recovered real work
on changed graphs. Most extra hits were cheap, allocation fell by
less than 3% and neither comparison established faster edits.

## What a later pass needs

A pass evaluates one rule in one synchronous round. The
[current cache](../../lib/tfl/session_rules.ml) validates the ordered
names and identity representatives, the rule at this position and
the newest parent ID for each signed key read, including absent keys.
A changed read discards that pass and all later passes of the rule.

The [saturation loop](../../lib/tfl/support.ml) remembers which
assignments already fired. The experiment recomputes a changed pass
and uses its **new** outputs, including their current proof parents.
If exactly the same ordered assignment IDs fired, the next pass
will skip exactly the same assignments. It can check its own reads
again. Otherwise the rule loses its remaining saved passes. A short
allowance still runs normally to reproduce the stopping field.
A hit still pays the entire saved charge.

This argument depends on the same ordered domain, rule and prior
firing history at each round. Each assignment fires at most once
per rule. Comparison walks the existing output lists, introduces no
persistent index and never links revisions. Callers can retain old
snapshots separately. The collision build gives every fired key
(rule ID, assignment ID) the same hash and uses exact equality.
The cache itself compares values directly.

### Why comparing counts failed

Start with Reader(a) and Maker(b). Readers get Release. Makers
become Readers. Replace Reader(a) with Reader(b). In both versions
each rule fires once in round one. The old second pass for Release
read Reader(b), whose newest parent still has the same ID. But b
already fired in the edited first round. The second pass must check
a instead. A disposable count-only variant reused the old pass and
failed the comparison with fresh evaluation on the edit. Both real
variants recomputed that pass and reused only the Maker rule on
that edit. The swap is separate from the application totals.

## What actually hit

The [42.1 histories](history.md) had 8,432 later passes with saved
counterparts after a changed read. The prototype recovered 3,072
(36.43%). First-scan hits rose from 30,129 to 33,201 of 60,637
passes (49.69% to 54.75%). Every previous hit survived. This counts
openings and rejected edits, excludes the swap and excludes the
deliberate second scan, which always hit.

At the first invalidated pass of each rule with changed reads, the
model counted 2,550 fields gaining their first support, 2,550 losing
their last support and 12,798 changing from one present ID to another.
These count field occurrences, including repeated lookups. A new ID
can reflect renumbering after an edit. None of those passes hit.

| History | Passes | Parent hits | Trial hits | Extra hits with body reads |
|---|---:|---:|---:|---:|
| Payments | 56,820 | 28,545 | 31,403 | 0 |
| Diamonds | 506 | 192 | 240 | 48 |
| Aliases | 772 | 400 | 416 | 16 |
| Repeated | 384 | 176 | 238 | 48 |
| Skew | 384 | 144 | 184 | 40 |
| Irrelevant | 1,771 | 672 | 720 | 48 |

Of all additional hits, 2,872 (93.49%) had **no remaining body
reads**. On payments the only assignment for that rule already
fired. Reuse can save iteration and fired-set checks there. For the
other 200 passes, the cache still has to validate 3,488 recorded
lookups. Appending or retracting a duplicate accounted for 160 of
these 200 passes. Moving locations without changing any keys or
parent IDs already hit all 480 passes in the parent.

The [checks](suffix/checks.jsonl) bind requests and full responses to
the prior archive. They include the extra assignment swap. The reader
predicts each pass from the independent ordered models, keeping
separate client histories and checking prior reads and fired IDs.
Each of the four release builds returned identical application bytes
for all 6,528 events, including 63,068,935 bytes of positive-query
records and 476,435,138 units of first-scan integrity work. The native
client compares fresh results, both signs, complete and partial
coverage, refusals, recovery, stale requests and ordered evidence.
It replays original bytes on the trial with an explicit external
request. Fresh and cached calls share kernel code. Native evidence
checking and charging remain trusted.

Both variants passed the existing [720 edit orders](../../test/test_session_history.ml)
and [integrity suite](../../test/test_session_integrity.ml), including 719
accepted and 81 rejected random edits, and every build cancelled a
supervised candidate before publication and recovered. A failed edit
retained the prior version. The 53 frozen records and CLI and engine
checks passed. The two private builds changed compiler identity as
expected. Both rejected the original project pin with `different_build`.
The [compatibility rules](README.md) independently block integration.

## Changed requests

Each measured job edits an already warmed embedding and checks
integrity. The client compares the complete report against fresh
evaluation outside timing. These jobs exercise the session cache.
Embedding support queries and record exports follow a separate path.
The table gives totals for **one sweep** of destination requests.
Proof lengths are for the corresponding positive queries in 42.1.
Export is outside the timed operation.

| Edit and reversal | Edits | Hits before → after / passes | Charged work | Proof bytes |
|---|---:|---:|---:|---:|
| Withdraw payment observation | 64 | 222 → 258 / 530 | 2,096,126 | 556,370 |
| Remove graph fact | 40 | 0 → 32 / 471 | 32,973,952 | 818,651 |
| Duplicate graph fact | 40 | 72 → 152 / 480 | 33,546,866 | 887,310 |

The seeded payment timing subset includes 46 neither, 14 opposition
only and four support only answers. Conflicts are covered by the full
correctness trial. Graph removals gave 37 support only and three neither.
All duplicate destinations were supported only. These mixes do not
estimate production traffic.

The [initial timings](suffix/costs.jsonl) used two series of nine pairs
per workload with reversed initial order and separate controls.
A ratio below one favors the prototype. Noise is the larger of the two
eighth-smallest absolute paired relative differences comparing the
unchanged builds. All primary edit clock comparisons exceeded the
10% noise limit. The duplicate case warrants particular caution.

| Edit | Control noise | Paired median wall ratios | Allocation reduction |
|---|---:|---:|---:|
| Withdraw | 20.6% | 0.907, 1.069 | 0.16% |
| Remove | 10.7% | 1.022, 1.013 | 0.43% |
| Duplicate | 16.3% | 1.109, 1.085 | 2.91% |

Allocation reductions were consistent in both launch orders and
below the 5% floor. Repeats allocated the same amounts. Post-collection
live words were identical for each batch across builds. The largest
increase in a paired median process peak was 1.79%. In three longer
histories per build, live words started at 19,065, ended at 19,125 and
peaked at 21,372 at the recorded checkpoints. Process peaks reached
9,960 KiB for the parent and 9,836 KiB for the prototype. These runs
retained only two current clients. They do not bound callers that
keep arbitrary older versions.

## Longer batches

The [separate control](suffix-longer.md) used the same executables
and 216 fresh launches, pinned to CPU 7 of the recorded Intel i5-8350U.
The [raw measurements](suffix/longer.jsonl) include both series.
Times below are median milliseconds per edit in each series. Paired
ratios use the median of nine within-pair ratios, which can differ
from dividing the two medians.

| Edit | Parent ms | Trial ms | Paired wall ratios | Control noise |
|---|---:|---:|---:|---:|
| Withdraw | 0.207, 0.211 | 0.213, 0.215 | 1.008, 1.003 | 13.5% |
| Remove | 2.614, 2.674 | 2.805, 2.775 | 1.062, 1.025 | 9.0% |
| Duplicate | 2.365, 2.299 | 2.434, 2.500 | 1.104, 1.066 | 14.2% |

Only removal cleared the edit timing noise threshold. Both ratios
were inside its measured margin, with just three faster pairs out of
nine each time. CPU gave the same classifications. Duplicate edits
leaned slower in all four series across both experiments. Graph
repeat ratios also exceeded one in every series, even though an exact
hit never enters the new assignment comparison. Repeat timing noise
exceeded 10% throughout. We cannot attribute those differences to
the guard or rule out a regression. In the longer batches, allocation
savings stayed below 3%, live words again agreed and paired median
peak memory ratios were within 2% of one.

There is no confirmed end-to-end gain here. The extra hits suggest
a narrower question for a future workload with many changed parents
and expensive later rounds. The small graphs and payment requests
give no basis to generalize to such workloads or to change the
compiler identity policy.

## Reproduce

The first two commands check the shipped recordings offline.
The last creates a new directory, rebuilds the four trees and runs
the primary and longer series in order. Use a checkout with git
history on Linux, Python 3.12 and the locked OCaml 4.14.5 switch.

```sh
python3 -IB bench/performance/test_suffix.py
python3 -IB bench/performance/suffix_report.py bench/performance/suffix
opam exec -- python3 -IB bench/performance/suffix_longer.py /tmp/logibra-422
```

The offline report includes both series' ranges, medians, paired
ratios, control spreads, counts and decisions. It checks archive
digests, build roles, client identities, the schedule, work and
timing bounds. The digests can detect a changed recording relative
to this checkout. They cannot authenticate a new experiment.
