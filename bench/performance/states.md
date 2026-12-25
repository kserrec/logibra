# Step 43.3 · Repeated successor lookups in exact counting

[Protocol](states-protocol.md) · [Builds](states_builds.py)
· [Prototype](states_memo.ml) · [Collector](states_trial.py)
· [Reader](states_report.py) · [Log](../../LOG.md#step-433)

**Keep the current release solver.** The private prototype saved
substantial allocation on one family of refutations. On the six-
credential question it avoided 12,284 tree lookups during search and
14,454 during the automatic check. The queue held exactly as many
states. The first timing series missed the calibration requirement
and the prototype changed the compiler fingerprint.

## What repeats

The [existing algorithm](../../lib/tfl/region_automaton.ml) reads
population sizes one bit at a time. For every state and possible digit
sum it subtracts the sum from the remaining bounds and shifts right
one bit, rounding down. Different inputs often lead to the same
vector. The solver already enqueues an unseen vector just once. The
checker rebuilds the allowed sums and must independently establish
that every successor belongs to the supplied closed set.

For the [sharp bound](regions.md#two-questions-about-the-same-applicants),
each credential admits one exception. At most n applicants can lack
at least one of n credentials. The solver must exclude n + 1. Here
are the [observed counts](states/check.jsonl) on that denial.

| Credentials | States | Expansions begun | Peak queue | Lookups | Already present | Search hits | Checker hits |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 18 | 18 | 11 | 144 | 127 | 0 | 0 |
| 4 | 46 | 46 | 30 | 736 | 691 | 515 | 666 |
| 5 | 99 | 99 | 62 | 3,168 | 3,070 | 2,356 | 2,882 |
| 6 | 244 | 244 | 158 | 15,616 | 15,373 | 12,284 | 14,454 |
| 8 | 811 | 235 | 765 | 59,977 | 59,166 | 49,939 | — |

Lookups count successor attempts in search. Checking made the same
number for each completed closure. At eight, one insertion ran out of
work, the 235th expansion remained incomplete and no proof was issued.
A faster refusal cannot answer that question. No state was expanded
twice within a search. There is no reason here to add another queue
deduplication pass.

The observer tracks pending states before each removal. On the single-
search grids the reader also accounts for growth after the last removal
by subtracting expansions and any unqueued accepting state from the
final indexed count. For two exceptions on six credentials the final
queue reached 65 versus a maximum of 64 before removals.

## How a hit can preserve the work charge

The original ordered set charges a vector-length fee for each
comparison. Its shape matters. Even a previously successful lookup
can cost more or less after an insertion.

* Use a private 256-slot array per eligible index, with at least
  16 digit sums and at most 16 coordinates. Recompute each successor
  in scratch space with the original arithmetic and charge. Hashing
  selects one slot. Require full vector equality and a matching
  index generation. A collision can only cause a miss.
* Cache a result only after a completed operation confirmed membership.
  Record the difference in remaining work immediately around that
  operation. A duplicate insertion leaves the tree unchanged. A new
  insertion increments the generation, invalidating all saved costs
  before the next lookup. At tight six, 1,941 same-vector probes
  found stale entries. For 86 of them the charge had changed.
* Freeze a vector by giving up the scratch array whenever a tree or
  slot takes ownership. A hit never mutates a retained key. The lookup
  would follow the same comparisons in the same tree. Its charges are
  positive and no intermediate result is observable. Paying their sum
  either gives the same balance or exhausts the same allowance. The
  original index still chooses every new state, reconstruction path
  and ordered proof.
* Verification reads the supplied proof and validates its order, sizes,
  nonacceptance and initial state first. It builds its own membership
  table only after that, with fresh digits, no producer entries and no
  recorded negative answers. Every transition is recomputed. This is a
  separate check inside Logibra and still shares its arithmetic and
  translation with search.

For tight six, 3,332 successor calls still used the tree in search and
1,162 during checking. This excludes building the proof index and the
initial membership test. Forcing all keys into one slot yielded 12,240
unequal-key probes in search and 12,263 in checking. Hits fell to
3,351 and 3,352. The ordered vectors, balances, queue readings,
reconstruction lengths and results agreed in all three observer modes.

### Storage

The observer uses `Obj.reachable_words` on 64-bit OCaml after each
new state and each previously vacant slot fill. The latter measures
the slots, generations, charges, vector keys and scratch, excluding
the temporary measuring tuple. Occupied slots keep fixed-size keys,
even when invalidated. The maximum additional heap reachable from
these structures is 45,232 bytes at 16 coordinates. The table gives
observed per-index peaks in bytes. Search and checking are sequential.
The index column excludes the queue, paths, digits and code.

| Credentials | Ordered state index | Extra search storage | Extra checker storage |
|---:|---:|---:|---:|
| 3 | 1,440 | 0 | 0 |
| 4 | 4,048 | 5,256 | 5,336 |
| 5 | 9,504 | 9,448 | 9,448 |
| 6 | 25,376 | 17,224 | 17,416 |
| 8 | 97,320 | 29,944 | — |

The extra table exceeded the index size at four. At six, median
process peak resident memory was 9,892 / 9,908 KiB on the parent
and 9,980 / 9,892 KiB with memoization. After a full collection,
live words were 20,980 and 20,979. These process measurements include
the warmed client, batches and evidence operations. They answer a
different question from peak reachable table size.

## Evidence and failures

All five builds reproduced the 50 [prior cases](regions/check.jsonl)
byte for byte, including work, verification threshold, records and
refusals. The offline checks revalidated the 600,022 small populations
and the independently reconstructed closures from 43.1. The native
client rejected wrong requests, damaged models and incomplete proofs.
It removed each of 46 states in turn at tight four and sampled interior
and final holes in the larger proofs after verifying the intact record.

Eight extra cases set each credential's exception allowance to two
or three and ask for one below the sum, at widths three through six.
The empty model satisfies the question. To break it one must use
every allowance with no overlap. Each reconstructed counterexample
used exactly the predicted groups in two bit steps. All eight were
open. During development the offline reader expected increasing masks.
[Model conversion](../../lib/tfl/counting_decision.ml) reverses the
ascending reconstruction, so groups missing lower bits appear first.
The reader now checks this exact order and rejects a reordering.
No result or protocol was revised.

At tight six the first memoized search lookup began after 38,683
units and ended at 38,719. The first stale lookup with a changed
price ran from 38,988 to 39,010. The first hit in automatic checking
ran from 1,585,042 to 1,585,098. Tested immediately below, at and
above all six boundaries. The same 18 requests refused with the
same diagnostic and interruption point across variants. Finishing
one lookup leaves more work to do. The checked answer took 2,727,906
units and its record occupied 7,128 bytes.

## Timing and adoption

The [original series](states/cost.jsonl) contains 720 fresh launches.
Each case has two orders of nine alternating pairs for calibration
and two for parent versus candidate. Times are per-call medians for
checked ask in milliseconds. Allocation is bytes per call rounded to
the nearest byte. Noise is the larger of the two calibration estimates.
The [decision rule](README.md) vetoes timing conclusions above 10%.

| Case | Parent ms | Memo ms | Noise | Parent → memo bytes | Outcome |
|---|---:|---:|---:|---:|---|
| Bound 1 | 0.0324 / 0.0332 | 0.0324 / 0.0320 | 19.52% | 29,042 → 29,186 | open |
| Parity | 0.2782 / 0.3009 | 0.2912 / 0.2926 | 19.17% | 129,252 → 129,676 | no |
| Repeat 128 | 1.9793 / 1.7928 | 2.0249 / 2.0642 | 24.91% | 1,215,984 → 1,216,184 | yes |
| Width 12 | 10.3987 / 12.7126 | 10.7395 / 12.1807 | 8.13% | 1,698,456 → 1,698,456 | open |
| Tight 3 | 0.1501 / 0.1483 | 0.1442 / 0.1520 | 60.36% | 82,988 → 83,236 | yes |
| Tight 4 | 0.6023 / 0.5699 | 0.3937 / 0.4203 | 24.77% | 211,848 → 167,856 | yes |
| Tight 5 | 2.8161 / 2.7034 | 1.4632 / 1.4632 | 14.51% | 638,312 → 382,248 | yes |
| Tight 6 | 15.3694 / 14.4720 | 6.8237 / 6.7697 | 16.99% | 2,645,941 → 1,077,181 | yes |
| Tight 8 | 36.5172 / 35.9086 | 15.7357 / 16.0296 | 8.47% | 5,873,712 → 2,188,992 | work limit |
| Disjoint 3 × 4 | 0.1057 / 0.0936 | 0.0957 / 0.0886 | 33.28% | 69,048 → 69,368 | open |

On tight six the candidate used 59.3% fewer allocated bytes and
ran faster in every pair. The checked wall and CPU results were
inconclusive. The whole process passed the timing rule, but includes
warm-up and other stages. Separate verification fell from 6.87 / 6.62
to 2.85 / 2.99 ms with 16.15% noise. Verification allocation fell
from 1,315,285 to 427,725 bytes. Only tight eight passed the ask
time rule and that result was a refusal. Small searches paid for
the new dispatch even where the cache was bypassed. The open width
12 case never entered search and allocated exactly the same amount.

### One larger-batch confirmation

The [follow-up protocol](states-repeat.md) kept the same binaries.
The [360 additional launches](states/repeat.jsonl) have separate
calibration and leave the first decision intact.

| Case | Batch | Parent ms | Memo ms | Noise |
|---|---:|---:|---:|---:|
| Repeat 128 | 16 | 1.9595 / 2.0313 | 2.0292 / 2.0376 | 55.70% |
| Tight 4 | 128 | 0.5552 / 0.5954 | 0.3885 / 0.4032 | 23.01% |
| Tight 5 | 64 | 2.6160 / 2.4594 | 1.4203 / 1.2762 | 10.68% |
| Tight 6 | 24 | 14.9222 / 13.5270 | 6.6981 / 6.1819 | 14.91% |
| Disjoint 3 × 4 | 256 | 0.0816 / 0.0833 | 0.0826 / 0.0770 | 19.37% |

Allocation savings repeated on all three sharp bounds. The short
disjoint example again added 320 bytes and repeated premises added
200. All five ask wall comparisons remained inconclusive. At tight six
separate verification passed in this series at 9.61% noise, falling
from 6.83 / 6.49 to 2.86 / 2.53 ms. This supports further investigation
of repeated membership checks on substantial closures. The data do
not establish a general latency improvement or higher capacity.

### Decision and reproduction

The [release controls](README.md#compatibility-matrix) passed for
the two strict builds. The three private builds matched the 53 frozen
records and process controls and rejected the original project approval.
The project fingerprint changed from
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`
to `sha256:fc0b5e83266f3cb9668936c393949c7ecf4c52f8abfcc46e32ae542d61a8deae`
for the candidate. Any future adoption would require accepting accurate
per-compiler fingerprints, preserving rejection of foreign approvals,
and resolving the remaining timing and extra storage costs. No change
to the installed solver or work budget.

The first two commands need only the repository and Python. The third
rebuilds all five variants and runs both studies in a new directory.
Use Linux, Python 3.12, a full checkout with 39.1 and `bee45bf6` and
the locked OCaml 4.14.5 switch. Use `states_trial.py` in place of
`states_repeat.py` to collect just the first series.

```sh
python3 -IB bench/performance/test_states.py
python3 -IB bench/performance/states_report.py bench/performance/states
opam exec -- python3 -IB bench/performance/states_repeat.py /tmp/logibra-433
```

The reader includes archived stage counts, work, outcomes and proof
sizes, plus new per-mode counts, ordered trace digests, lookup
boundaries and per-order distributions. The timings cover checked
ask, separate verification, evidence checking, export and replay,
with CPU, wall, allocation, live words and peak resident memory.
Refusals have ask timings only. The collector compares ordered events
before saving digests and totals. Reproduce with the same compiler
and lock to check the traces. The [tests](test_states.py) also
exercise altered models, stale prices, missing proof states, changed
build roles and incomplete recordings. Digests bind the archive to
these checks without authenticating an unknown executable.
