"""Single source execution of the 2025 Northstar revision history."""

from importlib.metadata import version
import os
from pathlib import Path
import platform
import resource
import sys
from time import monotonic_ns

from history import build, requests
from history_cases import assignments
from history_trace import pack
from zen_graph import document, encode


def collect(directory):
    import zen

    if version("zen-engine") != "2.1.8":
        raise ValueError("recording requires zen-engine 2.1.8")
    directory.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design="8ca0472aa891881b9547c23b342f8a89957d9f9f",
                python=platform.python_version(), system=platform.platform(), cpu=cpu,
                zen=version("zen-engine"), load=os.getloadavg(), trace=True,
                address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0], deadline_seconds=12)
    models, _ = build()
    jobs = [(kind, req) for month, kind, order in assignments()
            for req in requests(models, month, kind, order)]
    info["assigned"] = len(jobs)
    receipt = directory / "environment.json"
    receipt.write_text(encode(info) + "\n")
    decisions, guards = {}, {}
    engine = zen.ZenEngine()
    with (directory / "graphs.jsonl").open("x") as stream:
        for model in models.values():
            graph = document(model)
            stream.write(encode(dict(version=model.version, graph=graph)) + "\n")
            decisions[model.version] = engine.create_decision(encode(graph))
            guards[model.version] = {}

    failed = False
    with (directory / "records.jsonl").open("x") as stream:
        for kind, request in jobs:
            key = request["version"]
            known = set(guards[key])
            entry = dict(request=request)
            start = monotonic_ns()
            try:
                point = models[int(key[-2:])].point(request)
                entry["response"] = decisions[key].evaluate(point, {"trace": True})
                entry["elapsed_ns"] = monotonic_ns() - start
                entry = pack(entry, guards[key])
            except Exception as exc:
                failed = True
                entry.setdefault("elapsed_ns", monotonic_ns() - start)
                entry["failure"] = dict(kind=type(exc).__name__, detail=str(exc))
            # Store a native guard with its first use so any complete
            # prefix of the run remains readable after a timeout.
            added = {r: guards[key][r] for r in guards[key].keys() - known}
            stream.write(encode(dict(kind=kind, guards=added, entry=entry)) + "\n")
            stream.flush()
    info.update(peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, children=0)
    receipt.write_text(encode(info) + "\n")
    if failed:
        raise SystemExit("Source execution failed. See the retained records.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a new recording directory")
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2,) * 2)
    collect(Path(sys.argv[1]))
