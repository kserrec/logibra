# Term Logibra Step 40.6 · Propagating new support

> **Later finding in [44.4a](reliability.md#a-rule-the-index-cannot-evaluate).**
> This version inherits the 40.5 admission error and can lose a
> supported conclusion. Retire it. The original measurements follow.

[Protocol](delta-protocol.md) · [Incremental rows](delta_index.ml) ·
[Driver](delta.py) · [Reader](delta_report.py) ·
[Samples and counters](delta/samples.jsonl) · [Validation](../../LOG.md#step-406)

**Keep this candidate for the private capacity trial.** Relative to
40.5, it eliminated 140 repeated path-8 matches and saved 15.78% of
solve allocation. The checked pipeline saved 4.26%, below the 5%
threshold. Elapsed and CPU time were inconclusive. The same query
still costs 6,166,650 units. The compiler identity changed, so strict
v1 integration remains blocked. No public limit or behavior changed.

## What changes inside the private build

[40.5](joins.md) rebuilt its index and found all matching assignments
each round. This experiment keeps one index for the duration of a
single fresh closure. The index holds only the signed relation directions
mentioned by a potential join. Each direction stores a full neighbor
mask and a mask of new neighbors per catalog position. A round number
and a mask of changed positions identify which additions are current.
A stale addition is invisible even if a direction goes quiet and then
changes again. Positive and negative facts use separate entries.

The changed positions are a compact worklist. Each rule still gets
its turn for funding and accounting in the original order. A rule
whose inputs acquired no new facts skips matching. An active rule
uses semi-naive evaluation, meaning it considers only matches that
use a new fact. Both changes are measured together. The comparison
cannot attribute their timing effects separately.

### Why one match suffices

Within one closure the catalog, identity forest and rules are fixed.
The only change to a signed condition that can enable an unfired
assignment is its **first** supporting proof. Each valid match was
either available last round and already applied, or uses at least
one newly present condition. In round one every present key is new.

- For one condition, enumerate its new matches.
- For two, join each new first edge with every matching second edge.
  An old first edge can join only a new second edge. A changed second
  row restricts either the first or the second catalog coordinate,
  depending on which variable is shared. The new third variable can
  be at either end of that row.
- Form the union of eligible second coordinates before visiting them.
  Each coordinate selects just one of the two paths above. Simultaneous
  arrivals occur once. Keep the existing fired table and iterate low
  bits first, so `(i*n+j)*n+k` stays in increasing order including
  all alias spellings.

The index holds membership only. The original ordered lookup reads
the newest proof ID for **each** parent when a match first fires.
All rules finish reading before the first commit. During commit,
the existing first-key check marks the next round's rows. Subsequent
proofs of the same key enter the database in order without scheduling
another round. The terminal pass can still add alternative reasons.
A failed call exposes no new persistent index.

### Limits and observation

The [40.5 charging argument](joins.md#why-the-charge-matches) still
applies. Pay every logical visit and all unfired fields, including for
idle rules. Each newly fired instance pays its actual fields and
binding once. Commit charges are unchanged. A fast pass requires the
full conservative reserve. If a guard fails, it uses the original
fallback from the start of that pass. Funding can only decrease and
database size can only increase. A rule that falls back cannot later
use stale subtotals. When a commit takes the count past 1,024, no
later pass can use this index.

At most 16 rules describe 32 signed directions. With at most 60 names
this requires at most 3,840 mask slots across both arrays. Other bounds
and shape restrictions are inherited from 40.5. There is no allocation
by assignment count for the index. Output proofs and the fired table
still grow with the number of applications.

Only unobserved `Support.close` uses propagation. Public
`Support.saturate` and session reuse keep full observation, including
every absent condition. This matters when a later edit supplies a
missing fact. A new closure always constructs a new identity mapping.
The original support traversal passes a no-op poll to `Rule_engine.each`.
The separate rule evaluator with a caller-supplied cancellation callback
is outside this experiment. No inference about interrupt latency follows.

## Structural results

Three instrumented repetitions per build on each complete graph
matched the fixed reference. Counts are per compiled solve. A physical
visit in 40.5 includes matches already fired. A logical visit is a
charged assignment even when skipped physically.

| Case | Rounds | Logical visits | 40.5 visits | 40.6 visits | Idle passes / indexed passes | Parent reads in both | Steps | Proof bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Path 4 | 4 | 320 | 20 | 6 | 3 / 8 | 9 | 13 | 10,864 |
| Path 8 | 8 | 4,608 | 168 | 28 | 7 / 16 | 49 | 43 | 38,704 |
| Cycle 8 | 9 | 5,184 | 360 | 72 | 8 / 18 | 136 | 88 | 58,021 |
| Dense 8 | 3 | 1,728 | 1,008 | 504 | 2 / 6 | 952 | 568 | 255,531 |

Path 2 stayed on the original scan with 24 visits and 39 parent
reads. On path 8, 28 visits cover seven one-edge and 21 two-edge
applications. The 43 proof steps also include seven input edges and
eight reflexive identities. The dense case still needs 504 applications
to preserve all reasons for 64 supported pairs.

| Case | Keys processed, 40.5 → 40.6 | Row updates | Neighbor mask probes | Mask tree calls | Index bytes |
|---|---:|---:|---:|---:|---:|
| Path 4 | 42 → 13 | 52 → 9 | 46 → 31 | 398 → 304 | 1,168 → 544 |
| Path 8 | 260 → 43 | 392 → 35 | 268 → 127 | 2,984 → 1,254 | 2,320 → 672 |
| Cycle 8 | 432 → 80 | 720 → 72 | 432 → 208 | 5,824 → 2,741 | 2,608 → 672 |
| Dense 8 | 312 → 128 | 576 → 120 | 168 → 112 | 3,368 → 3,375 | 2,608 → 672 |

For path 8 the initial scan reads 15 unique keys. The other 28 come
from first-key notifications. Mask calls include empty branches and
the new insertion traversal. That traversal slightly increases the
dense call count. Probes count lookups of neighbor masks during
matching, excluding updates. Each comparison includes two diagonal
pricing sweeps of the catalog. The [reader](delta_report.py) computes
these counts independently using edge sets, row degrees and occupied
bit ranges. These operations have different costs.

Index bytes are additional reachable words times eight, excluding
the catalog, database keys and rules already reachable. The measured
arrays retain the same capacity throughout the call. On this locked
build the empty table occupies 22 words. Each of the two watched
directions adds four key words, four bucket words, five record words,
two array headers and twice the width in mask words. The 40.5 measure
is its largest single table. Neither includes proofs, temporary overlap,
or total process memory.


## Allocation and timing

Median allocated bytes over three rotating orders. The full pipeline
covers compilation, solving, checking, export and replay against the
expected request. A refusal during solve has no checked pipeline.

| Case | Reference solve | 40.5 solve | 40.6 solve | 40.5 pipeline | 40.6 pipeline |
|---|---:|---:|---:|---:|---:|
| Path 2 | 105,788 | 75,244 | 75,308 | 502,924 | 503,116 |
| Path 4 | 863,640 | 119,664 | 112,968 | 1,204,720 | 1,184,632 |
| Path 8 | 11,676,520 | 371,760 | 313,096 | 4,127,072 | 3,951,080 |
| Cycle 8 | 12,944,008 | 548,768 | 448,800 | 6,290,104 | 5,990,200 |
| Dense 8 | 4,601,640 | 1,850,944 | 1,799,600 | 27,380,968 | 27,226,936 |
| Path 16, refused | 14,930,984 | 1,396,048 | 1,393,632 | — | — |
| People 32 | 41,044,712 | 41,044,712 | 41,044,712 | 132,024,832 | 132,024,832 |
| People 64, partial | 104,793,872 | 104,793,872 | 104,793,872 | 326,575,920 | 326,575,920 |

The smallest solve incurred 64 extra bytes. Median live heap after
collection rose by 18–22 words across the grid. The largest relative
increase in median peak process memory was on People 64, from 13,632
to 14,216 KiB. No median allocation or memory increase exceeded 5%.
People 64 still checked 22 of 64, with the other 42 unchecked.
The catalog workloads do not use this join. Dense 8 retained almost
all its pipeline allocation even after halving candidate visits.
These cases give no evidence of an increased work allowance.

### Path 8 with paired controls

Two independently built copies of 40.5 supplied the control. Each
comparison used nine four-pair blocks per order, six calls per
warmed child and 288 fresh children in total across both comparisons.
Measurements used Linux, Intel i5-8350U, Python 3.12.3 and the locked
OCaml 4.14.5 release profile. The displayed reductions are medians of
paired block reductions. The grouped figures amortize measurement
overhead over more calls than the rotating grid.

| Metric | Control noise | First order | Reverse order | Decision |
|---|---:|---:|---:|---|
| Solve elapsed | 19.48% | 36.30% | 33.62% | Inconclusive |
| Solve CPU | 18.64% | 36.91% | 33.50% | Inconclusive |
| Solve allocated | 0% | 15.78% | 15.78% | Gain |
| Pipeline elapsed | 19.18% | 17.07% | 15.35% | Inconclusive |
| Pipeline CPU | 18.46% | 17.53% | 15.34% | Inconclusive |
| Pipeline allocated | 0% | 4.26% | 4.26% | Below threshold |

All 18 blocks had lower means for each metric. Every timing control
exceeded the 10% ceiling. The observed solve elapsed block medians
were 1.002 → 0.626 ms and 0.905 → 0.589 ms. The corresponding
pipeline values were 4.698 → 3.831 ms and 4.625 → 3.903 ms. Treat
these as observations only. A timing decision would require a new
protocol with lower control variation. The allocation gain and measured
structural savings qualify under the original private decision rule.

## Correctness, failures and trust

- The [830 frozen cases](delta/rules.jsonl) and [272 signed and alias
  cases](delta/extra.jsonl) matched the fixed reference. The independent
  model checks the signed binary fragment, including cost after indexing.
  Native observation compares each pass and parent read. Both builds
  replayed serialized evidence and rejected a mismatched request or
  insufficient work. The two native verifiers share code.
- The [64 arrival cases](delta/arrivals.jsonl) independently vary initial
  presence of each condition, the shared endpoint, sign and orientation
  of the second edge, and a possible alias of the shared endpoint.
  Round one supplies both facts even when already present. The model
  predicted 368 applications in 176 rounds, 30,448 observed reads
  including 28,640 misses, 80 supported rows and 944 open rows.
  The builds agreed on 923,616 bytes of evidence. These are small
  deterministic tests. They do not exhaust the grammar.
- The [session test](../../test/test_session_integrity.ml) starts with
  a dormant join. Adding a seed creates a new right condition and a
  later proof for the left one. Both middle spellings must survive a
  merge, use the newest parents and support a final self-cycle proof.
  Splitting the alias and removing the seed must remove the corresponding
  reasons. The prior branch must remain available. Fresh compilation,
  replay, exact work and the incomplete prefix are checked throughout.
- The [direct comparison](join_probe.ml) checked 8,753 calls per variant
  with 8,691 refusals including 4,893 with a partially updated database.
  It compares the first diagnostic, remaining work, proof and key map.
  A reference-only setup attempt [timed out](delta/preflight.jsonl)
  during the private suite. Three isolated repeats of the same binary
  finished in 10.43, 10.49 and 11.42 seconds under the same 12-second
  limit. The full comparison then passed. The record shows little
  headroom on this host. No measured pair was retried.
- Four deliberate changes in scratch builds lost a late condition at
  either endpoint, lost a match with an older second edge or chose an
  older parent. Each changed the evidence. One extra work unit changed
  the debit, and dropping the reserve changed the first failure at
  2,890 units. Restoration passed each time.
- The real project fingerprint became
  `sha256:e57e8ff3c2ea593671fc9ee74b799ed8e915413adc6cb4951098cf00f5f0d9ac`.
  A reference pin failed with `different_build`. Integration would
  require approval of accurate build-specific project IDs while
  preserving the current mismatch behavior. The reader checks record
  consistency. It cannot authenticate the machine or the measurements.

## Reproduce

Run the offline checks with Python 3.12.

```sh
python3 -IB bench/performance/test_delta.py
python3 -IB bench/performance/delta_report.py bench/performance/delta
```

For a new comparison use a checkout with local history on Linux with
procfs and the locked switch. Run without competing builds. The live
runner creates its own temporary repository and requires a fresh output
directory. The one-off setup timeout log belongs to the original run.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/delta.py "$work/experiment"
python3 -IB bench/performance/delta_report.py "$work/experiment"
```
