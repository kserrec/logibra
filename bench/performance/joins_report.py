"""Offline validation of the private Step 40.5 records."""
from collections import Counter
from itertools import batched
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_report as previous
import ground
import ground_report as paired
import joins as j
import report
import rule_oracle as oracle
import run
from common import encode, require

INDEXED = "55036b378764627289ddc4d16b5432b8afb6affa"
STAMP = "6aa83bb73a1ac2ff9278ef31858664f4fbebdeb9e095d079215264cbaeadfcc2"
EXTRA = "06bea8548a26877dbed33c93654db3e02fe3ba90bc6091b73a530c3dcfa3a587"


def check_header(header, rule_header, baseline):
    report.check_environment(header)
    report.check_load(header)
    require(header["strict_v1"] is False and header["parent"] == j.PARENT and
            header["flags"] == run.FLAGS, "private comparison")
    require(header["sources"] == {s: run.digest((HERE/s).read_bytes()) for s in j.SOURCES},
            "different join experiment")
    combined = previous.REVISIONS["combined"]
    revisions = dict(reference=run.BASE, indexed=INDEXED, combined=combined, control=combined)
    builds = header["builds"]
    require(set(builds) == set(revisions), "missing build")
    for name, commit in revisions.items():
        report.check_builds([builds[name]["build"]], [commit], baseline[1]["builds"][0])
        require(report.hex_id(builds[name]["observer"]), "observer")
    require(all(header[k] == rule_header[k] for k in ("cpu", "affinity", "platform", "python"))
            and rule_header["candidate_compiler"] == "logibra-sha256:"+STAMP
            and rule_header["builds"] == [builds[n]["build"] for n in ("reference", "indexed")]
            and rule_header["observers"] == [builds[n]["observer"] for n in ("reference", "indexed")],
            "different rule comparison")
    c = header["controls"]
    stamp = "logibra-sha256:"+previous.STAMPS["combined"]
    require(c["combined"] == dict(old_pin="different_build", compiler=stamp,
                                  fingerprint=run.identity.fingerprint(stamp)), "control compiler")
    require(c["signature"] == "77ce8b52ab6b60c6ccb8a47ac13c3bdcbe0c70b51c834872b5ffb10928044647"
            and c["observed"] == dict(checks=4427, refusals=4388, overflow=2)
            and c["direct"] == {name: dict(attempts=8753, refusals=8691, partial_db=4893)
                                for name in j.NAMES}, "closure checks")
    failures = [
        ("p.symbol,true,reverse,x", "sign proof at 8000000"),
        ("walk (bits lsr half) (start+half) half; walk (bits land ((1 lsl half)-1)) start half",
         "order proof at 8000000"),
        ("(ignore old; 1 lsl i)", "alias proof at 8000000"),
        ("pay budget (t.due+1);", "sign work at 8000000"),
        ("true", "sign failure at 2890"),
    ]
    for edit, (change, failure) in zip(header["negative"], failures, strict=True):
        require(edit["restored"] is True and edit["change"] == change
                and f'Failure("{failure}")' in edit["mismatch"], "mutation")


def extra(records):
    digest = run.identity.framed(encode({k: v for k, v in r.items() if k != "metrics"})
                                 for r in records)
    require(digest == EXTRA, "changed additional observations")
    total = Counter()
    for row, cases in zip(records, batched(j.extra_cases(), 16), strict=True):
        require(row["inputs"] == run.identity.framed(encode(c.request()) for c in cases),
                "different extra requests")
        require(len(row["metrics"]) == 2, "missing measurements")
        for side in row["metrics"]:
            require(set(side) == {"wall_ms", "cpu_ms", "allocated", "live_words", "peak_kib"}
                    and all(report.number(v, True) for v in side.values())
                    and max(side["wall_ms"], side["cpu_ms"]) <= 12000
                    and type(side["peak_kib"]) is int and side["peak_kib"] <= 768*1024,
                    "additional measurements")
        total.update({k: row[k] for k in ("count", "work", "proof_bytes", "applications", "reads")})
        total.update(row["states"])
    return dict(total)


