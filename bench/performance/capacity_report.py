"""Validate and summarize the private Step 40.7 recordings without invoking OCaml."""
from collections import Counter
from itertools import batched
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capacity as trial
import capacity_model as cm
import delta_report
import joins_report
import report
import rule_oracle as oracle
import run
from common import encode, require

REVISIONS = dict(reference=run.BASE, control=run.BASE, indexed=joins_report.INDEXED,
                 delta=delta_report.DELTA, original="1aa7ab5881a00b51df17f6e833c0324e84bae420",
                 funded="dd2b1a5492e5742e93d276e84eae49b3c9796ed5")
BASE_STAMP = "3439320ba0b05bd1bad6443c342dcce479f995bf61b8ff5617294b7cb06cbdec"
STAMPS = dict(reference=BASE_STAMP, control=BASE_STAMP, indexed=joins_report.STAMP,
              delta=delta_report.STAMP,
              original="60df76722a86b18add57478ceefe0392350c2c71cf65e046eb106a7a573fb5b1",
              funded="7f8ddc993e3e63684de78db630a1c182f8ac43c96b7001afd8b4913e378d0315")
# Frozen after agreement across both traversals. Include the measured
# index charges and exact refusal locations. No timings in either digest.
DIAGNOSTICS = "26abeb7376e710a7964491b5cff274a01e89eb604d92438ddeae632fc7ecced2"
HOLDOUT = "d4c90b0f423c4ee748f259f3283e8dc1935afc1d5f4c5ba160136c4a81b3c98c"
# The original producer predates the per-run manifest. Preserve the
# exact seven files at 16eb819, including the header and sample times.
ORIGINAL_DRIVER = "0e7e5af748b43d8e1706f3b621ebdc89ab6b7e22d732f7d0b45a9c092f0535c1"
ORIGINAL = dict(
    capacity="7794972798296190b9e602c4e6b4de7643157ca565f33dbbc20a682a5c97c5f8",
    grid="f3bc758968dbfa9da8af1d0c665e68d23b0ed48d6b5a7ee0190c04c5c67618ab",
    paired="36ac7743cf4e4153b3387ed4aa3680be175413c9bdcc41ba4c0a2a8184485e11",
    rules="7c4e3dbbe41ac0be5a60376aab313b9f37431dbc929ddf0a831be41b75ca736c",
    extra="0fddcb6b0ed52011e8fa63f19f4794878dd2b21f72ffeb065830b173574b4acc",
    arrivals="b5a5e32b8cd0f3abeec8c3aafd7f6b40d33980a93bdfee4f3ea89c3452260ff4",
    holdout="0ed6add9ed0aaa01459993740f70003fc35cca3b64503599b28a0fae53e9079b")


def recordings(directory):
    manifest = directory/"recording.json"
    files = {name: (directory/(name+".jsonl")).read_bytes() for name in trial.SERIES}
    header = json.loads(files["capacity"].split(b"\n", 1)[0], object_pairs_hook=report.unique)
    if header["sources"]["capacity.py"] == ORIGINAL_DRIVER:
        require(not manifest.exists(), "unexpected historical manifest")
        expected = ORIGINAL
    else:
        require(manifest.is_file(), "missing collection manifest")
        expected = json.loads(manifest.read_bytes(), object_pairs_hook=report.unique)
    require(expected == {name: run.digest(raw) for name, raw in files.items()},
            "different recording or changed measurements")
    return {name: [json.loads(line, object_pairs_hook=report.unique) for line in raw.splitlines()]
            for name, raw in files.items()}


