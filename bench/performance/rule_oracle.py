"""Step 40.3. Cross-check native rule traversal against the frozen model."""
import json
import os
from pathlib import Path
from itertools import batched, groupby
import platform
from statistics import median
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import report
import ground
import rule_model as model
from identity import framed
from common import encode, require

PARENT = "0a282d596bf37b5a52fde7972fff4d00305b9741"
PROBE = "_build/default/observer/rule_probe.exe"
# Two builds of each comparison agreed before freezing. Includes inputs,
# predicted traces, native results, proof bytes and work. Excludes timings.
FROZEN = "d607aa22972f9dcc1fe1349a19a8d2b15ecf097ce5b15d2de2d85e2495e37f81"
SOURCES = ("rule_model.py", "rule_probe.ml", "rule-protocol.md",
           "rule_oracle.py", "run.py", "identity.py", "probe.ml")


def link(root):
    client = root/"observer"
    client.mkdir(exist_ok=True)
    (client/"rule_probe.ml").write_bytes((HERE/"rule_probe.ml").read_bytes())
    (client/"dune").write_text("(executable (name rule_probe) (libraries tfl yojson unix))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "observer/rule_probe.exe"],
                   cwd=root, check=True, timeout=600)
    return run.digest((root/PROBE).read_bytes())


def invoke(root, mode, requests):
    require(1 <= len(requests) <= 16, "batch size")
    data = "".join(encode(r)+"\n" for r in requests).encode()
    out, _ = run.invoke(root, [PROBE, mode], data)
    rows = [json.loads(line, object_pairs_hook=report.unique) for line in out.splitlines()]
    require(len(rows) == len(requests), "incomplete batch")
    return rows


class Mismatch(ValueError):
    def __init__(self, case, field, actual, expected):
        self.case = case
        self.field = field
        # Keep the smallest distinct prefix within the failing projection.
        path = field
        while isinstance(actual, list) and isinstance(expected, list):
            for i, (a, b) in enumerate(zip(actual, expected)):
                if encode(a) != encode(b):
                    actual, expected = a, b
                    path += f"[{i}]"
                    break
            else:
                actual, expected = len(actual), len(expected)
                path += ".length"
                break
        super().__init__(f"{case} {path}: {encode(actual)[:180]} expected {encode(expected)[:180]}")


def compare(case, row, prediction):
    for key, value in prediction.items():
        actual = row["work"]-row["index"] if key == "after_index" else row[key]
        if encode(actual) != encode(value):
            raise Mismatch(case.name, key, actual, value)
    work = row["work"]
    expected = ["resource_limit", f"Inference search exceeded the {work-1}-term-node work limit",
                "rules", None, None, None, None]
    if row["below"] != expected:
        raise Mismatch(case.name, "below", row["below"], expected)


def batches():
    for family, group in groupby(model.fixtures(), key=lambda case: case.family):
        for cases in batched(group, 16):
            yield family, cases


