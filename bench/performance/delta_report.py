"""Offline checks for the private Step 40.6 incremental support trial."""
from collections import Counter
from itertools import batched
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_report as previous
import delta as d
import joins_report as synchrony
import report
import rule_oracle as oracle
import run
from common import encode, require

DELTA = "f8de67096179e46745a54a10d6645ec0c86e9c57"
STAMP = "09b63fba232daaf49b7e2abdbd5705e5fc92f00057a929a61ace994b195e13f2"


def structural(case):
    """Predict the incremental work on the graph grid with sets.
    The second edge (Direct) is fixed. It arrives in the initial round.
    Later joins therefore use the difference of consecutive Reach sets."""
    kind, width = case.split("-")
    n = int(width)
    direct = {(x, x+1) for x in range(n-1)}
    if kind == "dense":
        direct = {(x, y) for x in range(n) for y in range(n) if x != y}
    elif kind == "cycle":
        direct.add((n-1, 0))
    totals = Counter(scans=0, diagonal=2*n, rows_max=4*n, idle=0,
                     joins=0, probes=0, branches=0, visits=0, reads=0)
    # Two signed directions are needed, each with two width-n arrays.
    # 22 empty table words. Per direction: key 4, bucket 4, record 5,
    # and two array headers, excluding the existing catalog and rules.
    totals["peak"] = 8*(22+2*(15+2*n))

    def walk(values):
        totals["branches"] += 1+2*sum(len({v//size for v in values})
                                      for size in (2, 4, 8, 16, 32, 64))

    reach = set()
    fresh = set()
    first = True
    while True:
        totals["joins"] += 2
        starts = {x for x, _ in direct} if first else set()
        walk(starts)
        for x in starts:
            walk({y for a, y in direct if a == x})
        if first:
            totals.update(visits=len(direct), reads=len(direct), probes=len(starts))
        else:
            totals["idle"] += 1
        # Each two-edge pass reads n full masks, one fresh mask per
        # changed row and a Direct mask per new first-edge match.
        totals["probes"] += n + len({x for x, _ in fresh}) + len(fresh)
        for x in range(n):
            walk({m for a, m in fresh if a == x})
        for _, middle in fresh:
            walk({z for y, z in direct if y == middle})
        joined = {(x, m, z) for x, m in fresh for y, z in direct if m == y}
        totals.update(visits=len(joined), reads=2*len(joined))
        fresh = (direct | {(x, z) for x, _, z in joined}) - reach
        if not fresh:
            break
        reach.update(fresh)
        first = False
    # The initial keys include the n reflexive identities. A single
    # position mask is traversed on insertion of each distinct edge.
    totals["inserts"] = len(direct)+len(reach)
    totals["keys"] = n+totals["inserts"]
    totals["branches"] += 13*totals["inserts"]
    return dict(totals)


def counts(profiles, baseline, expected):
    reference = [r for r in baseline if "profile" in r]
    summary = {}
    ordered = ((name, r) for name in d.NAMES[1:] for r in reference)
    for row, (name, original) in zip(profiles, ordered, strict=True):
        case = original["case"]
        if case == "path-2":
            target = dict(visits=original["visits"], reads=original["parents"],
                          scans=2*original["rounds"], joins=0, probes=0, keys=0, inserts=0,
                          branches=0, diagonal=0, rows_max=0, peak=0)
            if name == "delta":
                target["idle"] = 0
        elif name == "indexed":
            target = synchrony.structural(case)
            target["peak"] = 8*(38+9*target["rows_max"])
        else:
            target = structural(case)
            n = int(case.split("-")[1])
            written = {"path": n-1, "cycle": n, "dense": n*(n-1)}[case.split("-")[0]]
            require(target["joins"] == 2*original["rounds"] and
                    target["visits"]+n+written == expected[case]["steps"], "applications")
        full = dict(case=case, build=name, trial=original["profile"],
                    wire_sha256=expected[case]["wire_sha256"], **target)
        require(set(row) == set(full) and all(type(row[k]) is type(v) and row[k] == v
                                             for k, v in full.items()), "wrong profile "+name+" "+case)
        item = summary.setdefault(case, dict(logical_visits=original["visits"],
                                             rounds=original["rounds"], outcome=expected[case]))
        item[name] = target
    return summary


def check_header(header, rule_header, baseline):
    report.check_environment(header)
    report.check_load(header)
    require(header["strict_v1"] is False and header["parent"] == d.PARENT and
            header["flags"] == run.FLAGS, "private comparison")
    require(header["sources"] == {s: run.digest((HERE/s).read_bytes()) for s in d.SOURCES},
            "different experiment")
    revisions = dict(reference=run.BASE, indexed=synchrony.INDEXED,
                     delta=DELTA, control=synchrony.INDEXED)
    builds = header["builds"]
    require(set(builds) == set(revisions), "missing build")
    for name, commit in revisions.items():
        report.check_builds([builds[name]["build"]], [commit], baseline[1]["builds"][0])
        require(report.hex_id(builds[name]["observer"]), "observer")
    names = ("reference", "delta")
    require(all(header[k] == rule_header[k] for k in ("cpu", "affinity", "platform", "python"))
            and rule_header["candidate_compiler"] == "logibra-sha256:"+STAMP
            and rule_header["builds"] == [builds[n]["build"] for n in names]
            and rule_header["observers"] == [builds[n]["observer"] for n in names],
            "different rule comparison")
    stamp = "logibra-sha256:"+synchrony.STAMP
    checks = dict(
        indexed=dict(compiler=stamp, fingerprint=run.identity.fingerprint(stamp), old_pin="different_build"),
        direct={n: dict(attempts=8753, refusals=8691, partial_db=4893) for n in d.NAMES},
        observed={n: dict(checks=4427, refusals=4388, overflow=2) for n in d.NAMES},
        signature="77ce8b52ab6b60c6ccb8a47ac13c3bdcbe0c70b51c834872b5ffb10928044647")
    require(encode(header["controls"]) == encode(checks), "closure controls")
    for edit, (_, change, target) in zip(header["negative"], d.EDITS, strict=True):
        failure = "observer changed evidence" if isinstance(target, int) else target
        require(edit["restored"] is True and edit["change"] == change
                and encode(edit["target"]) == encode(target)
                and edit["mismatch"] == f'Fatal error: exception Failure("{failure}")', "mutation")


def check_duration(row):
    require(report.number(row["process_ms"], True) and row["process_ms"] <= 12000,
            "child duration")


def grid(records, expected):
    groups = {}
    for row, (_, _, item) in zip(records, d.schedule(), strict=True):
        case = item["case"]
        check_duration(row)
        previous.check_sample(row, item, expected[case])
        groups.setdefault(case, {}).setdefault(item["build"], []).append(dict(report.measures(row)))
    alerts, results = [], {}
    for case, builds in groups.items():
        data = {name: {metric: median(r[metric] for r in group) for metric in group[0]}
                for name, group in builds.items()}
        for k, value in data["indexed"].items():
            if k.endswith(".allocated") or k in ("peak_kib", "live_words"):
                if data["delta"][k] > 1.05*value:
                    alerts.append([case, k, value, data["delta"][k]])
        results[case] = data
    return results, alerts


def grouped(records, expected):
    for row in records:
        check_duration(row)
    return synchrony.grouped(records, expected)


def arrivals(records):
    digest = run.identity.framed(encode({k: v for k, v in r.items() if k != "metrics"})
                                 for r in records)
    require(digest == "b5b6708cff08efece784930929daf9d0bde1714f2a1928c83795974bd66153c7",
            "changed arrival records")
    total = Counter()
    for row, cases in zip(records, batched(d.arrivals(), 16), strict=True):
        predicted = [d.model.predict(c) for c in cases]
        expected = oracle.expected_batch("arrivals", cases, predicted)
        require(all(encode(row[k]) == encode(v) for k, v in expected.items()), "arrival model")
        require(len(row["metrics"]) == 2, "missing side")
        for side in row["metrics"]:
            require(set(side) == {"wall_ms", "cpu_ms", "allocated", "live_words", "peak_kib"}
                    and all(report.number(v, True) for v in side.values())
                    and max(side["wall_ms"], side["cpu_ms"]) <= 12000
                    and type(side["peak_kib"]) is int and side["peak_kib"] <= 768*1024,
                    "arrival measurements")
        total.update({k: row[k] for k in ("count", "work", "proof_bytes", "applications",
                                          "reads", "missing", "rounds")})
        total.update(row["states"])
    return dict(total)


def validate(directory, rows):
    require(len(rows)>2 and rows[-1].get("completed") is True, "incomplete measurements")
    baseline = report.baseline()
    header, end = rows[0], rows[-1]
    report.check_load(end)
    rules = report.read(directory/"rules.jsonl")
    check_header(header, rules[0], baseline)
    require(oracle.summarize(rules)["strict_v1"] is False, "private recording")
    additional = synchrony.extra(report.read(directory/"extra.jsonl"))
    late = arrivals(report.read(directory/"arrivals.jsonl"))
    expected = {r["case"]: {k: v for k, v in r.items()
                            if k not in ("case", "batch", "input_sha256")}
                for r in baseline if "wire_sha256" in r}
    profiles = counts(header["profiles"], baseline, expected)
    boundary = 1+len(list(d.schedule()))
    cases, alerts = grid(rows[1:boundary], expected)
    path = grouped(rows[boundary:-1], expected)
    elapsed = sum(r["process_ms"] for r in rows[1:-1])
    require(report.number(end["seconds"], True) and elapsed <= end["seconds"]*1000 <= 900000,
            "duration")
    return dict(strict_v1=False, extra=additional, arrivals=late, profiles=profiles, grid=cases,
                path8=path, allocation_or_memory_alerts=alerts)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    print(json.dumps(validate(directory, report.read(directory/"samples.jsonl")), indent=2))
