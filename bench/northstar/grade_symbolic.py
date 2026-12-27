"""Grade the sealed answers without loading Z3, ZEN or the symbolic translator."""

from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

from baseline_inputs import ROOT
from check_symbolic import check, check_rows
from check_zen import require, same
from grade_python import lines, native_challenge, reason_sets, reference, shipping_reference, shipping_signs
from symbolic_cases import DESIGN, LIMIT, PINS, QUERY_MS, QUESTIONS, SECOND, assignments, filename, unresolved
from zen_graph import decode, encode


def tables(job):
    """Yield the two pairs of sign bitsets and the violating masks for each day and amount."""
    d = job["domain"]
    if job["task"] == "discovery":
        cells = reference()[1][d["id"]]
        same([(c["day"], c["cents"]) for c in cells], list(product(d["days"], d["prices"])),
             "reference coverage")
        for cell in cells:
            signs = [tuple(int(cell[side][k], 16) for k in ("support", "opposition"))
                     for side in ("old", "new")]
            yield cell["day"], cell["cents"], signs, int(cell["violations"], 16)
    else:
        for cents in range(10001):
            signs, permissions = [], []
            for source in job["sources"]:
                truth = [shipping_signs(source["version"], cents, mask) for mask in range(8)]
                signs.append(tuple(sum(1 << i for i, pair in enumerate(truth) if pair[j]) for j in (0, 1)))
                permissions.append(sum(1 << i for i, pair in enumerate(truth) if pair == (True, False)))
            yield "2025-07-01", cents, signs, permissions[1] & ~permissions[0]


@lru_cache(maxsize=4096)
def answer(bits, mask):
    reasons = reason_sets(*bits, mask)
    return int(bool(reasons[0])) + 2 * int(bool(reasons[1])), reasons


def events(family, d, day, cents, mask, before, after, bad):
    """Use membership differences in the saved finite tables, independent of solver formulas."""
    old, a = before
    new, b = after
    hits = {"violation"} if bad else set()
    if old == new:
        if a != b:
            hits.add("reasons_only")
        return hits
    states = ("neither", "support_only", "opposition_only", "both")
    hits.update(("changed", states[old], states[new]))
    if 1 in (old, new):
        hits.add("loss" if old == 1 else "gain")
    for bit, key in enumerate(("support", "opposition")):
        if bool(a[bit]) != bool(b[bit]):
            hits.add(key + ("_added" if b[bit] else "_removed"))
    allowed = day in d["active_days"]
    if family in ("scoped", "objection", "threshold"):
        reports = {k for i, k in enumerate(d["flags"]) if mask & (1 << i)} | set(d["fixed"])
        if family == "scoped":
            allowed &= cents < 4500 and {"case_pack", "framework_calloff", "campaign_approved"} <= reports
        elif family == "threshold":
            allowed &= 5000 <= cents <= 5499
        else:
            allowed &= cents <= 999 and "invoice_disputed" in reports
    if not allowed:
        hits.add("outside_scope")
    return hits


def exhaustive(job, family, rows, witnessed):
    d = job["domain"]
    requested = {tuple(r["point"][1:]) for r in rows if r["status"] == "sat"}
    orders = {tuple(p[1:]): states for p, states in witnessed.items()}
    matched, totals = {}, Counter(dict.fromkeys(QUESTIONS, 0))
    n, detected = 0, False
    for day, cents, signs, violations in tables(job):
        for mask in range(1 << len(d["flags"])):
            n += 1
            pair = [answer(bits, mask) for bits in signs]
            hits = events(family, d, day, cents, mask, *pair, bool(violations & (1 << mask)))
            totals.update(hits)
            key = day, cents, mask
            if key in requested:
                matched[key] = hits
            if key in orders:
                same(orders.pop(key), [a[0] for a in pair], "witness signs in truth table")
                # Any confirmed order can disprove an obligation, even
                # after an unknown on the direct query. For a rewrite
                # require a concrete sign change. A distinguishing subset
                # is itself a confirmed order with that change.
                if "violation" in hits and (family != "rewrite" or "changed" in hits):
                    detected = True
    require(not orders, "unassigned witness")
    same(n, 576 if job["task"] == "discovery" else 80008, "grid size")
    for r in rows:
        name = r["name"]
        if r["status"] == "sat":
            require(name in matched[tuple(r["point"][1:])], f"invalid model for {name}")
        elif r["status"] == "unsat":
            require(totals[name] == 0, f"false absence for {name}")
        if job["task"] == "discovery":
            native = native_challenge("discovery", d["id"])
            for model in r.get("fresh", []):
                for source, item in zip(job["sources"], model["versions"], strict=True):
                    same(item["rows"], native[source["version"], model["point"][0]], "prior ZEN hits")
    return n, totals, detected


def check_attempt(entry, rows):
    require(entry["children"] == 2 and 0 < entry["total_ns"] <= 12 * SECOND, "process deadline")
    require(0 < entry["producer_ns"] + entry["check_ns"] <= entry["total_ns"], "phase times")
    checks = entry["check"]["checks"]
    # The checker skips inconclusive searches and stops on the first
    # inconclusive replay. Derive the batch label from those actual calls.
    definite = [r for r in rows if r["status"] in ("sat", "unsat")]
    stop = next((r["status"] for r in rows if r["status"] not in ("sat", "unsat")), None)
    require(len(checks) <= len(definite), "extra replay")
    for i, check_row in enumerate(checks):
        same(check_row["name"], definite[i]["name"], "replay order")
        require(all(type(check_row[k]) is int and check_row[k] >= 0 for k in ("elapsed_ns", "work")),
                "invalid replay cost")
        if check_row["status"] in ("unknown", "solver_timeout"):
            reason = check_row.get("reason")
            require(i == len(checks)-1 and isinstance(reason, str) and reason, "invalid replay status")
            stop = unresolved(reason, check_row["elapsed_ns"])
            same(check_row["status"], stop, "replay status")
            break
        same(check_row["status"], definite[i]["status"], "replay status")
    else:
        same(len(checks), len(definite), "missing replay")
    same(entry["status"], stop or "complete", "solver outcome")
    same(entry["check"].get("status"), stop, "checker outcome")