def expected_batch(family, cases, predictions):
    reads = [read for p in predictions for _, _, _, events in p["passes"] for read in events]
    states = [r[-1] for p in predictions for r in p["rows"]]
    return dict(family=family, first=cases[0].name, last=cases[-1].name, count=len(cases),
                inputs=framed(encode(c.request()) for c in cases),
                model=framed(encode(p) for p in predictions),
                applications=sum(s[2][0] == "applied" for p in predictions for s in p["steps"]),
                rounds=sum(len(p["passes"])//len(c.rules) for c, p in zip(cases, predictions)),
                reads=len(reads), missing=sum(r[1] is None for r in reads),
                states={name: states.count(name) for name in
                        ("supported-only", "opposed-only", "both", "neither")})


def metrics(rows):
    wall, cpu, allocated, live, peak = zip(*(r.pop("metrics") for r in rows))
    return dict(wall_ms=sum(wall), cpu_ms=sum(cpu), allocated=sum(allocated),
                live_words=median(live), peak_kib=max(peak))


def compare_batch(roots, family, cases):
    inputs = [c.request() for c in cases]
    expected = [model.predict(c) for c in cases]
    observations = []
    measured = []
    for root in roots:
        rows = invoke(root, "solve", inputs)
        for c, row, p in zip(cases, rows, expected, strict=True):
            compare(c, row, p)
        measured.append(metrics(rows))
        observations.append(rows)
    left, right = observations
    for c, a, b in zip(cases, left, right, strict=True):
        if encode(a) != encode(b):
            for k in a:
                if encode(a[k]) != encode(b[k]):
                    raise Mismatch(c.name, k, b[k], a[k])
            raise ValueError(c.name+" native layout")
    for root, records in zip(roots, reversed(observations)):
        messages = [dict(request, wire=row["wire"]) for request, row in zip(inputs, records)]
        require(all(v is True for v in invoke(root, "cross", messages)), "cross replay")
    return dict(expected_batch(family, cases, expected),
                work=sum(r["work"] for r in left), max_work=max(r["work"] for r in left),
                proof_bytes=sum(len(r["wire"].encode()) for r in left),
                records=framed(r["wire"] for r in left),
                native=framed(encode(r) for r in left), metrics=measured)


# Tiny inputs run in this order. The changed producer and its own verifier
# can agree on the wrong answer. Require the independent model to object.
CONTROLS = [
    ("support.ml", "id::_ -> Some id", "ids -> Some (List.hd (List.rev ids))",
     "twins", "steps"),
    ("support.ml", "observe key parent;", "if Option.is_some parent then observe key parent;",
     "missing", "passes"),
    ("support.ml", "List.rev !batch", "!batch", "order", "steps"),
    ("support.ml", "{round;rule_id=rule.id;", "{round=round+1;rule_id=rule.id;",
     "twins", "steps"),
    ("rule_engine.ml", "let price = 128 +", "let price = 129 +", "missing", "passes"),
]


def mutations(root):
    cases = list(model.witnesses())
    predictions = [model.predict(c) for c in cases]

    def check():
        rows = invoke(root, "solve", [c.request() for c in cases])
        for c, row, expected in zip(cases, rows, predictions, strict=True):
            compare(c, row, expected)

    check()
    for filename, original, change, witness, field in CONTROLS:
        path = root/"lib/tfl"/filename
        source = path.read_bytes()
        require(source.count(original.encode()) == 1, original)
        try:
            path.write_bytes(source.replace(original.encode(), change.encode()))
            link(root)
            try:
                check()
            except Mismatch as error:
                require((error.case, error.field) == (witness, field), str(error))
                difference = str(error)
            else:
                raise ValueError("missed mutation: "+change)
        finally:
            path.write_bytes(source)
            link(root)
        check()
        yield dict(change=change, mismatch=difference, restored=True)


def setup(root, commit):
    meta = run.prepare(root, commit)
    return meta, link(root)


def compare_builds(path, roots, builds, observers, private):
    with path.open("x") as output:
        def emit(row):
            print(encode(row), file=output, flush=True)

        try:
            require(builds[0]["locked"] == builds[1]["locked"], "different locks")
            controls, difference = run.check_processes(roots, private)
            emit(dict(builds=builds, observers=observers, flags=run.FLAGS,
                      candidate_compiler=run.identity.compiler(roots[1], builds[1]["locked"]),
                      controls=controls, difference=difference, strict_v1=not private,
                      platform=platform.platform(), python=platform.python_version(),
                      affinity=sorted(os.sched_getaffinity(0)), load=os.getloadavg(),
                      cpu=next(line.split(":", 1)[1].strip() for line in
                               Path("/proc/cpuinfo").read_text().splitlines()
                               if line.startswith("model name")),
                      sources={s: run.digest((HERE/s).read_bytes()) for s in SOURCES}))
            start = monotonic()
            for family, cases in batches():
                result = compare_batch(roots, family, cases)
                emit(result)
                require(monotonic()-start < 900, "comparison time cap")
            final = run.completion(monotonic()-start)
            summarize(report.read(path)+[final])
            emit(final)
        except Exception as exc:
            emit(dict(completed=False, error=str(exc)[:1000],
                      timeout=isinstance(exc, subprocess.TimeoutExpired)))
            raise


def summarize(rows):
    require(len(rows) >= 3 and all(type(row) is dict for row in rows), "missing records")
    frozen = report.baseline()
    header, end = rows[0], rows[-1]
    require(end.get("completed") is True and report.number(end["seconds"], True)
            and end["seconds"] <= 900, "incomplete rule comparison")
    report.check_environment(header)
    report.check_load(header)
    report.check_load(end)
    require(set(header["sources"]) == set(SOURCES) and all(map(report.hex_id, header["sources"].values()))
            and all(type(header[k]) is str and header[k] for k in ("cpu", "python")),
            "missing source or host metadata")
    candidate = header["builds"][1]["commit"]
    report.check_builds(header["builds"], [run.BASE, candidate], frozen[1]["builds"][0])
    require(report.hex_id(candidate, 40) and header["flags"] == run.FLAGS
            and len(header["observers"]) == 2 and all(map(report.hex_id, header["observers"])),
            "build metadata")
    controls = dict(frozen[2]["controls"])
    del controls["profile_fingerprint"]
    require(encode(header["controls"]) == encode(controls), "process controls")
    diff = header["difference"]
    stamp = header.get("candidate_compiler")
    require(type(stamp) is str and stamp.startswith("logibra-sha256:") and
            report.hex_id(stamp.removeprefix("logibra-sha256:")), "missing compiler stamp")
    pin = run.identity.fingerprint(stamp)
    require(header["strict_v1"] is (diff is None) and
            (pin == controls["fingerprint"]) == (diff is None), "comparison mode")
    if diff is not None:
        require(candidate not in (run.BASE, PARENT)
                and diff == dict(old_pin="different_build", compiler=stamp, fingerprint=pin),
                "private build")
    fingerprint = framed(encode({k: v for k, v in row.items() if k != "metrics"})
                         for row in rows[1:-1])
    require(fingerprint == FROZEN, "changed deterministic rule observations")
    totals = {}
    wall = cpu = 0
    for row, (family, cases) in zip(rows[1:-1], batches(), strict=True):
        expected = expected_batch(family, cases, [model.predict(c) for c in cases])
        require(all(encode(row[k]) == encode(v) for k, v in expected.items()), expected["first"])
        require(all(report.hex_id(row[k]) for k in ("records", "native"))
                and all(type(row[k]) is int and row[k]>0 for k in ("work", "max_work", "proof_bytes"))
                and row["max_work"] <= 8000000
                and row["max_work"] <= row["work"] <= row["count"]*row["max_work"],
                "record or work")
        require(len(row["metrics"]) == 2, "missing side")
        for values in row["metrics"]:
            require(set(values) == {"cpu_ms", "wall_ms", "allocated", "live_words", "peak_kib"}
                    and all(report.number(v) for v in values.values())
                    and 0 < values["wall_ms"] <= 12000 and values["cpu_ms"] <= 12000
                    and min(values["allocated"], values["live_words"]) > 0
                    and type(values["peak_kib"]) is int and 0 < values["peak_kib"] <= 768*1024,
                    "invalid observations")
            wall += values["wall_ms"]
            cpu += values["cpu_ms"]
        counts = totals.setdefault(family, {})
        for k in ("count", "applications", "rounds", "reads", "missing", "work", "proof_bytes"):
            counts[k] = counts.get(k, 0) + row[k]
        counts["max_work"] = max(counts.get("max_work", 0), row["max_work"])
        for k, n in row["states"].items():
            counts[k] = counts.get(k, 0)+n
    require(max(wall, cpu) <= 1000*end["seconds"], "impossible total duration")
    return dict(strict_v1=header["strict_v1"], difference=diff, families=totals,
                deterministic=fingerprint)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", type=Path, help="new JSONL recording")
    action.add_argument("--read", type=Path, help="check a recording offline")
    action.add_argument("--mutations", action="store_true", help="check five isolated regressions")
    action.add_argument("--fixture", help="print a request by case name")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--candidate", help="committed local candidate (defaults to the pinned parent)")
    choice.add_argument("--ground", action="store_true", help="rebuild private Step 40.2")
    parser.add_argument("--private-compiler", action="store_true",
                        help="explicit diagnostic comparison for a changed compiler stamp")
    args = parser.parse_args()
    if (args.candidate or args.ground or args.private_compiler) and not args.measure:
        parser.error("candidate options require --measure")
    if args.fixture:
        for case in model.fixtures():
            if case.name == args.fixture:
                print(encode(case.request()))
                return
        parser.error("unknown fixture")
    if args.read:
        print(json.dumps(summarize(report.read(args.read)), indent=2))
        return
    path = args.measure.resolve() if args.measure else None
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        if args.mutations:
            setup(work/"negative", PARENT)
            for finding in mutations(work/"negative"):
                print(encode(finding), flush=True)
            return
        subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--",
                        *run.build.INPUTS, "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
        if args.ground:
            candidate = ground.private_export(work/"fixture")
        else:
            candidate = run.build.output("git", "rev-parse", "--verify", "--end-of-options",
                                         (args.candidate or PARENT)+"^{commit}")
        roots = [work/"reference", work/"candidate"]
        builds, observers = zip(*(setup(root, rev)
                                  for root, rev in zip(roots, (run.BASE, candidate))))
        compare_builds(path, roots, builds, observers, args.private_compiler or args.ground)
        print(json.dumps(summarize(report.read(path)), indent=2))


if __name__ == "__main__":
    main()
