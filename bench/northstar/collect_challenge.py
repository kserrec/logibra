"""Run each development pair once. No reference predicates or grading."""

from importlib.metadata import version
from itertools import islice
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from time import monotonic_ns

from challenge_cases import ADDENDUM, DESIGN, assignment, generate, orders
from history import END
from policy_map import load
from zen_graph import Source, decode, encode


def execute(directory, index):
    import zen

    with (directory / "inputs.jsonl").open() as stream:
        assigned = decode(next(islice(stream, index, None)))
    domain = assigned["domain"]
    engine = zen.ZenEngine()
    ready = []
    reports = frozenset(load()[0])
    for source in assigned["sources"]:
        graph = source["graph"]
        decision = engine.create_decision(encode(graph))
        tables = [{r["_id"]: r["result"].strip("'") for r in node["content"]["rules"]}
                  for node in graph["nodes"][1:-1]]
        ready.append((Source(source["version"], reports, (), END), decision, tables))
    with (directory / (domain["id"] + ".jsonl")).open("x") as stream:
        for mask, order in orders(domain, reports):
            for model, decision, tables in ready:
                request = dict(order, version=model.version)
                record = dict(order=order["order"], mask=mask, version=model.version,
                              day=order["day"], cents=order["cents"])
                start = monotonic_ns()
                try:
                    point = model.point(request)
                    native = decision.evaluate(point)
                    record["elapsed_ns"] = monotonic_ns() - start
                    record["performance"] = native["performance"]
                    # Factor out the request and literal conclusions. A full
                    # native collect result must round-trip before saving.
                    restored = model.point(request)
                    record["matches"] = []
                    for i, table in enumerate(tables, 1):
                        key = f"hits{i}"
                        rows = [hit["row"] for hit in native["result"][key]]
                        restored[key] = [dict(row=r, result=table[r]) for r in rows]
                        record["matches"].append(rows)
                    if encode(native) != encode(dict(performance=record["performance"], result=restored)):
                        record["native"] = native
                        raise ValueError("native result did not round-trip")
                except Exception as exc:
                    record["failure"] = dict(kind=type(exc).__name__, detail=str(exc))
                    stream.write(encode(record) + "\n")
                    raise
                stream.write(encode(record) + "\n")
                stream.flush()


def collect(directory, task):
    start = monotonic_ns()
    if version("zen-engine") != "2.1.8":
        raise ValueError("expected zen-engine 2.1.8")
    if task == "review" and not (directory / "discovery/environment.json").is_file():
        raise ValueError("record discovery first")
    if task == "controls" and not (directory / "review/environment.json").is_file():
        raise ValueError("record the initial review before separate diagnostics")
    target = directory / task
    target.mkdir(parents=True, exist_ok=False)
    pairs = generate(task)
    with (target / "inputs.jsonl").open("x") as stream:
        for pair in pairs:
            stream.write(encode(assignment(pair)) + "\n")
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=ADDENDUM if task == "controls" else DESIGN,
                task=task, split="development", zen=version("zen-engine"),
                python=platform.python_version(), system=platform.platform(), cpu=cpu,
                load=os.getloadavg(), deadline_seconds=12, row_seconds=1800,
                address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0],
                attempts=[dict(id=p.domain["id"], status="unattempted") for p in pairs])
    receipt = target / "environment.json"
    receipt.write_text(encode(info) + "\n")
    for i, attempt in enumerate(info["attempts"]):
        begin = monotonic_ns()
        remaining = 1800 - (begin - start) / 1e9
        if remaining <= 0:
            break
        try:
            child = subprocess.run([sys.executable, "-EB", __file__, "one", str(target), str(i)],
                                   timeout=min(12, remaining), capture_output=True, text=True)
            if child.returncode:
                attempt.update(status="memory" if "MemoryError" in child.stderr else "process_failure",
                               detail=child.stderr, code=child.returncode)
            else:
                attempt["status"] = "complete"
        except subprocess.TimeoutExpired:
            attempt["status"] = "timeout"
        attempt["elapsed_ns"] = monotonic_ns() - begin
        if attempt["elapsed_ns"] >= 12_000_000_000 and attempt["status"] == "complete":
            attempt["status"] = "timeout"
        info.update(children=i + 1, peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                    peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        receipt.write_text(encode(info) + "\n")
    if any(a["status"] != "complete" for a in info["attempts"]):
        raise SystemExit("Incomplete reference execution. Retain attempts and withhold labels.")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2,) * 2)
    if len(sys.argv) == 4 and sys.argv[1] == "one":
        execute(Path(sys.argv[2]), int(sys.argv[3]))
    elif len(sys.argv) == 3 and sys.argv[1] in ("discovery", "review", "controls"):
        collect(Path(sys.argv[2]), sys.argv[1])
    else:
        raise SystemExit("usage: collect_challenge.py discovery|review|controls OUTPUT_ROOT")
