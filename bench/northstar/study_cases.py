"""Cross-check the populations shared by the frozen Northstar graders."""

from collections import Counter
from functools import lru_cache

from challenge_cases import fingerprint, regenerate
from check_zen import require, same
from grade_reserved import STATES, aggregate
from maintenance_cases import DESIGN, FREEZE, cases as pilot
from reserved_cases import REVIEW, SEARCH, SPLITS
import timing_cases as timing
from timing_rule import verdict


TIMER = "5eaf43442ead6ca2b1bc47e79691e3b2802d4dcd"
MAINTENANCE = "c4ecf0ce521381307b2dd33673872bbd661cb0dc"


def roster(actual, expected, name):
    """Compare multisets. A duplicated assignment cannot stand in for another."""
    same(sorted(actual), sorted(expected), name)


@lru_cache(maxsize=None)
def identities(task, split):
    pairs = pilot() if split == "reserved" else regenerate(task, split, FREEZE)
    result = []
    for pair in pairs:
        d = pair.domain
        row = dict(id=d["id"], family=pair.family, index=pair.index, fingerprint=fingerprint(pair))
        if split == "reserved":
            row.update(day=d["days"][0], cents=d["prices"][0])
        elif split != "development":
            row.update(schedule=pair.schedule, variant=pair.variant)
        result.append(row)
    return result


def check_cases(task, split, rows):
    for case, expected in zip(rows, identities(task, split), strict=True):
        same({k: case[k] for k in expected}, expected, f"{task} {split} assignment")
        if split != "development":
            methods = SEARCH if task == "discovery" else REVIEW
            roster(case["methods"], methods, "case implementations")
            common = all(m["status"] != "unsupported" for m in case["methods"].values())
            same(case["common"], common, "common population")
            if "reference" in case:
                ref = case["reference"]
                same([ref[k] for k in ("id", "family", "index", "fingerprint")],
                     [case[k] for k in ("id", "family", "index", "fingerprint")], "reference")


def final_cases(summary, task, split):
    same([summary["revision"], summary["task"], summary["split"]], [FREEZE, task, split],
         "reserved versions")
    cases = summary["cases"]
    check_cases(task, split, cases)
    same(aggregate(task, cases), summary["results"], "reserved counts")
    return summary["results"]["all"]["full"]


def maintenance(summary):
    same([summary["revision"], summary["registration"], summary["checkout"]],
         [FREEZE, DESIGN, MAINTENANCE], "maintenance versions")
    check_cases("review", "reserved", summary["cases"])
    counts = aggregate("review", summary["cases"])
    same(counts, summary["reviews"], "maintenance totals")
    result = {}
    replay = summary["replay"]
    anchor, = (c for c in identities("review", "heldout")
               if c["family"] == "dispatch" and c["index"] == 0)
    same(replay["assignment"], anchor["id"], "archived review")
    for method, scores in counts["all"]["full"].items():
        old = replay["methods"][method]
        passed = (scores["correct_complete"] == 640 and old["status"] == "complete"
                  and old["original"] == old["regenerated"] == 64 and replay["stale"] == "complete")
        same(summary["requirement_met"][method], passed, "maintenance requirement")
        result[method] = dict(assigned=1, met=int(passed), regressions=scores, replay=old)
    return result


def direct(data, task):
    py = data["baseline"]["totals"][task + "/python"]
    lb = data["logibra"]["totals"][task]
    return dict(python=dict(assigned=py["assigned"], checked=py["checked"]),
                logibra=dict(assigned=lb["assigned"], checked=lb["complete"]))


