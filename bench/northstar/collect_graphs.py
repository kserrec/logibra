"""One interleaved pass, with no oracle and no retries."""

import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from time import monotonic_ns

from baseline_inputs import ROOT
from graph_cases import assignments, cases
from zen_graph import decode, encode


DESIGN = "71b1fc92e5a3b85f95a4208643e70273502372cc"
COMPILER = "631163e83052d3238acaf9b11c6273553bd9491b"
LIMIT = 768 * 1024**2
SECOND = 10**9
ROW = 1800 * SECOND


def filename(method, graph):
    return f'{method}-{graph["id"]}.json'


def attempt(method, graph, target, exe, remaining):
    start = monotonic_ns()
    raw = encode(graph).encode()
    path = target / filename(method, graph)
    record = dict(task="graphs", method=method, id=graph["id"], source_bytes=len(raw), children=0)
    if remaining <= 0:
        return dict(record, status="unattempted")
    budget = min(remaining, 12 * SECOND)
    for stage in ("producer", "check"):
        tick = monotonic_ns()
        command = [sys.executable, "-ESB", ROOT / "graph_worker.py", method, stage, path, exe]
        with subprocess.Popen(command, start_new_session=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            expired = False
            try:
                out, err = child.communicate(raw, timeout=max(0, start + budget - monotonic_ns()) / SECOND)
            except subprocess.TimeoutExpired:
                expired = True
                os.killpg(child.pid, signal.SIGKILL)
                out, err = child.communicate()
            record[stage + "_ns"] = monotonic_ns() - tick
            record["children"] += 1 + int(out.startswith(b"started\n"))
            if child.returncode or expired:
                detail = err.decode(errors="replace")
                memory = "MemoryError" in detail or "Out of memory" in detail
                status = "timeout" if expired else "memory_limit" if memory else "process_failure"
                record.update(status=status, stopped=stage, detail=detail, code=child.returncode)
                break
            info = record[stage] = decode(out.splitlines()[-1])
            if "status" in info:
                record.update(status=info["status"], stopped=stage)
                break
            if monotonic_ns() - start > budget:
                record.update(status="timeout", stopped=stage)
                break
    else:
        record["status"] = "complete"
    record["total_ns"] = monotonic_ns() - start
    if record["status"] == "complete" and record["total_ns"] > budget:
        record.update(status="timeout", stopped=stage)
    if path.exists():
        record.update(file=path.name, evidence_bytes=path.stat().st_size)
    return record


def collect(target, exe):
    def output(*cmd):
        return subprocess.check_output(cmd, cwd=ROOT, text=True).strip()

    if not exe.is_file() or (ROOT / "graph-inputs.jsonl").read_text() != "".join(
            encode(case) + "\n" for case in cases()):
        raise ValueError("driver or frozen input mismatch")
    target.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=DESIGN, compiler=COMPILER, adapter=output("git", "rev-parse", "HEAD"),
                python=platform.python_version(), system=platform.platform(), cpu=cpu,
                load=os.getloadavg(), ocaml=output("ocamlc", "-version"), dune=output("dune", "--version"),
                build="timeout 600 opam exec -- dune build bench/northstar/graph_driver.exe",
                deadline_seconds=12, row_seconds=1800, work=8_000_000,
                address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0])
    env = target / "environment.json"
    env.write_text(encode(info) + "\n")
    left = dict(python=ROW, logibra=ROW)
    with (target / "attempts.jsonl").open("x") as stream:
        for method, graph in assignments():
            record = attempt(method, graph, target, exe, left[method])
            left[method] -= record.get("total_ns", 0)
            print(encode(record), file=stream, flush=True)
    info.update(peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    env.write_text(encode(info) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply a fresh output directory and graph driver")
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
