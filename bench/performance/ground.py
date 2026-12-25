"""Private Step 40.2 experiment. See ground-protocol.md for the decision rule."""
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
import study
import report
from common import encode, require

PARENT = "bd0e174a7be0c6a6c3e7475959dea35a542e5ca3"
SUPPORT = "lib/tfl/support.ml"


def prototype():
    before = run.committed(PARENT, SUPPORT)
    require(run.digest(before) == "729858dc4a0c1db527f4f9a72e94d5f0fc0d9c37a3016c0aeabcdf2b3fd5b0f3",
            "unexpected Support implementation")
    start = before.index(b"let instantiate ")
    end = before.index(b"(* An instance reads", start)
    return before[:start] + (HERE/"bound.ml").read_bytes() + b"\n" + before[end:]


def private_export(root):
    # Use the existing commit-only release harness, with a disposable
    # object store. Nothing written to the developer's Git repository.
    subprocess.run(["git", "diff", "--exit-code", run.BASE, PARENT, "--",
                    *run.build.INPUTS, "test/evidence-v1.record", *run.build.EXCLUDE], check=True)
    root.mkdir()
    run.build.unpack_source(root, PARENT)
    record = "test/evidence-v1.record"
    (root/record).write_bytes(run.committed(PARENT, record))
    (root/SUPPORT).write_bytes(prototype())
    original = run.build.output("git", "rev-parse", "--absolute-git-dir")
    git = ["git", "-C", str(root)]
    subprocess.run([*git, "init", "--quiet"], check=True)
    subprocess.run([*git, "add", "--force", "--", *run.build.INPUTS, record,
                    *run.build.EXCLUDE], check=True)
    tree = run.build.output(*git, "write-tree")
    date = "1798171695 +0000"  # Fixed fixture metadata for repeatable exports.
    commit = subprocess.check_output(
        [*git, "-c", "user.name=Benchmark", "-c", "user.email=benchmark@example.invalid",
         "commit-tree", tree, "-m", "Step 40.2 private build inputs"],
        env=dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date), text=True).strip()
    os.environ.update(GIT_DIR=str(root/".git"), GIT_ALTERNATE_OBJECT_DIRECTORIES=original+"/objects")
    return commit

def signature(root):
    return subprocess.check_output(["ocamlc", "-I", "_build/default/lib/tfl/.tfl.objs/byte",
                                    "-open", "Tfl", "-i", SUPPORT], cwd=root)


def direct(root, negative=False):
    client = root/"checks"
    client.mkdir(exist_ok=True)
    (client/"check_bound.ml").write_bytes((HERE/"check_bound.ml").read_bytes())
    (client/"dune").write_text("(executable (name check_bound) (libraries tfl))\n")
    subprocess.run(["dune", "build", *run.FLAGS, "checks/check_bound.exe"], cwd=root,
                   timeout=600, check=True)
    out, err = run.invoke(root, ["_build/default/checks/check_bound.exe"],
                          code=2 if negative else 0, stderr_expected=negative)
    if negative:
        require(b"ground differential case " in err, err)
        return err.decode().strip()
    return out.decode().strip()


def checks(reference, candidate):
    interface = signature(reference)
    require(interface == signature(candidate), "Support signature")
    original = direct(reference)
    require(direct(candidate) == original, "control count")
    source = candidate/SUPPORT
    code = prototype()
    require(source.read_bytes() == code, "wrong prototype")
    detected = {}
    for old, new in [("then pay budget (4 * size)", "then ()"),
                     ("String.is_valid_utf_8 a", "true"),
                     ("size <= Safe.max_source_bytes", "true")]:
        require(code.count(old.encode()) == 1, old)
        try:
            source.write_bytes(code.replace(old.encode(), new.encode()))
            detected[old] = direct(candidate, True)
        finally:
            source.write_bytes(code)
        require(direct(candidate) == original, "failed restoration")
    try:
        run.check_projects([reference, candidate], False)
    except ValueError as exc:
        require("strict comparison requires identical project IDs" in str(exc), str(exc))
    else:
        raise ValueError("changed compiler passed strict v1")
    return dict(signature=run.digest(interface), direct=original, detected=detected)


def grid(directory, commit):
    for reverse, name in enumerate(("forward", "reverse")):
        subprocess.run([sys.executable, "-IB", str(HERE/"run.py"), str(directory/name),
                        "--candidate", commit, "--private-compiler",
                        *(["--reverse"] if reverse else [])], check=True)