def early_reviews(data, task, amendments, size):
    reviews = data["hybrid"]["reviews"][task]
    roster(reviews, amendments, f"{task} amendments")
    result = direct(data, task)
    for key, family in amendments.items():
        same([reviews[key]["question"], reviews[key]["assigned"]], [family, size], key)
    for method in ("zen-python", "zen-logibra", "zen-both"):
        result[method] = dict(assigned=size * len(amendments),
                              checked=sum(r[method]["complete"] for r in reviews.values()))
    # The direct checks were staged. The original dispatch version was shared.
    n = size * (len(amendments) + 1 if task == "dispatch" else 2 * len(amendments))
    edits = data["edits"][task]
    same([edits["assigned"], edits["complete"]], [n, n], "versioned edits")
    for method in ("python", "logibra", "zen-python"):
        same(edits["methods"][method]["exact"], n, "edit lists")
        same(data["external"][method]["counts"][task], dict(assigned=n, correct=n), "source check")
        source = "zen" if method == "zen-python" else method
        for sign in ("support", "opposition"):
            same(data["reasons"][task][source]["signs"][sign]["full"]["match"], n, "reasons")
    return result


def discovery(data, task, truth):
    python = data["baseline"]
    rows = [r for r in python["discovery"] if r["task"] == task]
    runs = {m: [r for r in rows if r["method"] == m] for m in ("python", "examples", "property")}
    same(sum(map(len, runs.values())), len(rows), "search methods")
    runs["logibra"] = [r for r in data["logibra"]["batches"] if r["task"] == task]
    runs["z3"] = [r for r in data["symbolic"]["assignments"] if r["task"] == task]
    scores = {}
    for method, cases in runs.items():
        roster(((r["id"], r["violates"]) for r in cases), truth.items(), f"{method} contracts")
        states = Counter(r["status"] for r in cases)
        require(states.keys() <= set(STATES), "unclassified search stop")
        if method == "logibra":
            t = data["logibra"]["totals"][task]
        elif method == "z3":
            t = data["symbolic"]["totals"][task]
        else:
            t = python["totals"][task + "/" + method]
            # Python's sparse counters omit zeros, including shipping/examples.
            decisions = Counter(r["decision"] for r in cases)
            for key, label in (("detected", "violation"), ("preserved", "preserved_on_grid"),
                               ("inconclusive", "inconclusive")):
                same(t.get(key, 0), decisions[label], "search decisions")
        same([t["assigned"], t["violating"], t["compliant"]],
             [len(cases), sum(truth.values()), len(cases) - sum(truth.values())], "search labels")
        for status in states:
            if status in t:
                same(states[status], t[status], "execution status")
        preserved = t.get("preserved", t.get("preserved_on_grid", 0))
        detected = t.get("detected", 0)
        scores[method] = dict(assigned=len(cases), states=states, violating=t["violating"],
                              compliant=t["compliant"], detected=detected, preserved=preserved,
                              partial_detections=t.get("partial_detections", 0),
                              inconclusive=t.get("inconclusive", 0), misses=t["violating"] - detected)
    return scores


def early(data):
    groups = dict(data["challenge"], **data["controls"])
    for task in ("review", "discovery", "controls"):
        check_cases(task, "development", groups[task])
    months = [f"2025-{i:02d}" for i in range(2, 13)]
    history = data["history"]
    roster(history["history"], months, "history edits")
    orders = sum(row["orders"] for row in history["history"].values())
    same(history["counts"]["history_calls"], 2 * orders, "history versions")
    batches = [("history", "history-" + m[-2:]) for m in months] + [("dispatch", "dispatch")]
    batches += [(task, r["id"]) for task, cases in groups.items() for r in cases]
    shipping = {"shipping-0": False, "shipping-1": True}
    batches += [("shipping", k) for k in shipping]
    roster(((b["task"], b["id"]) for b in data["logibra"]["batches"]), batches, "direct batches")
    for v in ("original", "director", "bypass"):
        same(data["zen"][v]["requests"], 512, "dispatch versions")
    reviews = {t: early_reviews(data, t, {r["id"] + "-new": r["family"] for r in groups[t]}, 64)
               for t in ("review", "controls")}
    truth = {r["id"]: r["violations"] > 0 for r in groups["discovery"]}
    return {
        "history/public": dict(direct(data, "history"), zen=dict(assigned=orders, checked=orders)),
        "dispatch/public": early_reviews(data, "dispatch", dict.fromkeys(("director", "bypass"), "dispatch"), 512),
        "review/development": reviews["review"],
        "shipping/public": discovery(data, "shipping", shipping),
        "discovery/development": discovery(data, "discovery", truth),
        "evidence/public": {m: dict(assigned=v["challenge_assigned"] + v["control_assigned"], **v)
                            for m, v in data["hybrid"]["evidence"].items()},
    }, reviews["controls"]


