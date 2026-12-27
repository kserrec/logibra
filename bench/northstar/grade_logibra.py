"""Offline grading of the frozen public and development recordings."""

from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path
import resource
import sys

from baseline_inputs import ROOT
from challenge_cases import generate
from check_logibra import verify
from check_zen import require, same
from collect_logibra import COMPILER, DESIGN, LIMIT, SECONDS, assignments, filename
from dispatch_oracle import decide
from grade_python import grade, lines, reference, shipping_reference
from history import END
from history_reference import expected
from intermediate_reference import signed_results
from logibra_bridge import driver
import policy_map
from zen_graph import decode, encode


@lru_cache(maxsize=1)
def pairs(task):
    return {p.domain["id"]: p for p in generate(task)}


@lru_cache(maxsize=1)
def january():
    return policy_map.load(stop=END)[1]


def compare(job, result):
    """Compare applications with the registered predicates and Python coordinates."""
    d, task = job["domain"], job["task"]
    baseline = ROOT / "python_run" / f'{task}-python-{d["id"]}.json'
    recorded = decode(baseline.read_bytes())
    same(result["first"], recorded["first"], "Python event order")
    heads = [{cell["_id"]: cell["result"].strip("'") for node in source["graph"]["nodes"][1:-1]
              for cell in node["content"]["rules"]} for source in job["sources"]]
    for row, prior in zip(result["records"], recorded["records"], strict=True):
        same(row["point"], prior["point"], "Python coordinates")
        _, day, cents, mask = row["point"]
        present = set(d["fixed"]) | {key for i, key in enumerate(d["flags"]) if mask >> i & 1}
        for i, (item, old) in enumerate(zip(row["outcomes"], prior["outcomes"], strict=True)):
            same(item, {k: v for k, v in old.items() if k not in ("answer_ns", "explanation_ns")},
                 "Python claims")
            version = result["versions"][i]
            found = {heads[i][key] for key in item["rows"]}
            if task in ("discovery", "review", "controls"):
                case = pairs(task)[d["id"]]
                target = signed_results(case.family, case.variant, i == 1, d["question"], cents, present)
                same(sorted(found), sorted(target), "intermediate signs")
            elif task == "dispatch":
                same("credit.support" in found, decide(version, mask).credit, "dispatch credit")
            elif task == "history":
                order = dict(day=day, cents=cents, reports=dict.fromkeys(present, True))
                hits, _ = expected(january(), int(version[-2:]), order)
                same(sorted(item["rows"]), sorted(hits), "history closure")


def telemetry(attempt, counts):
    require(all(type(t) is int and t >= 0 for t in attempt["replay_cpu_us"]),
            "invalid replay timing")
    completed = len(attempt["replay_cpu_us"])
    require(completed <= counts["calls"], "too many timed replays")
    if attempt["status"] == "complete":
        same(completed, counts["calls"], "incomplete replay")
        same(attempt["children"], 4, "process count")
        require(0 < attempt["total_ns"] <= 12 * SECONDS, "outside deadline")
        original = attempt["check"]["totals"]
        same(sum(attempt["replay_cpu_us"]), original["replay_cpu_us"], "replay times")
        for key, value in counts.items():
            if key not in ("replay_cpu_us", "replay_ns", "rebuild_ns", "scan_ns"):
                same(original[key], value, "measured " + key)
    elif attempt["status"] == "timeout":
        require(attempt["total_ns"] >= 12 * SECONDS, "early timeout")
        require(attempt["stopped"] == "check" and attempt["producer_ns"] < 12 * SECONDS,
                "expected a sealed producer and interrupted checker")
    else:
        raise ValueError("unrecognized recording outcome")
    return completed


