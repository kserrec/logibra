"""Validate 44.1 order, results, provenance and budgets before pairing observations."""
from collections import defaultdict
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import ground_report
import report
import traversal as trial
import traversal_builds as builds
import traversal_cases as cases
from common import encode, require

TIMING = ("wall_ms", "cpu_ms")
METRICS = (*TIMING, "allocated", "peak_kib", "live_words")
ARCHIVE = "30aae4da3203748c645aaf0f8ffe4e796369aeae592a9f8be1be4fca16f0169c"
HEADER = "9554302e21a76824b07effdee090b3c89fb1f4853cc97a09b104dcf1f0bd1e15"
CHECKS = "dc62bac1a81d6e018d17299fc588e7f2349bf23dd127b2f5a38cc4985b5d1258"
ORIGINAL = "1cf499e14dbe70d80fd75c0a9edaeadca7605a4a49f8a1dc3b42920479fd622e"
EDITORS = dict(fixed=ORIGINAL, parent=ORIGINAL,
               count="ea31780b61e8119bd5d60160246a4ccb5d30093b1f601481074e46cc0d3c7826",
               trial="decba5408cad52513cef23c104bcbe7962e7f32a61b73cf86e4c6d15d24a1886",
               trace="7253e0b83f2ed7e352e70f9442d40972766a9c3fb419f672aeec83f8182d766e")


def decisions(rows, names, repeat):
    expected = list(trial.schedule(names, repeat))
    require(len(rows) == len(expected), "missing or extra samples")
    groups = defaultdict(dict)
    for row, key in zip(rows, expected):
        require(encode(row["key"]) == encode(key), "pair order")
        name, _, arm, reverse, pair, side = key
        groups[name, arm, reverse, pair][side] = {**row["stage"], **row}

    def series(name, metric, arm, a, b):
        def value(rev, pair, side):
            return groups[name, arm, rev, pair][side][metric]
        return [[(value(r, p, a), value(r, p, b)) for p in range(9)] for r in (0, 1)]

    return {name: {metric: ground_report.decision(series(name, metric, "control", "fixed", "parent"),
                                                 series(name, metric, "trial", "parent", "trial"))
                   for metric in METRICS} for name in names}


def noisy(initial):
    return [name for name, metrics in initial.items()
            if any(metrics[m]["decision"] == "inconclusive" for m in TIMING)]


def verdict(initial, repeats):
    reasons = []
    for name, metrics in initial.items():
        for metric, entry in metrics.items():
            other = repeats.get(name, {}).get(metric)
            if entry["decision"] == "inconclusive" and other and metric in TIMING:
                entry = other
            if any(v and v["decision"] == "investigate" for v in (entry, other)):
                reasons.append([name, metric, "adverse"])
            elif entry["decision"] == "inconclusive":
                reasons.append([name, metric, "unresolved"])
            elif name in cases.TARGETS and metric in ("wall_ms", "allocated") and (
                    entry["decision"] != "gain" or other and other["decision"] != "gain"):
                reasons.append([name, metric, "target missed"])
    return dict(decision="private" if reasons else "reprofile", blockers=reasons,
                initial=initial, repeats=repeats)


