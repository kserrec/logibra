"""Utilities for the offline extension. Pass a new output directory per run."""
import json
import platform
import sqlite3
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NATIVE = ROOT / "_build/default/bench/compare/native.exe"
TRIAL = ROOT / "_build/default/bench/trials/trial.exe"


def require(condition, context):
    if not condition:
        raise ValueError(context)


def encode(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def save(directory, name, data):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / name).open("x", encoding="utf-8") as out:
        out.write(encode(data) + "\n")


def environment():
    cpu = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
               if s.startswith("model name"))
    return dict(cpu=cpu, system=platform.platform(), python=platform.python_version(),
                sqlite=sqlite3.sqlite_version,
                ocaml=subprocess.check_output(["opam", "exec", "--", "ocamlc", "-version"],
                                              text=True).strip(),
                packages={p: version(p) for p in ("hypothesis", "zen-engine", "z3-solver",
                                                   "sortedcontainers")})


def timed(fn):
    start = perf_counter_ns()
    result = fn()
    return result, (perf_counter_ns() - start) / 1e6


def samples(fn, check, n=9):
    check(fn())
    times = []
    for _ in range(n):
        result, ms = timed(fn)
        check(result)
        times.append(ms)
    return times


def limits():
    import resource
    ceiling = 768 * 1024 ** 2
    resource.setrlimit(resource.RLIMIT_AS, (ceiling, ceiling))


def child(script, *args):
    command = [sys.executable, "-EB", str(HERE / script), *map(str, args)]
    try:
        p = subprocess.run(command, timeout=12, capture_output=True, preexec_fn=limits)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    if p.returncode:
        return dict(status="error", code=p.returncode, error=p.stderr.decode()[-450:])
    return json.loads(p.stdout)