def structural(case):
    """An independent graph calculation, including index construction.
    No query, commit-time checks or replay in these solve counters."""
    kind, width = case.split("-")
    n = int(width)
    direct = {(x, x+1) for x in range(n-1)}
    if kind == "dense":
        direct = {(x,y) for x in range(n) for y in range(n) if x != y}
    elif kind == "cycle":
        direct.add((n-1, 0))
    reach = set()
    totals = Counter(scans=0, diagonal=2*n)

    def degrees(edges):
        return len({x for x, _ in edges})+len({y for _, y in edges})

    def probe(edges, left):
        # Every probe visits the root. Each occupied internal node
        # visits both children. Count distinct occupied ranges per level.
        right = {y for x, y in edges if x == left}
        totals["probes"] += 1
        totals["branches"] += 1+2*sum(len({v//size for v in right})
                                      for size in (2,4,8,16,32,64))

    while True:
        totals.update(joins=2, keys=n+len(direct)+len(reach), inserts=2*(len(direct)+len(reach)))
        totals["rows_max"] = max(totals["rows_max"], degrees(direct)+degrees(reach))
        for i in range(n):
            probe(direct, i)
            probe(reach, i)
        for _, middle in reach:
            probe(direct, middle)
        joined = {(x, m, z) for x, m in reach for y, z in direct if m == y}
        totals["visits"] += len(direct)+len(joined)
        more = direct | {(x,z) for x, _, z in joined}
        if more <= reach:
            # Only newly applied instances read parents. The final join
            # contains every previously supported triple.
            totals["reads"] = len(direct)+2*len(joined)
            return dict(totals)
        reach.update(more)


def counts(profiles, baseline, expected):
    reference = [row for row in baseline if "profile" in row]
    summary = {}
    for row, (name, original) in zip(profiles, ((name, r) for name in j.NAMES[1:] for r in reference),
                                     strict=True):
        case = original["case"]
        indexed = name == "indexed" and case != "path-2"
        target = structural(case) if indexed else dict(
            visits=original["visits"], reads=original["parents"], scans=2*original["rounds"],
            joins=0, probes=0, keys=0, inserts=0, branches=0, diagonal=0, rows_max=0)
        peak = row["peak"]
        # Locked OCaml 4.14.5, 64-bit, no resize on these grids. The
        # empty table has 38 words. Each row adds a 4-field key and
        # 3-field bucket plus their headers. Its payloads are immediate
        # or reachable from the source keys and catalog already.
        require(target["rows_max"] <= 32, "profile exceeds measured layout")
        size = 8*(38+9*target["rows_max"]) if indexed else 0
        require(type(peak) is int and peak == size, "snapshot size")
        full = dict(case=case, build=name, trial=original["profile"], peak=peak,
                    wire_sha256=expected[case]["wire_sha256"], **target)
        require(set(row) == set(full) and all(type(row[k]) is type(v) and row[k] == v
                                             for k, v in full.items()), "wrong profile "+case)
        data = summary.setdefault(case, {})
        require(data.setdefault(name, dict(peak=peak, **target))["peak"] == peak,
                "snapshot size changed across repeats")
    return summary

def grid(records, expected):
    groups = {}
    for row, (_, _, item) in zip(records, j.schedule(), strict=True):
        case = item["case"]
        previous.check_sample(row, item, expected[case])
        groups.setdefault(case, {}).setdefault(item["build"], []).append(dict(report.measures(row)))
    alerts = []
    results = {}
    for case, builds in groups.items():
        data = {name: {metric: median(r[metric] for r in group) for metric in group[0]}
                for name, group in builds.items()}
        for k, value in data["combined"].items():
            if k.endswith(".allocated") or k in ("peak_kib", "live_words"):
                if data["indexed"][k] > 1.05*value:
                    alerts.append([case, k, value, data["indexed"][k]])
        results[case] = data
    return results, alerts


def grouped(samples, expected):
    for row, item in zip(samples, ground.schedule(), strict=True):
        previous.check_sample(row, item, expected["path-8"])
    return {m: paired.decision(paired.pairs(samples, "control", m),
                               paired.pairs(samples, "prototype", m)) for m in paired.METRICS}


def validate(directory, rows):
    require(len(rows)>2 and rows[-1].get("completed") is True, "incomplete measurements")
    baseline = report.baseline()
    header, end = rows[0], rows[-1]
    report.check_load(end)
    rules = report.read(directory/"rules.jsonl")
    check_header(header, rules[0], baseline)
    require(oracle.summarize(rules)["strict_v1"] is False, "indexed recording")
    additional = extra(report.read(directory/"extra.jsonl"))
    expected = {r["case"]: {k: v for k, v in r.items()
                            if k not in ("case", "batch", "input_sha256")}
                for r in baseline if "wire_sha256" in r}
    profiles = counts(header["profiles"], baseline, expected)
    boundary = 1+len(list(j.schedule()))
    cases, alerts = grid(rows[1:boundary], expected)
    path = grouped(rows[boundary:-1], expected)
    elapsed = sum(r["process_ms"] for r in rows[1:-1])
    require(report.number(end["seconds"], True) and elapsed <= end["seconds"]*1000 <= 900000,
            "duration")
    return dict(strict_v1=False, extra=additional, profiles=profiles, grid=cases,
                path8=path, allocation_or_memory_alerts=alerts)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    print(json.dumps(validate(directory, report.read(directory/"samples.jsonl")), indent=2))
