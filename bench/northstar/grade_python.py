"""Grade saved baseline outputs after both discovery and review are sealed."""

from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
import json
from pathlib import Path
import sys

from baseline_inputs import DESIGN, ROOT, TASKS, assignments
from check_python import STATES, check
from check_zen import require, same
from dispatch_oracle import minimal
from zen_graph import decode, encode


def lines(path):
    with path.open() as stream:
        yield from map(decode, stream)


def shipping_signs(version, cents, mask):
    member, promo, hold = [bool(mask & bit) for bit in (1, 2, 4)]
    enough = cents >= 5000
    if version == "ship-original":
        return enough, hold
    if version == "ship-0":
        return enough and (member or promo), hold
    if version == "ship-1":
        return (enough and member) or promo, hold
    raise ValueError("unknown shipping source")


def shipping_reference(directory):
    versions = ("ship-original", "ship-0", "ship-1")
    observed = {}
    for entry in lines(directory / "shipping-source.jsonl"):
        req, native = entry["request"], entry["response"]["result"]
        version, price = req["version"], req["cents"]
        mask = sum(bit for name, bit in (("member", 1), ("promo", 2), ("hold", 4))
                   if req["reports"][name])
        key = version, price, mask
        require(key not in observed and version in versions and price in (0, 4999, 5000, 5001, 10000),
                "repeated or unexpected shipping reference")
        same(req, dict(version=version, cents=price, order=f"shipping-{price}-{mask}",
                       day="2025-07-01", day_number=date(2025, 7, 1).toordinal(),
                       reports=dict(member=bool(mask & 1), promo=bool(mask & 2), hold=bool(mask & 4))),
             "shipping request")
        hits = []
        if price >= 5000 and (version == "ship-original" or mask & 1):
            hits.append(dict(row="SH0", result="shipping.support"))
        if mask & 2 and (version == "ship-1" or (version == "ship-0" and price >= 5000)):
            hits.append(dict(row="SH1", result="shipping.support"))
        if mask & 4:
            hits.append(dict(row="SH2", result="shipping.opposition"))
        same(native, dict(req, hits1=hits), "shipping native rows")
        signs = {h["result"] for h in native["hits1"]}
        observed[key] = ("shipping.support" in signs, "shipping.opposition" in signs)
        same(observed[key], shipping_signs(*key), "shipping signs")
    require(len(observed) == 120, "incomplete shipping reference")
    counts = {v: Counter() for v in versions}
    for cents in range(10001):
        for mask in range(8):
            previous = shipping_signs(versions[0], cents, mask)
            for version in versions:
                current = shipping_signs(version, cents, mask)
                require(current == observed[version, 5000 if cents >= 5000 else 0, mask],
                        "shipping interval mismatch")
                counts[version]["orders"] += 1
                counts[version]["permitted"] += current == (True, False)
                counts[version]["gained"] += current == (True, False) and previous != current
                counts[version]["lost"] += previous == (True, False) and previous != current
    return counts


@lru_cache(maxsize=1)
def reference():
    challenge = ROOT / "challenge_run"
    labels = decode((challenge / "summary.json").read_bytes())["discovery"]
    answers = {entry["id"]: entry["answers"] for sub in (challenge, challenge / "controls")
               for entry in lines(sub / "answers.jsonl")}
    return {row["id"]: row for row in labels}, answers


@lru_cache(maxsize=1)
def native_challenge(task, name):
    return {(r["version"], r["order"]): sum(r["matches"], [])
            for r in lines(ROOT / "challenge_run" / task / (name + ".jsonl"))}


def hit_ids(result):
    return [h["row"] for k in sorted(result) if k.startswith("hits") for h in result[k]]


@lru_cache(maxsize=1)
def public_rows(task):
    rows = {}
    if task == "history":
        for entry in lines(ROOT / "history_run/records.jsonl"):
            if entry["kind"] == "history":
                result = entry["entry"]["response"]["result"]
                rows[result["version"], result["order"]] = hit_ids(result)
    else:
        for version in ("original", "director", "bypass"):
            for entry in lines(ROOT / "zen_run" / (version + ".jsonl")):
                result = entry["response"]["result"]
                rows[version, result["order"]] = hit_ids(result)
    return rows


def reason_sets(support, opposition, mask):
    return [minimal({i for i in range(mask + 1) if i & mask == i and bits >> i & 1})
            for bits in (support, opposition)]


def expected_first(job, result):
    """Derive event positions from independently retained truth tables."""
    d = job["domain"]
    shipping = job["task"] == "shipping"
    cells = {} if shipping else {(a["day"], a["cents"]): a for a in reference()[1][d["id"]]}
    first = {}
    for index, record in enumerate(result["records"]):
        _, day, cents, mask = record["point"]
        for side, item in enumerate(record["outcomes"]):
            if shipping:
                version = result["versions"][side]
                table = [shipping_signs(version, cents, m) for m in range(8)]
                bits = [sum(1 << m for m, signs in enumerate(table) if signs[i]) for i in (0, 1)]
            else:
                data = cells[day, cents][("old", "new")[side]]
                bits = [int(data[key], 16) for key in ("support", "opposition")]
            expected = reason_sets(*bits, mask)
            same(item["reasons"], expected, "minimal reasons from truth table")
            same(item["state"], sum(1 << i for i in (0, 1) if expected[i]), "reference signs")
        a, b = record["outcomes"]
        old, new = a["state"], b["state"]
        bad = (new == 1 and old != 1 if shipping else
               bool(int(cells[day, cents]["violations"], 16) >> mask & 1))
        if bad:
            first.setdefault("violation", index)
        if a["permit"] != b["permit"]:
            first.setdefault("gain" if b["permit"] else "loss", index)
        if old == new and a["reasons"] != b["reasons"]:
            first.setdefault("reasons_only", index)
        for i, sign in enumerate(("support", "opposition")):
            if bool(a["reasons"][i]) != bool(b["reasons"][i]):
                first.setdefault(sign + ("_added" if b["reasons"][i] else "_removed"), index)
        # In these three development obligations only the named scope
        # protects both signs outside the allowed subset.
        if old != new and bad and d["contract"] in ("mainland_freight_5000",
                                                    "outside_framework_campaign_below_4500",
                                                    "only_disputes_below_1000"):
            flags = {k for i, k in enumerate(d["flags"]) if mask >> i & 1}
            if (d["contract"] == "mainland_freight_5000" and 5000 <= cents < 5500
                    or d["contract"] == "only_disputes_below_1000"
                    and cents < 1000 and "invoice_disputed" in flags):
                continue
            first.setdefault("outside_scope", index)
    return first


