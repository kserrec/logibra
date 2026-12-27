"""Render the human reading of the verified, fixed Northstar archive."""

from reserved_cases import REVIEW, SEARCH, SPLITS


def table(columns, rows):
    return "\n".join(["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns),
                      *("| " + " | ".join(map(str, row)) + " |" for row in rows)])


def render(study):
    tasks, aux = study["tasks"], study["diagnostics"]
    timing = study["timing"]

    def scores(key):
        return tasks[key]["methods"]

    reviews = []
    for key in ("dispatch/public", "review/development", "review/heldout", "review/confirmation"):
        mark = "checked" if "checked" in scores(key)["python"] else "correct_complete"
        reviews.append([key, tasks[key]["assigned_per_method"], *(scores(key)[m][mark] for m in REVIEW)])

    evidence = scores("evidence/public")
    receipts = [(m, evidence[m]["control_correct"], evidence[m]["challenge_correct"],
                 scores("maintenance/reserved")[m]["met"],
                 scores("maintenance/reserved")[m]["regressions"]["correct_complete"]) for m in REVIEW]
    cited = aux["dispatch_withdrawals"]["cited"]
    changes = aux["maintenance_changes"]
    breaches = [scores("discovery/" + split)["logibra"] for split in SPLITS]
    search = []
    for key in ("shipping/public", "discovery/development", "discovery/heldout", "discovery/confirmation"):
        for m in SEARCH:
            r = scores(key)[m]
            states = r.get("states", r)
            search.append([key, m, r["assigned"], states.get("complete", 0), states.get("timeout", 0),
                           f'{r["detected"]}/{r["violating"]}', r["partial_detections"],
                           f'{r["preserved"]}/{r["compliant"]}', r["inconclusive"]])

    pairs = []
    for split in SPLITS:
        for family, row in sorted(timing["families"][split].items()):
            cold, warm = row["cold"], row["warm"]
            pairs.append([split, family, cold["wins"] if cold else "—",
                          f'{-cold["median"]:.1%}' if cold else "—",
                          f'{-warm["median"]:.1%}' if warm else "—",
                          f'{warm["margin"]:.1%}' if warm else "—", timing["decisions"][family]])

    graph = [(m, r["correct"], r["work_refusal"]) for m, r in sorted(scores("graphs/public").items())]
    policies = {**scores("scale/public"), **aux["minimal_scale"]}
    scale = []
    for method, policy in sorted(policies.items()):
        states = policy["states"]
        scale.append([method, states["cold"]["complete"], states["cold"].get("work_refusal", 0),
                      states["warmup"].get("unattempted", 0), states["warm"].get("unattempted", 0),
                      ", ".join(sorted(policy["stops"])) or "—"])
    return f"""# Term Logibra · Northstar Supply reconstruction

[Reproduce offline](study-protocol.md) · [Study JSON](study.json) · [Archive pins](study-pins.json)
· [Registered tasks](tasks.csv) · [Scoring](protocol.md#scoring)

**Adding Logibra to GoRules ZEN recovered no extra complete reviews on
either reserved set.** The additional native proof can be replayed.
Indexed Python already met the checked review requirements here.
The two discovery trials also show why a useful counterexample and a
completed analysis need separate counts.

## Can a second process check both sides of a dispute?

{table(["Population", "Per method", *REVIEW], reviews)}

Each entry counts orders checked against both versions. A `zen-` prefix
means the workflow uses ZEN traces. `zen-both` adds a Logibra check
to the indexed Python review. Public and development
checks were staged across the [direct](logibra.md), [external](external.md)
and [hybrid](hybrid.md) trials. The [reserved reviews](reserved.md)
required complete answers within budget. The {aux["activation_reviews"]["python"]["assigned"]}
additional activation controls per method stay outside these totals.
The [history exercise](history.md) checked {scores("history/public")["zen"]["checked"]}
paired orders each with ZEN, Python and Logibra. Those are exploratory
answer checks.

{table(["Method", "Intact accepted / 11", "Changed rejected / 11", "Requirement met / 1", "Regressions / 640"], receipts)}

The [evidence tests](hybrid.md) include two orders checked under a
translation that dropped a required director signature. Native replay
accepted {evidence["logibra"]["embedded_accepts"]} embedded claims. Supplying the original request rejected
{evidence["logibra"]["expected_rejects"]}. Both checks use the same replay engine. A separate source
reader also detected the translation error.

Following only the cited proofs could suggest an ineffective withdrawal
on {cited["affected"]} of {cited["present"]} public versioned inputs with support.
Recovering [all reasons](reasons.md) from the applications brought
that count to {aux["dispatch_withdrawals"]["full"]["affected"]} in the [edit trial](edits.md).

The [maintenance exercise](maintenance.md) changed permission on
{changes["first_permission"]} orders and minimal edits on {changes["changed_edits"]}.
All methods used a shared loader. The author specified this single
requirement after seeing earlier outcomes. The regression cells give
no estimate of developer productivity.

## Can a method find the unintended change?

{table(["Population", "Method", "Pairs", "Runs finished", "Timeouts", "Found / violations", "Of those, partial", "Settled / compliant", "Inconclusive"], search)}

The [shipping control](python.md) spans {aux["shipping"]["ship-original"]["orders"]:,}
orders per version. The faulty edit newly permitted {aux["shipping"]["ship-1"]["gained"]:,}.
A sampled run can finish inconclusively. A timed-out run can still
supply a source-confirmed counterexample. Of the {sum(r["detected"] for r in breaches)}
reserved Logibra detections, {sum(r["breach_replayed_in_time"] for r in breaches)}
had both native proofs for the first breach replayed within budget.
[Offline checks](reserved.md) leave the original timeouts in place.
Python and [Z3](symbolic.md) settled the compliant grids. All conclusions
are limited to the stated domains.

## Did substitution help on the same orders?

{table(["Set", "Family", "Cold wins / 9", "Cold extra", "Warm extra", "Warm margin", "Two-set verdict"], pairs)}

[Timing](timing.md) reuses {sum(tasks["timing/" + s]["assigned_per_method"] for s in SPLITS)}
reviews across the two sets. Extra time is the median paired percentage
over nine eight-order rounds for ZEN with Logibra relative to ZEN with
indexed Python. The warm slowdown exceeded its own calibrated margin
in each family on both sets. That withholds the registered timing
verdict even before considering cold wins.

## Where did execution stop?

{table(["Graph method", "Correct / 35", "Work refusals"], graph)}

[All four](alternatives.md) completed {aux["graphs_common"]} graphs in common.
The logic implementation uses SWI-Prolog. The [scale diagnostic](timing.md)
counts ten policies per method. Each cold refusal prevented a warm-up
and a warm measurement. Minimal methods return rows, signs and actions
without explanations or external checks.

{table(["Method", "Cold finished / 10", "Cold work refusals", "Warm-ups skipped", "Warm skipped", "Stopped at"], scale)}

This reconstruction covers {len(tasks)} registered populations from
{len(study["components"])} component grades. The [machine summary](study.json)
links each grade for case, cost and status details. The data are synthetic,
the methods share software and the trials reuse related policies.
They cannot establish reviewer preference, production reliability or demand.
"""