def physical(kind, n, nodes):
    """Set-based prediction including the switch to a full scan.
    No bit masks or OCaml iteration order are used for answering."""
    shape = cm.bounds(kind, n)
    totals = Counter()
    for key in "scans joins idle visits reads inserts probes keys branches diagonal rows_max peak".split():
        totals[key] = 0
    totals["evidence_nodes"] = min(nodes, cm.NODES)
    if kind not in cm.GRAPHS:
        totals["visits"] = totals["scans"] = shape["visits"]
        totals["reads"] = sum(n-i for i in range(shape["rounds"]))
        return dict(totals)

    direct = {(x, x+1) for x in range(n-1)}
    if kind == "cycle":
        direct.add((n-1, 0))
    elif kind == "dense":
        direct = {(x, y) for x in range(n) for y in range(n) if x != y}
    count = n+len(direct)
    totals.update(keys=count, inserts=len(direct), diagonal=2*n,
                  rows_max=4*n, peak=8*(22+2*(15+2*n)))
    reach, fired = set(), set()

    def walk(values):
        totals["branches"] += 1+2*sum(len({v//size for v in values})
                                      for size in (2, 4, 8, 16, 32, 64))

    fresh = set()
    for turn in range(1, shape["rounds"]+1):
        first = turn == 1
        joined = {(x, m, z) for x, m in reach for y, z in direct if m == y}
        additions = joined - fired
        if count <= 1024:
            totals["joins"] += 2
            starts = {x for x, _ in direct} if first else set()
            walk(starts)
            for x in starts:
                walk({y for a, y in direct if a == x})
            if not first:
                totals["idle"] += 1
            totals["probes"] += len(starts)+n+len({x for x, _ in fresh})+len(fresh)
            for x in range(n):
                walk({m for a, m in fresh if a == x})
            for _, middle in fresh:
                walk({z for y, z in direct if y == middle})
            singles = len(direct) if first else 0
            totals.update(visits=singles+len(additions), reads=singles+2*len(additions))
        else:
            # Previously fired assignments still pay for a visit.
            totals.update(scans=2, visits=n*n+n**3, reads=n*n-len(direct)+2*(n**3-len(fired)))
        heads = sorted(direct) if first else [(x, z) for x, _, z in sorted(additions)]
        fresh = set()
        for head in heads:
            if head not in reach:
                fresh.add(head)
                reach.add(head)
                if count < 1024:
                    totals.update(inserts=1, keys=1)
            count += 1
        fired = joined
        require(bool(fresh) == (turn < shape["rounds"]), "terminal pass")
    require(count == n+len(direct)+shape["applications"], "all applications")
    totals["branches"] += 13*totals["inserts"]
    return dict(totals)


def check_header(header, rule_header, baseline, expected):
    report.check_environment(header)
    report.check_load(header)
    require(header["strict_v1"] is False and header["parent"] == trial.PARENT
            and header["seed"] == trial.SEED and header["flags"] == run.FLAGS
            and report.hex_id(header["profile"]) and header["sqlite"], "private experiment")
    sources = {s: run.digest((HERE/s).read_bytes()) for s in trial.SOURCES}
    if header["sources"]["capacity.py"] == ORIGINAL_DRIVER:
        sources["capacity.py"] = ORIGINAL_DRIVER
    require(header["sources"] == sources, "changed experiment sources")
    require(rule_header["sources"] == {s: run.digest((HERE/s).read_bytes()) for s in oracle.SOURCES},
            "changed rule sources")
    require(all(header[k] == rule_header[k] for k in ("cpu", "platform", "python", "affinity")),
            "different environment")
    builds = header["builds"]
    require(set(builds) == set(REVISIONS), "missing build")
    for name, commit in REVISIONS.items():
        entry = builds[name]
        report.check_builds([entry["build"]], [commit], baseline[1]["builds"][0])
        stamp = "logibra-sha256:"+STAMPS[name]
        require(entry["compiler"] == stamp and entry["fingerprint"] == run.identity.fingerprint(stamp)
                and entry["signature"] == "77ce8b52ab6b60c6ccb8a47ac13c3bdcbe0c70b51c834872b5ffb10928044647"
                and report.hex_id(entry["observer"]) and report.hex_id(entry["client"]), "identity")
    require(rule_header["candidate_compiler"] == builds["delta"]["compiler"]
            and rule_header["builds"] == [builds[n]["build"] for n in trial.STRICT]
            and rule_header["observers"] == [builds[n]["observer"] for n in trial.STRICT],
            "different comparison")
    hashes = {}
    for item, kind in zip(header["anchors"], cm.STARTS, strict=True):
        model, wire = cm.predict(kind, 4, item["model"]["work"]["index"])
        hashes[kind] = model["wire_sha256"]
        target = dict(kind=kind, input_sha256=run.digest(trial.request(kind, 4)), model=model)
        if kind == "dense":
            target.update(rejected={k: run.digest(v) for k, v in trial.mutations(wire)},
                          stale=hashes["cycle"])
        require(encode(item) == encode(target), "small control")
        if kind == "path":
            require(model["wire_sha256"] == expected["path-4"]["wire_sha256"], "frozen control")
    return delta_report.counts(header["profiles"], baseline, expected)


def check_sample(row, model, limit):
    delta_report.check_duration(row)
    require("profile" not in row, "instrumented sample")
    for k in ("peak_kib", "live_words", "index"):
        require(type(row[k]) is int and row[k] > 0, k)
    require(row["peak_kib"] <= 768*1024, "peak memory")
    stages = ["compile", "solve"]
    result = dict(index=model["work"]["index"], bytes=0, wire_sha256=None)
    if limit == cm.STRICT:
        diagnostic = row["diagnostic"]
        require(diagnostic["status"] == "resource_limit"
                and diagnostic["message"] == "Inference search exceeded the 8000000-term-node work limit"
                and model["total"] > limit, "strict refusal")
        result.update(status="refused", diagnostic=diagnostic)
    else:
        require(model["total"] <= limit and model["bytes"] <= cm.BYTES, "capacity bound")
        result.update(work=model["total"], steps=model["steps"], rows=model["shape"]["rows"])
        stages.append("check")
        if model["nodes"] > cm.NODES:
            result.update(status="Evidence node limit exceeded")
        else:
            stages.extend(("export", "replay"))
            result.update(status="complete", bytes=model["bytes"], wire_sha256=model["wire_sha256"])
    actual = trial.outcome(row)
    require(set(actual) == set(result) and all(encode(actual[k]) == encode(v) for k, v in result.items()),
            "capacity outcome")
    require(list(row["stages"]) == stages, "stage order")
    report.check_stages(row["stages"], "capacity", 1, row["process_ms"])
    for k in ("wall_ms", "cpu_ms", "allocated"):
        require(report.number(row[k], True) and
                sum(s[k] for s in row["stages"].values()) <= row[k]+0.01, "stage total")
    require(max(row["wall_ms"], row["cpu_ms"]) <= row["process_ms"], "process total")


def distribution(values):
    return dict(low=min(values), median=median(values), high=max(values))


def summarize(samples):
    fields = [dict(report.measures(s), **{k: s[k] for k in ("wall_ms", "cpu_ms", "allocated")})
              for s in samples]
    return dict(outcome=trial.outcome(samples[0]),
                ranges={k: distribution([s[k] for s in fields]) for k in fields[0]})


def check_sqlite(records, graph):
    require(len(records) == (3 if graph else 0), "SQLite coverage")
    for row in records:
        require(set(row) == {"status", "compile", "first", "warm", "peak_kib", "wall"}
                and row["status"] == "ok" and len(row["warm"]) == 2
                and type(row["peak_kib"]) is int and 0 < row["peak_kib"] <= 768*1024,
                "SQLite projection")
        costs = [row["compile"], row["first"], *row["warm"]]
        require(all(report.number(t, True) for t in costs+[row["wall"]])
                and sum(costs) <= row["wall"] <= 12000, "SQLite timings")


def capacity(records):
    result, stops, diagnostics = {}, [], []
    iterator = iter(records)

    def read():
        row = next(iterator, None)
        require(type(row) is dict, "missing capacity record")
        return row

    for kind, n in cm.STARTS.items():
        while True:
            shape = cm.bounds(kind, n)
            if shape["stops"]:
                stop = read()
                require(encode(stop) == encode(dict(kind=kind, n=n, preflight=shape)), "safety stop")
                stops.append(stop)
                break
            groups = {}
            model, diagnostic = None, None
            for item in trial.schedule(kind, n):
                record = read()
                row = record["sample"]
                require(encode(record) == encode(dict(**item, sample=row)), "capacity order")
                if model is None:
                    model, _ = cm.predict(kind, n, row["index"])
                    diagnostic = row["diagnostic"]
                    diagnostics.append(encode([kind, n, model["work"]["index"], diagnostic]))
                check_sample(row, model, item["limit"])
                if item["limit"] == cm.STRICT:
                    require(encode(diagnostic) == encode(row["diagnostic"]), "different refusal")
                groups.setdefault(item["build"], []).append(row)
            end = read()
            verified = model["nodes"] <= cm.NODES
            audits = dict(funded="audit", reference="strict", delta="strict") if verified else {}
            counters = physical(kind, n, model["nodes"])
            actual = end["profile"]
            require(set(actual) == set(counters) and
                    all(type(actual[k]) is int and actual[k] == v for k, v in counters.items()),
                    "physical traversal "+kind+str(n))
            check_sqlite(end["sqlite"], kind in cm.GRAPHS)
            expected = dict(kind=kind, n=n, input_sha256=run.digest(trial.request(kind, n)),
                            model=model, profile=actual, matrix_sha256=model["matrix_sha256"],
                            verified=verified, audits=audits, sqlite=end["sqlite"])
            require(encode(expected) == encode(end), "capacity checks")
            result[f"{kind}-{n}"] = dict(model=model, profile=counters, verified=verified,
                                          builds={k: summarize(rows) for k, rows in groups.items()})
            if not verified:
                break
            n *= 2
    sentinel = object()
    require(next(iterator, sentinel) is sentinel, "unexpected expansion")
    digest = run.identity.framed(diagnostics)
    require(digest == DIAGNOSTICS, "changed refusal or initial index")
    return result, stops, digest


def holdout(records):
    total = Counter()
    for row, cases in zip(records, batched(trial.holdout(), 8), strict=True):
        predictions = [trial.model.predict(c) for c in cases]
        expected = oracle.expected_batch("holdout", cases, predictions)
        require(all(encode(row[k]) == encode(v) for k, v in expected.items()), "holdout oracle")
        require(len(row["metrics"]) == 2 and all(report.hex_id(row[k]) for k in ("native", "records"))
                and all(type(row[k]) is int and row[k] > 0 for k in ("work", "proof_bytes", "max_work"))
                and row["max_work"] <= cm.STRICT
                and row["max_work"] <= row["work"] <= row["count"]*row["max_work"], "holdout records")
        for side in row["metrics"]:
            require(set(side) == {"wall_ms", "cpu_ms", "allocated", "live_words", "peak_kib"}
                    and all(report.number(v, True) for v in side.values())
                    and max(side["wall_ms"], side["cpu_ms"]) <= 12000
                    and type(side["peak_kib"]) is int and side["peak_kib"] <= 768*1024, "holdout metrics")
        total.update({k: row[k] for k in ("count", "work", "proof_bytes", "applications", "reads", "missing")})
        total.update(row["states"])
    digest = run.identity.framed(encode({k: v for k, v in r.items() if k != "metrics"})
                                 for r in records)
    require(digest == HOLDOUT, "changed holdout observations")
    return dict(total), digest


def check_tail(rows):
    require(len(rows) > 1 and rows[-1].get("completed") is True
            and set(rows[-1]) == {"completed", "load", "seconds"}
            and all({"error", "timeout", "completed"}.isdisjoint(r) for r in rows[:-1]),
            "incomplete comparison")
    report.check_load(rows[-1])


def completed(rows):
    check_tail(rows)
    seconds = rows[-1]["seconds"]
    if "parent" in rows[0]:
        duration = sum(r["sample"]["process_ms"] for r in rows[1:-1] if "sample" in r)
        duration += sum(x["wall"] for r in rows[1:-1] for x in r.get("sqlite", []))
    else:
        duration = sum(r["process_ms"] for r in rows[:-1])
    require(report.number(seconds, True) and duration <= 1000*seconds <= 900000, "comparison duration")
    return rows[:-1]


def reference_alerts(grid):
    alerts = []
    for name, builds in grid.items():
        for key, value in builds["reference"].items():
            if key.endswith(".allocated") or key in ("peak_kib", "live_words"):
                if builds["delta"][key] > 1.05*value:
                    alerts.append([name, key, value, builds["delta"][key]])
    return alerts


def validate(directory):
    require(not (directory/"failure.json").exists(), "failed run")
    baseline = report.baseline()
    expected = {r["case"]: {k: v for k, v in r.items()
                            if k not in ("case", "batch", "input_sha256")}
                for r in baseline if "wire_sha256" in r}
    series = recordings(directory)
    raw = completed(series["capacity"])
    rules = series["rules"]
    check_tail(rules)  # The rule reader totals per-side child metrics.
    profiles = check_header(raw[0], rules[0], baseline, expected)
    require(oracle.summarize(rules)["strict_v1"] is False, "compiler identity")
    extras, arrivals, new = (series[k] for k in ("extra", "arrivals", "holdout"))
    extra = joins_report.extra(extras)
    late = delta_report.arrivals(arrivals)
    unseen, holdout_digest = holdout(new)
    seconds = raw[0]["rule_seconds"]
    children = sum(max(m["cpu_ms"], m["wall_ms"]) for row in extras+arrivals+new for m in row["metrics"])
    require(report.number(seconds, True) and rules[-1]["seconds"]+children/1000 <= seconds <= 900,
            "rule comparison duration")
    cases, stops, diagnostic_digest = capacity(raw[1:])
    grid, alerts = delta_report.grid(completed(series["grid"]), expected)
    cumulative = reference_alerts(grid)
    paired = delta_report.grouped(completed(series["paired"]), expected)
    return dict(strict_v1=False, extra=extra, arrivals=late, holdout=unseen,
                holdout_digest=holdout_digest, diagnostic_digest=diagnostic_digest,
                capacity=cases, stops=stops, profiles=profiles, grid=grid,
                indexed_alerts=alerts, reference_alerts=cumulative, path8=paired)


if __name__ == "__main__":
    print(json.dumps(validate(Path(sys.argv[1])), indent=2))
