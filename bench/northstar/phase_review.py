"""Retrospective checks on sealed Northstar data, independent of the scoring modules.

Run after the archive checks in replication.md. This file only understands the
two complete reference collections and the paired timing schedule in that study.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import permutations, product
import json
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parent
P, L = "zen-python", "zen-logibra"
SPLITS = ("heldout", "confirmation")


def require(ok, context):
    if not ok:
        raise ValueError(context)


def rows(path):
    with path.open() as stream:
        yield from map(json.loads, stream)


def states(job, path):
    """Use source conclusions of the actual ZEN hits, never the reported answer."""
    d = job["domain"]
    heads = {}
    for source in job["sources"]:
        heads[source["version"]] = {r["_id"]: r["result"][1:-1]
                                   for n in source["graph"]["nodes"][1:-1]
                                   for r in n["content"]["rules"]}
    result = {}
    for r in rows(path):
        key = r["version"], r["day"], r["cents"], r["mask"]
        require(key not in result, ("duplicate", key))
        hits = {heads[key[0]][rid] for group in r["matches"] for rid in group}
        result[key] = sum(bit for bit, sign in ((1, "support"), (2, "opposition"))
                          if d["question"] + "." + sign in hits)
    require(len(result) == 128 * len(d["days"]) * len(d["prices"]), d["id"])
    return {cell: tuple(bytes(result[s["version"], *cell, mask] for mask in range(64))
                        for s in job["sources"])
            for cell in product(d["days"], d["prices"])}


@lru_cache(maxsize=256)
def reasons(table):
    # For each sign, find its entire antichain of minimal sufficient masks.
    # Intersecting with the subsets of a given order recovers all its reasons.
    smallest = []
    for bit in (1, 2):
        enough = {m for m, value in enumerate(table) if value & bit}
        smallest.extend((bit, m) for m in enough if not any(t != m and t & m == t for t in enough))
    return tuple(frozenset(pair for pair in smallest if pair[1] & mask == pair[1])
                 for mask in range(64))


def violation(contract, cents, reports, old, new, reason_change):
    """Active-day obligations from challenge-ledger.md. Only state 1 permits."""
    if contract == "same_states_and_reasons":
        return old != new or reason_change
    if contract == "retain_permissions":
        return old == 1 and new != 1
    if contract == "no_new_permissions":
        return new == 1 and old != 1
    if contract == "outside_framework_campaign_below_4500":
        allowed = {"case_pack", "framework_calloff", "campaign_approved"} <= reports
        return old != new and (cents >= 4500 or not allowed)
    if contract == "require_bond_for_new_support":
        return bool((new & ~old) & 1) and "bond_verified" not in reports
    if contract == "only_disputes_below_1000":
        allowed = 2 if cents < 1000 and "invoice_disputed" in reports else 0
        return bool((old ^ new) & ~allowed)
    if contract == "director_on_delegation_only":
        permitted_route = "standing_mandate" in reports or {"buyer_delegated", "director_purchase"} <= reports
        support = "supplier_listed" in reports and permitted_route
    elif contract == "mainland_freight_5000":
        if not 5000 <= cents < 5500 and old != new:
            return True
        support = "mainland_route" in reports and (
            cents >= 5000 or {"freight_signed", "freight_scoped"} <= reports)
    else:
        raise ValueError(contract)
    return new != (old & 2) + int(support)


def inspect_pair(d, tables, ref, population):
    counts = Counter()
    breaches = []
    selected = {}
    review = d["contract"] == "complete_review"
    for (day, cents), (before, after) in tables.items():
        for m, (a, b) in enumerate(zip(before, after, strict=True)):
            changed = reasons(before)[m] != reasons(after)[m]
            counts.update(orders=1, changed_states=a != b, changed_reasons=changed,
                          gained=b == 1 and a != 1, lost=a == 1 and b != 1,
                          reasons_only=a == b and changed)
            if review:
                attrs = dict(n=1, external=bool(m & 32), permission=(a == 1) != (b == 1),
                             reasons_only=a == b and changed, conflict=a == 3,
                             multiple_support=sum(bit == 1 for bit, _ in reasons(before)[m]) > 1)
                population["full"].update(attrs)
                if a not in selected:
                    selected[a] = m
                    population["timed"].update(attrs)
            else:
                reports = set(d["fixed"]) | {key for i, key in enumerate(d["flags"]) if m & (1 << i)}
                if day in d["active_days"]:
                    breach = violation(d["contract"], cents, reports, a, b, changed)
                else:
                    breach = a != b
                if breach:
                    breaches.append(dict(day=day, cents=cents, mask=m))
    require(all(ref[k] == v for k, v in counts.items()), (d["id"], counts))
    if review:
        require(set(selected) == set(range(4)), d["id"])
    else:
        require(ref["violations"] == len(breaches) and ref["label"] ==
                ("violation" if breaches else "preserved_on_grid"), d["id"])
        require(ref.get("first_violation") == next(iter(breaches), None), d["id"])
    return selected


def signature(tables, order):
    # Reindex the old and new state vectors together. Retain every day and cent.
    masks = [sum(1 << i for j, i in enumerate(order) if m & (1 << j)) for m in range(64)]
    return tuple((cell, *(bytes(t[m] for m in masks) for t in pair))
                 for cell, pair in sorted(tables.items()))


def diversity(task, original, repeat):
    named, shapes, sample = defaultdict(list), defaultdict(list), {}
    for split in SPLITS:
        population = defaultdict(Counter)
        grades = json.loads((original / f"{task}-{split}.json").read_bytes())["cases"]
        jobs = rows(original / task / split / "inputs.jsonl")
        for job, case in zip(jobs, grades, strict=True):
            d = job["domain"]
            key = d["id"]
            require(case["id"] == key and key not in sample, key)
            path = Path("reference-" + task) / split / (key + ".jsonl")
            table = states(job, original / path)
            require(states(job, repeat / path) == table, key)
            selection = inspect_pair(d, table, case["reference"], population)
            sample[key] = (split, d["question"], selection)
            flags = d["flags"]
            order = sorted(range(6), key=flags.__getitem__)
            tag = (split, case["family"], case["index"])
            named[d["question"], tuple(sorted(flags)), signature(table, order)].append(tag)
            if task == "review":
                shape = min(signature(table, (*perm, 5)) for perm in permutations(range(5)))
                shapes[shape].append(tag)
        if task == "review":
            print(split, "orders", dict(population))
    require(len(sample) == (12 if task == "review" else 64), task)
    print(task, len(sample), "pairs,", len(named), "named state tables")
    if task == "review":
        print("review shapes", len(shapes))
    for group in (shapes if task == "review" else named).values():
        if len(group) > 1:
            print("same states", group)
    return sample


def clocks(folder, sample):
    expected = defaultdict(set)
    for key, (split, family, masks) in sample.items():
        for n, method, state in product(range(9), (P, L), range(4)):
            expected[split, family, n].add((method, key, masks[state]))
    rounds = defaultdict(dict)
    for split in SPLITS:
        for row in rows(folder / split / "attempts.jsonl"):
            u = row["unit"]
            if u["lane"] != "cross":
                continue
            key = split, u["family"], u["round"]
            first = P if (split == "heldout") == (u["round"] % 2 == 0) else L
            require(u["position"] == int(u["method"] != first), key)
            require(sample[u["key"]][2][u["state"]] == u["mask"], u)
            slot = u["method"], u["key"], u["mask"]
            require(slot not in rounds[key] and len(row["calls"]) == 3 and
                    all(c["status"] == "complete" for c in row["calls"]), u)
            rounds[key][slot] = row["calls"]
    groups = defaultdict(lambda: defaultdict(list))
    require(len(rounds) == 54 and rounds.keys() == expected.keys(), folder)
    for (split, family, n), units in rounds.items():
        orders = {(key, mask) for _, key, mask in units}
        require(len(orders) == 8 and units.keys() == expected[split, family, n], family)
        first = P if (split == "heldout") == (n % 2 == 0) else L
        for label, i, clock in (("cold", 0, "elapsed_ns"), ("warm", 2, "elapsed_ns"),
                                ("warm producer", 2, "producer_ns")):
            p, l = (sum(units[m, key, mask][i][clock] for key, mask in orders) for m in (P, L))
            groups[split, first, label][family].append(Fraction(100 * (l - p), p))
    for (split, first, label), families in sorted(groups.items()):
        for family, values in sorted(families.items()):
            print(split, first, "first", label, family, len(values), "rounds, Logibra wins",
                  sum(v < 0 for v in values), "median extra %", round(float(median(values)), 2))


def batches(folder):
    for split in SPLITS:
        costs = Counter()
        wins = 0
        pairs = defaultdict(dict)
        for row in rows(folder / "review" / split / "attempts.jsonl"):
            key, version = row["version"].rsplit("-", 1)
            slot = row["stage"], version
            require(slot not in pairs[key] and row["status"] == "complete", (key, slot))
            pairs[key][slot] = row
        require(len(pairs) == 6, split)
        for key, stages in pairs.items():
            charges = {}
            for stage in ("index", "replace"):
                cost = sum(stages[s, v]["elapsed_ns"] for s in ("zen", stage) for v in ("old", "new"))
                require(cost == stages[stage, "new"]["charged_ns"], (key, stage))
                costs[stage] += cost
                charges[stage] = cost
            wins += charges["replace"] < charges["index"]
        print(split, "6 batches, Logibra wins", wins, "seconds",
              {k: round(v / 1e9, 3) for k, v in costs.items()})


def discovery_costs(folder):
    times, check, overrun = Counter(), Counter(), []
    slower = reached = boundary = violations = 0
    for split in SPLITS:
        # Reference coordinates have been independently checked in inspect_pair.
        refs = json.loads((ROOT / "reserved_run" / f"discovery-{split}.json").read_bytes())
        first = {r["id"]: r["reference"].get("first_violation") for r in refs["cases"]}
        pairs = defaultdict(dict)
        for row in rows(folder / "discovery" / split / "attempts.jsonl"):
            m = row["method"]
            if m in ("python", "logibra"):
                pair = pairs[row["id"]]
                require(m not in pair, row["id"])
                pair[m] = row
                times[m] += row["producer_ns"]
                check[m] += row["check_ns"]
        require(len(pairs) == 32 and pairs.keys() == first.keys(), split)
        for key, pair in pairs.items():
            native, baseline = pair["logibra"], pair["python"]
            require(baseline["status"] == "complete", baseline["id"])
            slower += native["producer_ns"] > baseline["total_ns"]
            if first[key]:
                violations += 1
                point = [first[key][k] for k in ("day", "cents", "mask")]
                # Count actual proof records, including the second version.
                stream = rows(folder / "discovery" / split / f"discovery-logibra-{key}.jsonl")
                next(stream)
                found = [i for i, r in enumerate(stream, 1) if r.get("point", [])[1:] == point]
                require(len(found) == 2 and found[1] == found[0] + 1, key)
                prefix = len(native["replay_cpu_us"])
                reached += prefix >= found[1]
                boundary += prefix in found
            if native["status"] == "timeout":
                require(native["stopped"] == "check", native["id"])
                overrun.append((native["total_ns"] - 12_000_000_000) / 1e6)
            else:
                require(native["status"] == "complete", native["id"])
    for m in times:
        print(m, "producer seconds", round(times[m] / 1e9, 3),
              "check seconds", round(check[m] / 1e9, 3))
    print("native production alone exceeded Python total", slower, "of 64")
    print("both proofs in replay prefix", reached, "of", violations, "at boundary", boundary)
    print("timeouts", len(overrun), "total elapsed beyond cap (ms)",
          round(min(overrun), 3), round(max(overrun), 3))


if __name__ == "__main__":
    original = ROOT / "reserved_run"
    repeat = ROOT / "replication" / "reserved"
    masks = diversity("review", original, repeat)
    diversity("discovery", original, repeat)
    for name, reserved, timed in (("original", original, ROOT / "timing_run"),
                                  ("repeat", repeat, ROOT / "replication" / "timing")):
        print(name)
        clocks(timed, masks)
        batches(reserved)
        discovery_costs(reserved)
