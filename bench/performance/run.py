"""Offline, paired Term Logibra release comparison. See README.md for the protocol."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "release"), str(ROOT / "bench/compare")]
import build
import identity
import report
from common import encode, limits, require
from scale import fixture

BASE = "c40967762ce6521812d541b01451adf4bebf254a"
GRID = [("path", 2), ("path", 4), ("path", 8), ("path", 16),
        ("cycle", 8), ("dense", 8), ("people", 32), ("people", 64)]
PROBE = "_build/default/probe/probe.exe"
CLI = "_build/default/bin/tfl_command.exe"
ENGINE = "_build/default/bin/tfl_cli.exe"
FLAGS = ["--root", ".", "--profile", "release", "-j", "3"]


def digest(data):
    return sha256(data).hexdigest()


def completion(seconds):
    # The final row must pass the saved reader before it is written.
    return dict(completed=True, load=list(os.getloadavg()), seconds=seconds)


def committed(rev, name):
    return subprocess.check_output(["git", "show", rev + ":" + name])


def instrument(src):
    # Fail closed if the profiling points move. The comparison builds never
    # use these sources. Report the counters *before* checking the proof.
    def replace(path, edits):
        text = path.read_text()
        for old, new in edits:
            require(text.count(old) == 1, old)
            text = text.replace(old, new)
        path.write_text(text)

    replace(src / "lib/tfl/support.ml", [
        ("open Rule_syntax", "open Rule_syntax\n" + (HERE / "counters.ml").read_text()),
        ("ignore (render budget k)", "measured_render budget k"),
        ("let rec loop round =", "let rec loop round = incr rounds;"),
        ("assignment values =", "assignment values = incr visits;"),
        ("observe key parent;", "incr probes; if parent=None then incr misses; observe key parent;"),
        ("  loop 1\n", "  measured closure_cpu closure_alloc (fun () -> loop 1)\n"),
    ])
    replace(src / "probe/probe.ml", [
        ("let r = solve req p in", "let r = Support.measured_solve (fun () -> solve req p) in"),
    ])


def prepare(src, rev, profile=False):
    src.mkdir()
    build.unpack_source(src, rev)
    (src / "test/evidence-v1.record").write_bytes(committed(rev, "test/evidence-v1.record"))
    versions = build.check_versions(src)
    client = src / "probe"
    client.mkdir()
    (client / "probe.ml").write_bytes((HERE / "probe.ml").read_bytes())
    (client / "dune").write_text("(executable (name probe) (libraries tfl yojson unix))\n")
    if profile:
        instrument(src)
    subprocess.run(["dune", "build", *FLAGS, "probe/probe.exe", "bin/tfl_command.exe",
                    "bin/tfl_cli.exe"], cwd=src, check=True, timeout=600)
    return dict(commit=rev, locked=versions, instrumented=profile,
                executables={name: digest((src / name).read_bytes()) for name in (CLI, ENGINE, PROBE)})


def invoke(root, command, data=b"", code=0, stderr_expected=False):
    p = subprocess.run(command, cwd=root, input=data, capture_output=True, timeout=12,
                       preexec_fn=limits)
    require(p.returncode == code and (stderr_expected or not p.stderr),
            (root.name, command, p.returncode, p.stderr[:500], p.stdout[:250]))
    return p.stdout, p.stderr


def check_projects(roots, private):
    project = "examples/logibra.json"
    goal = "±Mei*+(PathsV1.Reach±Eve*)"
    frozen = report.baseline()
    locked = frozen[1]["builds"][0]["locked"]
    stamps = [identity.compiler(root, locked) for root in roots]
    pins = [identity.fingerprint(c) for c in stamps]
    require(pins[0] == frozen[2]["controls"]["fingerprint"], "changed reference project")
    require(private == (pins[0] != pins[1]),
            ("strict comparison requires identical project IDs" if not private else
             "private compiler comparison requires a changed ID", pins))

    # Predict the candidate response byte for byte. Keep both actual IDs
    # and require rejection of the other build before private measurements.
    def predict(original, check=False):
        expected = original
        for pair in ([stamps, pins] if check else [pins]):
            before, after = (s.encode() for s in pair)
            require(expected.count(before) == 1, "missing or repeated ID")
            expected = expected.replace(before, after)
        return expected

    checks = [invoke(root, [CLI, "check", "--json", project])[0] for root in roots]
    require(checks[1] == predict(checks[0], True), "unexpected project metadata")
    questions = [["--expect-fingerprint", pin, project, goal] for pin in pins]
    wires = [invoke(root, [CLI, "evidence", "project-ask", *q])[0]
             for root, q in zip(roots, questions)]
    require(wires[0] == wires[1] and digest(wires[0]) == frozen[2]["controls"]["project_wire"],
            "project proof changed")
    for root, q in zip(roots, questions):
        require(invoke(root, [CLI, "project-ask", *q])[0] == b"yes\n", "human project result")
    for args, data, field in [(["project-ask", "--json"], b"", "verdict"),
                              (["replay", "--json", "project-ask"], wires[0], "outcome")]:
        a, b = [invoke(root, [CLI, *args, *q], data)[0] for root, q in zip(roots, questions)]
        require(json.loads(a)[field] == "yes" and b == predict(a), "project response changed")
    if private:
        for args in (["project-ask", "--json"], ["replay", "--json", "project-ask"],
                     ["evidence", "project-ask"]):
            a, b = [invoke(root, [CLI, *args, *q], code=2, stderr_expected=True)
                    for root, q in zip(roots, reversed(questions))]
            require(a == b and b"different_build" in b"".join(a), "foreign approval accepted")
    return pins[0], digest(wires[0]), dict(compiler=stamps[1], fingerprint=pins[1],
                                          old_pin="different_build") if private else None


def check_processes(roots, private=False):

    def same(command, data=b"", code=0):
        a, b = [invoke(root, command, data, code)[0] for root in roots]
        require(a == b, (command, a[:250], b[:250]))
        return a

    same([PROBE, "frozen"])
    approved, wire, difference = check_projects(roots, private)
    path = "examples/readers.tfl"
    source = (roots[0] / path).read_text()
    query = "±?who+Reader"
    budgets = [1, 20000, 8000000]
    msgs = [encode(dict(cmd="signed-find", program=source, query=query, max_work=w))
            for w in budgets]
    stream = same([ENGINE], ("\n".join(msgs) + "\n").encode())
    replies = list(map(json.loads, stream.splitlines()))
    require(len(replies) == 3, "framing")
    for w, reply, code, count in zip(budgets, replies, (2, 3, 0), (0, 1, 3)):
        out = same([CLI, "signed-find", "--json", "--max-work", str(w), path, query], code=code)
        cli = json.loads(out)
        if not count:
            for r in [cli, reply]:
                require(not r["ok"] and r["errors"][0]["class"] == "resource_limit", r)
        else:
            a = reply["answer"]
            require(reply["ok"] and cli["ok"] and cli["answer"] == a, w)
            require(len(a["rows"]) == count and len(a["coverage"]["unchecked"]) == 3-count, w)
    return dict(frozen_per_build=53, fingerprint=approved, project_wire=wire,
                engine_stream=digest(stream), cli_exits=[2, 3, 0]), difference


def expected(kind, n):
    if kind == "people":
        stop = 22 if n == 64 else n
        rows = [[f"u{i}", "yes" if i % 2 else "open"] for i in range(stop)]
        return rows, [f"u{i}" for i in range(stop, n)]
    return [[f"u{i} u{j}", "supported-only" if kind != "path" or i < j else "neither"]
            for i in range(n) for j in range(n)], []


def validate(kind, n, history, response):
    result, wire = response["result"], response["wire"]
    status = result["status"]
    require(status == history["status"], (kind, n, result))
    if (kind, n) == ("path", 16):
        require(status == "resource_limit" and result["message"] == history["reason"]
                and wire is None and "rows" not in result, result)
    else:
        rows, unchecked = expected(kind, n)
        require(result["rows"] == rows, (kind, n, "changed rows"))
        require(result.get("unchecked", []) == unchecked, (kind, n, "changed unchecked suffix"))
        require(result["work"] == history["work"] and wire, (kind, n, "changed work or missing proof"))
        if status == "ok":
            require(len(wire.encode()) == history["bytes"], (kind, n, "length"))
        if kind != "people":
            require(response["below"]["status"] == "resource_limit", response["below"])
    return dict(status=status, work=result.get("work"), rows=len(result.get("rows", [])),
                steps=result.get("steps"), bytes=len(wire.encode()) if wire else None,
                wire_sha256=digest(wire.encode()) if wire else None,
                result_sha256=digest(encode([result, response["below"]]).encode()))


def observation(root, data, kind, n, target, original):
    start = monotonic()
    payload, _ = invoke(root, [PROBE, "sample"], data)
    elapsed = (monotonic() - start) * 1000
    sample = json.loads(payload)
    invariant = validate(kind, n, target, sample)
    # Compare actual strings and structured results, never only hashes.
    current = (sample["result"], sample["wire"], sample["below"])
    if original is not None:
        require(original == current, (kind, n, "proof or report changed"))
    return sample, elapsed, invariant, current


def compare(roots, profile, emit, reverse):
    history = json.loads(committed(BASE, "bench/compare/results/scale.json"))
    recorded = {(s["series"], s["n"]): s["samples"][0]
                for s in history["series"] if s["tool"] == "Logibra"}
    for kind, n in GRID:
        case = f"{kind}-{n}"
        batch = {2: 32, 4: 4}.get(n, 1)
        data = (encode(dict(fixture(kind, n), batch=batch)) + "\n").encode()
        print(case, flush=True)
        original = None
        for pair in range(9):
            for side in ((1, 0) if (pair + reverse) % 2 else (0, 1)):
                root = roots[side]
                sample, elapsed, invariant, current = observation(
                    root, data, kind, n, recorded[kind, n], original)
                if original is None:
                    original = current
                    emit(dict(case=case, batch=batch, input_sha256=digest(data), **invariant))
                if sample["wire"]:
                    invoke(roots[1-side], [PROBE, "cross"], data + sample["wire"].encode() + b"\n")
                emit(dict(case=case, pair=pair, side=root.name, process_ms=elapsed,
                          **{k: sample[k] for k in ("stages", "peak_kib", "live_words")}))
        if kind != "people" and n <= 8:
            for i in range(3):
                payload, counters = invoke(profile, [PROBE, "profile"], data, stderr_expected=True)
                row = json.loads(payload)
                require((row["result"], row["wire"]) == original[:2], "instrumented drift")
                emit(dict(case=case, profile=i, **json.loads(counters)))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new results directory")
    parser.add_argument("--candidate", default="HEAD", help="local commit, never the dirty tree")
    parser.add_argument("--reverse", action="store_true", help="start each case with candidate")
    parser.add_argument("--private-compiler", action="store_true",
                        help="measure a different compiler identity, always outside strict v1")
    args = parser.parse_args()
    out = args.output.resolve()
    os.chdir(ROOT)
    candidate = build.output("git", "rev-parse", "--verify", "--end-of-options",
                             args.candidate + "^{commit}")
    for path in ["bench/compare/common.py", "bench/compare/scale.py",
                 "test/evidence-v1.record", "test/evidence-v1.records"]:
        require((ROOT / path).read_bytes() == committed(BASE, path) == committed(candidate, path), path)
    out.mkdir(parents=True)
    with (out / "raw.jsonl").open("x") as log:
        def emit(d):
            print(encode(d), file=log, flush=True)

        if args.private_compiler:
            print("PRIVATE experiment. Changed build identity fails strict v1.", flush=True)
        emit(dict(base=BASE, candidate=candidate, flags=FLAGS, reverse=args.reverse,
                  comparison="private-compiler" if args.private_compiler else "strict",
                  platform=platform.platform(), python=platform.python_version(),
                  affinity=sorted(os.sched_getaffinity(0)),
                  cpu=next(x.split(":")[1].strip() for x in Path("/proc/cpuinfo").read_text()
                           .splitlines() if x.startswith("model name")),
                  sources={f: digest((HERE/f).read_bytes())
                           for f in ("run.py", "probe.ml", "counters.ml", "README.md",
                                     "identity.py", "report.py")}))
        try:
            with tempfile.TemporaryDirectory() as tmp:
                ref, test, profile = [Path(tmp) / name for name in ("reference", "candidate", "profile")]
                builds = [prepare(ref, BASE), prepare(test, candidate), prepare(profile, BASE, True)]
                require(builds[0]["locked"] == builds[1]["locked"] == builds[2]["locked"], "lock")
                emit(dict(builds=builds, candidate_compiler=identity.compiler(test, builds[1]["locked"])))
                controls, difference = check_processes([ref, test], args.private_compiler)
                controls["profile_fingerprint"] = json.loads(
                    invoke(profile, [CLI, "check", "--json", "examples/logibra.json"])[0])["fingerprint"]
                emit(dict(controls=controls, load=os.getloadavg(),
                          **({"difference": difference} if difference else {})))
                start = monotonic()

                def sample(row):
                    emit(row)
                    require(monotonic()-start < 900, "comparison time cap")

                compare([ref, test], profile, sample, int(args.reverse))
                final = completion(monotonic()-start)
                report.summarize(report.read(out / "raw.jsonl") + [final])
                emit(final)
        except Exception as exc:
            emit(dict(completed=False, error=str(exc)[:1000], timeout=isinstance(exc, subprocess.TimeoutExpired)))
            raise


if __name__ == "__main__":
    main()