def discovery_score(result, truth, status, replayed):
    """The source and reference checks in grade() precede scoring.

    The protocol allows detection on one confirmed order. A timed-out
    scan cannot establish preservation, even with a correct producer.
    """
    witnesses = {row["index"] for row in result["replays"]}
    checked = {i for i in witnesses if 2 * (i + 1) <= replayed}
    first = result["first"].get("violation")
    require((first is not None) == (result["decision"] == "violation"), "violation claim")
    if first is not None:
        require(first in witnesses, "unconfirmed violation")
    complete = status == "complete"
    return dict(source_confirmations=len(witnesses), timed_witness_pairs=len(checked),
                detected=int(truth and first is not None),
                missed=int(truth and first is None),
                partial_detections=int(truth and first is not None and not complete),
                violation_replayed_in_time=int(truth and first in checked),
                false_alarms=int(not truth and first is not None),
                false_preservation=int(truth and complete and first is None),
                preserved_on_grid=int(not truth and complete and first is None),
                inconclusive=int(not truth and not complete and first is None))


def summarize(directory, exe):
    info = decode((directory / "environment.json").read_bytes())
    for key, value in dict(design=DESIGN, compiler=COMPILER, deadline_seconds=12, work=8_000_000,
                           row_seconds=1800, address_bytes=LIMIT, zen="2.1.8").items():
        same(info[key], value, key)
    shipping = shipping_reference(ROOT / "python_run")
    totals, outcomes = defaultdict(Counter), []
    for job, attempt in zip(assignments(), lines(directory / "attempts.jsonl"), strict=True):
        task, name = job["task"], job["domain"]["id"]
        file = filename(job)
        path = directory / file
        for key, value in dict(task=task, method="logibra", id=name, file=file,
                               evidence_bytes=path.stat().st_size, source_bytes=len(encode(job).encode())).items():
            same(attempt[key], value, key)
        units = {"dispatch": 1024, "review": 64, "controls": 64, "history": 16}.get(task, 1)
        status = attempt["status"]
        total = totals[task]
        if not total:
            for key in ("unsupported", "invalid_input", "unknown", "incomplete", "work_refusal",
                        "timeout", "memory_limit", "process_failure", "unattempted", "incorrect",
                        "rejected", "complete"):
                total[key] = 0
        total["assigned"] += units
        total["attempted"] += units
        total[status] += units
        total["elapsed_ns"] += attempt["total_ns"]
        total["storage_bytes"] += attempt["evidence_bytes"]
        total["source_bytes"] += attempt["source_bytes"]
        total["children"] += attempt["children"]
        require(total["elapsed_ns"] < 1800 * SECONDS, "row exhausted")
        discovery = task in ("discovery", "shipping")
        entry = dict(task=task, id=name, status=status)
        truth = None
        if discovery:
            if task == "shipping":
                truth = shipping[job["sources"][1]["version"]]["gained"] > 0
                family = task
            else:
                ref = reference()[0][name]
                truth, family = ref["label"] == "violation", ref["family"]
            entry.update(family=family, violates=truth)
            total["violating" if truth else "compliant"] += 1

        # A new check of stored bytes does not change the measured status.
        with driver(exe) as call:
            result, counts = verify(job, path, call)
        grade(job, result, truth)
        compare(job, result)
        replayed = telemetry(attempt, counts)
        entry.update(timed_replays=replayed, calls=counts["calls"])
        total["timed_replays"] += replayed
        total["offline_replays"] += counts["calls"]
        total["orders"] += len(result["records"])
        for key in ("applications", "wire_bytes", "work", "compile_cpu_us", "ask_cpu_us",
                    "check_cpu_us", "export_cpu_us", "translate_ns", "explain_ns", "pack_ns", "native_ns"):
            total[key] += counts[key]
        total["peak_work"] = max(total["peak_work"], counts["peak_work"])
        total["timed_replay_cpu_us"] += sum(attempt["replay_cpu_us"])
        if discovery:
            score = discovery_score(result, truth, status, replayed)
            entry.update(producer=result["decision"], first_violation=result["first"].get("violation"),
                         **score)
            total.update(score)
        outcomes.append(entry)
    return dict(totals=totals, batches=outcomes)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("supply a recording directory and native executable")
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    report = summarize(Path(sys.argv[1]), Path(sys.argv[2]).resolve())
    print(json.dumps(report, indent=2, sort_keys=True))
