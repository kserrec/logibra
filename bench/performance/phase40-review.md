# Phase 40 follow-up · Which join is worth keeping?

> **Recommendation superseded by [44.4a](reliability.md).**
> Both private joins failed the new repeated-variable comparison.
> The review below covers the original inputs.

[Protocol](phase40-review-protocol.md) · [Builds and checks](phase40/run.json) ·
[Work log](../../LOG.md#step-407a) · [Earlier capacity study](capacity.md)

**Keep 40.5 as the preferred private prototype.** It uses an index to
find matching facts each round. Step 40.6 additionally tracks which
facts arrived in the previous round. That saved solve time in three
small examples. It cleared the full-call threshold in **zero of three**
cases, against a requirement of two. Retain 40.6 as an experiment for
workloads with a larger share of time in recursive joins.

Neither version can preserve the original project fingerprint. Requests
pinned to the reference correctly gave `different_build` in both.
Neither version increases the normal work limit. The previously reported
12.42–13.31× path-8 speedup compares **all** changes through 40.6 against
39.1. We have no such estimate for 40.5 alone.

## What changed for the caller?

The synthetic queries return every ordered pair of names, with a
checked, exported and replayed proof. [Supervision](phase40/supervision.jsonl)
has seven names and converging paths. [Delegation](phase40/delegation.jsonl)
has six names, an alias, and separate transitive positive and negative
relations. Thirteen pairs have support on both sides. This is a
synthetic rule choice, with no precedence or default denial.
[Routing](phase40/routing.jsonl) fans out from three names to four
others in one hop. These are review inputs, with no claim about
production traffic or the frequency of such rules.

Each cell below gives median milliseconds per call across nine
four-pair blocks in a launch order. Each child warms up before six
timed calls per stage. The full call independently compiles, solves,
checks, exports and replays. There were 288 children per workload,
including alternating comparisons with an independent 40.5 build.
All timed responses matched the reference.

| Case and stage | First order, 40.5 → 40.6 | Reverse, 40.5 → 40.6 | Control noise | Elapsed decision |
|---|---:|---:|---:|---|
| Supervision solve | 0.490 → 0.385 | 0.470 → 0.375 | 7.34% | Gain |
| Supervision full | 3.219 → 2.973 | 3.046 → 2.820 | 10.30% | Inconclusive |
| Delegation solve | 0.801 → 0.671 | 0.799 → 0.667 | 7.50% | Gain |
| Delegation full | 4.479 → 4.237 | 4.439 → 4.273 | 9.28% | No confirmed gain |
| Routing solve | 0.314 → 0.281 | 0.318 → 0.281 | 7.11% | Gain |
| Routing full | 2.625 → 2.485 | 2.632 → 2.495 | 5.30% | No confirmed gain |

The decision uses the median of paired ratios. Solve elapsed fell
22.43% and 21.10% on supervision, 16.74% and 15.25% on delegation,
and 10.65% and 10.93% even on shallow routing. Solve CPU also met
the rule on all three. The control noise is the larger eighth
absolute deviation in the two orders. Above 10% the result is
inconclusive. Otherwise both orders must beat the larger of 5% and
the noise, with at least eight improving blocks in each.

Delegation missed the full elapsed margin in both orders, with six
improving blocks in the second. Routing missed the margin in the
second order. No full CPU gain qualified. Full allocation fell
2.03%, 2.35% and 0.17% respectively. There was no confirmed slowdown
or median allocation, live or peak increase above 5% on these cases.
The solves take a small part of each full call. The measured savings
alone give little reason to add the extra bookkeeping here. This
sample cannot establish a zero effect.

## Correctness near the fallback

The [native check](review_boundary.ml) starts with repeated written
reasons and an actual indexed database. It runs the reference loop
and each prototype against the same starting state. It compares the
result, remaining work, ordered reasons and key map even on a partial
commit. The final competing reasons must both use the newest parent.
A separate instrumented copy counts the dispatches on the full call.

| Initial reasons | Indexed dispatches | Scans | Comparisons per variant | Refusals | Partial commits |
|---:|---:|---:|---:|---:|---:|
| 1,022 | 6 | 6 | 78 | 74 | 42 |
| 1,023 | 6 | 6 | 78 | 74 | 42 |
| 1,024 | 3 | 9 | 78 | 74 | 42 |
| 1,025 | 0 | 12 | 78 | 74 | 42 |

Per variant, all 312 comparisons agreed, including 296 refusals of
which 168 had committed some new reasons. The complete calls each
charged 740,730 units. The checks include one below, at and one above
pass and commit boundaries, then recovery. Moving the two 40.6
cutoffs individually in disposable builds lost proofs starting at
1,023 and 1,024 respectively. Both changes were detected and both
restorations passed. This compares saturation with a shared compiler
and rule evaluator. It cannot catch all shared errors.

The [generated cases](phase40/rules.jsonl) also use the separate
[Python model](rule_model.py). At seed 400801 the 64 four-name
queries yielded 190 supported only, 169 opposed only, 40 both and
625 neither. The model counted 928 applications and 65,416 reads,
including 56,662 misses. Native observations agreed across builds,
including work and 1,384,181 bytes of evidence per side. Each
prototype and 39.1 checked each other's bytes against the request.
These replay checks share the Logibra verifier. The model predicts
the fragment's derivations independently. Session tests included
alias merge, split and withdrawal, with 719 accepted and 81 rejected
random edits on each variant.

## The people-64 memory alert

Keep the [earlier alert](capacity.md#peak-memory-follow-up) on record.
The original grid showed +5.30% against 40.5, with +5.09% in the
reversed follow-up. This workload uses the signed catalog solver.
Each new run checked 22 names, left 42 unchecked at 8,000,000 work
units and returned the same 303,522-byte partial record.

In [48 new calls](phase40/memory.jsonl), six per build in each of
two modes, every full call allocated 326,575,920 bytes and had three
major and 156 minor collections. Earlier 40.5 runs had four and 157.
In the externally sampled mode median probe peaks were 14,348 KiB
on 39.1, 14,336 on a control build of 40.5, 14,314 on 40.5 and
14,284 on 40.6. At the highest sampled resident total the anonymous
component medians were 8,976 and 8,996 KiB on 40.5 and 40.6, and
file-backed medians were 4,970 and 4,980 KiB. Sampling can miss
the peak and perturb the child. Component medians need not sum to
the median peak. Each child supplied 1,147–1,304 samples. The reader
also checks short series. A higher component maximum needs a separate
sample from the resident peak. If both components have higher maxima
and their sum exceeds the peak, they need separate samples too.

The 40.6 executable's text and data grew by 5,622 bytes. In the
separate heap diagnostic all 24 calls reported a high-water mark
of 694,272 words and final heap of 238,080 words. Neither observation
measures resident pages at the instant of the peak.

### Relocating the same executable

The changed collection counts motivated a [separate protocol](phase40-location-protocol.md).
We copied each probe to different temporary roots and verified its
bytes at every launch. The first attempt tried to reuse a read-only
destination for the second build. The [failure and first sample](phase40/location-stop.jsonl)
are preserved. The [remaining 35 launches](phase40/locations.jsonl)
used fresh destinations in the original order. The first launch
was counted once. No timed child was replaced.

| Root length in bytes | 40.5 median peak KiB | 40.6 median peak KiB | Difference KiB |
|---:|---:|---:|---:|
| 24 | 13,620 | 14,328 | +708 |
| 33 | 13,620 | 13,596 | −24 |
| 45 | 14,336 | 14,164 | −172 |
| 64 | 14,392 | 14,264 | −128 |
| 128 | 14,392 | 13,620 | −772 |
| 256 | 14,348 | 14,208 | −140 |

For 40.5, all three peaks at length 128 exceeded all three at 24.
For 40.6 the ordering reversed. The higher median exceeded the lower
by 5.67% for 40.5 and 5.20% for 40.6. Allocations were identical.
Collections varied
between three major and 156 minor and four major and 157 minor.
Even when counts matched, peaks could differ substantially.

Relocation can produce differences as large as the earlier alert
on this machine. Three observations per length, different temporary
directories, separate copies and a change in setup after the first
launch cannot isolate path length, runtime layout or collection
timing as the cause. The original alert remains unresolved. Future
measurements should balance launch paths across builds, retain
collection counts and compare the same executable across roots
before attributing any residual difference to the implementation.

## Benchmark and test audit

The [project rules](../../CLAUDE.md) say “Tests protect concrete
threats” and the [plan](../../PLAN.md#working-a-step) calls for
“focused positive and adversarial tests”. Two defects affected
what could pass offline review.

- Six older readers accepted successful completion together with a
  timeout flag or error. They checked success and duration without
  excluding a simultaneous failure. The shared reader now requires
  an unambiguous completion record. Step 40.7 already checked this.
- Matching output and launch order cannot identify the builds that
  produced a timing. In a copy, replacing the 40.7 paired series
  with valid 40.6 pairs changed the apparent full allocation saving
  from 89.61% to 4.26%. The older 40.2, 40.4 and 40.5 readers also
  accepted transplanted pairs. The file reader now checks archived
  paired measurements against their exact headers and file digests.
  Step 40.7 checks all seven original files together. Its live driver
  writes a separate digest manifest once at collection. The offline
  reader never creates one. Historical inputs and reported decisions
  were preserved.

These checks detect accidental substitutions in saved measurements.
The file reader recognizes the original headers even after JSON
reformatting and requires the exact archived file. The new review
also binds the five recorded series to their original run manifest.
Direct calls taking parsed objects can exercise the semantic checks
separately. A fresh recording with different metadata has no trusted
historical digest. These checks cannot authenticate the producer,
its clock or a replacement set of measurements and metadata.

The [regression tests](test_phase40_review.py) recalculate 24 metric
decisions from chronological positions, independent of the labels
used to group samples. They include the previous path-8 comparison.
Individual changes to the readers exercised record mixing, failure
flags, proof and session observations, altered build or schedule,
resident totals, the retained first launch and the decision rule.
The [log](../../LOG.md#step-407a) records the initial tests that
passed for the wrong reason, the independent findings and their
corrected controls. The timing test now also requires all four
workloads and six metrics even if an entire comparison disappears.

The review concentrated on saturation, dispatch, proof equality,
stop order, the paired statistics and the readers used here.
Other Phase 40 fixtures and tests supplied regression coverage.
Earlier installation checks, mass differentials and long oracle
runs belong to [40.7](../../LOG.md#step-407). This review made no
inference change and did not repeat those gates. No integration,
remote CI or release claim.

## Reproduce

Read the saved results with Python 3.12 from the repository root.

```sh
python3 -IB bench/performance/test_phase40_review.py
python3 -IB bench/performance/phase40_report.py bench/performance/phase40
python3 -IB bench/performance/review_location.py bench/performance/phase40/locations.jsonl
```

For fresh measurements use Linux with procfs, GNU size, local Git
history and the locked OCaml 4.14.5 switch with the existing test
dependencies. Use the release profile, one run at a time. Each
command builds separate temporary trees. The second command with
`--run` collects all 36 locations in a new file. No earlier partial
run is needed. The original host was an Intel i5-8350U running
Linux 6.17 and Python 3.12.3. Recalibrate on other hosts.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/phase40_review.py "$work/review"
opam exec -- python3 -IB bench/performance/review_location.py "$work/locations.jsonl" --run
```
