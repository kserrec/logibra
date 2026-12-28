# Term Logibra · Northstar decision

**Keep GoRules ZEN with the indexed Python reviewer. Stop this line of
adoption work.** For the tested policies, adding Logibra bought an
explicit, replayable derivation. It gained no complete reviews,
found no extra violations and cost more time. The evidence does
not justify an external trial or an optimization project for this use.

[Registration](protocol.md) · [Original results](study.md) ·
[Repeat](replication.json) · [Reproduce both](replication.md) ·
[Phase review](phase-review.md)

## Disputed orders

**High confidence on these inputs.** Each of the five workflows
checked 384/384 orders on the held-out set and 384/384 on confirmation,
in both the [original](reserved.md) and the [repeat](replication/reserved/review/).
Each family contains two different amendments per set. The
[coverage rule](protocol.md#timing-and-decision-rule) requires at least
one extra correct complete review on each amendment with no losses.
There was no room for a gain.

The useful result was the ability to reconstruct every reason and
every permitted minimal edit. Of 768 orders, 28 changed permission,
34 more changed signed state and another 170 changed reasons alone.
The [direct](logibra.md) and [matched workflows](hybrid.md) share the
host search. Where a ZEN trace is unnecessary, direct indexed Python
also met the review obligations. It cannot substitute for observing
the original engine when that trace is required.

### Did the timing result hold?

Each cell below is the median extra elapsed time relative to ZEN with
indexed Python, calculated within each paired round. Nine rounds
cover eight orders each. The 48 orders are reused across runs.
[Original measurements](timing.md) and [repeated observations](replication/timing/)
are separate. Both have all 5,184 measured calls and 2,592 warm-ups.
The [sample review](phase-review.md#which-orders-were-timed) found
that none of the 48 had the fixed report present or multiple minimal
support reasons under the old policy. The complete review batches
included both groups. Their timings cannot establish single-order
latency for either group.

| Set and family | Original cold | Repeat cold | Original warm | Repeat warm | Repeat warm margin |
|---|---:|---:|---:|---:|---:|
| Held-out dispatch | 15.7% | 17.1% | 102.1% | 102.1% | 5.9% |
| Held-out replenishment | 19.5% | 15.8% | 90.2% | 106.9% | 7.3% |
| Held-out discount | 15.9% | 14.9% | 113.3% | 109.2% | 6.3% |
| Confirmation dispatch | 17.7% | 16.2% | 99.7% | 102.7% | 7.3% |
| Confirmation replenishment | 18.5% | 17.7% | 96.0% | 100.0% | 6.3% |
| Confirmation discount | 16.3% | 16.0% | 106.8% | 116.1% | 5.4% |

Logibra won **0/54 cold rounds and 0/54 warm rounds in each run**.
Every warm penalty exceeded its calibrated margin. The formal timing
verdict is **withheld** in each family. There is no qualifying speed
gain. High confidence in this ordering on the registered workloads,
low confidence in predicting absolute latency elsewhere. The same CPU
model ran both collections. The initial one-minute load averages were
[9.21](timing_run/environment.json) and [1.96](replication/timing/environment.json).
The study did not isolate the effect of load.

The paired warm gap to parity fell from [78–94 ms](timing.md#where-the-time-went)
to 30–36 ms per order. In the repeat, the six family-by-set medians
for warm source reconstruction ranged from 12 to 13 ms for both
workflows. Preparing the Logibra translation took about 0.26 ms.
Checking the translation and proof took 7–9 ms and replay against the
expected request took 8–10 ms. Deriving and projecting native results
took another 12–13 ms. These are separate component medians for both
versions together. Improving just the solver would leave much of the
gap. Removing the checks would change what the comparison measures.

The repeated cold reviews exported 37,603–83,603 bytes with Python
and 185,877–246,486 with Logibra, across the six groups using the
[grader's lower median](grade_timing.py#L266). Including warm-ups and
calibration, peak resident memory for any single process was 31,084 KiB
and 31,848 KiB respectively. These peaks cannot tell us total memory
use. The Logibra workflow starts two more processes and adds
[translation, proof inspection and native replay](hybrid.md#who-checks-what)
to the shared source and trace checks.

Reopen this choice if a matched workflow gains the registered coverage
on fresh cases or saves more than the calibrated cold margin with at
least eight wins in nine rounds on both sets, full coverage, valid
evidence and no material warm regression. The repeat thresholds alone
cannot establish a benefit for customers.

## Finding a bad change without a supplied order

**Use exhaustive Python on these finite grids.** High confidence for
the [eight written contracts](challenge-ledger.md) and these 576-order
grids. The independent reference ran both original versions for
36,864 paired inputs. The public [shipping bypass](python.md#public-controls)
is a separate control. The same assignments were used again, so each
column still has 32 violating and 32 compliant changes.

| Method | Violations found in each run | Compliant grids settled originally | Settled on repeat | Repeat seconds across 64 |
|---|---:|---:|---:|---:|
| Fixed examples | 3/32 | 0/32 | 0/32 | 15.09 |
| Hypothesis | 23/32 | 0/32 | 0/32 | 61.60 |
| Indexed Python | 32/32 | 32/32 | 32/32 | 25.65 |
| Logibra | 32/32 | 0/32 | 2/32 | 767.88 |
| Z3 | 32/32 | 32/32 | 32/32 | 62.44 |

The [original search](reserved.md#discovery-without-a-supplied-failing-order)
timed out on all 64 Logibra contracts. The [repeat](replication/reserved/discovery/)
finished three expansion cases between 11.84 and 11.98 seconds under
the 12-second cap. One delivered a completed violation result and
two established preservation on their grids. The other 61 timed out
during checking, with 31 partial detections and 30 inconclusive cases.

All 32 Logibra counterexamples had source confirmation in each run.
The native checker's recorded progress included both proofs for the
first breach on 24 originally and all 32 on repeat. It reported
33,166 and 58,456 of 73,728 versioned proofs respectively. The three
completions and eight gains in replay coverage show sensitivity to
conditions. Progress was [collected without a clock reading for each
proof](phase-review.md#what-the-deadline-establishes).
There was no change in the methods or budgets. Replaying a single
witness does not establish the absence of other differences.

In the separate [development exercise](logibra.md), Logibra finished
two of 16 searches on repeat, up from zero. They covered one expansion
violation and one compliant scoped edit. The [Python rehearsal](python.md#how-to-read-the-evidence)
had earlier checker omissions, including acceptance of a changed
overall verdict by the timed receipt scan. The independent grader
rejected it. The corrections predate both reserved runs. The repeat
uses the corrected freeze and preserved [sampling schedule](replication/draws.json).
Keep the development results separate from the final sets.

Search times include different obligations and all stops. These are
descriptive costs. Z3 also answers auxiliary questions and Logibra
exports native proofs. Use [Z3](symbolic.md) as the next comparator
if a specific domain makes enumeration impractical. Its advantage
at larger sizes is untested here. Samples are useful for finding
examples. A clean sample cannot establish preservation.

## Evidence, maintenance and scale

* **Check the expected request and the policy source.** High confidence
  in this distinction. Removing the director requirement changed the
  list of eligible rules for
  [order 15](hybrid.md#a-translation-error-that-survives-proof-replay).
  The action, fired rows, reasons and edits stayed the same.
  Embedded replay accepted the altered proof. Supplying
  the intended request exposed the mismatch. Indexed Python caught it
  by comparing eligible rule bodies. Native replay shares the OCaml
  implementation. A separate source reader checks the business mapping
  and a separate enumeration checks completeness. All five workflows
  accepted 11 intact controls and rejected 11 challenges each. These
  are bounded checks with shared code and known failure modes.
* **Retain complete reason reconstruction.** On 40 of 144 public
  inputs with support, using cited proofs alone could suggest an
  ineffective withdrawal. Reconstructing every applicable route
  reduced that count to zero in the [edit trial](edits.md). High
  confidence here. Reconsider the method if a richer interface can
  deliver every alternative and edit with less trusted host code.
* **No measured maintenance advantage.** All five methods met the
  [one requirement](maintenance.md), checked 640 comparisons and
  replayed 64 old receipts each. Five permissions and 84 edit lists
  changed. A shared loader and two source rows sufficed. Low confidence
  beyond that one author-designed exercise. A change requiring genuinely
  independent policy copies or an unsupported construct would be a
  different test of maintenance cost.
* **Keep the simpler graph implementation.** Indexed Python, SQLite
  and SWI-Prolog each completed [35/35 graphs](alternatives.md).
  Logibra completed 27 and refused eight. At the [scale points](timing.md#a-long-dependency-chain-reaches-a-different-limit)
  both native paths refused chains of 200 and 400 rules, with eight
  dependent calls skipped. They completed 400 rules with unrelated
  growth. High confidence in these stops. Choose among the three
  complete alternatives according to where data already live. Test
  representative deployments before inferring a speed ranking or
  a general cutoff.

## Independent review and limits

A separate agent read the original policies and ZEN row hits,
reconstructed signed states, enumerated report subsets and editable
destinations, and applied the eight change contracts to the original
grid. It reproduced the review and search counts, graph results and
paired timing statistics. It also checked the repeated measurements
and all 640 maintenance comparisons. It used the same synthetic data
and written contracts. This checks the calculations without providing
independent authorship of the workloads.

Review also identified a case where a hypothetical incorrect warm-up
could coexist with a favorable timing verdict. The frozen grader
records such failures but excludes warm-ups from timed rounds.
The [repeat checks](replication.md) verify every call, failure entry
and evidence control separately before accepting a verdict. No such
failure occurred in either collection. The same review process caught
an inherited control count and the risk that opposite replay changes
could cancel in aggregate. The new reader uses the repeated controls
and reports each changed first-breach replay. All original scores stand.

The clearest reason to reopen work would be a concrete requirement
for separately replayable logical steps that the checked business
receipt cannot meet. A reviewer would need to demonstrate better
diagnoses, fewer missed conflicts or more reliable second-person
verification at acceptable cost. This study measured none of those
human outcomes. It establishes neither demand nor willingness to pay.