def partial(job, directory, entry, family):
    """Retain whole, source-checked lines. A prefix never certifies preservation."""
    solver_stop = entry["status"] in ("unknown", "solver_timeout")
    if solver_stop:
        require(entry["stopped"] == "check" and "file" in entry, "missing solver record")
    if "file" not in entry:
        return dict(questions=0, confirmations=0, detected=False)
    same(entry["file"], filename(job), "partial record name")
    raw = (directory / filename(job)).read_bytes()
    same(len(raw), entry["evidence_bytes"], "partial record size")
    lines = [decode(line) for line in raw.split(b"\n")[:-1]]
    if not lines or "assignment" not in lines[0]:
        require(not solver_stop, "missing solver header")
        return dict(questions=0, confirmations=0, detected=False)
    if "name" not in lines[-1] and "status" in lines[-1]:
        lines.pop()
    _, rows, witnessed = check_rows(job, lines[0], lines[1:], partial=not solver_stop)
    if solver_stop:
        check_attempt(entry, rows)
    detected = exhaustive(job, family, rows, witnessed)[2] if rows else False
    return dict(questions=len(rows), confirmations=len(witnessed), detected=detected)


def summarize(directory):
    info = decode((directory / "environment.json").read_bytes())
    for key, value in dict(design=DESIGN, packages=PINS, deadline_seconds=12, row_seconds=1800,
                           query_ms=QUERY_MS, address_bytes=LIMIT).items():
        same(info[key], value, key)
    shipping = shipping_reference(ROOT / "python_run")
    statuses = ("complete", "unsupported", "invalid_input", "unknown", "solver_timeout",
                "timeout", "incomplete", "memory_limit", "process_failure", "work_refusal",
                "unattempted", "rejected", "missing_tool")
    zero = statuses + ("incorrect", "misses", "false_alarms", "false_preservation",
                       "inconclusive", "invalid_models", "partial_detections")
    totals = {task: Counter(dict.fromkeys(zero, 0)) for task in ("discovery", "shipping")}
    hits = {task: Counter(dict.fromkeys(QUESTIONS, 0)) for task in totals}
    results = []
    for job, entry in zip(assignments(), lines(directory / "attempts.jsonl"), strict=True):
        task, name = job["task"], job["domain"]["id"]
        group = totals[task]
        for key, value in dict(method="z3", task=task, id=name, source_bytes=len(encode(job).encode())).items():
            same(entry[key], value, key)
        if task == "discovery":
            label = reference()[0][name]
            family, truth = label["family"], label["label"] == "violation"
        else:
            family, truth = task, shipping[job["sources"][1]["version"]]["gained"] > 0
        status = entry["status"]
        require(status in statuses, "unrecognized attempt status")
        group["assigned"] += 1
        group["attempted"] += int(status != "unattempted")
        group["violating" if truth else "compliant"] += 1
        group[status] += 1
        group["elapsed_ns"] += entry.get("total_ns", 0)
        result = dict(id=name, task=task, family=family, status=status, violates=truth)
        results.append(result)
        if status != "complete":
            if status == "unattempted":
                require(entry["children"] == 0 and "file" not in entry, "unexpected unattempted output")
            if status in ("timeout", "solver_timeout", "unknown", "memory_limit", "process_failure",
                          "incomplete", "work_refusal"):
                result["partial"] = partial(job, directory, entry, family)
            if result.get("partial", {}).get("detected"):
                group["detected"] += 1
                group["partial_detections"] += 1
            else:
                group["misses" if truth else "inconclusive"] += 1
            continue
        path = directory / filename(job)
        same(entry["file"], path.name, "record name")
        raw = path.read_bytes()
        same(entry["evidence_bytes"], len(raw), "record size")
        smt, rows, witnessed = check(job, path)
        check_attempt(entry, rows)
        count, expected, detected = exhaustive(job, family, rows, witnessed)
        same(truth, expected["violation"] > 0, "label")
        same(rows[0]["status"] == "sat", truth, "contract")
        same(detected, truth, "source-confirmed detection")
        sat = [r for r in rows if r["status"] == "sat"]
        hits[task].update(r["name"] for r in sat)
        group["detected" if truth else "preserved_on_grid"] += 1
        group.update(cells=count, sat=len(sat), unsat=len(rows)-len(sat), valid_models=len(sat),
                     reason_subsets=sum("subset" in r for r in rows), confirmed_orders=len(witnessed),
                     assertion_bytes=len(smt.encode()), evidence_bytes=len(raw),
                     source_bytes=entry["source_bytes"], producer_ns=entry["producer_ns"],
                     check_ns=entry["check_ns"], solve_ns=sum(r["elapsed_ns"] for r in rows),
                     solve_work=sum(r["work"] for r in rows),
                     confirmation_ns=sum(r["confirm_ns"] for r in sat),
                     model_ns=sum(r["model_ns"] for r in sat),
                     prepare_ns=entry["producer"]["prepare_ns"], replay_ns=entry["check"]["replay_ns"],
                     scan_ns=entry["check"]["scan_ns"])
        result.update(counts=expected, models={r["name"]: r["point"][1:] for r in sat},
                      confirmations=len(witnessed), sha256=sha256(raw).hexdigest())
    return dict(totals=totals, pairs_with_event=hits, assignments=results)


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2, sort_keys=True))