def controls(row, fixtures):
    require(set(row) == {"builds", "checks", "transport"} and
            list(row["builds"]) == list(trial.SIDES), "missing builds")
    reference = report.baseline()
    baseline = dict(reference[2]["controls"])
    baseline.pop("profile_fingerprint")
    for side, record in row["builds"].items():
        counted = side in ("count", "trace")
        require(record["revision"] == (run.BASE if side == "fixed" else builds.PARENT)
                and record["locked"] == reference[1]["builds"][0]["locked"]
                and record["counted"] is counted and record["editor"] == EDITORS[side]
                and set(record["binaries"]) == set(trial.BINS)
                and all(map(report.hex_id, record["binaries"].values())), side)
        if side != "fixed":
            require(record["controls"] == baseline, side)
            private = record["private"]
            if counted:
                require(private["old_pin"] == "different_build"
                        and private["fingerprint"] == run.identity.fingerprint(private["compiler"])
                        and private["fingerprint"] != baseline["fingerprint"], side)
            else:
                require(private is None, "strict identity drift")
        if not counted:
            suites = record["suites"]
            require(type(suites["notation_seed"]) is int and all(
                suites[s].endswith(f": {n} passed, 0 failed")
                for s, n in zip(builds.SUITES, (12, 26, 71, 6, 30))), "suite totals")
    records = row["builds"]
    require(records["count"]["private"] == records["trace"]["private"], "patch assignments")
    require(row["transport"] == dict(
        request="64afa841507f4a78e020c755761af246977c79c3327b4573f62ccf77e992b9e8",
        responses=124, wire="46efae0b8c1a8587bb3297343d788df3c46441247dfba26d6e5f3029e0fea952",
        maps="f206700231ff3af1379e7e43d14c8a8e49ffcdf0c5b2c12780bd7e69ccf1d8ef"),
        "transport or positions")
    require(list(row["checks"]) == list(fixtures), "case list")
    for name, case in fixtures.items():
        entry = row["checks"][name]
        size = sum(len(s.encode()) for s in case["texts"]) + int(name == "invalid")
        require(entry["request"] == run.digest(encode(case).encode()) and entry["size"] == size, name)
        cases.validate(name, case, entry["answer"])
        counts = entry["counts"]
        require(set(counts) == {"count", "trace"} and all(
            type(x) is int and x >= 0 for d in counts.values() for x in d.values()), name)
        if case["action"] in ("hover", "definition") and size >= 1024:
            require(counts["count"]["array_passes"] == 2*size and
                    counts["count"]["decode"] == 2*size + counts["trace"].get("decode", 0) and
                    size <= counts["trace"]["sparse"] <= size+2*127*4, name)
        elif name != "edits":
            require(counts["count"] == counts["trace"], name)
    require(run.digest(encode(row["checks"]).encode()) == CHECKS, "changed answers or counts")


def summary(rows):
    require(len(rows) > 3 and rows[-1].get("completed") is True, "incomplete")
    report.check_observations(rows[:-1])
    header, data, *samples, end = rows
    report.check_load(header)
    report.check_load(end)
    report.check_environment(header)
    require(header["sources"] == trial.sources() and type(header["integrated"]) is bool and
            report.number(end["seconds"], True) and end["seconds"] <= 900, "inputs or time")
    fixtures = cases.fixtures()
    controls(data, fixtures)
    for row in samples:
        name, repeat, _, _, _, side = row["key"]
        require(set(row) == {"key", "batch", "binary", "process_ms", "peak_kib", "live_words", "stage"}
                and row["binary"] == data["builds"][side]["binaries"][builds.CLIENT]
                and repeat in (0, 1) and type(row["batch"]) is int
                and row["batch"] == fixtures[name]["batch"] * (1 if not repeat else 4)
                and all(type(row[m]) is int and row[m] > 0 for m in ("peak_kib", "live_words"))
                and row["peak_kib"] <= 768*1024 and report.number(row["process_ms"], True),
                "sample or executable")
        report.check_stages({"call": row["stage"]}, name, row["batch"], row["process_ms"])
    require(sum(s["process_ms"] for s in samples) <= end["seconds"]*1000, "run duration")
    n = len(list(trial.schedule(fixtures, 0)))
    initial = decisions(samples[:n], fixtures, 0)
    return verdict(initial, decisions(samples[n:], noisy(initial), 1))


def read(path):
    rows = report.read(path)
    require(rows, "empty recording")
    canonical = json.dumps(rows[0], sort_keys=True, separators=(",", ":")).encode()
    if run.digest(canonical) == HEADER or path.resolve() == HERE/"traversal/samples.jsonl":
        require(run.digest(path.read_bytes()) == ARCHIVE, "changed recording")
    return summary(rows)


if __name__ == "__main__":
    print(encode(read(Path(sys.argv[1]))))
