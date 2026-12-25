"""Offline checks for the Phase 40 follow-up. No claims about other machines."""
from collections import Counter
from itertools import batched
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import phase40_review as trial
import bindings_report
import capacity_report as verified
import delta_report
import ground_report
import report
import review_memory
import rule_oracle as oracle
import run
from common import encode, require

# Freeze only after observing agreement on both sides of each trial.
TRACE = "46be35d3cb5ce8638443f7c04758b20806599cdfd7b5859d531fe7beb06247c6"
BOUNDARY = "e01d681b22d434e451f56d3cb0ddaf1b10fbc3ee1a7215fd59f1633b1ef65c35"
ORIGINAL_RUN = "e328f607fc77f36f16e07354b79f8987468b92888665f75860b9abed5c8216b5"
ORIGINAL_STUDY = "03ca3415ac7e380eaed9100d98fc8951f69610e7170e476784abe9842938e25b"
# A copy containing any original timed series must retain its original
# metadata. Fresh runs create their own observations and manifests.
ORIGINAL_FILES = {
    "819c8b1b692ecfd0a5d8ccc0b8b9e71a8f53ad4cbb03086e26f9bc84c8947622",
    "4f4b6dc2c7ab14ea383da81ef3c666ba773834d63668743bad8fef4ed15c5b92",
    "c50961f2fb13b6f2fd72f093bd9f60d4ef05025182ad02deede07be1b9eedf41",
    "5359b56e7f8ca41346038fa776426f2da3ac0afc5ef8216a0bb5d2618f627e18",
    "98f4df09ba6f6a85c8853f00f6ba0c94173d0f30a8f504a644e920f923fc129b",
}


def header(meta):
    report.check_environment(meta)
    report.check_load(meta)
    require(meta["parent"] == trial.PARENT and meta["seed"] == trial.SEED and
            meta["strict_v1"] is False and meta["flags"] == run.FLAGS and
            all(type(meta[k]) is str and meta[k] for k in ("cpu", "python")), "review environment")
    sources = {s: run.digest((HERE/s).read_bytes()) for s in trial.SOURCES}
    if meta["sources"]["study.py"] == ORIGINAL_STUDY:
        sources["study.py"] = ORIGINAL_STUDY  # Before the intermediate status check.
    require(meta["sources"] == sources, "changed review source")
    require(run.digest(encode(meta["checks"]).encode()) == BOUNDARY, "closure or session observation")
    require(set(meta["builds"]) == set(meta["layout"]) == set(trial.BUILDS), "build set")
    for name, item in meta["builds"].items():
        revision = verified.REVISIONS["indexed" if name == "control" else name]
        report.check_builds([item["build"]], [revision], report.baseline()[1]["builds"][0])
        layout = meta["layout"][name]
        require(report.hex_id(item["observer"]) and report.hex_id(layout["heap"]) and
                all(type(layout[k]) is int and layout[k]>0 for k in ("text", "data", "bss")), "probe")


def rules(rows):
    verified.check_tail(rows)
    digest = run.identity.framed(encode({k: v for k, v in r.items() if k != "metrics"})
                                 for r in rows[:-1])
    require(digest == TRACE, "different rule observations")
    groups = [(cases, trial.VARIANTS) for cases in batched(trial.generated(), 8)]
    groups.extend(((case,), trial.BUILDS) for case in trial.workloads())
    iterator = iter(rows[3:-1])
    random = Counter()
    workloads = {}
    duration = 0
    for cases, names in groups:
        expected = oracle.expected_batch("review", cases, [trial.model.predict(c) for c in cases])
        first = None
        for name in names:
            row = next(iterator)
            require(row["build"] == name and all(encode(row[k]) == encode(v) for k,v in expected.items()),
                    "independent case model")
            projection = {k:v for k,v in row.items() if k not in ("build", "metrics")}
            if first is None:
                first = projection
            require(projection == first and len(row["metrics"]) == 2, "different results")
            for side in row["metrics"]:
                require(set(side) == {"wall_ms","cpu_ms","allocated","peak_kib","live_words"}
                        and all(report.number(x, True) for x in side.values())
                        and 0 < side["peak_kib"] <= 768*1024
                        and max(side["wall_ms"],side["cpu_ms"]) <= 12000, "rule metrics")
                duration += max(side["wall_ms"],side["cpu_ms"])
        if len(cases) == 1:
            workloads[cases[0].name] = first
        else:
            random.update(first["states"])
            random.update({k:first[k] for k in ("count","reads","missing","applications","proof_bytes")})
    seconds = rows[-1]["seconds"]
    require(report.number(seconds, True) and duration <= 1000*seconds <= 900000, "rule duration")
    return dict(random), workloads


