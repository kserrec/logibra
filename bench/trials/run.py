"""Run Term Logibra's fixed pairs. Only --measure emits a candidate recording."""
import argparse
import json
import math
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter_ns

from checks import NORMALIZE, TARGETS, explanations, optimize, require
from programs import PROGRAMS, encode

HERE = Path(__file__).resolve().parent
TRIAL = "_build/default/bench/trials/trial.exe"
TFL = "_build/default/bin/tfl_command.exe"
DATALOG = ["racket", str(HERE / "datalog.rkt")]


def run(args, data, statuses=(0,)):
    payload = data.encode()
    start = perf_counter_ns()
    proc = subprocess.run(args, input=payload, capture_output=True, timeout=30)
    elapsed = (perf_counter_ns() - start) / 1_000_000
    require(proc.returncode in statuses,
            (args, proc.returncode, proc.stdout[:300], proc.stderr[:300]))
    if statuses == (0, 2):
        require((proc.returncode == 2) == (proc.stdout.strip() == b"This problem is infeasible"),
                (proc.returncode, proc.stdout))
    return proc.stdout, elapsed


def native_datalog(source, rows):
    # Independently exercise the ordinary language reader on the same clauses.
    plain = source.replace('"', '')
    predicates = re.findall(r"^([a-z]+)\(.*\)\?$", plain, re.M)
    require(len(predicates) == len(rows) == 2, predicates)
    expected = [f"{name}({', '.join(row)})." for name, group in zip(predicates, rows) for row in group]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "trial.rkt"
        path.write_text("#lang datalog\n" + plain + "\n", encoding="utf-8")
        output, _ = run(["racket", str(path)], "")
    require(sorted(filter(None, output.decode().splitlines())) == sorted(expected), output)


def logibra(source, mode, target):
    raw, elapsed = run([TRIAL] + mode, source)
    reply = json.loads(raw)
    require(reply["answer"] == target, (target, reply["answer"]))
    return reply, elapsed


def replay(source, target):
    reply, _ = logibra(source, ["check"], target)
    wire = reply["record"]
    summary = json.loads(run([TFL, "replay", "--json"], wire)[0])
    record = json.loads(wire)
    size = len(wire.encode())
    require(summary["ok"] and summary["source_id"] == record["source_id"]
            and summary["bytes"] == size, summary)
    # Keep the valid request intact and truncate the proof.
    invalid = json.loads(run([TFL, "replay", "--json"], wire[:-1], (2,))[0])
    require(invalid["errors"][0]["class"] == "invalid", invalid)
    return reply["work"], size, record


def solution(raw):
    if raw.strip() == b"This problem is infeasible":
        return None
    match = re.fullmatch(rb"\s*Value of objective function:\s*(\d+)(?:\.0+)?\s+"
                         rb"Actual values of the variables:\s+"
                         rb"x\s+(\d+)\s+y\s+(\d+)\s+z\s+(\d+)\s*", raw)
    require(match is not None, raw)
    return list(map(int, match.groups()))


def alternative(sources, mode, task, stage, target):
    if task == "counts":
        solves = [run(["lp_solve"], source, (0, 2)) for source in sources]
        elapsed = sum(ms for _, ms in solves)
        reply = {"answer": [solution(raw) for raw, _ in solves]}
    else:
        raw, elapsed = run(DATALOG + mode, sources[0])
        reply = json.loads(raw)
    check_other(task, stage, target, reply["answer"])
    return reply, elapsed


def check_other(task, stage, target, answer):
    result = optimize(stage, answer) if task == "counts" else NORMALIZE[task](answer)
    require(result == target, (task, result, target))


def sample_pair(task, stage, sources, target):
    # One unreported pair followed by nine measurements, alternating order.
    cold = [[], []]
    for i in range(10):
        for side in (0, 1) if i % 2 == 0 else (1, 0):
            if side == 0:
                _, ms = logibra(sources[0], [], target)
            else:
                _, ms = alternative(sources[1], [], task, stage, target)
            if i:
                cold[side].append(round(ms, 6))
    if task == "counts":
        return dict(cold=cold)
    left, _ = logibra(sources[0], ["batch"], target)
    right, _ = alternative(sources[1], ["batch"], task, stage, target)
    warm = [[round(ms, 6) for ms in reply["samples"]] for reply in (left, right)]
    return dict(cold=cold, warm=warm)


def timing(samples):
    require(len(samples) == 2, samples)
    for side in samples:
        require(len(side) == 9 and all(math.isfinite(ms) and ms > 0 for ms in side), side)
    return " / ".join(f"{median(side):.3f}" for side in samples)


def table_row(task, stage, result):
    left, right = result["inputs"]
    sizes = f"{len(left.encode())} / {sum(len(s.encode()) for s in right)}"
    warm = "—" if task == "counts" else timing(result["warm"])
    return (f"| {task} {stage} | {sizes} | {result['work']} | {result['bytes']} "
            f"| {timing(result['cold'])} | {warm} |")


def check(task, mode):
    targets = json.loads((HERE / "expected.json").read_bytes())[task]
    require(len(targets) == 4, task)
    if mode == "recorded":
        saved = json.loads((HERE / (task + ".json")).read_bytes())
        require(len(saved) == len(targets), task)
    results = []
    for stage, expected in enumerate(targets):
        target = TARGETS[task](stage, expected)
        source, other = PROGRAMS[task](stage)
        work, size, record = replay(source, target)
        explanations(stage, json.loads(source), record)
        result = dict(inputs=[source, other], work=work, bytes=size)
        if mode == "recorded":
            prior = saved[stage]
            require(all(prior[k] == v for k, v in result.items()), f"stale {task} {stage}")
            check_other(task, stage, target, prior["alternative"])
            row = table_row(task, stage, prior)
            require(row in (HERE / "README.md").read_text(encoding="utf-8").splitlines(), row)
            print(row)
            continue
        reply, _ = alternative(other, [], task, stage, target)
        if task != "counts":
            native_datalog(other[0], reply["answer"])
        if mode == "measure":
            result["alternative"] = reply["answer"]
            result.update(sample_pair(task, stage, result["inputs"], target))
            print(table_row(task, stage, result), file=sys.stderr)
            results.append(result)
        else:
            if mode == "show":
                print(source, *other, sep="\n")
                print("Returned by the alternative", reply["answer"])
            print(task, stage, target, "work", work, "replayed bytes", size)
    if mode == "measure":
        print("[\n" + ",\n".join(encode(item) for item in results) + "\n]")


def main():
    global TRIAL, TFL
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--measure", choices=PROGRAMS)
    action.add_argument("--show", choices=PROGRAMS)
    action.add_argument("--recorded", action="store_true",
                        help="run Logibra and validate recorded alternative outputs offline")
    parser.add_argument("--trial", default=TRIAL)
    parser.add_argument("--tfl", default=TFL)
    args = parser.parse_args()
    TRIAL, TFL = args.trial, args.tfl
    if args.measure:
        check(args.measure, "measure")
    elif args.show:
        check(args.show, "show")
    else:
        for task in PROGRAMS:
            check(task, "recorded" if args.recorded else "live")


if __name__ == "__main__":
    main()
