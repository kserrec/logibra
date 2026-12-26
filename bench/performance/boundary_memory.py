"""Descriptive batch-length diagnostic. Does not re-score the paired decision."""
import os
from pathlib import Path
import platform
from statistics import median
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boundary_report as reader
from boundary_report import trial, builds, run, report, encode, require

GRID = {"render-large": (1, 2, 4, 8, 16, 32), "render-search": (1, 8, 32, 128, 256, 512),
        "engine-large": (1, 2, 4, 8, 16, 32)}


def schedule():
    for rotation in range(3):
        sides = trial.SIDES[rotation:]+trial.SIDES[:rotation]
        for name, batches in GRID.items():
            for batch in batches:
                for side in sides:
                    yield [rotation, name, batch, side]


def sources():
    return dict(trial.sources(), **{p: run.digest((HERE/p).read_bytes()) for p in
                                    ("boundary-memory-protocol.md", "boundary_memory.py")})


def collect(work, emit, start):
    records = {}
    for side in trial.SIDES:
        root = work/side
        rev = run.BASE if side == "fixed" else builds.PARENT
        meta = run.prepare(root, rev)
        binaries = builds.build(root, side == "trial")
        trial.cases.files(root)
        records[side] = dict(runtime=run.digest((root/builds.SOURCE).read_bytes()),
                             locked=meta["locked"], rev=rev, binaries=binaries)
        print(side, flush=True)
    raw, checks = trial.controls([work/s for s in trial.SIDES])
    require(run.digest(encode(checks).encode()) == reader.CHECKS, "different responses")
    emit(dict(sources=sources(), builds=records, checks=reader.CHECKS, load=list(os.getloadavg()),
              platform=platform.platform(), affinity=sorted(os.sched_getaffinity(0))))
    replies = trial.expected(raw)
    for key in schedule():
        _, name, batch, side = key
        require(monotonic()-start < 900, "comparison deadline")
        root = work/side
        result = (trial.native(root, name, batch, replies[name]) if name in trial.NATIVE else
                  trial.peers.peer(root, name, raw, batch))
        emit(dict(key=key, batch=batch, binary=records[side]["binaries"][trial.binary(name)], **result))
    for side, record in records.items():
        require(all(run.digest((work/side/b).read_bytes()) == v for b, v in record["binaries"].items()),
                "changed executable")


def summarize(rows):
    require(len(rows) > 2 and rows[-1].get("completed") is True, "incomplete diagnostic")
    report.check_observations(rows[:-1])
    header, *samples, end = rows
    report.check_load(header)
    report.check_environment(header)
    report.check_load(end)
    require(header["sources"] == sources() and header["checks"] == reader.CHECKS and
            list(header["builds"]) == list(trial.SIDES) and report.number(end["seconds"], True)
            and end["seconds"] <= 900, "diagnostic inputs")
    archive = HERE/"boundary/samples.jsonl"
    reader.read(archive)
    original = report.read(archive)[1]
    for side, record in header["builds"].items():
        require(all(record[k] == original["builds"][side][k] for k in ("runtime", "rev", "locked"))
                and set(record["binaries"]) == set(builds.BINS)
                and all(map(report.hex_id, record["binaries"].values())), side)
    groups = {}
    for key, sample in zip(schedule(), samples, strict=True):
        _, name, n, side = key
        require(encode(sample["key"]) == encode(key) and type(sample["batch"]) is int
                and sample["batch"] == n and
                sample["binary"] == header["builds"][side]["binaries"][trial.binary(name)], key)
        reader.sample(sample, name, n, original["checks"])
        groups.setdefault((name, n, side), []).append({**sample, **sample.get("stage", {})})
    require(sum(s["process_ms"] for s in samples) <= end["seconds"]*1000, "duration")
    return [dict(case=name, batch=n, side=side,
                 **{k: median(s[k] for s in values)
                    for k in ("peak_kib", "minor_gc", "major_gc", "live_words") if k in values[0]})
            for (name, n, side), values in groups.items()]


def main(path):
    start = monotonic()
    rows = []
    with path.open("x") as stream:
        def emit(row):
            stream.write(encode(row)+"\n")
            stream.flush()
            rows.append(row)
        try:
            with tempfile.TemporaryDirectory(prefix="boundary-memory-") as tmp:
                collect(Path(tmp), emit, start)
                end = run.completion(monotonic()-start)
                summarize(rows+[end])
                emit(end)
        except Exception as error:
            emit(dict(error=str(error)))
            raise


if __name__ == "__main__":
    main(Path(sys.argv[1]))
