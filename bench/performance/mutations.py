"""Negative controls for Step 40.1. Only edit a disposable release export."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run
from common import encode, require

# A mutation must fail the intended comparison. A compiler error, changed
# fingerprint or unrelated refusal is not a successful negative control.
MUTATIONS = [
    ("support.ml", "parents=List.map Option.get parents", "parents=List.rev_map Option.get parents",
     "path", 4, "proof or report changed"),
    ("support_query.ml", "let groups = project budget columns rows in",
     "let groups = List.rev (project budget columns rows) in", "cycle", 4, "changed rows"),
    ("runtime.ml", "spent = b.limit - b.remaining }", "spent = b.limit - b.remaining - 1 }",
     "people", 32, "changed work or missing proof"),
    ("rule_syntax.ml", "message;where=Some where;span;", "message;where=Some where;span=None;",
     "path", 16, "proof or report changed"),
    ("runtime.ml", "Partial { reason; unchecked }", "Partial { reason; unchecked=List.rev unchecked }",
     "people", 64, "changed unchecked suffix"),
]


def expect_failure(reason, action):
    try:
        action()
    except ValueError as error:
        if reason not in str(error):
            raise
        return
    raise AssertionError("undetected change: " + reason)


def rebuild(root):
    subprocess.run(["dune", "build", *run.FLAGS, "probe/probe.exe", "bin/tfl_command.exe"],
                   cwd=root, timeout=600, check=True)


@contextmanager
def changed(root, path, old, new):
    original = path.read_bytes()
    require(original.count(old.encode()) == 1, f"mutation site changed: {old}")
    try:
        path.write_bytes(original.replace(old.encode(), new.encode()))
        rebuild(root)
        yield
    finally:
        path.write_bytes(original)
        rebuild(root)
        require(path.read_bytes() == original, path)


def exercise(ref, test):
    pair = [ref, test]
    clean = run.check_processes(pair)
    support = test / "lib/tfl/support.ml"
    with changed(test, support, "open Rule_syntax", "open Rule_syntax\n(* identity control *)"):
        expect_failure("strict comparison requires identical", lambda: run.check_projects(pair, False))
        controls, difference = run.check_processes(pair, True)
        require(controls == clean[0] and difference["old_pin"] == "different_build", "identity")
        print("Private diagnostic only", encode(difference), flush=True)
    require(run.check_processes(pair) == clean, "project restoration")
    with changed(test, test / "bin/tfl_command.ml",
                 '"profile",`String (Tfl.Modules.profile project.snapshot)', '"profile",`String "other"'):
        expect_failure("project response changed", lambda: run.check_projects(pair, False))
    require(run.check_processes(pair) == clean, "command restoration")
    print("Unrelated project field rejected and restored", flush=True)

    history = json.loads(run.committed(run.BASE, "bench/compare/results/scale.json"))
    for filename, old, new, kind, n, reason in MUTATIONS:
        target = next(r["samples"][0] for r in history["series"] if r["tool"] == "Logibra"
                      and r["series"] == kind and r["n"] == n)
        data = (encode(dict(run.fixture(kind, n), batch=1)) + "\n").encode()
        original = run.observation(ref, data, kind, n, target, None)[3]

        def compare():
            run.observation(test, data, kind, n, target, original)

        compare()
        with changed(test, test / "lib/tfl" / filename, old, new):
            expect_failure(reason, compare)
        compare()
        print(filename, kind, n, reason, "detected and restored", flush=True)


def main():
    os.chdir(run.ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        ref, test = Path(tmp)/"reference", Path(tmp)/"candidate"
        for root in [ref, test]:
            run.prepare(root, run.BASE)
        exercise(ref, test)


if __name__ == "__main__":
    main()
