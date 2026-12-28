# Term Logibra · Phase 45 review

**Keep ZEN with indexed Python for Northstar reviews and exhaustive
Python for these finite change contracts.** The [decision](decision.md)
survives the checks below. The main limitation is which orders were
timed. The study gives stronger evidence about reviewing a whole batch
than about reviewing a single order with several ways to qualify.

After [verifying the two archives](replication.md#verify-both-collections-offline),
run the following from the repository root.

```sh
python3 -ESB bench/northstar/phase_review.py
```

## Scope set before the additional counts

Review commit `092ef02`. This is a retrospective review of a known
result. Use only the two sealed collections and standard library.
Keep the [original decision rule](protocol.md#timing-and-decision-rule),
assignments, graders and scores fixed. No new runs of the competitors
or claims about other populations.

1. Reconstruct final states from recorded ZEN hits and source heads.
   Check the [eight written contracts](challenge-ledger.md) without
   importing the generator, graders or business predicates. Compare
   the two sets and the repeat. Count distinct old/new state tables
   after restoring flag order, also ignoring flag names for structurally
   similar reviews. Keep the external sixth flag fixed. Expect some
   repetition across different policies. A different violation label
   or review outcome requires investigation.
2. Check how the registered lowest-mask timing sample represents
   changed permissions, changed reasons, conflicts and the uneditable
   observation. Test the sign of the cost difference by who ran first
   and, for warm calls, even if checking took no time. That last
   calculation is a sensitivity check with reduced obligations. Expect
   a narrower sample than the full review and no consistent speed
   advantage for the matched workflow. Separate the cost of producing
   a discovery record from verifying one. Check what the records can
   establish about time to a first counterexample.
   After seeing the sample omissions, also compare all 12 complete
   review batches per run. Expect the same cost ordering in aggregate.
   Keep this follow-up separate from the registered single-order test.
3. Challenge the tests for source binding, coverage, timing and
   incomplete proof checks using temporary in-memory changes, restoring
   each before the next. Check which independent evidence is required
   to detect a wrong claim. Expect the current decision to stand.
   Preserve any discrepancy and state what could change that decision.

## How much behavior was distinct?

The [review script](phase_review.py) joins each recorded ZEN hit
to its signed conclusion in the assigned source. It identifies every
minimal sufficient set of reports for each sign. It uses those sets
and the observed decisions to apply the written contracts. All 768
review comparisons and 36,864 discovery comparisons agreed across
collections. The state, permission and reason change counts, the
64 contract labels, counts of violations and first violating orders
agreed with the original references. This check shares the policies,
contract descriptions and ZEN observations. It cannot resolve a
mistake in the business brief.

The [assignment rule](challenge-ledger.md#selection-and-recording)
distinguishes different source policies. A different question is how
many distinct patterns of decisions those policies exercise.

* Keeping the question, six report names, days and amounts, all
  12 review pairs had distinct old/new state tables. Allowing the
  five editable reports to exchange roles, dropping business names
  and keeping the sixth report fixed gave **eight patterns**. In
  each set the two dispatch patterns also occurred in replenishment.
  This comparison preserves both signs and the direction of the edit.
  Source rules, fired rows and proof costs can still differ.
* For discovery there were **61 distinct tables across 64 pairs**
  with the report names retained. Four compliant rewrites with
  different schedules had the same states on every tested input.
  All remain in the original denominator. Repeating these inputs
  checks reproducibility. It adds no new policy patterns.

## Which orders were timed?

The [selection rule](timing-protocol.md#unit-and-prior-expectations)
chose the lowest report mask for each old state. This included
conflicts while favoring orders without additional reports. The
counts below can overlap. Each order counts once across all rounds.

| Property | Held-out | Timed | Confirmation | Timed |
|---|---:|---:|---:|---:|
| Orders | 384 | 24 | 384 | 24 |
| Support and opposition originally present | 102 | 6 | 102 | 6 |
| Sixth report present, fixed for edits | 192 | 0 | 192 | 0 |
| Multiple minimal reasons for original support | 40 | 0 | 40 | 0 |
| Permission changed | 15 | 4 | 13 | 1 |
| Signs unchanged, reasons changed | 104 | 2 | 66 | 1 |

The timed cases cannot settle the cost of an individual review in
either omitted group. All workflows checked those orders in batches.
ZEN with indexed Python was faster in **each batch**. Each row below
sums six batches, including both versions and charging shared ZEN work
once per workflow. A batch shares setup and edit search across its 64
orders. These are descriptive totals from a different workload.

| Collection and set | ZEN with Python | ZEN with Logibra |
|---|---:|---:|
| Original held-out | 13.679 s | 27.716 s |
| Original confirmation | 13.861 s | 30.379 s |
| Repeat held-out | 10.200 s | 22.279 s |
| Repeat confirmation | 10.448 s | 22.943 s |

## Did ordering or verification explain the cost?

Each percentage range spans the three family medians for extra
time with Logibra relative to indexed Python. Both include ZEN.
The [protocol](timing-protocol.md#schedule-and-clocks) keeps the sets
separate. A round covers eight orders within a family. Splitting by
who ran first leaves four or five rounds per family in each row.

| Collection and set | First | Rounds per family | Cold | Warm | Warm production only |
|---|---|---:|---:|---:|---:|
| Original held-out | Logibra | 4 | 16.08–18.49% | 92.17–113.03% | 82.79–142.92% |
| Original held-out | Python | 5 | 15.73–19.57% | 85.99–113.29% | 95.56–156.39% |
| Original confirmation | Logibra | 5 | 16.33–21.39% | 101.26–113.64% | 104.58–141.07% |
| Original confirmation | Python | 4 | 17.10–17.70% | 91.30–100.92% | 85.83–133.33% |
| Repeat held-out | Logibra | 4 | 13.23–17.11% | 103.14–107.47% | 101.58–127.06% |
| Repeat held-out | Python | 5 | 14.93–18.70% | 100.49–109.15% | 102.54–140.75% |
| Repeat confirmation | Logibra | 5 | 16.00–17.66% | 100.03–114.97% | 102.93–133.92% |
| Repeat confirmation | Python | 4 | 15.57–18.41% | 98.39–116.58% | 101.22–138.48% |

Logibra won zero rounds in each column. The last column ends when the
[controller](collect_timing.py) receives the serialized output from
each producer. Both workflows still perform ZEN execution, derivation,
explanation and export. Excluding the separate check for both leaves
the same ordering. These reduced obligations cannot qualify a method
for adoption. The original rule evaluates each family separately.

In discovery, producing the full Logibra record alone took longer
than the **entire** Python run for each of 64 contracts in both
collections. Production took 577.806 s originally and 485.805 s on
repeat. The [full Python runs](decision.md#finding-a-bad-change-without-a-supplied-order)
took 30.231 s and 25.65 s respectively. The Logibra producer also
exports proof evidence. Faster verification alone would leave the
cost of that work. Neither timer measures an implementation that
stops after delivering its first checked witness.

## What the deadline establishes

The [checker](check_logibra.py) prints CPU time after each successful
proof check. On timeout the [collector](collect_logibra.py) stops the
process group and reads the remaining output. The
[grader](reserved_search.py) counts the completed checks in order.
The saved progress covered both proofs for 24/32 first violations
originally and 32/32 on repeat. None of those decisions was exactly
one proof short or ended exactly at the second proof. Counting one
proof too few or too many would escape detection in these recordings.

The logs contain no wall-clock timestamp for each proof. Total time
on timed-out attempts exceeded 12 seconds by 2.033–7.019 ms originally
and 1.980–5.022 ms on repeat, including stopping and collecting output.
This does not show that any proof finished late. It limits how precisely
we can interpret the historical field `breach_replayed_in_time`.
Timeouts remain timeouts. A future first-witness experiment would need
to time receipt of the checked witness separately and give both
methods the same stopping rule.

## What the tests caught

[Project guidance](../../CLAUDE.md#engineering-principles) says
“Tests protect concrete threats” and “Preserve legacy evidence”.
The review used temporary changes to one check at a time in an
isolated Python process. Each target passed before and after the
change. Historical data and scoring code stayed intact.

* The [source and proof tests](test_external.py) detected disabled
  binding, dependency, location and reason checks. The
  [maintenance test](test_maintenance_records.py) caught a stale
  proof credited through embedded replay alone. The [Z3 receipt
  test](test_symbolic_records.py) caught a skipped assignment check.
* The [reason](test_reason_score.py) and [edit](test_edit_score.py)
  tests caught wrong presence scoring and credit for an unexhausted
  search. The [combined workflow test](test_hybrid_score.py) caught
  a skipped shared-cost check. The [timing tests](test_timing.py)
  caught lowering the eight-win threshold, accepting equality at
  the calibrated margin and ignoring a warm slowdown. The
  [repeat test](test_replicate.py) caught dropping the control group.
* Two changes escaped the original [reserved tests](test_reserved.py).
  Counting a confirmed breach from an interrupted checker as a complete
  search left the detection count intact. Moving the cutoff for two
  checked proofs by one in either direction also passed. The
  [development tests](test_logibra_score.py) caught the latter error
  in their own grader. The reserved grader has a separate calculation.
  The live code calculated both correctly. The review adds checks for
  partial versus complete credit and replay progress just before, at
  and beyond the second proof for early and later witnesses.

Other suites were run as regression checks. These experiments sample
specific faults. They cannot rule out shared mistakes in how the
policies were designed, or establish that a person reviewing a dispute
would value the additional derivation. The case for a new trial still
depends on a concrete need that the existing receipt cannot meet.
