"""Deterministic offline readings of sealed evidence. No subset labels."""

from contextlib import contextmanager
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from time import monotonic_ns

from baseline_inputs import ROOT, jobs
from collect_graphs import LIMIT, ROW, SECOND
from reason_graphs import graph_records
from reason_tables import table_records
from zen_graph import encode


DESIGN = "a2ce139491dd4be8e8c498ac1eb781d0cdcb756f"


def expired(*_):
    raise TimeoutError("reason extraction deadline")


@contextmanager
def measurement(stats, name, start):
    before = monotonic_ns()
    remaining = min(12 * SECOND, start + ROW - before)
    if remaining <= 0:
        expired()
    signal.setitimer(signal.ITIMER_REAL, remaining / SECOND)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        stats[name] = monotonic_ns() - before


def extract(stream):
    start = monotonic_ns()
    costs = {}
    for task in ("dispatch", "review", "controls"):
        for job in jobs(task):
            with measurement(costs, job["domain"]["id"], start):
                for record in table_records(task, job):
                    print(encode(record), file=stream)
    graphs = graph_records()
    for _ in range(35):
        with measurement(costs, "graph", start):
            record = next(graphs)
            print(encode(record), file=stream)
        costs[record["id"]] = costs.pop("graph")
    if next(graphs, None) is not None:
        raise ValueError("unexpected graph output")
    return costs


def collect(directory):
    directory.mkdir(exist_ok=False)
    info = dict(design=DESIGN, adapter=subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        system=platform.platform(), python=platform.python_version(), load=os.getloadavg(),
        address_bytes=LIMIT, batch_seconds=12, overall_seconds=1800, work=262144)
    path = directory / "records.jsonl"
    try:
        with path.open("x") as stream:
            info["elapsed_ns"] = extract(stream)
        info["status"] = "complete"
    except (TimeoutError, OverflowError, MemoryError) as exc:
        info["status"] = {TimeoutError: "timeout", OverflowError: "work_refusal",
                          MemoryError: "memory_limit"}[type(exc)]
        raise
    finally:
        info.update(peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    bytes=path.stat().st_size)
        (directory / "environment.json").write_text(encode(info) + "\n")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    signal.signal(signal.SIGALRM, expired)
    if len(sys.argv) == 1:
        extract(sys.stdout)
    else:
        collect(Path(sys.argv[1]))
