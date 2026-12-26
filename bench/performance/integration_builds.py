"""Locked clean exports and recorded checks, separate from all live measurements."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import monotonic

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run
import history_trial as history
from common import encode, require

PARENT = "f4440d1d3630c2c2af3e0230031517ab301f14d2"
SIDES = ("original", "reviewed")
REVS = (run.BASE, PARENT)
DATABASE = "_build/default/bench/database.exe"
NATIVE = "_build/default/bench/compare/native.exe"
TRIAL = "_build/default/bench/trials/trial.exe"
BINS = (run.CLI, run.ENGINE, run.PROBE, DATABASE, NATIVE, TRIAL, history.CLIENT)
TESTS = ("rule_plan", "model_index", "operation", "cli", "tfl_command")


def save(path, value):
    with path.open("x") as stream:
        stream.write(encode(value)+"\n")


def command(root, args, timeout=600, env=None):
    p = subprocess.run(args, cwd=root, capture_output=True, timeout=timeout, env=env)
    require(p.returncode == 0, (args, p.returncode, p.stdout[-800:], p.stderr[-800:]))
    return p.stdout, p.stderr


def images(root):
    return {b: run.digest((root/b).read_bytes()) for b in BINS}


def roots(work, out):
    info = json.loads((out/"builds.json").read_bytes())
    result = [work/s for s in SIDES]
    for root, revision in zip(result, REVS):
        build = info["builds"][root.name]
        require(build["commit"] == revision and images(root) == build["images"], "replaced build")
    return result


def build(work, out):
    work.mkdir()
    out.mkdir()
    subprocess.run(["git", "diff", "--exit-code", *REVS, "--", *run.build.INPUTS, "engine",
                    "bench/database.ml", "bench/dune", "test/evidence-v1.record",
                    *run.build.EXCLUDE], check=True)
    info = {}
    for side, rev in zip(SIDES, REVS):
        print("building", side, flush=True)
        root = work/side
        entry = run.prepare(root, rev)
        raw = subprocess.check_output(["git", "archive", "--format=tar", rev, "--", "test",
                                      "bench/dune", ":(glob)bench/*.ml", *run.build.EXCLUDE])
        subprocess.run(["tar", "-xf", "-"], cwd=root, input=raw, check=True)
        history.link(root)
        targets = ["test/test_"+name+".exe" for name in TESTS]
        command(root, ["dune", "build", *run.FLAGS, "bench/database.exe", "bench/compare/native.exe",
                       "bench/trials/trial.exe", *targets])
        entry["images"] = images(root)
        require(all(entry["images"][b] == v for b, v in entry["executables"].items()), side)
        info[side] = entry
    controls, diff = run.check_processes([work/s for s in SIDES])
    require(diff is None, "compiler drift")
    save(out/"builds.json", dict(builds=info, controls=controls, platform=platform.platform(),
         cpu=next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text()
                  .splitlines() if s.startswith("model name")),
         affinity=sorted(os.sched_getaffinity(0)), load=list(os.getloadavg()),
         protocol=run.digest((HERE/"integration-protocol.md").read_bytes())))


def recorded(work, out):
    saved = {}
    for root in roots(work, out):
        print("recorded", root.name, flush=True)
        stdout, stderr = command(root, ["dune","build",*run.FLAGS, "@bench/trials/recorded",
                                         "@bench/compare/verify","--sandbox=copy","--force"])
        suites = {}
        for name in TESTS:
            output, err = command(root, ["_build/default/test/test_"+name+".exe"])
            require(not err, (name, err[:300]))
            suites[name] = output.decode().strip()
        saved[root.name] = dict(stdout=stdout.decode(), stderr=stderr.decode(), tests=suites)
    require(saved["original"]["tests"] == saved["reviewed"]["tests"], "suite drift")
    save(out/"recorded.json", saved)


if __name__ == "__main__":
    task, work, out = sys.argv[1:]
    {"build": build, "recorded": recorded}[task](Path(work), Path(out))