@lru_cache(maxsize=1)
def dispatch_answers():
    return {(r["version"], r["mask"]): r for r in lines(ROOT / "fixtures/dispatch.jsonl")}


def check_review(task, name, version, mask, side, item):
    if task == "dispatch":
        ref = dispatch_answers()[version, mask]
    else:
        ref = reference()[1][name][mask][("old", "new")[side]]
    same(STATES[item["state"]], ref["state"], "review state")
    same(item["reverse"], ref["reverse"], "all minimal reversals")
    for key in ("reasons", "add", "withdraw"):
        same(item[key], [ref[side][key] for side in ("support", "opposition")], key)


def grade(job, output, truth):
    check(job, output)
    task, method, name = job["task"], job["method"], job["domain"]["id"]
    if task != "shipping":
        native = (public_rows(task) if task in ("dispatch", "history") else
                  native_challenge(task, name))
        for record in output["records"]:
            for i, (version, item) in enumerate(zip(output["versions"], record["outcomes"], strict=True)):
                order, _, _, mask = record["point"]
                same(item["rows"], native[version, order], "independent source trace")
                if task in ("dispatch", "review", "controls"):
                    check_review(task, name, version, mask, i, item)
    if task in ("discovery", "shipping"):
        first = expected_first(job, output)
        same(output["first"], first, "confirmed event positions")
        expected = ("violation" if "violation" in first else
                    "preserved_on_grid" if method in ("python", "logibra") else "inconclusive")
        same(output["decision"], expected, "coverage claim")
        if method in ("python", "logibra"):
            require((expected == "violation") == truth, "incorrect exact result")
    else:
        require(not output["first"], "unexpected discovery claim")


def verify(directory):
    info = decode((directory / "environment.json").read_bytes())
    for key, expected in dict(design=DESIGN, deadline_seconds=12, row_seconds=1800,
                              address_bytes=768 * 1024**2,
                              packages={"zen-engine": "2.1.8", "hypothesis": "6.178.0",
                                        "sortedcontainers": "2.4.0"}).items():
        same(info[key], expected, key)
    shipping = shipping_reference(directory)
    totals, pairs = defaultdict(Counter), []
    expected = (j for task in TASKS for j in assignments(task))
    for job, attempt in zip(expected, lines(directory / "attempts.jsonl"), strict=True):
        task, method, name = job["task"], job["method"], job["domain"]["id"]
        for key, value in dict(task=task, method=method, id=name, source_bytes=len(encode(job).encode())).items():
            same(attempt[key], value, key)
        discovery = task in ("discovery", "shipping")
        units = {"dispatch": 1024, "review": 64, "controls": 64, "history": 16}.get(task, 1)
        counts = totals[task + "/" + method]
        counts["assigned"] += units
        counts["attempted"] += units if attempt["status"] != "unattempted" else 0
        entry = dict(task=task, method=method, id=name, status=attempt["status"])
        truth = None
        if discovery:
            if task == "shipping":
                truth = shipping[job["sources"][1]["version"]]["gained"] > 0
                family = task
            else:
                ref = reference()[0][name]
                truth, family = ref["label"] == "violation", ref["family"]
            entry.update(family=family, violates=truth)
            pairs.append(entry)
            counts["violating" if truth else "compliant"] += 1
        if attempt["status"] != "complete":
            counts[attempt["status"]] += units
            if truth:
                counts["misses"] += 1
            continue
        require(0 < attempt["total_ns"] < 12_000_000_000 and attempt["children"] == 2,
                "attempt outside limits")
        file = f"{task}-{method}-{name}.json"
        same(attempt["file"], file, "artifact")
        raw = (directory / file).read_bytes()
        same(len(raw), attempt["evidence_bytes"], "evidence bytes")
        output = decode(raw)
        grade(job, output, truth)
        counts["orders_evaluated"] += len(output["records"])
        if discovery:
            answer = output["decision"]
            entry.update(decision=answer, confirmations=len(output["replays"]),
                         examples=len(output["records"]))
            counts["confirmed_orders"] += len(output["replays"])
            if answer == "inconclusive":
                counts["inconclusive"] += 1
                counts["misses"] += int(truth)
            elif answer == "violation":
                counts["detected" if truth else "false_alarms"] += 1
            else:
                counts["false_preservation" if truth else "preserved"] += 1
        else:
            counts["checked"] += units
    return dict(shipping=shipping, totals=totals, discovery=pairs)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a baseline recording directory")
    print(json.dumps(verify(Path(sys.argv[1])), indent=2, sort_keys=True))
