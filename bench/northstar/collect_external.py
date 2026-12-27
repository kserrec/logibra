"""Bounded fresh processes for source checks. Keep every attempt before scoring."""

from hashlib import sha256
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from time import monotonic_ns

from baseline_inputs import ROOT
from external_cases import METHODS, project, schedule
from zen_graph import decode, encode


DESIGN = "b77c55598a95999665ae87159a35f038cd97f3f7"
LIMIT = 768 * 1024**2
SECOND = 10**9


def sizes(source, artifact):
    return dict(source_bytes=len(source), source_sha256=sha256(source).hexdigest(),
                artifact_bytes=len(artifact), artifact_sha256=sha256(artifact).hexdigest())


def invoke(unit, exe, source, artifact, deadline):
    mode = "batch" if unit["case"] == "batch" else "pair"
    cmd = [sys.executable, "-ESB", ROOT / "check_external.py", exe, mode]
    with subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        expired = False
        try:
            out, err = child.communicate(source + artifact, timeout=max(0, deadline-monotonic_ns()) / SECOND)
        except subprocess.TimeoutExpired:
            expired = True
            os.killpg(child.pid, signal.SIGKILL)
            out, err = child.communicate()
        lines = out.split(b"\n")
        results = list(map(decode, lines[:-1]))
        if expired or child.returncode:
            status = "memory_limit" if b"MemoryError" in err or b"Out of memory" in err else "process_failure"
            return dict(results=results, status="timeout" if expired else status,
                        detail=err.decode(errors="replace"), code=child.returncode,
                        partial=lines[-1].decode(errors="replace"))
        final = results.pop()
        return dict(final, results=results)


def attempt(unit, exe, remaining):
    if remaining <= 0:
        return dict(unit=unit, status="unattempted", children=0, results=[], total_ns=0)
    start = monotonic_ns()
    deadline = start + min(12 * SECOND, remaining)
    source, artifact = project(unit)
    info = dict(unit=unit, **sizes(source, artifact), children=0,
                prepare_ns=monotonic_ns() - start)
    if monotonic_ns() >= deadline:
        info.update(status="timeout", results=[])
    else:
        info["children"] = 1 + int(unit["method"] == "logibra")
        info.update(invoke(unit, exe, source, artifact, deadline))
    finish = monotonic_ns()
    if finish > deadline and info["status"] == "complete":
        info["status"] = "timeout"
    return dict(info, total_ns=finish-start)


def collect(directory, exe):
    directory.mkdir(exist_ok=False)
    def command(*args):
        return subprocess.check_output(args, cwd=ROOT, text=True).strip()

    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=DESIGN, implementation=command("git", "rev-parse", "HEAD"),
                python=platform.python_version(), system=platform.platform(), cpu=cpu, load=os.getloadavg(),
                compiler=command("ocamlc", "-version"), dune=command("dune", "--version"),
                replay_sha256=sha256(exe.read_bytes()).hexdigest(), address_bytes=LIMIT,
                unit_seconds=12, method_seconds=1800, work=8_000_000)
    budget = dict.fromkeys(METHODS, 1800 * SECOND)
    with (directory / "attempts.jsonl").open("x") as stream:
        for unit in schedule():
            method = unit["method"]
            entry = attempt(unit, exe, budget[method])
            print(encode(entry), file=stream, flush=True)
            budget[method] -= entry["total_ns"]
    info.update(peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (directory / "environment.json").write_text(encode(info) + "\n")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
