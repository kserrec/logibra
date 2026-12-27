# Term Logibra · Northstar Supply reconstruction

[Reproduce offline](study-protocol.md) · [Study JSON](study.json) · [Archive pins](study-pins.json)
· [Registered tasks](tasks.csv) · [Scoring](protocol.md#scoring)

**Adding Logibra to GoRules ZEN recovered no extra complete reviews on
either reserved set.** The additional native proof can be replayed.
Indexed Python already met the checked review requirements here.
The two discovery trials also show why a useful counterexample and a
completed analysis need separate counts.

## Can a second process check both sides of a dispute?

| Population | Per method | python | logibra | zen-python | zen-logibra | zen-both |
|---|---|---|---|---|---|---|
| dispatch/public | 1024 | 1024 | 1024 | 1024 | 1024 | 1024 |
| review/development | 192 | 192 | 192 | 192 | 192 | 192 |
| review/heldout | 384 | 384 | 384 | 384 | 384 | 384 |
| review/confirmation | 384 | 384 | 384 | 384 | 384 | 384 |

Each entry counts orders checked against both versions. A `zen-` prefix
means the workflow uses ZEN traces. `zen-both` adds a Logibra check
to the indexed Python review. Public and development
checks were staged across the [direct](logibra.md), [external](external.md)
and [hybrid](hybrid.md) trials. The [reserved reviews](reserved.md)
required complete answers within budget. The 128
additional activation controls per method stay outside these totals.
The [history exercise](history.md) checked 176
paired orders each with ZEN, Python and Logibra. Those are exploratory
answer checks.

| Method | Intact accepted / 11 | Changed rejected / 11 | Requirement met / 1 | Regressions / 640 |
|---|---|---|---|---|
| python | 11 | 11 | 1 | 640 |
| logibra | 11 | 11 | 1 | 640 |
| zen-python | 11 | 11 | 1 | 640 |
| zen-logibra | 11 | 11 | 1 | 640 |
| zen-both | 11 | 11 | 1 | 640 |

The [evidence tests](hybrid.md) include two orders checked under a
translation that dropped a required director signature. Native replay
accepted 2 embedded claims. Supplying the original request rejected
2. Both checks use the same replay engine. A separate source
reader also detected the translation error.

Following only the cited proofs could suggest an ineffective withdrawal
on 40 of 144 public versioned inputs with support.
Recovering [all reasons](reasons.md) from the applications brought
that count to 0 in the [edit trial](edits.md).

The [maintenance exercise](maintenance.md) changed permission on
5 orders and minimal edits on 84.
All methods used a shared loader. The author specified this single
requirement after seeing earlier outcomes. The regression cells give
no estimate of developer productivity.

## Can a method find the unintended change?

| Population | Method | Pairs | Runs finished | Timeouts | Found / violations | Of those, partial | Settled / compliant | Inconclusive |
|---|---|---|---|---|---|---|---|---|
| shipping/public | examples | 2 | 2 | 0 | 0/1 | 0 | 0/1 | 2 |
| shipping/public | property | 2 | 2 | 0 | 1/1 | 0 | 0/1 | 1 |
| shipping/public | python | 2 | 2 | 0 | 1/1 | 0 | 1/1 | 0 |
| shipping/public | logibra | 2 | 2 | 0 | 1/1 | 0 | 1/1 | 0 |
| shipping/public | z3 | 2 | 2 | 0 | 1/1 | 0 | 1/1 | 0 |
| discovery/development | examples | 16 | 16 | 0 | 1/8 | 0 | 0/8 | 15 |
| discovery/development | property | 16 | 16 | 0 | 6/8 | 0 | 0/8 | 10 |
| discovery/development | python | 16 | 16 | 0 | 8/8 | 0 | 8/8 | 0 |
| discovery/development | logibra | 16 | 0 | 16 | 8/8 | 8 | 0/8 | 8 |
| discovery/development | z3 | 16 | 16 | 0 | 8/8 | 0 | 8/8 | 0 |
| discovery/heldout | examples | 32 | 32 | 0 | 2/16 | 0 | 0/16 | 30 |
| discovery/heldout | property | 32 | 32 | 0 | 11/16 | 0 | 0/16 | 21 |
| discovery/heldout | python | 32 | 32 | 0 | 16/16 | 0 | 16/16 | 0 |
| discovery/heldout | logibra | 32 | 0 | 32 | 16/16 | 16 | 0/16 | 16 |
| discovery/heldout | z3 | 32 | 32 | 0 | 16/16 | 0 | 16/16 | 0 |
| discovery/confirmation | examples | 32 | 32 | 0 | 1/16 | 0 | 0/16 | 31 |
| discovery/confirmation | property | 32 | 32 | 0 | 12/16 | 0 | 0/16 | 20 |
| discovery/confirmation | python | 32 | 32 | 0 | 16/16 | 0 | 16/16 | 0 |
| discovery/confirmation | logibra | 32 | 0 | 32 | 16/16 | 16 | 0/16 | 16 |
| discovery/confirmation | z3 | 32 | 32 | 0 | 16/16 | 0 | 16/16 | 0 |

The [shipping control](python.md) spans 80,008
orders per version. The faulty edit newly permitted 10,000.
A sampled run can finish inconclusively. A timed-out run can still
supply a source-confirmed counterexample. Of the 32
reserved Logibra detections, 24
had both native proofs for the first breach replayed within budget.
[Offline checks](reserved.md) leave the original timeouts in place.
Python and [Z3](symbolic.md) settled the compliant grids. All conclusions
are limited to the stated domains.

## Did substitution help on the same orders?

| Set | Family | Cold wins / 9 | Cold extra | Warm extra | Warm margin | Two-set verdict |
|---|---|---|---|---|---|---|
| heldout | discount | 0 | 15.9% | 113.3% | 11.4% | withheld |
| heldout | dispatch | 0 | 15.7% | 102.1% | 12.0% | withheld |
| heldout | replenishment | 0 | 19.5% | 90.2% | 11.4% | withheld |
| confirmation | discount | 0 | 16.3% | 106.8% | 9.0% | withheld |
| confirmation | dispatch | 0 | 17.7% | 99.7% | 8.4% | withheld |
| confirmation | replenishment | 0 | 18.5% | 96.0% | 9.0% | withheld |

[Timing](timing.md) reuses 48
reviews across the two sets. Extra time is the median paired percentage
over nine eight-order rounds for ZEN with Logibra relative to ZEN with
indexed Python. The warm slowdown exceeded its own calibrated margin
in each family on both sets. That withholds the registered timing
verdict even before considering cold wins.

## Where did execution stop?

| Graph method | Correct / 35 | Work refusals |
|---|---|---|
| logibra | 27 | 8 |
| logic | 35 | 0 |
| python | 35 | 0 |
| sqlite | 35 | 0 |

[All four](alternatives.md) completed 27 graphs in common.
The logic implementation uses SWI-Prolog. The [scale diagnostic](timing.md)
counts ten policies per method. Each cold refusal prevented a warm-up
and a warm measurement. Minimal methods return rows, signs and actions
without explanations or external checks.

| Method | Cold finished / 10 | Cold work refusals | Warm-ups skipped | Warm skipped | Stopped at |
|---|---|---|---|---|---|
| logibra | 8 | 2 | 2 | 2 | chain-200, chain-400 |
| minimal-python | 10 | 0 | 0 | 0 | — |
| minimal-zen | 10 | 0 | 0 | 0 | — |
| python | 10 | 0 | 0 | 0 | — |
| zen-logibra | 8 | 2 | 2 | 2 | chain-200, chain-400 |
| zen-python | 10 | 0 | 0 | 0 | — |

This reconstruction covers 15 registered populations from
19 component grades. The [machine summary](study.json)
links each grade for case, cost and status details. The data are synthetic,
the methods share software and the trials reuse related policies.
They cannot establish reviewer preference, production reliability or demand.
