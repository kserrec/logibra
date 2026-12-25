"""Follow up Step 40.7's peak memory alert on the partial signed catalog."""
import argparse
import json
import os
from pathlib import Path
import platform
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_report
import capacity
import capacity_report as reader
import delta_report
import report
import run
from common import encode, require

NAMES = ("reference", "control", "indexed", "delta")
SOURCES = ("capacity-memory-protocol.md", "capacity_memory.py", *capacity.SOURCES)


def schedule():
    for order, names in enumerate((NAMES, NAMES[::-1])):
        for group in range(9):
            i = group % len(names)
            for name in names[i:]+names[:i]:
                yield dict(case="people-64", order=order, group=group, build=name, batch=1)


def inputs():
    return (encode(dict(run.fixture("people", 64), batch=1))+"\n").encode()


def sources():
    return {s: run.digest((HERE/s).read_bytes()) for s in SOURCES}


def measure(work, meta, emit):
    builds = {k: meta["builds"][k]["build"] for k in NAMES}
    for name, build in builds.items():
        require(run.digest((work/name/run.PROBE).read_bytes()) == build["executables"][run.PROBE],
                "different probe")
    data = inputs()
    emit(dict(builds=builds, sources=sources(), flags=run.FLAGS, input_sha256=run.digest(data),
              affinity=sorted(os.sched_getaffinity(0)), platform=platform.platform(), load=os.getloadavg(),
              cpu=next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                       if s.startswith("model name")), python=platform.python_version()))
    target = next(s["samples"][0] for s in json.loads(run.committed(
        run.BASE, "bench/compare/results/scale.json"))["series"]
                  if (s["tool"], s["series"], s["n"]) == ("Logibra", "people", 64))
    first = None
    for item in schedule():
        name = item["build"]
        sample, duration, outcome, current = run.observation(work/name, data, "people", 64, target, first)
        if first is None:
            first = current
        peer = "delta" if name == "reference" else "reference"
        run.invoke(work/peer, [run.PROBE, "cross"], data+sample["wire"].encode()+b"\n")
        emit(dict(**item, outcome=outcome, process_ms=duration,
                  **{k: sample[k] for k in ("peak_kib", "live_words", "stages")}))


def summarize(rows):
    header = rows[0]
    report.check_environment(header)
    report.check_load(header)
    baseline = report.baseline()
    # The first recording predates the reader's group-to-pair adapter.
    # Keep its original source hash. All other inputs must match exactly.
    recorded = dict(sources(), **{
        "capacity.py": reader.ORIGINAL_DRIVER,
        "capacity_memory.py": "51fb408450ec56dab778362a41ebc18d72a8e0dcd0b7b1a351c4b28dd2a9a25b"})
    require(header["sources"] in (recorded, sources()) and header["flags"] == run.FLAGS
            and header["input_sha256"] == run.digest(inputs())
            and set(header["builds"]) == set(NAMES), "follow-up metadata")
    for name, build in header["builds"].items():
        report.check_builds([build], [reader.REVISIONS[name]], baseline[1]["builds"][0])
    original = next(r for r in baseline if r.get("case") == "people-64" and "wire_sha256" in r)
    expected = {k: v for k, v in original.items() if k not in ("case", "batch", "input_sha256")}
    groups = [{k: [] for k in NAMES} for _ in range(2)]
    for item, row in zip(schedule(), reader.completed(rows[1:]), strict=True):
        delta_report.check_duration(row)
        # The shared sample validator calls the repetition index "pair".
        require("pair" not in row, "ambiguous order")
        bindings_report.check_sample(dict(row, pair=row["group"]), dict(item, pair=item["group"]), expected)
        values = {k: v for k, v in report.measures(row) if k.endswith(".allocated")}
        groups[item["order"]][item["build"]].append(dict(
            **values, peak_kib=row["peak_kib"], live_words=row["live_words"],
            **{k: row["stages"]["full"][k] for k in ("major_gc", "minor_gc")}))
    results, alerts = [], []
    for order, group in enumerate(groups):
        summary = {name: {k: reader.distribution([v[k] for v in observations])
                          for k in observations[0]} for name, observations in group.items()}
        results.append(summary)
        for name in NAMES[:-1]:
            for key, reference in summary[name].items():
                before, after = reference["median"], summary["delta"][key]["median"]
                if key not in ("major_gc", "minor_gc") and after > 1.05*before:
                    alerts.append([order, name, key, before, after])
    return dict(orders=results, alerts=alerts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--run", action="store_true", help="create a new recording")
    args = parser.parse_args()
    path = args.file.resolve()
    if args.run:
        os.chdir(run.ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            meta = capacity.prepare(work)
            capacity.record(path, lambda emit: measure(work, meta, emit))
    print(json.dumps(summarize(report.read(path)), indent=2))
