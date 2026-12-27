"""One registered pass. Shared source and completed baseline consume the branch budget."""

from hashlib import sha256
from importlib.metadata import version
import os
from pathlib import Path
import platform
import resource
import signal
import subprocess
import sys
from time import monotonic_ns

from baseline_inputs import ROOT, jobs
from hybrid_cases import batches, evidence_input, evidence_units, path
from zen_graph import decode, encode


DESIGN = "6eca7f10f3e7b995762650471ee712b36baa20b3"
LIMIT = 768 * 1024**2
SECOND = 10**9


def run_child(cmd, data, deadline):
    start = monotonic_ns()
    if start >= deadline:
        return dict(status="timeout", results=[], elapsed_ns=0)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          start_new_session=True) as child:
        expired = False
        try:
            out, err = child.communicate(data, timeout=max(0, deadline-monotonic_ns())/SECOND)
        except subprocess.TimeoutExpired:
            expired = True
            os.killpg(child.pid, signal.SIGKILL)
            out, err = child.communicate()
    lines = out.split(b"\n")
    results = list(map(decode, lines[:-1]))
    if expired or child.returncode:
        status = "memory_limit" if b"MemoryError" in err or b"Out of memory" in err else "process_failure"
        end = dict(status="timeout" if expired else status, code=child.returncode,
                   detail=err.decode(errors="replace"), partial=lines[-1].decode(errors="replace"))
    else:
        end = results.pop()
    return dict(end, results=results, elapsed_ns=monotonic_ns()-start)


def count_children(report):
    # If the deadline expired before launch, no worker ran. A worker
    # killed before reporting its nested process leaves only a lower bound.
    return int(report["elapsed_ns"] > 0) + int(report.get("native_kib", 0) > 0)


def arm(job, side, stage, directory, support, replay, prior):
    start = monotonic_ns()
    version_id = job["sources"][side]["version"]
    info = dict(version=version_id, stage=stage, children=0)
    if any(item["status"] != "complete" for item in prior):
        return dict(info, status="unattempted")
    spent = sum(item["elapsed_ns"] for item in prior)
    deadline = start + 12 * SECOND - spent
    data = encode([job, side]).encode()
    filename = path(directory, version_id, stage)
    cmd = [sys.executable, "-EB", ROOT / "hybrid_worker.py", stage, filename, support]
    produced = run_child(cmd, data, deadline)
    native = stage in ("replace", "extra", "drop-replace", "logibra")
    info.update(input_bytes=len(data), input_sha256=sha256(data).hexdigest(),
                producer=produced, children=count_children(produced),
                artifact_bytes=filename.stat().st_size if produced["elapsed_ns"] and filename.exists() else 0)
    status = produced["status"]
    if status == "complete" and stage in ("index", "replace", "extra", "python", "logibra"):
        cmd = [sys.executable, "-ESB", ROOT / "hybrid_check.py", stage, directory, replay]
        check = run_child(cmd, data, deadline)
        info["children"] += count_children(check)
        info["check"] = check
        status = check["status"]
        for entry in check["results"]:
            if status == "complete" and native and entry["replay"]["status"] != "accepted":
                reason = entry["replay"]["status"]
                status = {"resource_limit": "work_refusal", "incomplete_search": "incomplete",
                          "internal": "process_failure", "unsupported": "unsupported"}.get(reason, "rejected")
    end = monotonic_ns()
    if end > deadline and status == "complete":
        status = "timeout"
    return dict(info, status=status, elapsed_ns=end-start, charged_ns=end-start+spent)


def sequence():
    for job, side, stages in batches():
        for stage in stages:
            yield job, side, stage
    director = dict(next(jobs("dispatch")), task="dispatch")
    for stage in ("drop-index", "drop-replace"):
        yield director, 1, stage


def prerequisites(stage):
    return {"index": ["zen"], "replace": ["zen"], "extra": ["zen", "index"]}.get(stage, [])


def evidence(unit, directory, replay):
    start = monotonic_ns()
    deadline = start + 12 * SECOND
    try:
        data = encode(evidence_input(directory, unit)).encode()
    except (FileNotFoundError, ValueError, KeyError, IndexError, StopIteration) as exc:
        return dict(unit=unit, status="unattempted", detail=str(exc), children=0)
    cmd = [sys.executable, "-ESB", ROOT / "hybrid_check.py", "evidence", directory, replay]
    checked = run_child(cmd, data, deadline)
    end = monotonic_ns()
    status = "timeout" if end > deadline else checked["status"]
    return dict(unit=unit, input_bytes=len(data), input_sha256=sha256(data).hexdigest(),
                children=count_children(checked),
                status=status, check=checked, elapsed_ns=end-start)


def collect(directory, support, replay):
    directory.mkdir(exist_ok=False)
    def command(*args):
        return subprocess.check_output(args, cwd=ROOT, text=True).strip()

    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    env = dict(design=DESIGN, implementation=command("git", "rev-parse", "HEAD"),
               python=platform.python_version(), system=platform.platform(), cpu=cpu, load=os.getloadavg(),
               compiler=command("ocamlc", "-version"), dune=command("dune", "--version"),
               executables={e.name: sha256(e.read_bytes()).hexdigest() for e in (support, replay)},
               zen=version("zen-engine"), address_bytes=LIMIT, unit_seconds=12, work=8_000_000)
    done = {}
    with (directory / "attempts.jsonl").open("x") as stream:
        for job, side, stage in sequence():
            key = job["sources"][side]["version"]
            previous = [done[key, k] for k in prerequisites(stage)]
            record = arm(job, side, stage, directory, support, replay, previous)
            print(encode(record), file=stream, flush=True)
            done[key, stage] = record
    with (directory / "evidence.jsonl").open("x") as stream:
        for unit in evidence_units():
            print(encode(evidence(unit, directory, replay)), file=stream, flush=True)
    env.update(peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (directory / "environment.json").write_text(encode(env) + "\n")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    collect(*(Path(a).resolve() for a in sys.argv[1:]))
