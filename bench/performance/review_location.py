"""Relocate identical catalog probes. See phase40-location-protocol.md."""
from pathlib import Path
import json
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_report
import capacity
import capacity_report
import delta
import delta_report
import report
import run
from common import encode, require

LENGTHS = (24, 33, 45, 64, 128, 256)


def schedule():
    orders = (LENGTHS, LENGTHS[::-1], (45, 256, 33, 128, 24, 64))
    for trial, order in enumerate(orders):
        for i, length in enumerate(order):
            names = ("indexed", "delta")
            for name in names[::-1] if (i+trial)%2 else names:
                yield dict(case="people-64", batch=1, build=name, length=length, pair=trial)


def collect(work, meta, emit, prefix=None):
    raw = (encode(dict(run.fixture("people", 64), batch=1))+"\n").encode()
    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    target = next(r["samples"][0] for r in history["series"]
                  if (r["series"], r["n"], r["tool"]) == ("people", 64, "Logibra"))
    emit(dict(prefix=prefix, builds={k:meta[k]["build"] for k in ("indexed","delta")},
              sources={s:run.digest((HERE/s).read_bytes()) for s in
                       ("phase40-location-protocol.md","review_location.py","probe.ml")}))
    first = None
    for index, item in enumerate(schedule()):
        if index == 0 and prefix is not None:
            continue
        # Dune executables are read-only. Never reuse a destination.
        with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
            name, n = item["build"], item["length"]
            root = Path(tmp)/("x"*(n-len(tmp)-1))
            require(len(bytes(root)) == n, "unexpected root length")
            path = root/run.PROBE
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(work/name/run.PROBE, path)
            digest = run.digest(path.read_bytes())
            require(digest == meta[name]["build"]["executables"][run.PROBE], "probe copy")
            sample, ms, outcome, current = run.observation(root, raw, "people", 64, target, first)
            if first is None:
                first = current
            emit(dict(**item, probe=digest, outcome=outcome, process_ms=ms,
                      **{k:sample[k] for k in ("peak_kib","live_words","stages")}))


def summarize(rows, prefix=None):
    header = rows[0]
    require(set(header) == {"prefix","builds","sources"} and set(header["builds"]) == {"indexed","delta"},
            "location header")
    report.check_load(rows[-1])
    sources = {s:run.digest((HERE/s).read_bytes()) for s in
               ("phase40-location-protocol.md","review_location.py","probe.ml")}
    if header["prefix"] is not None:
        # The saved continuation predates the stricter header check.
        sources["review_location.py"] = "d31d09b71c5f734066d3ec6ff5afb1ba4c0178ef82439036f503bc2c5baf1a62"
    require(header["sources"] == sources, "changed location trial")
    baseline = report.baseline()
    for name in ("indexed", "delta"):
        report.check_builds([header["builds"][name]], [capacity_report.REVISIONS[name]],
                            baseline[1]["builds"][0])
    catalog = next(r for r in baseline if r.get("case")=="people-64" and "wire_sha256" in r)
    expected = {k:v for k,v in catalog.items() if k not in ("case", "batch", "input_sha256")}
    samples = capacity_report.completed(rows[1:])
    if header["prefix"] is not None:
        # The original second executable could not be copied. Keep the
        # one successful child and the failed setup as separate evidence.
        require(prefix is not None and run.digest(prefix) == header["prefix"] ==
                "d644dc9d9ed0de7276ecca76e5394c15223be5522524b824dac68f9a1e7ead5e",
                "missing initial observation")
        start, first, failure = map(json.loads, prefix.splitlines())
        require(start["builds"] == header["builds"] and failure["completed"] is False,
                "changed relocation preflight")
        samples = [first, *samples]
    results = {}
    for item, sample in zip(schedule(), samples, strict=True):
        name = item["build"]
        digest = header["builds"][name]["executables"][run.PROBE]
        delta_report.check_duration(sample)
        bindings_report.check_sample(sample, dict(item, probe=digest), expected)
        full = sample["stages"]["full"]
        results.setdefault(name, {}).setdefault(item["length"], []).append(
            [sample["peak_kib"], sample["live_words"], full["allocated"], full["major_gc"], full["minor_gc"]])
    return results


if __name__ == "__main__":
    path = Path(sys.argv[1]).resolve()
    if sys.argv[2:] == ["--run"]:
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            builds = delta.prepare(work)
            capacity.record(path, lambda emit: collect(work, builds, emit))
    rows = report.read(path)
    previous = path.with_name("location-stop.jsonl").read_bytes() if rows[0]["prefix"] else None
    print(json.dumps(summarize(rows, previous), indent=2))
