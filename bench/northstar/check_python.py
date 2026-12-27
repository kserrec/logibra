"""Fresh decision and row receipt check against a separately supplied assignment.

No imports of the baseline translator, index, search or reason reconstruction.
The later study of complete external evidence checks has a wider remit.
"""

from datetime import date
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys
from types import SimpleNamespace

from check_zen import check_record, require, same
from history_trace import expand
from zen_graph import Source, decode, encode


STATES = ("neither", "support-only", "opposition-only", "both")


def scan_plan(source, flags, dated):
    """Read raw table conditions from the original registered collect documents."""
    stages, roster = [], set(flags)
    for node in source["graph"]["nodes"][1:-1]:
        table = node["content"]
        require(table["hitPolicy"] == "collect" and table["passThrough"] is True,
                "expected collect table")
        rows = []
        for cell in table["rules"]:
            needs, bounds = set(), []
            for col in table["inputs"]:
                key = col["id"]
                text = cell[key]
                if not text:
                    continue
                if text == "true":
                    needs.add(key)
                    if col["field"].startswith("reports."):
                        roster.add(key)
                else:
                    op, value = text.split()
                    require(op in ("<", ">=") and col["field"] in ("day_number", "cents"),
                            "unrecognized guard")
                    bounds.append((col["field"], op, int(value)))
            rows.append(SimpleNamespace(id=cell["_id"], conclusion=cell["result"].strip("'"),
                                        needs=needs, bounds=bounds))
        stages.append(tuple(rows))
    return Source(source["version"], frozenset(roster), tuple(stages), date(2026, 1, 1) if dated else None)


def check_points(job, records):
    d, task, method = job["domain"], job["task"], job["method"]
    points = [r["point"] for r in records]
    if task == "history":
        same(points, d["orders"], "history orders")
        return
    full = (1 << len(d["flags"])) - 1
    days, prices = d["days"], d["prices"]
    for name, day, cents, mask in points:
        require(type(mask) is int and 0 <= mask <= full and day in days, "out-of-domain mask or day")
        if task == "dispatch":
            require(cents is None and name == f"dispatch-{mask}", "dispatch binding")
        else:
            require(type(cents) is int and (0 <= cents <= 10000 if task == "shipping" else cents in prices),
                    "out-of-domain amount")
            same(name, f'{d["id"]}-{day}-{cents}-{mask}', "order binding")
    if method == "property":
        require(1 <= len(points) <= 64, "property sample size")
        return
    masks = range(full + 1)
    if method == "examples":
        days, masks = days[::2], [0, full]
        prices = [0, 2500, 7500, 10000] if task == "shipping" else prices[::2]
    elif task == "shipping":
        # All masks at both interval starts. Check every price guard in
        # both source graphs, including guards on unmatched rows.
        prices = [0, 5000]
        for source in job["sources"]:
            table = source["graph"]["nodes"][1]["content"]
            require(len(source["graph"]["nodes"]) == 3, "unexpected shipping shape")
            for col in table["inputs"]:
                if col["field"] == "cents":
                    for rule in table["rules"]:
                        require(rule[col["id"]] in ("", ">= 5000"), "uncovered price boundary")
    same([p[1:] for p in points], list(product(days, prices, masks)), "coverage or order")


def scan(model, domain, point):
    name, day, cents, mask = point
    flags = set(domain["fixed"])
    for i, key in enumerate(domain["flags"]):
        if mask >> i & 1:
            flags.add(key)
    request = dict(order=name, version=model.version, reports={r: r in flags for r in model.reports})
    if day is not None:
        request.update(day=day, cents=cents)
    context = model.point(request)
    hits = []
    for stage in model.stages:
        results = set()
        for row in stage:
            if row.needs <= flags and all((context[k] < value) == (op == "<")
                                          for k, op, value in row.bounds):
                hits.append(row.id)
                results.add(row.conclusion)
        flags.update(results)
    q = domain["question"]
    state = int(q + ".support" in flags) + 2 * int(q + ".opposition" in flags)
    return request, hits, state


def check(job, result):
    require("failure" not in result, "unfinished method")
    d = job["domain"]
    same(result["assignment"], sha256(encode(job).encode()).hexdigest(), "assignment")
    for key in ("method", "task"):
        same(result[key], job[key], key)
    same(result["id"], d["id"], "pair ID")
    models = [scan_plan(s, d["flags"] + d["fixed"], job["task"] != "dispatch") for s in job["sources"]]
    same(result["versions"], [m.version for m in models], "source versions")
    records = result["records"]
    check_points(job, records)
    indices = sorted(set(result["first"].values()))
    require(all(type(i) is int and 0 <= i < len(records) for i in indices), "witness index")
    same([r["index"] for r in result["replays"]], indices, "missing or duplicated confirmation")
    confirmed = {r["index"]: r["versions"] for r in result["replays"]}
    require(len(result["guards"]) == len(models), "guard roster")
    for index, record in enumerate(records):
        if index in confirmed:
            require(len(confirmed[index]) == len(models), "missing source version")
        for side, (model, item) in enumerate(zip(models, record["outcomes"], strict=True)):
            req, hits, state = scan(model, d, record["point"])
            same(item["rows"], hits, "source rows")
            same(item["state"], state, "signed state")
            same(item["permit"], state == 1, "permission")
            if index in confirmed:
                entry = expand(confirmed[index][side], result["guards"][side])
                check_record(model, job["sources"][side]["graph"], entry, req, set(hits),
                             {d["question"]: STATES[state]})


if __name__ == "__main__":
    check(decode(sys.stdin.buffer.read()), decode(Path(sys.argv[1]).read_bytes()))
