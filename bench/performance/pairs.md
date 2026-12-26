# Step 43.7 · Skipping impossible donations in bounded search

[Protocol](pairs-protocol.md) · [Collector](pairs_trial.py)
· [Checks](pairs_oracle.py) · [Tests](test_pairs.py)
· [Work log](../../LOG.md#step-437)

**Keep the release solver.** The guard skipped 97.64% of donation
calls on the bounded miss with no distractors and 98.89% with eight.
Total allocation per ask fell by 13.79% and 38.92% respectively.
All primary allocation comparisons passed twice. Neither run
established a wall-time gain. One full-process measurement crossed
the regression threshold. The guard still visits every pair, scans
prepared targets and pays for all actual replacements. Large savings
on misses say little about short successful proofs.

The candidate also fails the strict compiler identity requirement.
Its changed `derive.ml` moved the example project's fingerprint from
`sha256:ba3643c9fad3d68f725a693415d9f98e28a39529674e81b2e311a11b553375f5`
to `sha256:ba85bf719923a6a6420245370e820bd3cb255c7e03dd63e4115463c8c1878dfe`.
Each build rejected the other's approval with `different_build`.
Integration would require permission to accept new compiler-specific
identities while preserving the encoding and the rejection of old
approvals, as well as qualifying performance evidence.

## Which calls can be skipped?

In [the original implementation](../../lib/tfl/rules.ml), a rule
such as `−M+Z` can donate `Z` wherever the host permits a positive
occurrence of `M`. Prepared donors already exclude identities. Prepared
targets include exactly the occurrences passing `Infer.can_be_plus`,
paired with the same canonical keys used by `Rules.donate`.

The private [guard](pairs_guard.ml) returns an empty list when there
is no donor reading, or when the only reading has no matching key
in those targets. In the second case every original replacement would
have failed the same equality test. On a match it delegates the entire
traversal, which can cost an extra scan. It also delegates multiple
readings and uncached hosts with a reading. It never builds a new index.
The [build script](pairs_builds.py) inserts the check in disposable
copies of [Derive.saturate](../../lib/tfl/derive.ml) at both call
sites, after the ordinary work debits. Add, unary rules and the
shared duplicate check keep their original code.

The [observers](pairs_trace.ml) compare ordered binary streams byte
for byte before recording their lengths, digests and counters. They
capture pass boundaries, pair indices, rule results for both DON
directions and Add, attempted pushes with rules and parents, charges
and remaining work, printed keys, duplicate and storage indices,
oversize refusals and first hits. A refused charge can stop a push
before key construction. Separate counters describe the path taken
through the guard. The [archive](pairs/check.jsonl) keeps the results
and summaries. Rebuilding regenerates the streams.

## What the checks establish

The [cases](pairs_cases.py) include the core tour, all 26 conformance
assertions, eight distractor cases from [43.4](profiles.md) and seven
additional legacy arguments. All 42 responses agreed across 39.1,
parent, candidate and the two observers. The parent and candidate
each passed 189 native tests. All five passed the process controls
appropriate to their compiler identities, replayed 53 frozen records
apiece and exposed identical inferred `Derive` interfaces.

* The 47 restricted searches cover both donor directions, nested
  signs, wild terms, aliases, disabled rules, passive and simplification
  steps, duplicate lines and first hits. A guarded donor still fires
  on an uncached host beyond 32 nodes or 512 printed bytes and at
  zero-based index 400. Index 399 uses the cache on the same small host.
* With two atomic seeds and only DON, 13 units refuse and 14 suffice.
  The next request succeeds in the same process. A two-line limit
  prevents the pair. A limit of three permits both results from one
  pair, so the second occurrence can give a fourth stored line. The
  original tests the ceiling between iterations. Add fails the size
  test at three nodes and succeeds at four. When both Add results
  print alike, only one survives.
* The four abstentions remain unknown. The contradiction retains its
  proof. The distributed occurrence case still exhausts 8,000,000
  units with no evidence. The ground-query assertion runs two searches
  and accounts for eight passes and 171,594 pairs in aggregate.
* For the 14 legacy records the search, check and replay streams
  matched, as did the original bytes after replay and re-export.
  [Additional controls](pairs_checks.ml) exercise adjacent solve
  budgets, evidence limits, wrong external premises and 38 mutations
  of verdicts, proof lines, parents or methods. Legacy checking
  reruns the same decision procedure. This tests reproducibility
  and request binding. It supplies no independent proof of semantic
  correctness or of non-entailment on an unknown.

## End-to-end measurements

The [client](profiles_probe.ml) runs the full conformance assertion
for the nine cases that used saturation in 43.4. “Ground” below
denotes `program-ground-query-search-unknown`. For legacy arguments
it times `Safe.check`, `Evidence.check`, export and request-bound
serialized replay separately where available. Each stage warms up
once. The [first run](pairs/cost.jsonl) covered 24 cases in 1,728
fresh processes. The three primary cases used batches of one.
Each had at least one inconclusive measurement, triggering the
[216-process repeat](pairs/repeat.jsonl) at batch four.

The tables show median wall milliseconds per operation for the two
opposite starting orders of nine alternating pairs each. The control
compares 39.1 with the parent on the same machine. Noise is the larger
of the two eighth-smallest absolute relative deviations. Above 10%
the decision is inconclusive. A gain requires a median paired reduction
above both 5% and noise with at least eight improvements in each
order. The reader reports ranges, paired ratios, process times and
peak resident memory separately. The two runs stand on their own.

### Original batches

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| ground | assert | 147.1116 | 139.0676 | 129.0658 | 155.3869 | 40.96% | inconclusive |
| abstain-0 | ask | 62.4455 | 59.5099 | 53.5056 | 57.4460 | 11.88% | inconclusive |
| abstain-0 | check | 57.7791 | 56.9260 | 51.8734 | 56.8810 | 14.46% | inconclusive |
| abstain-0 | replay | 57.0394 | 58.7423 | 53.5012 | 52.6578 | 14.77% | inconclusive |
| abstain-8 | ask | 20.0067 | 19.5463 | 19.4121 | 18.9352 | 27.33% | inconclusive |
| abstain-8 | check | 20.5774 | 19.5945 | 17.6019 | 19.0118 | 30.09% | inconclusive |
| abstain-8 | replay | 21.6076 | 19.3441 | 18.8932 | 18.7974 | 21.17% | inconclusive |

### Batch four

| Case | Operation | Parent 1 | Candidate 1 | Parent 2 | Candidate 2 | Noise | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|
| ground | assert | 134.2462 | 145.4051 | 119.0164 | 117.6543 | 20.91% | inconclusive |
| abstain-0 | ask | 57.6910 | 57.0935 | 56.5309 | 57.2054 | 16.10% | inconclusive |
| abstain-0 | check | 55.3301 | 58.7918 | 55.6767 | 57.4640 | 20.76% | inconclusive |
| abstain-0 | replay | 56.2163 | 57.8088 | 54.8457 | 57.8163 | 17.22% | inconclusive |
| abstain-8 | ask | 20.5555 | 19.6754 | 19.6667 | 20.2999 | 15.22% | inconclusive |
| abstain-8 | check | 21.1110 | 19.2438 | 20.3388 | 19.6134 | 21.96% | inconclusive |
| abstain-8 | replay | 19.2388 | 19.4118 | 20.7539 | 19.8036 | 14.75% | inconclusive |

All seven primary wall comparisons exceeded the noise ceiling in
both runs. Even ignoring calibration, none had eight improvements
in both orders. Every primary allocation pair favored the guard.
The following medians give CPU milliseconds and allocated bytes
per operation for the first order of the repeat. Export is a
separate control.

| Case | Operation | Parent CPU ms | Candidate CPU ms | Parent allocated B | Candidate allocated B |
|---|---:|---:|---:|---:|---:|
| ground | assert | 134.2515 | 144.5250 | 141,350,104 | 121,856,760 |
| abstain-0 | ask | 57.6855 | 56.4457 | 70,674,136 | 60,927,464 |
| abstain-0 | check | 55.2218 | 58.5382 | 70,678,728 | 60,932,056 |
| abstain-0 | export | 0.0025 | 0.0027 | 2,680 | 2,680 |
| abstain-0 | replay | 55.8062 | 57.7302 | 70,687,160 | 60,940,488 |
| abstain-8 | ask | 20.5625 | 19.6855 | 31,872,432 | 19,468,224 |
| abstain-8 | check | 21.1085 | 19.2030 | 31,882,976 | 19,478,768 |
| abstain-8 | export | 0.0037 | 0.0038 | 5,832 | 5,832 |
| abstain-8 | replay | 19.2310 | 19.4138 | 31,896,976 | 19,492,768 |

## Where allocation changed

DON counts directional evaluations after charging. “Empty” and
“Absent” count the two disjoint reasons the guard returned early.
DON out and Add out include all generated lines before the first-hit
test and duplicate check. Duplicates include setup and unary rules.
Allocation is the paired median change for the entire assertion or
ask in the first series. The first nine rows are conformance cases.

| Case | Pairs | DON | Empty | Absent | DON out | Add | Add out | Duplicates | Allocation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| premise-free-tautology-explanation | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.00% |
| compound-dictum-de-omni | 1 | 2 | 1 | 0 | 1 | 1 | 1 | 0 | -0.07% |
| relational-object-substitution | 1 | 2 | 1 | 0 | 1 | 1 | 0 | 0 | -0.09% |
| relational-contradicted | 13,007 | 26,014 | 21,489 | 3,717 | 1,166 | 13,007 | 163 | 1,214 | -14.75% |
| relational-search-abstains | 85,797 | 171,594 | 142,623 | 24,917 | 7,393 | 85,797 | 681 | 4,960 | -13.79% |
| program-ground-query-search-unknown | 171,594 | 343,188 | 285,246 | 49,834 | 14,786 | 171,594 | 1,362 | 9,920 | -13.79% |
| term-description-query | 1,314 | 1,980 | 1,452 | 484 | 48 | 0 | 0 | 243 | -20.98% |
| atomic-program-inconsistency | 1 | 2 | 1 | 0 | 1 | 1 | 1 | 1 | -0.06% |
| non-atomic-consistency-abstains | 22,791 | 45,582 | 25,986 | 18,830 | 1,586 | 22,791 | 370 | 1,203 | -23.08% |
| substitution-0 | 1 | 2 | 1 | 0 | 1 | 1 | 0 | 0 | -0.10% |
| substitution-4 | 15 | 30 | 5 | 24 | 1 | 15 | 0 | 0 | -7.24% |
| substitution-12 | 91 | 182 | 13 | 168 | 1 | 91 | 0 | 0 | -20.05% |
| substitution-24 | 325 | 650 | 25 | 624 | 1 | 325 | 0 | 0 | -32.01% |
| abstain-0 | 85,797 | 171,594 | 142,623 | 24,917 | 7,393 | 85,797 | 681 | 4,960 | -13.79% |
| abstain-2 | 50,010 | 100,020 | 57,773 | 39,715 | 3,608 | 50,010 | 1,611 | 5,621 | -22.81% |
| abstain-4 | 52,180 | 104,360 | 61,028 | 41,517 | 2,428 | 52,180 | 1,223 | 4,088 | -28.63% |
| abstain-8 | 57,015 | 114,030 | 62,794 | 49,975 | 1,388 | 57,015 | 1,007 | 2,746 | -38.92% |
| contradicted | 13,007 | 26,014 | 21,489 | 3,717 | 1,166 | 13,007 | 163 | 1,214 | -14.76% |
| passive | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.00% |
| double | 1 | 2 | 1 | 0 | 1 | 1 | 0 | 0 | -0.11% |
| indirect | 19,040 | 38,080 | 31,261 | 5,015 | 4,280 | 19,040 | 234 | 1,499 | -6.05% |
| premise | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | +0.00% |
| wild | 1 | 2 | 1 | 0 | 1 | 1 | 0 | 2 | -0.09% |
| distributed | 25,916 | 51,830 | 7,514 | 37,396 | 14,723 | 25,916 | 3,313 | 5,044 | -4.93% |

The next table isolates allocation within each rule and the
duplicate lookup in the observer builds. Values are bytes per search
request, summed over passes, after subtracting a 96-byte blank per
call. Lookup covers printing, the hash probe and the observer's
temporary result pair. The probes exclude insertion and other push
costs. They can include lazy preparation on first use. These columns
explain the source of a difference without providing an additive
breakdown of the uninstrumented totals.

| Case | DON parent B | DON guard B | Add parent B | Add guard B | Lookup parent B | Lookup guard B |
|---|---:|---:|---:|---:|---:|---:|
| abstain-0 | 34,814,456 | 25,067,784 | 2,406,480 | 2,406,480 | 10,446,672 | 10,446,672 |
| abstain-8 | 15,346,384 | 2,942,176 | 1,991,024 | 1,991,024 | 1,287,712 | 1,287,712 |
| substitution-0 | 2,144 | 2,112 | 200 | 200 | 2,648 | 2,648 |
| substitution-24 | 147,520 | 16,928 | 200 | 200 | 15,768 | 15,768 |
| distributed | 98,984,224 | 90,965,408 | 22,370,184 | 22,370,184 | 31,310,400 | 31,310,400 |

On `abstain-0`, only 4,054 of 171,594 directions still called
`Rules.donate`, yet they produced all 7,393 donations. The search
made 11,698 pushes overall. Of these, 4,960 were duplicates, 5,137
exceeded the size cap and 1,601 were stored across four passes.
The 6,439,072 units and 341-byte unknown record survived unchanged.
At eight distractors only 1,261 directions reached the original rule.
The search used 1,970,841 units and produced a 413-byte unknown
record. Adding distractors changes which lines fit in bounded
search. This grid does not measure a monotone scaling law.

The immediate substitution saved just 32 bytes. With 24 distractors,
649 of 650 directions returned early and allocation fell 32.01%.
The distributed refusal still generated 14,723 donations and 3,313
additions. It saved only 4.93% overall. Its final pair ran out of
work before both directional calls could run. Add and lookup
allocation matched throughout the grid.

## Adverse results and memory

The only calibrated alert was total child time on `abstain-2`.
Paired medians rose 6.14% and 11.54% against an 8.67% margin.
The candidate took longer in 15 of 18 pairs. This includes startup,
warm-up, all stages and validation. Ask and check also ran slower in
both orders by paired median, with calibration noise above 10%.
Replay rose 6.57% and 7.93%, within its 9.72% margin. The registered
repeat covered the three primary cases only. Keep this alert open.
These data cannot isolate a cause or establish a general slowdown.

The cost client's heap snapshot before a final collection increased
by 31.55% on `substitution-24`, 87.92% on `abstain-2` and 157.90%
on `abstain-8` in the first run. Collection timing can affect those
counts. In the [216 separate probes](pairs/live.jsonl), three per
case and build, the held deltas after full collection matched across
all three builds. These were 148 words for `substitution-24` and
11 for each abstention. Every released delta was zero relative to
the warmed baseline. Peak resident memory can still rise. In the
repeat on `abstain-8` median peaks rose from 10,036 to 10,468 KiB
and from 10,056 to 10,516 KiB. No paired median peak increase
exceeded 5%. There is no demonstrated retained-memory advantage.

## Reproduction

From the repository root, validate the retained data and print the
machine-readable report with the standard Python library.

```sh
python3 -IB bench/performance/test_pairs.py
python3 -IB bench/performance/pairs_report.py bench/performance/pairs
```

To recollect, use a new directory on the [locked Linux setup](README.md)
with full history including 39.1 and parent
`45cbc0e2cced424a0ce55f3646e5cef11f5d8bfe`. The collector builds
private copies, checks the controls and schedules the repeat only
if the first series requires it. Timings and load will vary.
Allow the machine to run the checks alone. During a separate
reproduction with other checks running, the parent's relational
suite timed out at 12 seconds. The identical executable passed
twice in isolation in 10.24 and 10.35 seconds. The timeout cause
is unconfirmed. The original child limit still applies.

```sh
opam exec -- python3 -IB bench/performance/pairs_trial.py /tmp/logibra-43-pairs
```

The [reader](pairs_report.py) validates the checked-in files against
fixed digests, pins the deterministic check body and checks the
schedule, build roles and request and response hashes for new runs.
This detects accidental changes to the archive. Anyone able to
rewrite the reader as well as the data can replace those commitments.