def schedule():
    from itertools import batched
    for block in batched(study.schedule(True), 8):
        _, series, pair, *_ = block[0]
        order = ("control", "prototype")
        for comparison in (order[::-1] if (series+pair) % 2 else order):
            for case, series, pair, batch, side, extra in block:
                yield dict(case=case, comparison=comparison, series=series, pair=pair,
                           batch=batch, side=side, **extra)


def samples(roots, emit):
    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    target = next(s["samples"][0] for s in history["series"]
                  if (s["tool"], s["series"], s["n"]) == ("Logibra", "path", 8))
    data = (encode(dict(run.fixture("path", 8), batch=6)) + "\n").encode()
    first = None
    for item in schedule():
        pair = [roots["reference"], roots[item["comparison"]]]
        side = item["side"]
        sample, duration, outcome, current = run.observation(
            pair[side], data, "path", 8, target, first)
        if first is None:
            first = current
        run.invoke(pair[1-side], [run.PROBE, "cross"], data + sample["wire"].encode() + b"\n")
        emit(dict(**item, process_ms=duration, outcome=outcome,
                  **{k: sample[k] for k in ("peak_kib", "live_words", "stages")}))


def profiles(reference, instrumented):
    for kind, n in run.GRID:
        if kind == "people" or n > 8:
            continue
        data = (encode(run.fixture(kind, n)) + "\n").encode()
        expected = run.invoke(reference, [run.PROBE, "profile"], data)[0]
        for i in range(3):
            actual, counts = run.invoke(instrumented, [run.PROBE, "profile"], data,
                                        stderr_expected=True)
            require(actual == expected, "instrumented answer or proof changed")
            yield dict(case=f"{kind}-{n}", profile=i,
                       wire_sha256=run.digest(json.loads(actual)["wire"].encode()),
                       **json.loads(counts))


def experiment(work, directory, commit, verification, builds):
    roots = {k: work/k for k in ("reference", "control", "prototype")}
    controls, difference = run.check_processes([roots["reference"], roots["prototype"]], True)
    require(run.check_processes([roots["reference"], roots["control"]]) == (controls, None),
            "control drift")
    for name, root in roots.items():
        for file, digest in builds[name]["executables"].items():
            require(run.digest((root/file).read_bytes()) == digest, "changed executable")
    instrumented = work/"instrumented"
    instrument = run.prepare(instrumented, commit, True)
    path = directory/"path.jsonl"
    with path.open("x") as f:
        def emit(row):
            print(encode(row), file=f, flush=True)

        try:
            data = (encode(dict(run.fixture("path", 8), batch=6)) + "\n").encode()
            emit(dict(parent=PARENT, candidate=commit, strict_v1=False,
                      controls=controls, difference=difference, checks=verification,
                      builds=builds, instrument=instrument, flags=run.FLAGS,
                      input_sha256=run.digest(data), platform=platform.platform(),
                      cpu=next(x.split(":")[1].strip() for x in Path("/proc/cpuinfo").read_text()
                               .splitlines() if x.startswith("model name")),
                      affinity=sorted(os.sched_getaffinity(0)), python=platform.python_version(),
                      load=os.getloadavg(), sources={k: run.digest((HERE/k).read_bytes()) for k in
                          ("bound.ml", "check_bound.ml", "ground.py", "ground-protocol.md",
                           "run.py", "probe.ml", "study.py", "counters.ml")}))
            start = monotonic()

            def sample(row):
                emit(row)
                require(monotonic()-start < 900, "grouped comparison cap")

            samples(roots, sample)
            for row in profiles(roots["reference"], instrumented):
                sample(row)
            final = run.completion(monotonic()-start)
            import ground_report
            ground_report.validate(report.read(path) + [final], directory)
            emit(final)
        except Exception as error:
            emit(dict(completed=False, timeout=isinstance(error, subprocess.TimeoutExpired),
                      error=str(error)[:1000]))
            raise


def main(directory, checks_only):
    os.chdir(run.ROOT)
    if not checks_only:
        directory.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        commit = private_export(work/"fixture")
        builds = {"reference": run.prepare(work/"reference", run.BASE),
                  "prototype": run.prepare(work/"prototype", commit)}
        verification = checks(work/"reference", work/"prototype")
        print(encode(verification), flush=True)
        if checks_only:
            return
        grid(directory, commit)
        builds["control"] = run.prepare(work/"control", PARENT)
        experiment(work, directory, commit, verification, builds)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", help="fresh directory for all raw results")
    parser.add_argument("--checks-only", action="store_true")
    args = parser.parse_args()
    if args.checks_only == bool(args.directory):
        parser.error("give a new results directory or --checks-only")
    main(args.directory.resolve() if args.directory else None, args.checks_only)
