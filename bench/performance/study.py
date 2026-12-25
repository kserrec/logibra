"""Step 40.1 review. A separate study, never mixed into the original grid."""
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
from statistics import mean, median
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import report
from common import encode, require

GRAPHS = ("path", "cycle", "dense")
BATCHES = {"path-2": (32, 256), "path-8": (1, 6), "dense-8": (1, 6)}
REVIEW_PROBE = "c2c8f3d597851cc4bb37984fd49d00a932359d18de65d895ab16101a5bd2ff66"


def schedule(blocked):
    if blocked:
        for reverse in (0, 1):
            for pair in range(9):
                swap = (pair + reverse) % 2
                for index, side in enumerate((0, 1, 1, 0, 1, 0, 0, 1)):
                    yield "path-8", reverse, pair, 6, side ^ swap, {"subpair": index//2}
        return
    for case, sizes in BATCHES.items():
        for reverse in (0, 1):
            for pair in range(9):
                swap = (pair + reverse) % 2
                for batch in sizes[::-1] if swap else sizes:
                    for side in (swap, 1-swap):
                        yield case, reverse, pair, batch, side, {}


def study(roots, emit, blocked):
    outcomes = {r["case"]: r for r in report.baseline() if "wire_sha256" in r}
    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    targets = {(r["series"], r["n"]): r["samples"][0]
               for r in history["series"] if r["tool"] == "Logibra"}
    expected = {}
    for kind in (() if blocked else GRAPHS):
        case = kind + "-8"
        data = (encode(run.fixture(kind, 8)) + "\n").encode()
        for i in range(3):
            out, _ = run.invoke(roots[0], [run.PROBE, "allocation"], data)
            obj = json.loads(out)
            answer = obj.pop("result"), obj.pop("wire")
            require(expected.setdefault(case, answer) == answer, case)
            run.invoke(roots[1], [run.PROBE, "cross"], data + answer[1].encode() + b"\n")
            emit(dict(case=case, profile=i, wire_sha256=run.digest(answer[1].encode()), **obj))
    for case, reverse, pair, batch, side, extra in schedule(blocked):
        kind, size = case.split("-")
        n = int(size)
        data = (encode(dict(run.fixture(kind, n), batch=batch)) + "\n").encode()
        out, _ = run.invoke(roots[side], [run.PROBE, "sample"], data)
        row = json.loads(out)
        actual = run.validate(kind, n, targets[kind, n], row)
        require(all(v == outcomes[case][k] for k, v in actual.items()), "changed calibration result")
        identity = row["result"], row["wire"]
        require(expected.setdefault(case, identity) == identity, case)
        emit(dict(case=case, series=reverse, pair=pair, batch=batch, side=side,
                  solve=row["stages"]["solve"], full=row["stages"]["full"],
                  wire_sha256=run.digest(row["wire"].encode()), **extra))


def run_study(path, blocked=False):
    os.chdir(run.ROOT)
    with path.open("x") as log, tempfile.TemporaryDirectory() as tmp:
        def emit(data):
            print(encode(data), file=log, flush=True)

        try:
            roots = [Path(tmp)/name for name in ("reference", "candidate")]
            builds = [run.prepare(root, run.BASE) for root in roots]
            emit(dict(builds=builds, load=os.getloadavg(), platform=platform.platform(),
                      affinity=sorted(os.sched_getaffinity(0)), flags=run.FLAGS,
                      probe=run.digest((HERE/"probe.ml").read_bytes())))
            start = monotonic()

            def sample(data):
                emit(data)
                require(monotonic()-start < 900, "study cap")

            study(roots, sample, blocked)
            final = run.completion(monotonic()-start)
            summarize(report.read(path) + [final], blocked)
            emit(final)
        except Exception as exc:
            emit(dict(completed=False, error=str(exc)[:1000]))
            raise


def calibration(series):
    # Each distribution has exactly nine pairs, never a pool of subpairs.
    bands = []
    for values in series:
        require(len(values) == 9, "missing pair")
        changes = sorted(abs(b-a)/a for a, b in values if a)
        require(len(changes) == 9, "undefined relative deviation")
        bands.append(dict(median=median(changes), eighth=changes[7]))
    require(len(bands) == 2, "need both launch orders")
    noise = max(item["eighth"] for item in bands)
    return dict(series=bands, noise=noise, margin=max(.05, noise) if noise <= .10 else None)


def summarize(rows, blocked):
    frozen = report.baseline()
    report.check_observations(rows[:-1])
    cases = {r["case"]: r["wire_sha256"] for r in frozen if "wire_sha256" in r}
    header, end = rows[0], rows[-1]
    report.check_load(header)
    report.check_load(end)
    report.check_builds(header["builds"], [run.BASE]*2, frozen[1]["builds"][0])
    report.check_environment(header)
    require(header["flags"] == run.FLAGS and
            header["probe"] in (REVIEW_PROBE, run.digest((HERE/"probe.ml").read_bytes())),
            "study build")
    require(end["completed"] is True and report.number(end["seconds"], True)
            and end["seconds"] <= 900, "incomplete study")
    result = {}
    samples = rows[1:-1]
    if not blocked:
        fractions = {}
        for kind in GRAPHS:
            case = kind + "-8"
            runs = samples[:3]
            samples = samples[3:]
            for i, row in enumerate(runs):
                require(type(row["profile"]) is int and row["profile"] == i and row["case"] == case and
                        row["wire_sha256"] == cases[case], "allocation order or proof")
                require(all(type(row[k]) is int for k in ("unknown", "render", "words")) and
                        0 <= row["render"] <= row["words"] and row["words"] >= 5000
                        and row["unknown"] == 0, "unusable allocation sample")
            fractions[case] = median(r["render"]/r["words"] for r in runs)
        result["render_share"] = fractions

    pairs = {}
    elapsed_ms = cpu_ms = 0
    for row, (case, series, pair, batch, side, extra) in zip(samples, schedule(blocked), strict=True):
        expected = dict(case=case, series=series, pair=pair, batch=batch, side=side,
                        wire_sha256=cases[case], **extra)
        require(all(type(row[k]) is type(v) and row[k] == v for k, v in expected.items()),
                "wrong calibration order or proof")
        stages = {k: row[k] for k in ("solve", "full")}
        report.check_stages(stages, f"{case} series {series} pair {pair}", batch)
        for stage in stages:
            elapsed_ms += batch * row[stage]["wall_ms"]
            cpu_ms += batch * row[stage]["cpu_ms"]
            for metric in ("wall_ms", "cpu_ms", "allocated"):
                name = ".".join((case, str(batch), stage, metric))
                values = pairs.setdefault(name, {})
                values.setdefault((series, pair, side), []).append(row[stage][metric])
    require(max(elapsed_ms, cpu_ms) <= 1000 * end["seconds"], "impossible study duration")
    for name, values in pairs.items():
        result[name] = calibration([[
            [mean(values[s, i, side]) for side in (0, 1)] for i in range(9)] for s in (0, 1)])
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--blocks", action="store_true")
    parser.add_argument("--measure", action="store_true", help="create a fresh recording")
    args = parser.parse_args()
    path = args.path.resolve()
    if args.measure:
        run_study(path, args.blocks)
    print(json.dumps(summarize(report.read(path), args.blocks), indent=2, allow_nan=False))