def graphs(data, ids):
    base, extra = data["graphs"], data["alternatives"]
    roster(base["reference"], ids, "graph reference")
    rows = base["results"] + extra["results"]
    for run, methods in ((base, ("python", "logibra")), (extra, ("logic", "sqlite"))):
        roster(((r["id"], r["method"]) for r in run["results"]),
               ((i, m) for i in ids for m in methods), "graph assignments")
    scores = {}
    common = set(ids)
    for method, result in extra["methods"].items():
        counts = result["all"]
        if method in base["methods"]:
            same(base["methods"][method]["all"], counts, "graph methods")
        states = Counter(r["status"] for r in rows if r["method"] == method)
        for status, n in states.items():
            same(counts[status], n, "graph outcomes")
        common.difference_update(r["id"] for r in rows if r["method"] == method and r["status"] != "correct")
        scores[method] = counts
    roster(extra["common"], common, "common graphs")
    return scores


def scale(results):
    roster(results, (f"{s}-{n}" for s in timing.SERIES for n in timing.SIZES), "scale cases")
    for case in results.values():
        roster(case, (*timing.METHODS, "source_confirmed"), "scale implementations")
    scores = {}
    for method in timing.METHODS:
        states = {t: Counter() for t in timing.CALLS}
        stops = {}
        for key, case in results.items():
            for t in timing.CALLS:
                record = case[method][t]
                status = record["status"]
                require(status in STATES and (record["costs"] is not None) == (status == "complete"),
                        "scale outcome")
                states[t][status] += 1
                if status != "complete":
                    stops.setdefault(key, {})[t] = status
        scores[method] = dict(assigned=len(results), states=states, stops=stops)
    return scores


def paired(results):
    same(results["timer"], TIMER, "timing checkout")
    by_split = results["comparisons"]
    roster(by_split, SPLITS, "timing sets")
    scores, details = {}, {}
    for split, report in by_split.items():
        masks = report["masks"]
        roster(masks, (r["id"] for r in identities("review", split)), "timing assignments")
        for values in masks.values():
            roster(values, ("0", "1", "2", "3"), "timing states")
            require(len(set(values.values())) == 4, "repeated mask")
        roster(report["families"], timing.REVIEW, "timing families")
        methods = {m: {t: Counter() for t in timing.CALLS} for m in (timing.P, timing.L)}
        details[split] = {}
        for family, row in report["families"].items():
            roster(row["methods"], methods, "paired methods")
            for m, readings in row["methods"].items():
                for t in timing.CALLS:
                    counts = readings[t]["all_lanes"]
                    same(sum(counts.values()), 8 * 9 * 3, "paired calls including self comparisons")
                    methods[m][t].update(counts)
            sample = details[split][family] = dict(eligible=row["eligible"])
            for t in ("cold", "warm"):
                sample[t] = (None if row[t] is None else
                             {k: row[t][k] for k in ("wins", "margin", "median", "faster", "slowdown")})
        scores["timing/" + split] = {m: dict(assigned=4 * len(masks), calls=counts)
                                    for m, counts in methods.items()}
    decisions = {f: verdict([details[s][f] for s in SPLITS]) for f in timing.REVIEW}
    same(results["decisions"], decisions, "registered timing rule")
    return scores, dict(families=details, decisions=decisions, failures=results["failures"])
