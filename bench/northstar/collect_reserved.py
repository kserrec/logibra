"""One serial run. No reference predicates, scoring or answer files in measured workers."""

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
from challenge_cases import PUBLIC, assignment, distinct, first_freeze, generate
import collect_logibra
import collect_python
import collect_symbolic
from collect_hybrid import arm
from hybrid_cases import path
from reserved_cases import (DESIGN, LIMIT, PINS, SECOND, SPLITS, digest, file_record, filename,
                            job_for, order, save, stages)
from zen_graph import decode, encode


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def host(revision, support, replay):
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    packages = {k: version(k) for k in PINS}
    ocaml, dune = command("ocamlc", "-version"), command("dune", "--version")
    if (packages != PINS or (ocaml, dune) != ("4.14.5", "3.25.0") or sys.version_info[:2] != (3, 12)
            or platform.machine() != "x86_64" or platform.system() != "Linux"):
        raise ValueError("expected the registered local toolchain")
    return dict(design=DESIGN, revision=revision, checkout=command("git", "rev-parse", "HEAD"),
                python=platform.python_version(), cpu=cpu, host=platform.platform(), load=os.getloadavg(),
                packages=packages, ocaml=ocaml, dune=dune, build="dune build (default profile)",
                executables={p.name: digest(p.read_bytes()) for p in (support, replay)},
                address_bytes=LIMIT, seconds=12, row_seconds=1800, work=8_000_000, query_ms=2000)


def schedules(directory, jobs):
    draws = {}
    for job in jobs:
        with TemporaryDirectory() as cwd:
            raw = subprocess.check_output([sys.executable, "-EB", ROOT / "replay_samples.py", "one"],
                                          cwd=cwd, input=encode(job).encode(), timeout=12)
            draws[job["domain"]["id"]] = decode(raw)
    save(directory / "draws.json", draws)


def discover(directory, job, support, remaining):
    for method in order(job):
        task = dict(job, method=method)
        dest = directory / filename(task)
        budget = remaining[method]
        if method == "logibra":
            row = collect_logibra.attempt(task, support, dest, budget)
        elif method == "z3":
            row = collect_symbolic.attempt(task, dest, budget)
        else:
            draws = directory / "draws.json" if method == "property" else None
            row = collect_python.attempt(task, directory, budget, draws)
        remaining[method] -= row.get("total_ns", 0)
        row["assignment"] = digest(encode(task).encode())
        if dest.is_file():
            row["record"] = file_record(dest)
        yield row


def review(directory, job, support, replay):
    done = {}
    for stage, side, previous in stages(job, done):
        row = arm(job, side, stage, directory, support, replay, previous)
        dest = path(directory, row["version"], stage)
        if dest.is_file():
            row["record"] = file_record(dest)
        done[stage, side] = row
        yield row


def reference(directory, job, index, remaining):
    name = job["domain"]["id"]
    row = dict(id=name, children=0, status="unattempted")
    if remaining > 0:
        tick = monotonic_ns()
        budget = min(12 * SECOND, remaining)
        row.update(children=1)
        try:
            child = subprocess.run([sys.executable, "-EB", ROOT / "collect_challenge.py", "one",
                                    directory, str(index)], capture_output=True, timeout=budget/SECOND)
            if child.returncode:
                status = "memory_limit" if b"MemoryError" in child.stderr else "process_failure"
                row.update(status=status, code=child.returncode, detail=child.stderr.decode(errors="replace"))
            else:
                row["status"] = "complete"
        except subprocess.TimeoutExpired:
            row["status"] = "timeout"
        row["elapsed_ns"] = monotonic_ns()-tick
        if row["status"] == "complete" and row["elapsed_ns"] > budget:
            row["status"] = "timeout"
    dest = directory / (name + ".jsonl")
    if dest.is_file():
        row["record"] = file_record(dest)
    yield row


def collect(root, task, split, pairs, info, support, replay, *, source=False):
    directory = root / ("reference-" + task if source else task) / split
    directory.mkdir(parents=True, exist_ok=False)
    jobs = [assignment(p) if source else job_for(p, info["revision"]) for p in pairs]
    with (directory / "inputs.jsonl").open("x") as stream:
        for job in jobs:
            print(encode(job), file=stream)
    if not source and task == "discovery":
        schedules(directory, jobs)
    begin = monotonic_ns()
    remaining = dict.fromkeys(order(jobs[0]), 1800 * SECOND) if not source else {}
    count = 0
    with (directory / "attempts.jsonl").open("x") as stream:
        for i, job in enumerate(jobs):
            if source:
                rows = reference(directory, job, i, 1800 * SECOND - (monotonic_ns()-begin))
            elif task == "discovery":
                rows = discover(directory, job, support, remaining)
            else:
                # Six pairs of at most twelve seconds per method are below the row cap.
                rows = review(directory, job, support, replay)
            for row in rows:
                print(encode(row), file=stream, flush=True)
                count += 1
            print(directory.parent.name, split, i+1, "/", len(jobs), flush=True)
    save(directory / "environment.json", dict(info, task=task, split=split, source=source,
         elapsed_ns=monotonic_ns()-begin, attempts=count,
         peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
         peak_child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
         inputs=file_record(directory / "inputs.jsonl"), records=file_record(directory / "attempts.jsonl")))


def run(mode, root, support, replay):
    rehearsal = mode == "rehearse"
    revision = PUBLIC if rehearsal else first_freeze()
    info = host(revision, support, replay)
    splits = ("development",) if rehearsal else SPLITS
    if not rehearsal:
        print("First freeze", revision, flush=True)
        needed = {"discovery": (), "review": ("discovery",), "reference": ("discovery", "review")}[mode]
        for task in needed:
            for split in splits:
                if not (root / task / split / "environment.json").is_file():
                    raise ValueError("seal preceding sets first")
    phases = ("discovery", "review", "reference") if rehearsal else (mode,)
    for phase in phases:
        if phase == "reference":
            all_cases = [p for task in ("discovery", "review", "controls") for p in generate(task)]
            if not rehearsal:
                all_cases.extend(p for t in ("discovery", "review") for s in splits for p in generate(t, s))
            if len(distinct(all_cases)) != (21 if rehearsal else 97):
                raise ValueError("incomplete assignment roster")
        for task in (("discovery", "review") if phase == "reference" else (phase,)):
            for split in splits:
                pairs = generate(task, split)
                collect(root, task, split, pairs[:1] if rehearsal else pairs, info, support, replay,
                        source=phase == "reference")


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    run(sys.argv[1], *(Path(p).resolve() for p in sys.argv[2:]))
