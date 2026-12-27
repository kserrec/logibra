"""Collect a single first attempt for each pair before reading the labels."""

from importlib.metadata import version
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

from baseline_inputs import ROOT
from symbolic_cases import DESIGN, PINS, LIMIT, QUERY_MS, SECOND, assignments, filename, write
from zen_graph import decode, encode


def attempt(job, path, remaining):
    start = monotonic_ns()
    raw = encode(job).encode()
    entry = dict(task=job["task"], id=job["domain"]["id"], method=job["method"],
                 source_bytes=len(raw), children=0)
    if remaining <= 0:
        return dict(entry, status="unattempted")
    deadline = start + min(remaining, 12 * SECOND)
    with TemporaryDirectory(prefix="northstar-z3-") as cwd:
        for step, script in (("producer", "symbolic_worker.py"), ("check", "check_symbolic.py")):
            tick = monotonic_ns()
            entry["children"] += 1
            try:
                child = subprocess.run([sys.executable, "-EB", ROOT / script, path], cwd=cwd,
                                       input=raw, capture_output=True,
                                       timeout=max(0, (deadline - tick) / SECOND))
            except subprocess.TimeoutExpired:
                entry.update(status="timeout", stopped=step)
                break
            finally:
                entry[step + "_ns"] = monotonic_ns() - tick
            if child.returncode:
                detail = child.stderr.decode(errors="replace")
                status = "memory_limit" if "MemoryError" in detail else "process_failure"
                entry.update(status=status, stopped=step, code=child.returncode, detail=detail)
                break
            info = decode(child.stdout)
            entry[step] = info
            if "status" in info:
                entry.update(status=info["status"], stopped=step)
                break
        else:
            entry["status"] = "complete"
    if path.exists():
        entry.update(file=path.name, evidence_bytes=path.stat().st_size)
    entry["total_ns"] = monotonic_ns() - start
    if entry["status"] == "complete" and start + entry["total_ns"] > deadline:
        entry.update(status="timeout", stopped=step)
    return entry


def collect(target):
    if any(version(package) != pin for package, pin in PINS.items()):
        raise ValueError("use registered optional packages")
    target.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=DESIGN, python=platform.python_version(), system=platform.platform(),
                cpu=cpu, load=os.getloadavg(), packages=PINS, deadline_seconds=12,
                row_seconds=1800, query_ms=QUERY_MS, address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0])
    env = target / "environment.json"
    env.write_text(encode(info) + "\n")
    left = dict.fromkeys(("discovery", "shipping"), 1800 * SECOND)
    with (target / "attempts.jsonl").open("x") as stream:
        for job in assignments():
            row = attempt(job, target / filename(job), left[job["task"]])
            left[job["task"]] -= row.get("total_ns", 0)
            write(stream, row)
    info.update(peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    env.write_text(encode(info) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a new output directory")
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(Path(sys.argv[1]).resolve())
