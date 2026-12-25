"""Private Phase 40 follow-up. See phase40-review-protocol.md."""
import argparse
from itertools import batched
import json
import os
from pathlib import Path
import platform
from random import Random
import subprocess
import sys
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capacity
import delta
import ground
import report
import rule_model as model
import rule_oracle as oracle
import run
from bindings import replace
from common import encode, require

PARENT = "16eb8197393318798deb27d5ad2d3385d3e40f9b"
SEED = 400801
VARIANTS = ("indexed", "delta")
BUILDS = ("reference", "control", *VARIANTS)
SOURCES = ("phase40-review-protocol.md", "phase40_review.py", "review_boundary.ml",
           "study.py", "ground_report.py", "review_memory.py", *delta.SOURCES)
BOUNDARY = "_build/default/boundary/check.exe"


def compile_client(root, client):
    subprocess.run(["dune", "build", *run.FLAGS, client.removeprefix("_build/default/")],
                   cwd=root, timeout=600, check=True)


def boundary(root, profile=False):
    src = run.committed(run.BASE, ground.SUPPORT).decode()
    loop = src[src.index("let saturate "):src.index("let close budget")]
    loop = replace(loop, "let saturate ", "let legacy mark ")
    loop = replace(loop, "record budget db key (Applied proof)",
                   "mark (); record budget db key (Applied proof); mark ()")
    body = (HERE/"review_boundary.ml").read_text()
    if profile:
        body = replace(body, "(* PROFILE *)", "Support.dump ();")
    folder = root/"boundary"
    folder.mkdir(exist_ok=True)
    (folder/"check.ml").write_text("open Tfl\nopen Rule_syntax\nopen Support\n"+loop+body)
    (folder/"dune").write_text("(executable (name check) (libraries tfl))\n")
    compile_client(root, BOUNDARY)


def probe(root, initial, profile=False):
    out, err = run.invoke(root, [BOUNDARY, str(initial)], stderr_expected=profile)
    return json.loads(out), err.decode().strip()


def observe(work, name):
    # The reference loop uses fire and never enters dispatch.
    root = work/("audit-"+name)
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    source = (work/name/ground.SUPPORT).read_text()
    tagged = replace(source, "| None -> scan run", "| None -> mark 's'; scan run")
    tagged = replace(tagged, "-> indexed budget db d ", "-> mark 'j'; indexed budget db d ")
    counters = """let events = Buffer.create 16
let mark = Buffer.add_char events
let dump () = prerr_endline (Buffer.contents events)
"""
    (root/ground.SUPPORT).write_text(counters+tagged)
    boundary(root, True)
    return root


def challenges(work):
    root = work/"audit-delta"
    path = root/ground.SUPPORT
    original = path.read_text()
    for before, after, count in (
            ("db.count<1024", "db.count<1023", 1023),
            ("db.count>1024", "db.count>1025", 1024)):
        restored = probe(root, count, True)
        try:
            path.write_text(replace(original, before, after))
            compile_client(root, BOUNDARY)
            _, err = run.invoke(root, [BOUNDARY, str(count)], code=2, stderr_expected=True)
            expected = f'Fatal error: exception Failure("proof at {count}/8000000")'
            require(err.decode().strip() == expected, err)
        finally:
            path.write_text(original)
            compile_client(root, BOUNDARY)
        require(probe(root, count, True) == restored, "failed restoration")
        yield dict(change=after, count=count, rejection=expected, restored=True)


def sessions(root):
    folder = root/"session_checks"
    folder.mkdir(exist_ok=True)
    for name in ("harness.ml", "test_session_integrity.ml"):
        (folder/name).write_bytes(run.committed(PARENT, "test/"+name))
    (folder/"dune").write_text("(executable (name test_session_integrity) (libraries tfl qcheck-core))\n")
    client = "_build/default/session_checks/test_session_integrity.exe"
    compile_client(root, client)
    return run.invoke(root, [client])[0].decode().splitlines()


def generated():
    rng = Random(SEED)
    x, y, z = model.X, model.Y, model.Z
    for trial in range(64):
        names = ["west", "hub", "x1", "longer"]
        rng.shuffle(names)
        a, b, c, d = names
        sign = "-" if trial & 1 else "+"
        arg = (z, y) if trial & 2 else (y, z)
        edge = (c, b) if trial & 2 else (b, c)
        facts = [("+Spare", a, b), ("+Spare", a, b), ("-Spare", *edge),
                 ("-Direct", a, b), ("+Direct", b, d)]
        if trial & 4:
            facts.extend([("+=", b, d), ("-=", b, d)])
        for _ in range(4):
            facts.append((rng.choice(("+Direct","-Direct","+Reach","-Reach")),
                          rng.choice(names), rng.choice(names)))
        first = ([("+Spare", x, y)], model.DIRECT)
        rules = [first, first, ([("-Spare", x, y)], (sign+"Missing", x, y)),
                 ([model.DIRECT, (sign+"Missing", *arg)], ("+Reach", x, z)),
                 ([model.REACH, ("-Direct", y, z)], ("-Reach", x, z)),
                 ([model.REACH], model.REACH)]
        rng.shuffle(rules)
        rng.shuffle(facts)
        yield model.Case("review", f"review-{trial}", names, facts, rules)


