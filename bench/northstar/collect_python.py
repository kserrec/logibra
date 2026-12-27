"""Run the Step 45.7 rehearsal once. Do not load the grading tables."""

from datetime import date
from importlib.metadata import version
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic_ns

from baseline_inputs import DESIGN, ROOT, TASKS, assignments, shipping
from zen_graph import decode, encode


def attempt(job, target, budget, draws=None):
    timer = monotonic_ns()
    raw = encode(job).encode()
    record = dict(task=job["task"], method=job["method"], id=job["domain"]["id"],
                  source_bytes=len(raw), children=0)
    if budget <= 0:
        return dict(record, status="unattempted")
    filename = f'{record["task"]}-{record["method"]}-{record["id"]}.json'
    output = target / filename
    deadline = timer + min(budget, 12_000_000_000)
    step = "producer"
    with TemporaryDirectory(prefix="northstar-python-") as cwd:
        for step, script in (("producer", "python_worker.py"), ("check", "check_python.py")):
            start = monotonic_ns()
            record["children"] += 1
            try:
                extra = [draws] if step == "check" and draws is not None else []
                child = subprocess.run([sys.executable, "-EB", str(ROOT / script), str(output), *extra],
                                       cwd=cwd, input=raw, capture_output=True,
                                       timeout=max(0, (deadline - start) / 1e9))
            except subprocess.TimeoutExpired:
                record.update(status="timeout", stopped=step)
                break
            record[step + "_ns"] = monotonic_ns() - start
            if child.returncode:
                detail = child.stderr.decode(errors="replace")
                status = "memory_limit" if "MemoryError" in detail else "process_failure"
                record.update(status=status, stopped=step, detail=detail, code=child.returncode)
                break
            if step == "producer":
                record.update(file=filename, evidence_bytes=output.stat().st_size)
                details = decode(child.stdout)
                record.update(details)
                if "status" in details:
                    break
        else:
            record["status"] = "complete"
    end = monotonic_ns()
    if end > deadline and record["status"] == "complete":
        record.update(status="timeout", stopped=step)
    record["total_ns"] = end - timer
    return record


def shipping_source(target):
    """Native outputs for the public single-table partition, outside method timing."""
    import zen

    sources = {s["version"]: s for case in shipping() for s in case["sources"]}
    with (target / "shipping-source.jsonl").open("x") as stream:
        for name, source in sorted(sources.items()):
            decision = zen.ZenEngine().create_decision(encode(source["graph"]))
            for cents in (0, 4999, 5000, 5001, 10000):
                for mask in range(8):
                    reports = {k: bool(mask & bit) for k, bit in (("member", 1), ("promo", 2), ("hold", 4))}
                    point = dict(order=f"shipping-{cents}-{mask}", version=name, reports=reports,
                                 cents=cents, day="2025-07-01", day_number=date(2025, 7, 1).toordinal())
                    result = decision.evaluate(point)
                    stream.write(encode(dict(request=point, response=result)) + "\n")


def collect(target):
    target = target.resolve()
    packages = {"zen-engine": "2.1.8", "hypothesis": "6.178.0", "sortedcontainers": "2.4.0"}
    for name, pin in packages.items():
        if version(name) != pin:
            raise ValueError(f"expected {name} {pin}")
    target.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=DESIGN, python=platform.python_version(), system=platform.platform(),
                cpu=cpu, load=os.getloadavg(), packages=packages, deadline_seconds=12,
                row_seconds=1800, address_bytes=resource.getrlimit(resource.RLIMIT_AS)[0])
    (target / "environment.json").write_text(encode(info) + "\n")
    with (target / "attempts.jsonl").open("x") as stream:
        for task, methods in TASKS.items():
            left = dict.fromkeys(methods, 1_800_000_000_000)
            for job in assignments(task):
                record = attempt(job, target, left[job["method"]])
                left[job["method"]] -= record.get("total_ns", 0)
                stream.write(encode(record) + "\n")
                stream.flush()
    shipping_source(target)
    info.update(peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                peak_parent_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (target / "environment.json").write_text(encode(info) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a new output directory")
    resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2,) * 2)
    collect(Path(sys.argv[1]))
