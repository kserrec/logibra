# Term Logibra Step 40.7 · Recursive capacity and Phase 40 review

[Protocol](capacity-protocol.md) · [Raw capacity measurements](capacity/capacity.jsonl) ·
[Paired comparison](capacity/paired.jsonl) · [Work log](../../LOG.md#step-407)

**Keep the experiment private.** On the eight-node path, the 40.6
prototype took 7.5–8.0% of the original time for a checked round trip.
The same query still costs 6,166,650 work units and exports the same
38,704 bytes. Every larger case tried here hit the normal work ceiling
on both builds. Even with more work, the dense 32-node proof hit a
separate traversal limit.

The original family project fingerprint starts with `ba3643c9`.
The 40.6 build produced `e57e8ff3`. Both correctly refused each
other's pinned requests with `different_build`. Adopting even the
unchanged-budget version requires accepting truthful compiler-specific
IDs and having users review and pin new builds. Preserving the old
pin would defeat that check. Capacity changes would require a separate
resource and compatibility decision.

## Phase 40 against the original

The [grouped comparison](capacity/paired.jsonl) used 288 fresh children,
six calls per warmed batch, four pairs per block and nine blocks in
each order, interleaving a separately built same-source control.
The table gives medians of block means in the two launch orders.
Elapsed and CPU figures are milliseconds per call. Allocation is in
decimal MB. Decisions use the paired ratios, with the larger eighth
absolute control deviation, a 5% floor and a 10% noise ceiling.

| Path 8 | First order, original → 40.6 | Reverse, original → 40.6 | Control noise | Decision |
|---|---:|---:|---:|---|
| Solve elapsed | 22.246 → 0.834 | 19.658 → 0.770 | 14.70% | Inconclusive |
| Solve CPU | 22.030 → 0.835 | 19.614 → 0.771 | 14.78% | Inconclusive |
| Solve allocated | 11.676 → 0.313 | 11.676 → 0.313 | 0% | 97.32% lower |
| Full elapsed | 67.416 → 5.131 | 61.272 → 4.736 | 7.73% | 12.42× and 13.31× faster |
| Full CPU | 67.413 → 5.115 | 61.258 → 4.737 | 7.66% | 91.97% and 92.48% lower |
| Full allocated | 38.041 → 3.951 | 38.041 → 3.951 | 0% | 89.61% lower |

All 18 blocks improved on each metric. Full elapsed block means ranged
from 60.24 to 78.73 ms on the original and 4.33 to 6.80 ms on the
prototype. The full call compiles, solves, checks, exports and replays.
The two launch orders support a **cumulative** result for this host
and fixture only. The separate 40.5 to 40.6 timing remains inconclusive.
A large observed solve difference still fails the timing rule.

### Other workloads and possible regressions

The [rotating grid](capacity/grid.jsonl) used three samples per build.
Medians below compare the original and 40.6. These times are descriptive.
The refusal has only a compile and solve stage. People 64 checks 22 names
and leaves 42 unchecked. The same partial record replays on both builds.

| Input | Solve ms | Full ms | Solve MB | Full MB | Peak KiB |
|---|---:|---:|---:|---:|---:|
| Path 2 | 0.22 → 0.13 | 0.74 → 0.59 | 0.106 → 0.075 | 0.595 → 0.503 | 9,376 → 9,408 |
| Path 4 | 1.52 → 0.21 | 4.58 → 1.35 | 0.864 → 0.113 | 3.437 → 1.185 | 9,360 → 9,224 |
| Path 8 | 19.54 → 0.65 | 57.41 → 4.71 | 11.677 → 0.313 | 38.041 → 3.951 | 9,772 → 9,452 |
| Path 16, refusal | 26.13 → 4.28 | — | 14.931 → 1.394 | — | 9,016 → 8,444 |
| Cycle 8 | 23.66 → 1.02 | 71.84 → 8.01 | 12.944 → 0.449 | 43.476 → 5.990 | 9,960 → 9,884 |
| Dense 8 | 9.20 → 5.11 | 47.53 → 37.39 | 4.602 → 1.800 | 35.633 → 27.227 | 13,548 → 13,316 |
| People 32 | 115.20 → 106.44 | 350.22 → 345.06 | 41.045 → 41.045 | 132.025 → 132.025 | 12,244 → 12,200 |
| People 64, partial | 340.19 → 342.16 | 1,017.37 → 1,024.38 | 104.794 → 104.794 | 326.576 → 326.576 | 14,212 → 14,312 |

### Peak memory follow-up

No median allocation, peak or live heap increase exceeded 5% against
the original. Against **40.5**, people 64 raised a peak memory alert
of **5.30%**, from 13,592 to 14,312 KiB. We kept this observation and
[registered a separate check](capacity-memory-protocol.md) before
[72 further calls](capacity/memory.jsonl). Each cell reports median
peak KiB and range over nine groups in that order.

| Build | First order | Reversed | Median live words, both orders |
|---|---:|---:|---:|
| Original | 14,244 [14,144–14,520] | 14,308 [14,116–14,408] | 103,432 |
| Original copy | 14,392 [14,012–14,472] | 14,260 [14,076–14,516] | 103,432 |
| 40.5 | 13,616 [13,576–13,716] | 13,596 [13,576–13,712] | 103,488 |
| 40.6 | 14,236 [13,752–14,312] | 14,288 [14,100–14,332] | 103,510 |

Against 40.5 the differences were +620 KiB (+4.55%) and +692 KiB
(+5.09%). Against the original they were −8 and −20 KiB. The full
call allocated exactly 326,575,920 bytes on all 72 runs. The 40.5
build had four major and 157 minor collections during every full
call. The other three builds had three major and 156 minor in 52
of 54 calls. Even with the extra collections, the other two calls
peaked above the 40.5 range. Collection counts alone do not explain
the difference. The signed scan uses a different solver path.
The 40.6 build retained 22 words more than 40.5 and 78 more than
the original in median observations. Live words after collection
cannot measure simultaneous residency at peak.

**Keep 40.6 under review.** The extra peak against 40.5 crossed the
threshold again. Retain 40.5 as a comparator. Before any adoption,
attribute peak residency separately from heap allocation on the
catalog workload. No runtime tuning or change to the acceptance rule.

## Where capacity runs out

All 72 normal-ceiling observations refused during solve. No answer
or proof was published. Below, each of the twelve larger inputs had
three fresh 40.6 runs with the higher explicit allowance. The original
traversal also ran three times at each starting size with the same
allowance. At those five sizes their evidence bytes matched exactly.
All 11 verified cases passed the independent derivation comparison.

| Input | Supported / rows | Work charged | Logical visits → actual | Proof steps | Record bytes | Traversal nodes |
|---|---:|---:|---:|---:|---:|---:|
| Path 16 | 120 / 256 | 95,266,140 | 69,632 → 120 | 151 | 149,338 | 10,380 |
| Path 32 | 496 / 1,024 | 1,509,325,780 | 1,081,344 → 496 | 559 | 590,723 | 41,212 |
| Cycle 16 | 256 / 256 | 100,274,424 | 73,984 → 272 | 304 | 216,779 | 15,237 |
| Cycle 32 | 1,024 / 1,024 | 1,549,448,504 | 1,115,136 → 68,576 | 1,120 | 841,579 | 59,109 |
| Dense 16 | 256 / 256 | 16,546,584 | 13,056 → 8,192 | 4,336 | 1,913,817 | 135,301 |
| Dense 32¹ | 1,024 / 1,024 | 126,385,784 | 101,376 → 68,576 | 33,760 | 0 exported | 1,000,000 reached |
| Chain 128 | 1 / 1 | 8,624,377 | 16,512 → 16,512 | 130 | 111,544 | 4,681 |
| Chain 256 | 1 / 1 | 34,012,409 | 65,792 → 65,792 | 258 | 224,313 | 9,289 |
| Chain 512 | 1 / 1 | 134,923,513 | 262,656 → 262,656 | 514 | 449,850 | 18,505 |
| Broken 128 | 0 / 1 | 8,605,050 | 16,384 → 16,384 | 129 | 111,254 | 4,664 |
| Broken 256 | 0 / 1 | 33,974,138 | 65,536 → 65,536 | 257 | 224,023 | 9,272 |
| Broken 512 | 0 / 1 | 134,847,354 | 262,144 → 262,144 | 513 | 449,560 | 18,488 |

¹ Dense 32 solved and its ordered answer matrix matched the independent
model. All three native checks stopped before verifying the proof.
The model projects **1,049,829 nodes and 14,840,631 bytes**. These
are predictions for a complete record. No such record was exported
or replayed. The native counter reached the traversal limit even though
the projected size fits under 16 MiB.

We stopped dense expansion there. Before building path and cycle 64,
the visit charge alone exceeded two billion and the matrix exceeded
1,024 rows. At chain length 1,024 the source and rule fields exceed
their limits. These four preflight stops are distinct from executions.

### First calls with extra work

Linux, Intel Core i5-8350U, OCaml 4.14.5 release, Python 3.12.3.
Times are median ms across three processes. Brackets show the observed
range of total elapsed time. The total includes the replay equality
check. Startup, final heap collection and writing to the parent are
outside that interval. The [raw series](capacity/capacity.jsonl)
includes total child duration, the normal-ceiling failures, per-stage
CPU, allocation, collections and live words. Peak is process high-water
resident memory in MiB. Allocation counts cumulative bytes in decimal MB.

| Input | Original total | 40.6 solve | Check | Export | Replay | 40.6 total [range] | CPU | MB | Peak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Path 16 | 1,000.6 | 3.3 | 6.1 | 2.4 | 10.3 | 22.8 [19.7–25.3] | 22.8 | 14.7 | 10.1 |
| Path 32 | — | 21.2 | 25.3 | 9.4 | 42.9 | 102.6 [99.4–115.2] | 102.6 | 57.2 | 12.6 |
| Cycle 16 | 1,070.0 | 5.5 | 9.6 | 2.9 | 16.5 | 35.5 [34.8–37.3] | 35.5 | 21.7 | 10.1 |
| Cycle 32 | — | 286.0 | 302.9 | 13.2 | 334.5 | 924.4 [896.8–969.2] | 924.2 | 280.2 | 14.0 |
| Dense 16 | 463.3 | 49.8 | 88.5 | 31.7 | 155.1 | 335.2 [334.5–349.3] | 335.2 | 201.5 | 22.2 |
| Dense 32, refused at check | — | 483.1 | 128.5 | — | — | 625.9 [615.6–670.4] | 625.9 | 308.1 | 37.8 |
| Chain 128 | 62.6 | 16.2 | 16.5 | 1.3 | 21.0 | 54.6 [53.7–59.4] | 54.6 | 63.7 | 10.3 |
| Chain 256 | — | 59.6 | 70.2 | 2.6 | 70.2 | 203.4 [201.6–208.6] | 203.4 | 230.9 | 11.4 |
| Chain 512 | — | 263.5 | 277.3 | 5.4 | 295.7 | 868.1 [804.1–873.2] | 864.0 | 875.9 | 13.3 |
| Broken 128 | 65.5 | 16.0 | 22.3 | 1.4 | 20.1 | 64.4 [61.5–68.8] | 64.4 | 63.4 | 10.3 |
| Broken 256 | — | 66.7 | 78.8 | 2.7 | 81.4 | 239.5 [224.2–284.3] | 238.3 | 230.3 | 11.3 |
| Broken 512 | — | 261.1 | 264.8 | 6.3 | 320.0 | 887.5 [822.3–1,082.6] | 887.5 | 874.7 | 13.6 |

The live SQLite 3.45.1 [projection](../compare/scale.py) returned the
expected reachability labels on all 18 launches. Median warm times over
six calls each for path, cycle and dense were respectively 0.49, 0.83
and 3.05 ms at size 16 and 2.06, 3.69 and 23.67 ms at size 32.
It computes a set of reachable pairs without ordered derivations or
replay. Its warm calls and the native first calls answer different
operational questions. No speed ratio follows.

## What the comparison can establish

The production sources at the parent and the [fixed reference](baseline.md)
are identical. All changes to OCaml inference were made in disposable
copies. The control builds used the same lock and release flags. Their
IDs and the original and changed project fingerprints are in the first
[capacity record](capacity/capacity.jsonl).

| Name in data | Traversal | Maximum explicit work |
|---|---|---:|
| reference, control | 39.1, built twice | 8,000,000 |
| indexed | [40.5](joins.md) | 8,000,000 |
| delta | [40.6](delta.md) | 8,000,000 |
| original | 39.1 | 2,000,000,000 |
| funded | 40.6 | 2,000,000,000 |

Only the last two change the upper clamp on a caller's explicit work
request in `Rule_syntax.run` and `Evidence.verify`. Both defaults
remain 8,000,000. A new work budget applies to each operation. All
charges, source, rule, evidence and safety ceilings remain in force.
The 250-fold maximum is an experimental stop, with no proposed public
increase. Crossing a work limit says nothing about truth.

### Independent checks

- The [model](capacity_model.py) uses nonempty shortest paths. A direct
  edge first proves reachability in round one. An extension via a middle
  point at distance *d* first fires in round *d* + 1. This also determines
  when a reason can arrive for an already supported conclusion. Sort by
  round, rule and assignment. Read the last ID from a **strictly earlier**
  round for each premise. For the unary chain use the position in the
  chain. Requiring the absent class on the last rule leaves the row
  neither supported nor opposed.
- The model reconstructs source locations, identity steps, every application,
  binding, parent, row, group and request ID. It sums visit charges, field
  costs until firing, bindings, commits and answers. Initial indexing is
  the single measured cost input, checked separately against both builds.
  The same calculation reproduced all five completed graph records from
  40.1 byte for byte. It is specific to the fixed generator and shares
  its request text and the encoding convention. It is no general verifier.
- A separate instrumented build records visits, lookups, index operations,
  evidence traversal and an ordered projection of row numbers, bound names
  and support states. The [reader](capacity_report.py) reconstructs the
  physical counts with sets. The live checker compares complete bytes
  wherever export succeeds. Large proof files are regenerated on demand.
  The recorded hashes check consistency and cannot authenticate a run.
- For each exported larger case the native client checks solve one unit
  below, at and above cost, underfunded replay and export, a changed
  request, exact replay and re-export. Both normal-ceiling builds must
  refuse the larger solve and replay even when given the private maximum.
  The native verifiers share source and re-solve the selection.
- At size four all four capacity builds rejected an older valid parent
  for the same fact, an omitted dependency, a different binding, a wrong
  round, a lost alternative, reordered rows and a one-unit cost change.
  A valid cycle record verified on its own and failed against the dense
  request. The original succeeded again afterward. The separate v1.0.0
  command accepted the five original small records and rejected all seven
  altered proofs as invalid. This last check used ordinary replay.

## What explains the results

1. **Sparse paths still pay for exhaustive search.** The [baseline](baseline.md)
   and [allocation review](review.md) found 13,005 discarded renders per
   path-8 solve. The [byte bound](ground.md) and [binding plan](bindings.md)
   reduced their cost. [Indexing](joins.md) then cut physical visits
   from 4,608 to 168. [Propagating additions](delta.md) cut them to 28.
   At size 32 just 496 physical visits generate the applications.
   Yet 241,172,480 work units pay for visits and 1,266,610,918 for
   fields. With *n* rounds of two- and three-variable rules, logical
   visits grow as *n*⁴. The required answer matrix grows as *n*².
   Faster execution alone cannot change admission under this contract.
2. **There is a distinct fallback cost.** The private join guard uses
   the length of the proof database. Above 1,024 steps it sends both
   rules back to full scans. Cycle 32 crosses that boundary for the
   final two rounds, giving four full scans. Dense 16 crosses for
   the last round and dense 32 for the last two. Explore bounding
   the live index by its actual entries separately from proof
   history before considering any relaxation. Test memory, first
   failures and the cost of maintaining the index in that range.
3. **Dense proofs cost more than their answers.** At size 16 cycle
   and dense have the same 256 supported pairs. Dense has 4,080 rule
   applications against 272, with 1,754,350 bytes of encoded steps
   against 118,297. Retaining all alternatives forces *n*³ − *n*
   applications in this dense family. An answer-only closure drops
   required information. Improving discovery cannot make dense 32
   verifiable under the present traversal ceiling.
4. **The chain misses the join entirely.** One object and hundreds of
   unary rules take the original loop. Scanning every rule every
   round grows quadratically even when the answer has one row.
   A unary worklist with exact skipped charges would need separate
   evidence for ordering, negative observations and early stops.
5. **Next compatible investigation.** Trace the signed catalog work
   in [41.1](../../PLAN.md#phase-41--signed-catalogs-and-evidence).
   Neither rule index saves any allocation there. For graphs,
   verification repeats expensive work, especially on dense inputs.
   Attribute the cost of checking and decoding separately before
   proposing any sharing. Keep identity, evidence and resource
   contracts intact unless explicitly revised.

### Coverage and uncertainty

The [830 development cases](capacity/rules.jsonl), [272 signed and
alias cases](capacity/extra.jsonl), [64 arrival cases](capacity/arrivals.jsonl)
and [21 fresh cases](capacity/holdout.jsonl) agreed with the reference
and the [signed binary model](rule_model.py). The holdout had 891
applications and 35,406 observed reads including 28,024 misses.
Across 381 rows the counts were 131 supported only, 59 opposed only,
36 both and 155 neither. Both sides checked the same 708,699 bytes.
The seed came from the pre-review parent after fixing the prototype.
These small generated cases cover a particular fragment. They do not
establish general equivalence or commercial demand.

## Reproduce

With Python 3.12 the offline checks need no OCaml executable.

```sh
python3 -IB bench/performance/test_capacity.py
python3 -IB bench/performance/capacity_report.py bench/performance/capacity
python3 -IB bench/performance/capacity_memory.py bench/performance/capacity/memory.jsonl
```

Use Linux with procfs, the locked OCaml 4.14.5 switch and local Git
history for a new run. Start with a fresh directory and avoid competing
builds. The [driver](capacity.py) uses a temporary object store and
separate build roots. It records each sample before testing the next
case. Save any failure alongside the partial series.

```sh
work=$(mktemp -d)
opam exec -- python3 -IB bench/performance/capacity.py "$work/experiment"
python3 -IB bench/performance/capacity_report.py "$work/experiment"
opam exec -- python3 -IB bench/performance/capacity_memory.py "$work/memory.jsonl" --run
```

The separate regression and compatibility checks are in the
[work log](../../LOG.md#step-407). The [protocol](capacity-protocol.md)
defines the budgets, comparisons and decision rule.
