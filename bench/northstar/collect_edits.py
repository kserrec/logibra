"""One fresh ZEN pass for each registered review version. No reference inputs."""

from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from time import monotonic_ns

from baseline_inputs import ROOT, jobs, seed
from edits import search
from python_model import read
from python_search import candidates, request
from zen_graph import UnsupportedGraph, decode, encode


DESIGN = "69ef123d1a824ff87dffc5f5f4e9790057c22561"
LIMIT = 768 * 1024**2
SECOND = 10**9


def assignments():
    cases = []
    for task in ("dispatch", "review", "controls"):
        for job in jobs(task):
            for side, source in enumerate(job["sources"]):
                cases.append(dict(task=task, domain=job["domain"], side=side, source=source))
    return sorted(cases, key=lambda j: seed(j["task"], j["domain"]["id"], j["side"], "edits"))


def identity(job):
    return dict(task=job["task"], id=job["domain"]["id"], side=job["side"],
                version=job["source"]["version"],
                assignment=sha256(encode(job).encode()).hexdigest())


def execute(job, stream):
    import zen

    if version("zen-engine") != "2.1.8":
        raise UnsupportedGraph("expected zen-engine 2.1.8")
    domain, source = job["domain"], job["source"]
    dated = job["task"] != "dispatch"
    declared = domain["flags"] + domain["fixed"]
    if (len(domain["flags"]) != (6 if dated else 9) or len(declared) != len(set(declared))
            or domain["days"] != (["2025-07-01"] if dated else [None])
            or domain["prices"] != ([5000] if dated else [None])):
        raise ValueError("unexpected review domain")
    model = read(source, dated, declared)
    engine = zen.ZenEngine()
    decision = engine.create_decision(encode(source["graph"]))
    states = []
    goal = domain["question"]
    for point in candidates(dict(job, method="zen-python"), [model]):
        req = request(model, domain, point)
        raw = model.point(req)
        tick = monotonic_ns()
        response = decision.evaluate(raw, {"trace": False})
        elapsed = monotonic_ns() - tick
        print(encode(dict(request=req, response=response, elapsed_ns=elapsed)),
              file=stream, flush=True)
        signs = {hit["result"] for node in source["graph"]["nodes"][1:-1]
                 for hit in response["result"][node["id"]]}
        states.append(int(goal + ".support" in signs) + 2 * int(goal + ".opposition" in signs))
    if len(states) != 1 << len(domain["flags"]):
        raise ValueError("incomplete source table")
    editable = 31 if dated else 511
    for mask, state in enumerate(states):
        tick = monotonic_ns()
        answer, count = search(states, mask, editable)
        elapsed = monotonic_ns() - tick
        print(encode(dict(mask=mask, state=state, edits=answer, candidates=editable + 1,
                          comparisons=count, elapsed_ns=elapsed)), file=stream, flush=True)


def worker(path):
    try:
        with path.open("x") as stream:
            execute(decode(sys.stdin.buffer.read()), stream)
    except (ModuleNotFoundError, UnsupportedGraph, ValueError, MemoryError, OverflowError) as exc:
        status = {ModuleNotFoundError: "unavailable", UnsupportedGraph: "unsupported",
                  ValueError: "invalid_input", MemoryError: "memory_limit",
                  OverflowError: "work_refusal"}.get(type(exc), "invalid_input")
        result = dict(status=status, detail=str(exc))
    else:
        result = dict(status="complete")
    print(encode(dict(result, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))


def attempt(job, directory, end):
    start = monotonic_ns()
    record = identity(job)
    if start >= end:
        return dict(record, children=0, status="unattempted")
    path = directory / (record["version"] + ".jsonl")
    deadline = min(end, start + 12 * SECOND)
    try:
        child = subprocess.run([sys.executable, "-EB", __file__, "--worker", path],
                               input=encode(job).encode(), capture_output=True,
                               timeout=max(0, deadline - monotonic_ns()) / SECOND)
    except subprocess.TimeoutExpired:
        record.update(status="timeout")
    else:
        if child.returncode:
            record.update(status="process_failure", code=child.returncode,
                          detail=child.stderr.decode(errors="replace"))
        else:
            record.update(decode(child.stdout))
    finish = monotonic_ns()
    if finish > deadline and record["status"] == "complete":
        record.update(status="timeout")
    return dict(record, children=1, total_ns=finish - start,
                bytes=path.stat().st_size if path.exists() else 0)


def collect(directory):
    directory.mkdir(exist_ok=False)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    info = dict(design=DESIGN, adapter=subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        python=platform.python_version(), system=platform.platform(), cpu=cpu, load=os.getloadavg(),
        address_bytes=LIMIT, unit_seconds=12, overall_seconds=1800, trace=False)
    start = monotonic_ns()
    with (directory / "attempts.jsonl").open("x") as stream:
        for job in assignments():
            print(encode(attempt(job, directory, start + 1800 * SECOND)), file=stream, flush=True)
    try:
        info["zen"] = version("zen-engine")
    except PackageNotFoundError:
        info["zen"] = None
    info.update(elapsed_ns=monotonic_ns() - start,
                peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (directory / "environment.json").write_text(encode(info) + "\n")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    if sys.argv[1:2] == ["--worker"]:
        worker(Path(sys.argv[2]))
    elif len(sys.argv) == 2:
        collect(Path(sys.argv[1]).resolve())
    else:
        raise SystemExit("supply a new output directory")
