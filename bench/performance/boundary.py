"""Collect the frozen Step 44.2 comparison in a fresh output directory."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import boundary_builds as builds
import boundary_cases as cases
import boundary_peers as peers
from common import encode, require

NATIVE = {"render-tiny": 32768, "render-large": 8, "render-search": 256,
          "render-long": 32, "refuse": 128, "dispatch-tiny": 8192, "dispatch-large": 2,
          "search": 64, "check-json": 2, "check-human": 2, "lines-json": 16, "lines-human": 8}
PEERS = {"launch-engine": 1, "launch-cli": 1, "once-json": 1, "once-human": 1,
         "engine-tiny": 2048, "engine-large": 2, "repl-json": 16, "repl-human": 16,
         "pipe-tiny": 2048, "pipe-large": 64}
BATCHES = {**NATIVE, **PEERS}
SIDES = ("fixed", "parent", "trial")
BLOCKED = ("engine-large", "repl-json", "repl-human")
SOURCES = ("boundary-protocol.md", "boundary.py", "boundary_cases.py", "boundary_builds.py",
           "boundary_peers.py", "boundary_probe.ml", "boundary_writer.ml", "traversal_probe.ml",
           "run.py", "bindings.py", "identity.py")


def sources():
    return {s: run.digest((HERE/s).read_bytes()) for s in SOURCES}


def schedule():
    for name in BATCHES:
        for arm, sides in (("control", ("fixed", "parent")), ("trial", ("parent", "trial"))):
            for reverse in (0, 1):
                for pair in range(9):
                    for side in (sides[::-1] if (reverse+pair) % 2 else sides):
                        yield [name, arm, reverse, pair, side]


def binary(name):
    if name in NATIVE or name.startswith("pipe-"):
        return builds.CLIENT
    if name.startswith("engine-") or name == "launch-engine":
        return run.ENGINE
    return run.CLI


def expected(raw):
    replies = {n: raw[n] for n in NATIVE if n in raw}
    for n in ("tiny", "large", "search"):
        replies["render-"+n] = raw[n][:-1]
        replies["search" if n == "search" else "dispatch-"+n] = raw[n][:-1]
    replies["render-long"] = cases.wire("\t"*65536)
    replies["refuse"] = b"resource_limit"
    return replies


def answer_bytes(obj):
    return obj.encode() if isinstance(obj, str) else cases.wire(obj)


def native(root, name, batch, answer):
    data = cases.wire(cases.request(name))
    start = monotonic()
    out, _ = run.invoke(root, [builds.CLIENT, name, str(batch)], data)
    elapsed = (monotonic()-start)*1000
    result = json.loads(out)
    require(answer_bytes(result.pop("answer")) == answer, ("native result", name))
    return dict(process_ms=elapsed, bytes=len(answer),
                calls_per_second=1000/result["stage"]["wall_ms"], **result)


def controls(roots):
    raw, checks = cases.controls(roots)
    replies = expected(raw)
    for name in NATIVE:
        data = cases.wire(cases.request(name))
        outputs = [run.invoke(r, [builds.CLIENT, name, "0"], data)[0] for r in roots]
        require(all(o == outputs[0] for o in outputs) and
                answer_bytes(json.loads(outputs[0])) == replies[name], ("probe", name))
    checks["native"] = {name: dict(bytes=len(v), digest=run.digest(v)) for name, v in replies.items()}
    checks["peers"] = {n: len(peers.exchange(n, raw)[4] or peers.exchange(n, raw)[2]) for n in PEERS}
    return raw, checks


def collect(work, emit, start, integrated):
    subprocess.run(["git", "diff", "--exit-code", run.BASE, builds.PARENT, "--",
                    "lib", "bin", *run.build.EXCLUDE], check=True)
    emit(dict(sources=sources(), load=list(os.getloadavg()), platform=platform.platform(),
              cpu=next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text()
                       .splitlines() if s.startswith("model name")),
              affinity=sorted(os.sched_getaffinity(0)), integrated=integrated))
    records = {}
    for side in SIDES:
        print("building", side, flush=True)
        root = work/side
        rev = run.BASE if side == "fixed" else builds.PARENT
        meta = run.prepare(root, rev)
        images = builds.build(root, side == "trial")
        runtime = (root/builds.SOURCE).read_bytes()
        if integrated and side == "trial":
            require(runtime == (run.ROOT/builds.SOURCE).read_bytes(), "different integration")
        tests = builds.suites(root, rev)
        cases.files(root)
        records[side] = dict(rev=rev, binaries=images, locked=meta["locked"],
                             runtime=run.digest(runtime), suites=tests)
        if side != "fixed":
            ctrl, diff = run.check_processes([work/"fixed", root])
            require(diff is None, "unexpected project identity")
            records[side]["controls"] = ctrl
    raw, checks = controls([work/s for s in SIDES])
    replies = expected(raw)
    paused = {s: {n: peers.peer(work/s, n, raw, 1, True) for n in BLOCKED} for s in SIDES}
    emit(dict(builds=records, checks=checks, paused=paused))
    for key in schedule():
        name, arm, reverse, pair, side = key
        if key[1:] == ["control", 0, 0, "fixed"]:
            print(name, flush=True)
        require(monotonic()-start < 900, "comparison deadline")
        batch = BATCHES[name]
        root = work/side
        result = (native(root, name, batch, replies[name]) if name in NATIVE else
                  peers.peer(root, name, raw, batch))
        emit(dict(key=key, batch=batch, binary=records[side]["binaries"][binary(name)], **result))
    for side in SIDES:
        for b, digest in records[side]["binaries"].items():
            require(run.digest((work/side/b).read_bytes()) == digest, (side, b))


def main(out, integrated):
    import boundary_report
    out.mkdir()
    start = monotonic()
    rows = []
    with (out/"samples.jsonl").open("x") as stream:
        def emit(row):
            stream.write(encode(row)+"\n")
            stream.flush()
            rows.append(row)
        try:
            with tempfile.TemporaryDirectory(prefix="boundary-") as tmp:
                collect(Path(tmp), emit, start, integrated)
                end = run.completion(monotonic()-start)
                result = boundary_report.summary(rows+[end])
                emit(end)
        except Exception as error:
            emit(dict(error=str(error)))
            raise
    (out/"report.json").write_text(encode(result)+"\n")
    print(result["decision"])


if __name__ == "__main__":
    require(len(sys.argv) == 2 or (len(sys.argv) == 3 and sys.argv[2] == "--integrated"),
            "use a fresh output directory [--integrated]")
    main(Path(sys.argv[1]), len(sys.argv) == 3)
