"""Collect once into a new directory. No Python results or labels as inputs."""

from importlib.metadata import version
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

from baseline_inputs import ROOT, TASKS, jobs
from logibra_records import write
from zen_graph import decode, encode


DESIGN = "a4e3fc9ebfc3f528ad6fc605be486aaa8c7bf01e"
COMPILER = "631163e83052d3238acaf9b11c6273553bd9491b"
LIMIT = 768 * 1024**2
SECONDS = 1_000_000_000


def assignments():
    for task in TASKS:
        for case in jobs(task):
            yield dict(task=task, method="logibra", **case)


def filename(job):
    return f'{job["task"]}-logibra-{job["domain"]["id"]}.jsonl'


def progress(record, step, output):
    # Preserve completed replay counts and costs even when the clock stops
    # the checker before it returns the final scan.
    lines = output.splitlines()
    if lines and lines[0] == b"started":
        record["children"] += 1
    if step == "check":
        record["replay_cpu_us"] = [int(v) for v in lines if v.isdigit()]


def attempt(job, exe, path, remaining):
    start = monotonic_ns()
    raw = encode(job).encode()
    record = dict(task=job["task"], method=job["method"], id=job["domain"]["id"],
                  source_bytes=len(raw), children=0)
    if remaining <= 0:
        return dict(record, status="unattempted")
    deadline = start + min(remaining, 12 * SECONDS)
    with TemporaryDirectory(prefix="northstar-support-") as cwd:
        for step, script in (("producer", "logibra_worker.py"), ("check", "check_logibra.py")):
            tick = monotonic_ns()
            cmd = [sys.executable, "-EB", ROOT / script, path, exe]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, cwd=cwd, start_new_session=True) as child:
                record["children"] += 1
                try:
                    output, errors = child.communicate(raw, timeout=max(0, (deadline-monotonic_ns()) / SECONDS))
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL)
                    output, errors = child.communicate()
                    progress(record, step, output)
                    record[step + "_ns"] = monotonic_ns() - tick
                    record.update(status="timeout", stopped=step, detail=errors.decode(errors="replace"))
                    break
                record[step + "_ns"] = monotonic_ns() - tick
                progress(record, step, output)
                if child.returncode:
                    detail = errors.decode(errors="replace")
                    status = "memory_limit" if "MemoryError" in detail or "Out of memory" in detail else "process_failure"
                    record.update(status=status, stopped=step, detail=detail, code=child.returncode)
                    break
                info = decode(output.splitlines()[-1])
                record[step] = info
                if "status" in info:
                    record.update(status=info["status"], stopped=step)
                    break
        else:
            record["status"] = "complete"
    if path.exists():
        record.update(file=path.name, evidence_bytes=path.stat().st_size)
    record["total_ns"] = monotonic_ns() - start
    if record["total_ns"] > deadline - start and record["status"] == "complete":
        record.update(status="timeout", stopped=step)
    return record


def collect(target, exe):
    if version("zen-engine") != "2.1.8" or not exe.is_file():
        raise ValueError("expected ZEN 2.1.8 and the native driver")
    target.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=DESIGN, compiler=COMPILER, python=platform.python_version(),
                system=platform.platform(), cpu=cpu, load=os.getloadavg(),
                ocaml=subprocess.check_output(["ocamlc", "-version"], text=True).strip(),
                dune=subprocess.check_output(["dune", "--version"], text=True).strip(),
                build="dune build bench/northstar/support_driver.exe", zen=version("zen-engine"),
                deadline_seconds=12, row_seconds=1800, work=8_000_000,
                address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0])
    env = target / "environment.json"
    env.write_text(encode(info) + "\n")
    left = dict.fromkeys(TASKS, 1800 * SECONDS)
    with (target / "attempts.jsonl").open("x") as stream:
        for job in assignments():
            task = job["task"]
            record = attempt(job, exe, target / filename(job), left[task])
            left[task] -= record.get("total_ns", 0)
            write(stream, **record)
    info.update(peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    env.write_text(encode(info) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply a new output directory and driver")
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
