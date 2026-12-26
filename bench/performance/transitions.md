# Step 43.8 · Reusing counter transitions in general counting

[Protocol](transitions-protocol.md) · [Prototype](transitions_cache.ml)
· [Builds](transitions_builds.py) · [Collector](transitions_trial.py)
· [Checks](transitions_oracle.py) · [Reader](transitions_report.py)
· [Log](../../LOG.md#step-438)

**Keep the release solver.** At bound 32 the cache avoided constructing
808 of 1,141 counter arrays per expansion. Allocation fell 5.37% on the
full ask and 5.22% on evidence checking. Replay saved only 4.42%.
No primary wall-time gain qualified. Replay time crossed the adverse
threshold on the repeat. Two small cases allocated over 7% more on
ask. The compiler fingerprint also changed.

## What is reusable?

[General counting](../../docs/numerical-relations.md#why-the-general-procedure-terminates)
tracks which claims can be true together as the number of members of
each class grows. A truth mask records one bit per claim. One and two
successes both fail a minimum of three. The next success distinguishes
those states. Stopping at equal masks or reusing by mask alone could
lose a legitimate witness.

The [build script](transitions_builds.py) adds 128 slots to a private
copy of [expand](../../lib/tfl/counted_general.ml) for the duration of
one call. The depth selects the role,
its quantities and whether to flip negated predicates. The child mask
and **complete capped input vector** then determine the next vector.
The table hashes these inputs, checks equality on all three and
overwrites a slot on collision. The arrays are read-only once built.
No tree, proof, map or state from another call is stored in the cache.

The lookup follows the original debit. Even on a hit the current
child is prepended to the current tree list. The same ordered folds
and map insertions resolve duplicate keys, keep the last witness
per mask and retain the first row for a given family. Termination
still compares the entire pair of counter sets. A closed branch
requires fresh reconstruction during the automatic check, the
external check and replay. Open cases can validate their trees
directly.

## What survived comparison?

* The [recording](transitions/check.jsonl) covers 19 named requests.
  The [43.4](profiles.md) responses, bytes, expansion counts and work
  agreed across the six original bounds and the mixed-verb refusal
  where applicable. Original, parent, candidate and two observers
  agreed on every named response. All five compiled against the
  same public counted interface and replayed and re-exported 53
  frozen records apiece. Parent and candidate each passed 110 tests
  in five native suites, including [9,604 binary comparisons](../../test/test_counted_general.ml)
  against 3,431 populations.
* The [independent enumerator](transitions_cases.py) covered 377
  ordered Boolean matrices across shapes with zero to four subjects
  and zero to two objects. Each comparison uses two claims with cap
  one. The size bound gives at most two leaf masks and four possible
  masks at the next layer. This covers the stated subset. All 324
  pairs matched on both layers and all reachable root masks, with
  50 yes, 40 no and 234 open results. Direct evaluation confirmed
  1,116 root trees, including common row widths. The two builds also
  selected identical trees. This enumeration does not cover arbitrary
  thresholds or more roles.
* Separate controls covered a conflict, exact counts, exception
  bounds, negation, three roles sharing class sizes, aligned reversed
  roles and an incompatible role order. The latter stayed outside
  the fragment. Width 61 succeeded and 62 exhausted the allowed
  truth bits. Bound three repeated a truth family before reaching
  its witness. The bound 65 stress case incurred 1,659 occupied-slot
  replacements, with no change in the chosen witness or charges.
* The [trace builds](transitions_trace.ml) compared complete ordered
  expansion events before hashing. Events cover ordinary debits,
  counter and family comparisons, mask comparisons inside expansion,
  state vectors with their accumulated trees, child transitions,
  row keys, equality stops, final ordered witnesses and layers.
  Cache diagnostics are separate. Search and all required rebuilds
  agreed. The archive retains one stream length and digest per case
  plus per-pass counts. Recollection is needed to inspect raw events.
* All 16 records survived cross-replay and byte-exact re-export.
  [Controls](transitions_checks.ml) checked ask, direct verification,
  evidence check and serialized replay at one unit, half the cost
  and immediately below, at and above their respective costs. The
  two paths agreed on diagnostics and recovered in the same process.
  Changed external goals and 131 distinct alterations counted across
  requests were rejected. These include missing, extra and damaged
  layers, malformed witnesses, changed roles and profiles. The
  external checker shares the expansion algorithm with search. The
  matrix comparison provides a separate check on the small subset.

## Where the work goes

Each row describes one expansion. Steps count all charged child
extensions. Built, hits and collisions describe the candidate.
The comparison columns count calls on counter vectors, individual
integers in family keys and masks in the integer maps. Counts exclude
the candidate's extra comparisons to check cache membership. Every
original comparison and debit was preserved.

| Case | Steps | Built | Hits | Collisions | Vectors compared | Family items | Mask comparisons | States visited | Work |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| general-1 | 13 | 8 | 5 | 0 | 19 | 5 | 5 | 7 | 573 |
| general-2 | 31 | 15 | 16 | 0 | 59 | 18 | 16 | 14 | 1,308 |
| general-4 | 49 | 19 | 30 | 0 | 110 | 24 | 28 | 23 | 2,036 |
| general-8 | 109 | 29 | 80 | 4 | 322 | 36 | 76 | 53 | 4,528 |
| general-16 | 325 | 93 | 232 | 56 | 1,264 | 60 | 268 | 161 | 13,812 |
| general-32 | 1,141 | 333 | 808 | 271 | 5,562 | 108 | 1,036 | 569 | 50,264 |

The [allocation probes](transitions_trace.ml) subtract a 96-byte
blank per call. Step bytes cover the transition including lookup and
replacement where present. They exclude table setup and the map
insertion. Lists count the fresh child list cells and Members counts
the tree wrappers. These two totals were identical in both builds.
They measure construction, including discarded candidates. The last
three columns cover a full request or record.

| Case | Parent steps B | Cached steps B | Lists B | Members B | Ask work | Verify work | Record B |
|---|---:|---:|---:|---:|---:|---:|---:|
| general-1 | 936 | 1,024 | 312 | 112 | 1,748 | 1,175 | 1,783 |
| general-2 | 2,232 | 1,920 | 744 | 224 | 3,246 | 1,938 | 1,827 |
| general-4 | 3,528 | 2,432 | 1,176 | 368 | 4,758 | 2,722 | 1,883 |
| general-8 | 7,848 | 3,712 | 2,616 | 848 | 9,854 | 5,326 | 1,995 |
| general-16 | 23,400 | 11,904 | 7,800 | 2,576 | 28,655 | 14,843 | 2,223 |
| general-32 | 82,152 | 42,624 | 27,384 | 9,104 | 102,007 | 51,743 | 2,671 |

At 32 the inner probes show 39,528 fewer bytes spent on transitions
per expansion. The full expansion saves 33,336 bytes. It still makes
5,562 counter comparisons and allocates 36,488 bytes for tree cells
and wrappers. Avoiding repeated counter construction leaves most of
the allocation in place. These measurements do not assign exclusive
CPU times to individual map operations.

### Search and automatic checking

The [split profiles](transitions/split.jsonl) use coarse CPU clocks
around the expansion bodies without per-event hooks. Each entry is
the median of three process means, excluding one warm-up ask and the
final external check. The first pair is search and the second is the
automatic reconstruction. Use these as diagnostics. The adoption
decision uses separate uninstrumented clients.

| Case | Search ms | Cached ms | Rebuild ms | Cached ms | Search B | Cached B | Rebuild B | Cached B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| general-1 | 0.0111 | 0.0093 | 0.0118 | 0.0099 | 11,448 | 12,896 | 11,448 | 12,896 |
| general-2 | 0.0287 | 0.0238 | 0.0249 | 0.0250 | 19,584 | 20,784 | 19,584 | 20,784 |
| general-4 | 0.0311 | 0.0198 | 0.0275 | 0.0241 | 27,736 | 28,240 | 27,736 | 28,240 |
| general-8 | 0.0873 | 0.0719 | 0.0875 | 0.0744 | 56,232 | 53,968 | 56,232 | 53,968 |
| general-16 | 0.2337 | 0.2359 | 0.2527 | 0.2237 | 165,832 | 157,136 | 165,832 | 157,136 |
| general-32 | 0.7578 | 0.6820 | 0.7094 | 0.7259 | 612,360 | 579,024 | 612,360 | 579,024 |

## Whole operations

The [first series](transitions/cost.jsonl) used 864 fresh launches
across 12 cases. Each stage warms up once. Each order has nine
alternating process pairs, with opposite starting orders. The control
pairs compare 39.1 with the parent. The trial compares parent with
candidate. The tables give wall milliseconds per operation by median.
Noise is the larger eighth-smallest absolute relative deviation
across the two calibration orders. Above 10% the rule returns
inconclusive. Gains require at least eight improvements and a median
paired reduction exceeding both 5% and noise in each order.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| general-16 | ask | 0.2525 | 0.2571 | 0.2544 | 0.2730 | 13.71% | inconclusive |
| general-16 | check | 0.1315 | 0.1627 | 0.1375 | 0.1385 | 21.89% | inconclusive |
| general-16 | replay | 0.2184 | 0.2322 | 0.1812 | 0.1990 | 30.72% | inconclusive |
| general-32 | ask | 0.9419 | 1.0589 | 1.1437 | 1.1587 | 22.84% | inconclusive |
| general-32 | check | 0.4825 | 0.4761 | 0.5823 | 0.7157 | 36.76% | inconclusive |
| general-32 | replay | 0.5613 | 0.5584 | 0.6603 | 0.6508 | 29.20% | inconclusive |

All six primary wall measurements exceeded the calibration ceiling.
The [144-launch repeat](transitions/repeat.jsonl) used 128 calls
per stage at 16 and 64 at 32. Keep the series separate.

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| general-16 | ask | 0.2620 | 0.2711 | 0.2521 | 0.2625 | 14.67% | inconclusive |
| general-16 | check | 0.1498 | 0.1442 | 0.1422 | 0.1373 | 14.80% | inconclusive |
| general-16 | replay | 0.2009 | 0.2042 | 0.1943 | 0.1946 | 17.26% | inconclusive |
| general-32 | ask | 0.9472 | 0.9551 | 0.9755 | 1.0282 | 13.16% | inconclusive |
| general-32 | check | 0.5108 | 0.4948 | 0.5029 | 0.5286 | 10.76% | inconclusive |
| general-32 | replay | 0.5547 | 0.5574 | 0.5441 | 0.6287 | 8.96% | investigate |

The first order of the repeat gives the following medians, in CPU
milliseconds and allocated bytes per operation. Ask includes automatic
checking. Export works on previously checked evidence.

| Case | Operation | Parent CPU ms | Candidate CPU ms | Parent allocated B | Candidate allocated B |
|---|---:|---:|---:|---:|---:|
| general-16 | ask | 0.2594 | 0.2681 | 349,369 | 331,977 |
| general-16 | check | 0.1466 | 0.1430 | 192,449 | 183,753 |
| general-16 | export | 0.0156 | 0.0182 | 11,513 | 11,513 |
| general-16 | replay | 0.2005 | 0.2042 | 269,561 | 260,865 |
| general-32 | ask | 0.9475 | 0.9517 | 1,242,426 | 1,175,754 |
| general-32 | check | 0.5108 | 0.4948 | 638,978 | 605,642 |
| general-32 | export | 0.0180 | 0.0178 | 12,410 | 12,410 |
| general-32 | replay | 0.5548 | 0.5574 | 753,978 | 720,642 |

The following changes are paired medians from the first series.
Allocation changes agreed across both orders. A positive value
indicates higher cost. The refusal has no evidence stages.

| Case | Result | Ask wall 1 | Ask wall 2 | Ask B | Check B | Export B | Replay B |
|---|---:|---:|---:|---:|---:|---:|---:|
| general-1 | yes | +3.09% | -11.55% | +7.14% | +3.82% | +0.00% | +1.84% |
| general-2 | yes | +8.49% | +6.91% | +4.22% | +2.60% | +0.00% | +1.33% |
| general-4 | yes | +2.82% | +0.06% | +1.38% | +0.93% | +0.00% | +0.49% |
| general-8 | yes | +5.16% | +2.54% | -3.48% | -2.73% | +0.00% | -1.61% |
| general-16 | yes | +1.68% | +0.87% | -4.98% | -4.52% | +0.00% | -3.23% |
| general-32 | yes | +3.74% | +7.75% | -5.37% | -5.22% | +0.00% | -4.42% |
| general-mix | outside_fragment | -1.64% | +0.34% | +0.00% | — | — | — |
| exact | yes | +4.38% | -7.28% | +2.88% | +1.85% | +0.00% | +0.98% |
| exception | yes | -3.38% | +7.05% | +2.84% | +1.84% | +0.00% | +1.00% |
| negated | no | -1.92% | +6.73% | +7.13% | +3.82% | +0.00% | +1.84% |
| open | open | -0.09% | +12.73% | +3.18% | +0.00% | +0.00% | +0.00% |
| conflict | conflict | -2.04% | -0.84% | +3.35% | +1.92% | +0.00% | +1.07% |

### Adverse results and retention

* At bound one and on the negated case, ask allocated 2,896 more
  bytes per operation, up 7.14% and 7.13%. The negated case's
  process time rose 0.18% and 9.48% against an 8.58% margin.
* On the repeat at 32, serialized replay wall time rose 4.36% and
  15.77% against an 8.96% margin. Replay CPU rose 4.97% and 15.82%
  against 8.96%. Total child time rose 1.94% and 8.17% against
  7.56%. These are flags under the registered rule. The first run
  was too noisy to establish a reproducible slowdown.
* The ordinary client's heap snapshot before a final collection
  increased 17.47% at 32 in the first run. The [108 dedicated probes](transitions/live.jsonl)
  showed identical held deltas after full collection on each case
  across all three builds. The delta was 353 words at 32. All
  released deltas returned to zero. On the repeat median peak
  resident memory at 32 rose from 9,588 to 9,736 KiB and from
  9,588 to 9,720 KiB. No peak increase crossed the threshold.

The private build moved the example project fingerprint from
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`
to `sha256:63412a7b32efb062058362baca000a254797169856fe5494ba0cb0349904955e`.
The builds rejected one another's approval with `different_build`.
Accepting compiler-specific IDs while keeping the encoding and
rejection of stale approvals would address only the identity issue.
The observed regressions independently rule out integration.

## Reproduction

Validate the retained records and generate the machine-readable
summary offline from the repository root.

```sh
python3 -IB bench/performance/test_transitions.py
python3 -IB bench/performance/transitions_report.py bench/performance/transitions
```

For a new run use the [locked Linux setup](README.md), a new
destination and full history including 39.1 and parent
`d507dcf93ffa466dfec0cbe1d54a83d0bf7c9e08`. The collector rebuilds
five exports and repeats the two targets only when indicated.
Timings and load will vary. The reader checks schedules, archive
digests, deterministic results, source pins, image roles and request
and response hashes. The hashes assume a trusted reader and checkout.

```sh
opam exec -- python3 -IB bench/performance/transitions_trial.py /tmp/logibra-43-transitions
```
