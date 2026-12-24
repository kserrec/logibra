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
TASKS = {"classes": "Eligibility", "routes": "Escalation routes", "counts": "Missing credentials"}
TRIAL = "_build/default/bench/trials/trial.exe"
TFL = "_build/default/bin/tfl_command.exe"
DATALOG = ["racket", str(HERE / "datalog.rkt")]


def decode(raw):
    # Duplicate names can hide an earlier, contradictory answer.
    def unique(pairs):
        fields = dict(pairs)
        require(len(fields) == len(pairs), "duplicate JSON field")
        return fields

    def invalid(token):
        raise ValueError(f"invalid JSON number {token}")

    # json.loads on bytes otherwise accepts UTF-16 and UTF-32 as well.
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)


def execute(args, data, statuses):
    payload = data.encode()
    start = perf_counter_ns()
    proc = subprocess.run(args, input=payload, capture_output=True, timeout=30)
    elapsed = (perf_counter_ns() - start) / 1_000_000
    require(proc.returncode in statuses,
            (args, proc.returncode, proc.stdout[:300], proc.stderr[:300]))
    return proc, elapsed


def run(args, data):
    proc, elapsed = execute(args, data, (0,))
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


def driver_reply(raw, mode, fields):
    # The two private drivers emit only a result and the requested extras.
    reply = decode(raw)
    extras = {"batch": {"samples"}, "check": {"record"}}[mode[0]] if mode else set()
    require(isinstance(reply, dict) and reply.keys() == fields | extras, "invalid driver reply")
    return reply


def logibra(source, mode, target):
    raw, elapsed = run([TRIAL] + mode, source)
    reply = driver_reply(raw, mode, {"answer", "work"})
    require(type(reply["work"]) is int and reply["work"] > 0, reply["work"])
    require(reply["answer"] == target, (target, reply["answer"]))
    return reply, elapsed


def cli_replay(wire, exit_code):
    proc, _ = execute([TFL, "replay", "--json"], wire, (exit_code,))
    require(not proc.stderr and len(proc.stdout.splitlines()) == 1, "invalid replay output streams")
    summary = decode(proc.stdout)
    success = exit_code == 0
    base = {"schema", "operation", "ok", "status", "exit_status"}
    result = {"evidence_schema", "source_id", "inputs", "method", "outcome", "bytes"}
    require(isinstance(summary, dict) and summary.keys() == base | (result if success else {"errors"})
            and summary["schema"] == "tfl-cli-0.1"
            and summary["operation"] == "replay" and summary["ok"] is success
            and type(summary["exit_status"]) is int and summary["exit_status"] == exit_code
            and summary["status"] == ("success" if success else "input-failure"), summary)
    return summary


def expected_replay(task, target):
    if task == "classes":
        base = "inconsistent" if "conflict" in target.values() else "consistent"
        return "signed-find", f"{base}, {len(target)} rows, complete"
    if task == "routes":
        return "selection", f"{len(target)} groups"
    return "numerical-exact", target


def replay(task, source, target):
    reply, _ = logibra(source, ["check"], target)
    wire = reply["record"]
    summary = cli_replay(wire, 0)
    record = decode(wire)
    size = len(wire.encode())
    require((summary["method"], summary["outcome"]) == expected_replay(task, target)
            and summary["inputs"] == "embedded" and summary["evidence_schema"] == record["schema"]
            and summary["source_id"] == record["source_id"]
            and type(summary["bytes"]) is int and summary["bytes"] == size, summary)
    # Remove the closing delimiter of the exported record.
    invalid = cli_replay(wire[:-1], 2)
    errors = invalid["errors"]
    require(isinstance(errors, list) and len(errors) == 1, invalid)
    diagnostic = errors[0]
    require(isinstance(diagnostic, dict)
            and diagnostic.keys() == {"class", "source", "message", "line", "column", "span", "source_line"}
            and diagnostic["class"] == "invalid" and diagnostic["source"] == "replay"
            and isinstance(diagnostic["message"], str) and diagnostic["message"].strip()
            and all(diagnostic[k] is None for k in ("line", "column", "span", "source_line")), invalid)
    return reply["work"], size, record


def solution(raw):
    if raw.strip() == b"This problem is infeasible":
        return None
    match = re.fullmatch(rb"\s*Value of objective function:\s*(\d+)(?:\.0+)?\s+"
                         rb"Actual values of the variables:\s+"
                         rb"x\s+(\d+)\s+y\s+(\d+)\s+z\s+(\d+)\s*", raw)
    require(match is not None, raw)
    return list(map(int, match.groups()))


