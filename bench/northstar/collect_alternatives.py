"""Cold SQLite and SWI-Prolog attempts with the Step 45.10 process harness."""

import os
from pathlib import Path
import platform
import resource
import sqlite3
import subprocess
import sys

from collect_graphs import LIMIT, ROOT, ROW, attempt
from graph_alternatives import METHODS, trace_control
from graph_cases import assignments, cases
from zen_graph import encode


DESIGN = "2f2ade8943dd2ddf7aad4528037c91129df30484"


def collect(target, exe):
    def output(*cmd):
        return subprocess.check_output(cmd, cwd=ROOT, text=True).strip()

    frozen = "".join(encode(case) + "\n" for case in cases())
    if (ROOT / "graph-inputs.jsonl").read_text() != frozen:
        raise ValueError("frozen graph mismatch")
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    with sqlite3.connect(":memory:") as db:
        source, = db.execute("SELECT sqlite_source_id()").fetchone()
    info = dict(design=DESIGN, adapter=output("git", "rev-parse", "HEAD"),
                python=platform.python_version(), system=platform.platform(), cpu=cpu,
                load=os.getloadavg(), sqlite=sqlite3.sqlite_version, sqlite_source=source,
                logic=output(exe, "--version"), build="distribution binaries",
                deadline_seconds=12, row_seconds=1800,
                address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0])
    target.mkdir(exist_ok=False)
    env = target / "environment.json"
    env.write_text(encode(info) + "\n")
    (target / "trace.json").write_text(encode(trace_control(exe)) + "\n")
    left = dict.fromkeys(METHODS, ROW)
    with (target / "attempts.jsonl").open("x") as stream:
        for method, graph in assignments(METHODS):
            record = attempt(method, graph, target, exe, left[method])
            left[method] -= record.get("total_ns", 0)
            print(encode(record), file=stream, flush=True)
    info.update(peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    env.write_text(encode(info) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply a fresh output directory and SWI-Prolog executable")
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