def memory(rows):
    baseline = next(r for r in report.baseline() if r.get("case")=="people-64" and "wire_sha256" in r)
    expected = {k:v for k,v in baseline.items() if k not in ("batch","case","input_sha256")}
    groups = {}
    for item, row in zip(review_memory.schedule(), verified.completed(rows), strict=True):
        copy = dict(row)
        diag = copy.pop("diagnostic")
        bindings_report.check_sample(copy, item, expected)
        delta_report.check_duration(row)
        if item["mode"] == "external":
            high = diag["high"]
            require(set(high) == {"VmHWM","VmRSS","RssAnon","RssFile","RssShmem"}
                    and all(type(x) is int and x>=0 for x in high.values())
                    and high["VmRSS"] == high["RssAnon"]+high["RssFile"]+high["RssShmem"]
                    and 0 < high["VmRSS"] <= high["VmHWM"] <= 768*1024
                    and type(diag["anon_max"]) is int and type(diag["file_max"]) is int
                    and high["RssAnon"] <= diag["anon_max"] <= high["VmRSS"]
                    and high["RssFile"] <= diag["file_max"] <= high["VmRSS"]
                    and type(diag["samples"]) is int and diag["samples"]>0, "resident samples")
            # A maximum above the component at peak needs another sample.
            # Two such maxima can share that sample only if they fit together.
            anon = diag["anon_max"] > high["RssAnon"]
            file = diag["file_max"] > high["RssFile"]
            separate = anon and file and diag["anon_max"] + diag["file_max"] > high["VmRSS"]
            require(diag["samples"] >= 1 + int(anon or file) + int(separate), "resident sample count")
            observed = dict(high, anon_max=diag["anon_max"], file_max=diag["file_max"])
        else:
            require(set(diag) == {"final_words","high_words","chunks"} and
                    all(type(x) is int and x>0 for x in diag.values())
                    and row["live_words"] <= diag["final_words"] <= diag["high_words"], "heap diagnostic")
            observed = diag
        values = dict(observed, live=row["live_words"], peak=row["peak_kib"], **row["stages"]["full"])
        groups.setdefault(row["mode"], {}).setdefault(row["build"], []).append(values)
    return {mode: {name: {k: verified.distribution([r[k] for r in samples]) for k in samples[0]}
                   for name, samples in builds.items()} for mode, builds in groups.items()}


def paired(rows, case, evidence):
    samples = verified.completed(rows)
    groups = {name: [] for name in ("control","indexed","delta")}
    for item, row in zip(trial.ground.schedule(), samples, strict=True):
        name = ("indexed" if item["side"] == 0 else
                {"control":"control", "prototype":"delta"}[item["comparison"]])
        expected = dict(item, case=case, build=name, response_sha256=evidence["response_sha256"])
        require(set(row) == set(expected) | {"process_ms","peak_kib","live_words","stages"}
                and all(encode(row[k]) == encode(v) for k,v in expected.items()), "wrong pair or evidence")
        delta_report.check_duration(row)
        report.check_sample(row, 6, case)
        require(row["peak_kib"] <= 768*1024 and set(row["stages"]) ==
                {"compile","solve","check","export","replay","full"}, "stages or peak")
        # Compare the two builds on the same 72 pairs. Keep calibration
        # launches of the baseline out of its memory medians.
        if name != "indexed" or item["comparison"] == "prototype":
            groups[name].append(dict(report.measures(row)))
    decisions = {k: ground_report.decision(ground_report.pairs(samples, "control", k),
                                            ground_report.pairs(samples, "prototype", k))
                 for k in ground_report.METRICS}
    medians = {name:{k:median(obs[k] for obs in group) for k in group[0]}
               for name,group in groups.items()}
    alerts = [k for k,v in medians["indexed"].items()
              if (k.endswith(".allocated") or k in ("live_words","peak_kib"))
              and medians["delta"][k] > 1.05*v]
    return dict(decisions=decisions, medians=medians, alerts=alerts)


def validate(directory):
    require(not (directory/"failure.json").exists(), "failed review")
    manifest = (directory/"run.json").read_bytes()
    meta = json.loads(manifest, object_pairs_hook=report.unique)
    if (directory.resolve() == HERE/"phase40" or meta["sources"]["study.py"] == ORIGINAL_STUDY
            or ORIGINAL_FILES.intersection(meta["files"].values())):
        require(run.digest(manifest) == ORIGINAL_RUN, "changed archived review manifest")
    header(meta)
    names = ["rules", "memory", *(c.name for c in trial.workloads())]
    require(set(meta["files"]) == {k+".jsonl" for k in names}, "missing review series")

    def read(name):
        file = name+".jsonl"
        data = (directory/file).read_bytes()
        require(run.digest(data) == meta["files"][file], "different review recording")
        return [json.loads(line, object_pairs_hook=report.unique) for line in data.splitlines()]

    generated, cases = rules(read("rules"))
    results = {k: paired(read(k), k, cases[k]) for k in cases}
    return dict(generated=generated, cases=cases, results=results, memory=memory(read("memory")))


if __name__ == "__main__":
    print(json.dumps(validate(Path(sys.argv[1])), indent=2, allow_nan=False))
