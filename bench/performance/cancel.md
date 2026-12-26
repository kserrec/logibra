# Step 43.6 · Skipping impossible cancellation branches

[Protocol](cancel-protocol.md) · [Prototype](cancel_skip.ml)
· [Builds](cancel_builds.py) · [Collector](cancel_trial.py)
· [Oracle](cancel_oracle.py) · [Reader](cancel_report.py)
· [Work log](../../LOG.md#step-436)

**Keep the release solver.** In the [first series](cancel/cost.jsonl)
a 16-link argument allocated 55,057,768 bytes per ask in the parent
and 64,088 in the candidate. The search entered just two nodes,
preserved the stop at 500,000 and returned exactly the original
512 bytes of evidence. The one-link and repeated-path controls
crossed the regression threshold for allocation. The compiler
fingerprint also changed. Both are grounds to reject integration.

## Per-operation results

The [43.4 client](profiles_probe.ml) measures a full legacy argument
through `Safe.check`, then evidence checking, export and replay as
separate operations. Both checking paths rerun the decision. Count
only the calls an application makes. Each row below gives median wall
milliseconds per call in two orders of nine fresh process pairs.
Noise is the larger eighth-smallest absolute paired deviation of the
two control orders comparing the 39.1 and parent builds. The 10%
ceiling applies regardless of the size of the observed difference.

### Original batches

The initial 720 launches cover ten cases, including batches of 16 at
eight links and two at 16 and 32 links. All nine primary wall metrics
exceeded the calibration ceiling. Allocation qualified on each.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| chain-8 | ask | 10.1995 | 0.0443 | 9.8891 | 0.0448 | 16.74% | inconclusive |
| chain-8 | check | 10.1161 | 0.0509 | 10.0417 | 0.0480 | 13.26% | inconclusive |
| chain-8 | replay | 10.4077 | 0.1355 | 10.0794 | 0.1236 | 16.94% | inconclusive |
| chain-16 | ask | 160.6710 | 0.0711 | 158.3462 | 0.0739 | 15.97% | inconclusive |
| chain-16 | check | 162.4452 | 0.0747 | 161.2585 | 0.0713 | 21.99% | inconclusive |
| chain-16 | replay | 159.9150 | 0.0842 | 162.9161 | 0.0847 | 14.07% | inconclusive |
| chain-32 | ask | 164.6356 | 0.2099 | 165.1709 | 0.1997 | 10.71% | inconclusive |
| chain-32 | check | 162.9454 | 0.2067 | 166.3101 | 0.2060 | 11.96% | inconclusive |
| chain-32 | replay | 163.3613 | 0.2238 | 169.5415 | 0.2249 | 15.56% | inconclusive |

### Larger batches

The [predeclared confirmation](cancel/repeat.jsonl) used 216 further
launches with batches of 64, six and six on the same builds. Each
series stands alone. The offline reader also reports paired ratios,
ranges, CPU, peak resident memory and process times.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| chain-8 | ask | 8.9935 | 0.0430 | 9.2058 | 0.0447 | 10.74% | inconclusive |
| chain-8 | check | 8.8779 | 0.0391 | 9.3173 | 0.0393 | 25.73% | inconclusive |
| chain-8 | replay | 8.9869 | 0.0808 | 9.3313 | 0.0729 | 16.62% | inconclusive |
| chain-16 | ask | 154.6096 | 0.0736 | 155.8235 | 0.0785 | 16.24% | inconclusive |
| chain-16 | check | 155.0619 | 0.0691 | 156.4198 | 0.0706 | 24.44% | inconclusive |
| chain-16 | replay | 158.1678 | 0.0866 | 159.9830 | 0.0912 | 16.85% | inconclusive |
| chain-32 | ask | 145.6692 | 0.2034 | 170.3338 | 0.2416 | 19.99% | inconclusive |
| chain-32 | check | 150.9925 | 0.1701 | 159.6825 | 0.1990 | 14.35% | inconclusive |
| chain-32 | replay | 148.0202 | 0.2077 | 161.4218 | 0.2332 | 28.74% | inconclusive |

Every primary pair favored the prototype on both wall time and
allocation in both series. All nine allocation comparisons cleared
the rule again. All nine wall metrics remained inconclusive. The
matched controls differed by more than the permitted 10%, even
when the visible difference between the implementations was far
larger. This trial supports a substantial reduction in work done
by the machine, but the protocol does not establish a reliable
wall-time improvement. Do not extrapolate a speedup factor.

The next table uses the first launch order of the larger batches.
Allocation is measured in bytes per call. Export serializes a checked
answer and never traverses the search tree.

| Case | Operation | Parent CPU ms | Candidate CPU ms | Parent allocated B | Candidate allocated B |
|---|---:|---:|---:|---:|---:|
| chain-8 | ask | 8.9907 | 0.0433 | 3,237,002 | 37,474 |
| chain-8 | check | 8.8776 | 0.0391 | 3,254,146 | 54,618 |
| chain-8 | export | 0.0103 | 0.0120 | 16,434 | 16,434 |
| chain-8 | replay | 8.9854 | 0.0809 | 3,325,578 | 126,050 |
| chain-16 | ask | 154.0743 | 0.0777 | 55,057,725 | 64,045 |
| chain-16 | check | 154.9623 | 0.0693 | 55,073,677 | 79,997 |
| chain-16 | export | 0.0045 | 0.0042 | 9,229 | 9,229 |
| chain-16 | replay | 158.0447 | 0.0868 | 55,093,381 | 99,701 |
| chain-32 | ask | 145.6390 | 0.2060 | 55,110,149 | 123,405 |
| chain-32 | check | 150.9367 | 0.1703 | 55,138,005 | 151,261 |
| chain-32 | export | 0.0065 | 0.0072 | 15,597 | 15,597 |
| chain-32 | replay | 147.8728 | 0.2083 | 55,168,973 | 182,229 |

### Smaller inputs and adverse results

These are paired median changes per ask on the seven other initial
cases. Negative percentages mean a reduction. The repeated case has
two copies of each link on a two-link path. The case labeled
`several` starts with an unrelated particular before a four-link chain.

| Case | Wall 1 | Wall 2 | Allocation 1 | Allocation 2 | Wall decision | Allocation decision |
|---|---:|---:|---:|---:|---:|---:|
| chain-1 | +8.76% | +1.79% | +8.95% | +8.95% | inconclusive | investigate |
| chain-4 | -55.42% | -56.88% | -31.51% | -31.51% | inconclusive | gain |
| repeated | +0.42% | +9.63% | +6.03% | +6.03% | inconclusive | investigate |
| several | -79.08% | -79.37% | -62.37% | -62.37% | inconclusive | gain |
| disconnected | -99.98% | -99.98% | -99.90% | -99.90% | inconclusive | gain |
| invalid | +2.94% | +5.01% | +0.00% | +0.00% | inconclusive | no confirmed gain |
| wild-1 | -1.69% | -0.43% | +3.66% | +3.66% | inconclusive | no confirmed gain |

The one-link solution takes three visits on either implementation.
Building the index costs 824 extra bytes per ask and per evidence
check. The repeated path saves four executed visits but still costs
1,192 extra bytes per ask. Both losses recur in both orders. The
disconnected example shows the opposite extreme. A missing key
rules out the entire tree at its root.

The three calibrated regressions were the one-link ask (+8.95%),
its evidence check (+5.26%) and the repeated-path ask (+6.03%),
all on allocation. No other registered metric crossed the calibrated
adverse threshold. Noisy controls leave some comparisons unresolved. Peak
resident memory improved on the 16- and 32-link chains in both
series. In the confirmation, the paired median reductions were
about 16% and 11% respectively. At eight links neither series
established a reduction.

One additional observation deserves attention. On `wild-1`, all
18 initial trial pairs reported 51,044 versus 55,736 words (+9.19%)
in the cost client's final `live_words` snapshot. This snapshot
precedes any final forced collection and includes the effects of
batch execution. The reader retains it in the raw data and uses
separate full collections for retention. Those probes measured
133 words held on every build for this case and zero after release.

The [90 retention probes](cancel/live.jsonl) each compared the
warmed heap with a single result held and after release, with full
collections. Each build had the same held deltas per case. Chains
8, 16 and 32 held 276, 34 and 34 words respectively. Every probe
returned to its warmed baseline after release. This single-call
check cannot establish stability under sustained load.

## Search and evidence counts

The [checks](cancel/check.jsonl) count physical entries in the
recursive search. The candidate charges omitted entries against the
same display cap. The ordinary work column measures the separate
inference budget per decision. “None” denotes a completed search
without a solution. “Stop” records exhaustion before completion.

| Case | Parent calls | Candidate calls | Ordinary work | Record bytes | Display |
|---|---:|---:|---:|---:|---:|
| chain-1 | 3 | 3 | 17 | 745 | yes |
| chain-4 | 117 | 9 | 62 | 1,309 | yes |
| chain-8 | 29,133 | 17 | 178 | 2,061 | yes |
| chain-16 | 500,000 | 2 | 602 | 512 | stop |
| chain-32 | 500,000 | 2 | 2,218 | 688 | stop |
| repeated | 11 | 7 | 46 | 933 | yes |
| several | 458 | 10 | 176 | 1,316 | yes |
| disconnected | 349,525 | 1 | 65 | 428 | none |
| invalid | 0 | 0 | 129 | 294 | no call |
| wild-1 | 19 | 7 | 76 | 952 | yes |
| wild-8 | 201 | 77 | 293 | 1,029 | yes |
| wild-9 | 50 | 10 | 328 | 482 | none |
| paths | 11 | 7 | 54 | 933 | yes |
| double | 14 | 6 | 20 | 914 | yes |

## Why two calls can consume 500,000 visits

[Decide.check_closure](../../lib/tfl/decide.ml) establishes a clash
first. On a local clash it also tries to display a cancellation.
For example, `+S−T` contributes +1 for S and −1 for T. One copy of
`−S+M` and one of `−M+T` cancel both contributions and leave M at
zero. The original depth-first search tries zero through three
copies of each universal in order. It returns the first solution
for the first successful particular and reading.

On a long chain the first branch uses zero copies of the first
edge. No later edge mentions the starting term. The branch cannot
balance, yet the original traversal will use its entire remaining
budget in that branch. The [private candidate](cancel_skip.ml)
records the last universal mentioning each key. It checks for
nonzero keys missing from the entire list at the root, then checks
keys just past their final opportunity to change. Repeated keys are
tested against the **net** total after both signed occurrences.
No later multiplicity can alter a stranded coefficient. Passing
this test does not establish that a solution exists.

A subtree with d choices left contains
`T(d) = (4^(d+1) − 1) / 3` nodes, including its root. The guard
runs after charging that root. Skip exactly `T(d) − 1` descendants
or the remaining budget, whichever is smaller. The prototype builds
the counts by multiplying the previous whole tree size by four and
saturating at the cap. Even at 32 links it never computes a large
power. Omitting a failed subtree leaves the same counts and selected
prefix as ordinary backtracking. The original loop, reading order
and single shared budget still determine the first solution.

## What happens at the limit

The release search decrements its counter **before** testing a node.
If the counter reaches zero the display must be absent, even on a
solution. The [boundary inputs](cancel_oracle.py) use one wild
subject, five fixed universals and p particulars. On the plus
reading, every one of the p+1 attempts fails. On the minus reading,
k unrelated particulars precede the first solution, which uses the
first two universals once and the other four zero times. Its position
in the traversal, counting from one, is
`(p+1) × 1,365 + k × 5,461 + 7 + 1,365 + 341`.

| p | k | First balancing node | Release calls | Candidate calls | Display at 500,000 |
|---:|---:|---:|---:|---:|---|
| 120 | 61 | 499,999 | 499,999 | 191 | Present |
| 116 | 62 | 500,000 | 500,000 | 188 | Absent |
| 112 | 63 | 500,001 | 500,000 | 184 | Absent |

All three arguments are valid. The observers also tested caps from
499,999 through 500,002. Both withheld solutions appeared exactly
one visit above their respective positions. The standard checker
rejected records that inserted these algebraically correct solutions
after exhaustion. It also rejected a second valid path where the
earlier display was required.

## What was checked

* On the [direct comparisons](cancel/check.jsonl) an independent
  Python enumerator tried multiplicities in Cartesian product order
  for every ordered list of up to four propositions from six choices.
  It calculated the position of a successful leaf from the sizes of
  preceding subtrees. The 1,555 lists at seven caps and 12 additional
  boundary probes gave 10,897 comparisons. There were 1,401 hits,
  2,319 completed misses and 7,177 stops. The two observers agreed
  with the predictions, including readings and particular attempts.
  Synthetic caps were confined to the direct observers.
* The 17 end-to-end requests used the release cap. All five builds
  returned the same verdicts, ordered literals and proof bytes, and
  matched the earlier records for the five chains. All five passed
  the process controls, including 53 frozen records per build. The
  inferred `Decide` interface matched byte for byte. Every changed
  build rejected the old project approval.
* At eight wild subjects a minus reading supplied a display. With
  nine, the original fallback uses only plus readings. The disconnected
  case completed all 349,525 visits with no solution. The invalid
  argument made no display call. These are different from stopping
  at the cap.
* The [observers](cancel_checks.ml) compared the ordered ordinary work
  charges of ask, check and replay and tested the exact and adjacent
  budgets, wrong requests, damaged evidence and recovery. The ordinary
  inference budget is separate from display visits. Saved legacy
  requests require the full default allowance of 8,000,000 even if
  the operation uses less. The reader verifies the archived totals
  and digests. Rebuilding regenerates the underlying streams.
* A separate command check fed each original record followed by
  the mutations in `cancel_oracle.damage` order to `tfl replay --json`
  on the three uninstrumented builds. All 17 originals succeeded
  and all 54 mutations returned exit 2 with the invalid evidence
  diagnostic. Responses were byte-identical across builds. This
  command checks embedded inputs. The native clients separately
  supply an external request to the replay API.
* [Legacy verification](../../lib/tfl/evidence_check.ml) repeats
  `Safe.check`. Replay agreement alone cannot establish correctness
  independently of the original algorithm. The separate enumerator
  covers the small display grammar and the three boundary formulas.
  It does not decide categorical validity in general. The benchmark
  cannot bound the savings when keys keep recurring near the end.

## Reproduction

Use Python 3.12 for the offline reader and tests. The third command
also needs a Linux checkout with full history, the locked OCaml
switch and a new output directory. It runs the additional comparison
only if the initial calibration requires it.

```sh
python3 -IB bench/performance/test_cancel.py
python3 -IB bench/performance/cancel_report.py bench/performance/cancel
opam exec -- python3 -IB bench/performance/cancel_trial.py /tmp/logibra-43-cancel
```

The [safety note](cancel-safety.md) retains the initial suite timeouts.
The [retention client](profiles_supplement.py) intentionally holds a
function without invoking it again, which produces OCaml warning 5.
Executable hashes can vary with build paths. The reader checks roles,
compiler stamps, source versions and the deterministic comparisons.
The existing release package and installed commands are unaffected.