def solve_lp(source):
    proc, elapsed = execute(["lp_solve"], source, (0, 2))
    optimum = solution(proc.stdout)
    require((proc.returncode == 2) == (optimum is None), (proc.returncode, proc.stdout))
    return optimum, elapsed


def alternative(sources, mode, task, stage, target):
    if task == "counts":
        solves = [solve_lp(source) for source in sources]
        elapsed = sum(ms for _, ms in solves)
        reply = {"answer": [answer for answer, _ in solves]}
    else:
        raw, elapsed = run(DATALOG + mode, sources[0])
        reply = driver_reply(raw, mode, {"answer"})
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
    warm = [[round(ms, 6) for ms in samples(reply["samples"])] for reply in (left, right)]
    return dict(cold=cold, warm=warm)


def samples(values):
    require(isinstance(values, list) and len(values) == 9 and all(
        type(ms) in (int, float) and math.isfinite(ms) and ms > 0 for ms in values), values)
    return values


def timing(pair):
    require(isinstance(pair, list) and len(pair) == 2, pair)
    return " / ".join(f"{median(samples(side)):.3f}" for side in pair)


def table_row(task, stage, result):
    left, right = result["inputs"]
    sizes = f"{len(left.encode())} / {sum(len(s.encode()) for s in right)}"
    warm = "—" if task == "counts" else timing(result["warm"])
    return (f"| {task} {stage} | {sizes} | {result['work']} | {result['bytes']} "
            f"| {timing(result['cold'])} | {warm} |")


def sample_range(records, mode):
    def span(side):
        values = [ms for record in records for ms in record[mode][side]]
        return f"{min(values):.3f}–{max(values):.3f}"
    return f"{span(0)} / {span(1)}"


def verify_table(task, records, report):
    rows = [table_row(task, i, record) for i, record in enumerate(records)]
    warm = "—" if task == "counts" else sample_range(records, "warm")
    table = "\n".join([
        "| Revision | Input bytes | Work | Evidence bytes | Fresh ms | Warm ms |",
        "|---|---:|---:|---:|---:|---:|",
        *rows,
        f"| Sample range | — | — | — | {sample_range(records, 'cold')} | {warm} |",
    ])
    heading = f"\n## {TASKS[task]}\n"
    require(report.count(heading) == 1, f"missing or duplicate heading for {task}")
    section = report.split(heading)[1].split("\n## ")[0]
    # A correct block can coexist with stale rows elsewhere in the report.
    def row_count(label):
        return len(re.findall(rf"(?im)^[ \t]*\|?[ \t]*{label}[ \t]*\|", report))

    require(row_count(r"Sample[ \t]+range") == len(TASKS), "expected one range per trial")
    require(row_count(rf"{task}[ \t]+\d+") == len(rows) and f"\n{table}\n\n" in section,
            f"expected one {task} table with these results\n{table}")
    return rows


def verify_record(task, stage, target, observed, saved):
    timings = {"cold"} if task == "counts" else {"cold", "warm"}
    require(saved.keys() == observed.keys() | timings | {"alternative"},
            f"unexpected fields for {task} {stage}")
    require(all(type(saved[k]) is type(v) and saved[k] == v for k, v in observed.items()),
            f"stale {task} {stage}")
    check_other(task, stage, target, saved["alternative"])


def check(task, mode, targets):
    require(len(targets) == 4, task)
    if mode == "recorded":
        saved = decode((HERE / (task + ".json")).read_bytes())
        require(len(saved) == len(targets), task)
    results = []
    for stage, expected in enumerate(targets):
        target = TARGETS[task](stage, expected)
        source, other = PROGRAMS[task](stage)
        work, size, record = replay(task, source, target)
        explanations(stage, decode(source), record)
        result = dict(inputs=[source, other], work=work, bytes=size)
        if mode == "recorded":
            verify_record(task, stage, target, result, saved[stage])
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
    if mode == "recorded":
        report = (HERE / "README.md").read_text(encoding="utf-8")
        print(*verify_table(task, saved, report), sep="\n")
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
    expected = decode((HERE / "expected.json").read_bytes())
    require(TASKS.keys() == expected.keys() == PROGRAMS.keys() == TARGETS.keys(),
            "trial list disagrees with the protocol")
    if args.measure:
        check(args.measure, "measure", expected[args.measure])
    elif args.show:
        check(args.show, "show", expected[args.show])
    else:
        for task in TASKS:
            check(task, "recorded" if args.recorded else "live", expected[task])


if __name__ == "__main__":
    main()
