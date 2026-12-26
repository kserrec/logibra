"""Step 44.1. Collect a new recording in a fresh directory under the locked switch."""
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import traversal_builds as builds
import traversal_cases as cases
from common import encode, require

SIDES = ("fixed", "parent", "count", "trial", "trace")
SOURCES = ("traversal-protocol.md", "traversal.py", "traversal_cases.py", "traversal_builds.py",
           "traversal_probe.ml", "traversal_sparse.ml", "run.py", "bindings.py", "identity.py")
BINS = (builds.CLIENT, builds.LSP, run.PROBE, run.CLI, run.ENGINE)


def sources():
    return {s: run.digest((HERE/s).read_bytes()) for s in SOURCES}


def call(root, op, request):
    return run.invoke(root, [builds.CLIENT, op], encode(request).encode())[0]


def schedule(names, repeat):
    for name in names:
        for arm, sides in (("control", ("fixed", "parent")), ("trial", ("parent", "trial"))):
            for reverse in (0, 1):
                for pair in range(9):
                    for side in (sides[::-1] if (reverse + pair) % 2 else sides):
                        yield [name, repeat, arm, reverse, pair, side]


def prepare(work, side, integrated):
    rev = run.BASE if side == "fixed" else builds.PARENT
    sparse, counted = side in ("trial", "trace"), side in ("count", "trace")
    root = work/side
    meta = run.prepare(root, rev)
    editor = root/"bin/editor.ml"
    if sparse:
        code = builds.candidate(editor.read_text())
        if integrated:
            require(code.encode() == (run.ROOT/"bin/editor.ml").read_bytes(), "different integration")
        editor.write_text(code)
    binaries = builds.client(root, sparse, counted)
    suites = {}
    if not counted:
        for suite, output in builds.suites(root, rev).items():
            suites[suite] = output.splitlines()[0]
            if suite == "notation":
                suites["notation_seed"] = int(re.search(r"random seed: (\d+)", output)[1])
                require("success" in output and "(ran 2 tests)" in output, "notation properties")
    return dict(revision=rev, locked=meta["locked"], editor=run.digest(editor.read_bytes()),
                counted=counted, binaries=binaries, suites=suites)


def compare(work, sides, request, expected):
    outputs = [run.invoke(work/side, [builds.LSP], request)[0] for side in sides]
    require(all(raw == outputs[0] for raw in outputs), "different stdio transcript")
    cases.check_frames(outputs[0], expected)
    wires = []
    for data, prediction in cases.position_checks():
        maps = [call(work/side, "map", data) for side in sides]
        require(all(raw == maps[0] for raw in maps) and json.loads(maps[0]) == prediction,
                "position map or cursor")
        wires.append(maps[0])
    return dict(request=run.digest(request), responses=len(expected), wire=run.digest(outputs[0]),
                maps=run.digest(b"".join(wires)))


def check(work, sides, fixtures):
    checks = {}
    for name, case in fixtures.items():
        raw = [call(work/side, "check", case) for side in sides]
        # Compare the exact Yojson bytes before decoding the counters.
        require(all(r.rsplit(b',"counts":', 1)[0] == raw[0].rsplit(b',"counts":', 1)[0]
                    for r in raw), name)
        answers = [json.loads(r) for r in raw]
        result = answers[0]["answer"]
        cases.validate(name, case, result)
        require(all(a["answer"] == result and (side in ("count", "trace") or not a["counts"])
                    for side, a in zip(sides, answers)), name)
        size = sum(len(t.encode()) for t in case["texts"]) + int(name == "invalid")
        counts = {s: a["counts"] for s, a in zip(sides, answers) if s in ("count", "trace")}
        checks[name] = dict(request=run.digest(encode(case).encode()), answer=result,
                            size=size, counts=counts)
        if name in cases.TARGETS:
            require(counts["count"]["decode"] >= 2*size, "no repeated decode")
    return checks


def collect(work, emit, integrated, start):
    import traversal_report as reader
    subprocess.run(["git", "diff", "--exit-code", run.BASE, builds.PARENT, "--",
                    "lib", "bin", *run.build.EXCLUDE], check=True)
    fixtures = cases.fixtures()
    records = {}
    emit(dict(sources=sources(), load=list(os.getloadavg()), platform=platform.platform(),
              cpu=next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text()
                       .splitlines() if s.startswith("model name")),
              affinity=sorted(os.sched_getaffinity(0)), integrated=integrated))
    for side in SIDES:
        print("building", side, flush=True)
        records[side] = prepare(work, side, integrated)
        if side != "fixed":
            ctrl, diff = run.check_processes([work/"fixed", work/side], records[side]["counted"])
            records[side].update(controls=ctrl, private=diff)
        if side == "count":
            check(work, SIDES[:3], fixtures)
    checks = check(work, SIDES, fixtures)
    emit(dict(builds=records, checks=checks, transport=compare(work, SIDES, *cases.transcript())))
    samples = []
    names = list(fixtures)
    for repeat, multiplier in enumerate((1, 4)):
        for key in schedule(names, repeat):
            name, _, _, _, _, side = key
            require(monotonic()-start < 900, "comparison budget")
            root = work/side
            case = fixtures[name]
            batch = multiplier * case["batch"]
            data = dict(case, batch=batch)
            before = monotonic()
            result = json.loads(call(root, "cost", data))
            ms = (monotonic()-before)*1000
            require(result.pop("answer") == checks[name]["answer"], key)
            row = dict(key=key, batch=batch, binary=records[side]["binaries"][builds.CLIENT],
                       process_ms=ms, **result)
            emit(row)
            samples.append(row)
        if not repeat:
            names = reader.noisy(reader.decisions(samples, fixtures, 0))
            print("noisy timing controls", names, flush=True)
    for side, record in records.items():
        require(all(run.digest((work/side/b).read_bytes()) == record["binaries"][b]
                    for b in BINS), ("executable changed", side))


def main(out, integrated):
    import traversal_report as reader
    out.mkdir()
    start = monotonic()
    rows = []
    with (out/"samples.jsonl").open("x") as stream:
        def emit(row):
            stream.write(encode(row)+"\n")
            stream.flush()
            rows.append(row)
        try:
            with tempfile.TemporaryDirectory(prefix="traversal-") as tmp:
                collect(Path(tmp), emit, integrated, start)
                final = run.completion(monotonic()-start)
                summary = reader.summary(rows+[final])
                emit(final)
        except Exception as error:
            emit(dict(error=str(error)))
            raise
    (out/"report.json").write_text(encode(summary)+"\n")
    print(summary["decision"])


if __name__ == "__main__":
    require(len(sys.argv) == 2 or (len(sys.argv) == 3 and sys.argv[2] == "--integrated"),
            "use a new output directory [--integrated]")
    main(Path(sys.argv[1]), len(sys.argv) == 3)