def workloads():
    names = ["lee", "kai", "nia", "sam", "jo", "dee", "eli"]
    def edges(pairs, rel="+Direct"):
        return [(rel, names[i], names[j]) for i, j in pairs]

    hierarchy = [(0,1),(0,2),(1,3),(2,3),(2,4),(3,5),(4,5),(5,6)]
    yield model.Case("review", "supervision", names, edges(hierarchy), model.paths())
    # Two explicit kinds of delegation, each transitive within its own sign.
    grants = edges([(0,1),(1,2),(2,3),(3,4),(4,5)])
    denies = edges([(0,2),(2,5),(5,3),(1,4)], "-Direct")
    yield model.Case("review", "delegation", names[:6],
                     grants+denies+[("+=", names[1], names[5])], model.paths()+model.paths("-"))
    fan = [(x,y) for x in range(3) for y in range(3,7)]
    yield model.Case("review", "routing", names, edges(fan), model.paths()[:1])


def checks(work):
    for name in VARIANTS:
        root = work/name
        boundary(root)
        instrumented = observe(work, name)
        rows = []
        for n in range(1022, 1026):
            counts, _ = probe(root, n)
            observed, path = probe(instrumented, n, True)
            require(counts == observed, "different instrumented closure")
            rows.append(dict(**counts, path=path))
        yield dict(build=name, boundaries=rows, sessions=sessions(root))
    yield dict(negative=list(challenges(work)))


def oracle_checks(work, emit):
    for name in ("indexed", "control", "delta"):
        _, change = run.check_processes([work/"reference", work/name], True)
        require(change["old_pin"] == "different_build", name)
        emit(dict(build=name, **change))
    for batch in batched(generated(), 8):
        for name in VARIANTS:
            row = oracle.compare_batch([work/"reference", work/name], "review", batch)
            emit(dict(build=name, **row))
    for case in workloads():
        item = request(case)
        outcome = None
        for name in BUILDS:
            actual = oracle.compare_batch([work/"reference", work/name], "review", [case])
            # The observed answer includes the ordered table and wire.
            raw = run.invoke(work/name, [run.PROBE, "profile"], item)[0]
            if outcome is None:
                outcome = raw
            require(outcome == raw, "different native answer")
            doc = json.loads(raw)
            peer = "delta" if name == "reference" else "reference"
            run.invoke(work/peer, [run.PROBE, "cross"], item+doc["wire"].encode()+b"\n")
            require(run.identity.framed([doc["wire"]]) == actual["records"], "observer proof")
            emit(dict(build=name, response_sha256=run.digest(raw), **actual))


def request(case):
    return (encode(dict(case.request(), task="routes", batch=6))+"\n").encode()


def paired(work, case, expected, emit):
    data = request(case)
    for item in ground.schedule():
        name = "indexed" if not item["side"] else (
            "delta" if item["comparison"] == "prototype" else "control")
        start = monotonic()
        raw, _ = run.invoke(work/name, [run.PROBE, "sample"], data)
        elapsed = (monotonic()-start)*1000
        row = json.loads(raw, object_pairs_hook=report.unique)
        response = (encode({k: row[k] for k in ("result", "wire")})+"\n").encode()
        require(response == expected and row["below"]["status"] == "resource_limit", "timed answer")
        emit(dict(item, case=case.name, build=name, process_ms=elapsed,
                  response_sha256=run.digest(response), **{k: row[k] for k in
                                                         ("peak_kib", "live_words", "stages")}))


def header(work, builds):
    import review_memory
    for name, data in builds.items():
        for path, digest in {**data["build"]["executables"], oracle.PROBE: data["observer"]}.items():
            require(run.digest((work/name/path).read_bytes()) == digest, "changed executable")
    return dict(parent=PARENT, seed=SEED, flags=run.FLAGS, builds=builds, strict_v1=False,
                layout={name: review_memory.build(work/name) for name in BUILDS},
                sources={s: run.digest((HERE/s).read_bytes()) for s in SOURCES},
                python=platform.python_version(), platform=platform.platform(),
                load=os.getloadavg(), affinity=sorted(os.sched_getaffinity(0)),
                cpu=next(line.split(":", 1)[1].strip() for line in
                         Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")))


def collect(work, directory, builds, controls):
    import review_memory
    meta = header(work, builds)
    meta["checks"] = controls
    files = {}

    def record(name, action):
        path = directory/(name+".jsonl")
        capacity.record(path, action)
        files[path.name] = run.digest(path.read_bytes())

    record("rules", lambda emit: oracle_checks(work, emit))
    record("memory", lambda emit: review_memory.collect(work, emit))
    for case in workloads():
        expected = run.invoke(work/"reference", [run.PROBE, "profile"], request(case))[0]
        print("comparing", case.name, flush=True)
        record(case.name, lambda emit: paired(work, case, expected, emit))
    (directory/"run.json").write_text(encode(dict(meta, files=files))+"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory.resolve()
    directory.mkdir()
    os.chdir(run.ROOT)
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--", *run.build.INPUTS,
                    "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        try:
            builds = delta.prepare(work)
            collect(work, directory, builds, list(checks(work)))
        except Exception as error:
            (directory/"failure.json").write_text(encode(dict(error=str(error)[:1000], completed=False)))
            raise
    import phase40_report
    print(json.dumps(phase40_report.validate(directory), indent=2))


if __name__ == "__main__":
    main()
