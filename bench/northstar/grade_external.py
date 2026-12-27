"""Reconcile and reproduce the additional checks independently of recorded times."""

from collections import Counter, defaultdict
from pathlib import Path
import resource
import signal
import sys
from time import monotonic_ns

from check_zen import require, same
from collect_external import DESIGN, LIMIT, SECOND, invoke, sizes
from external_cases import METHODS, project, schedule
from zen_graph import decode, encode


IMPLEMENTATION = "6fd17e432318f8f46a7e7198f7c616ac7e770d8a"
# For the first five interventions the proof is correct for the enclosed
# request. The last four corrupt proof evidence or its business equivalent.
RECEIPT = dict(order="order", revision="version", facts="observations", question="assignment",
               unused="assignment", binding="order", sign="sign", parent="dependency",
               uncited="applications")
PROOF = dict(order="translation", revision="source map", facts="translation", question="translation",
             unused="translation", binding="binding", sign="sign", parent="dependency",
             uncited="applications")


def expected(unit):
    case = unit["case"]
    bad = unit.get("arm") == "challenge"
    out = dict(business=RECEIPT[case] if bad else "accepted")
    if unit["method"] == "logibra":
        out.update(proof="accepted", expected="accepted")
        if case != "batch":
            out["embedded"] = "accepted"
        if bad:
            out["proof"] = PROOF[case]
            if case in ("order", "revision", "facts", "question", "unused"):
                out["expected"] = "different_request"
            else:
                out.update(embedded="invalid", expected="invalid")
                if case != "uncited":
                    out["business"] = "accepted"
    return out


def outcome(unit, observed):
    prediction = expected(unit)
    same(sorted(observed), sorted(prediction), "missing check")
    if observed == prediction:
        return "correct"
    if any(observed.get(k) not in (None, "accepted", "invalid", "different_request")
           for k in ("embedded", "expected")):
        return "inconclusive"
    if unit.get("arm") != "challenge":
        return "rejected_intact"
    if all(s == "accepted" for s in observed.values()):
        return "accepted_false"
    return "wrong_layer"


def semantic(result):
    return {k: v for k, v in result.items() if k not in ("elapsed_ns", "replay_ns")}


def layers(item):
    observed = dict(business=item["business"])
    if "proof" in item:
        observed.update(proof=item["proof"])
        for mode, replay in item["replay"].items():
            observed[mode] = replay["status"]
            if replay["status"] == "accepted":
                require(type(replay["work"]) is int and 0 < replay["work"] <= 8_000_000, "native work")
    return observed


def verify(unit, entry, exe, deadline):
    same(entry["unit"], unit, "assignment order")
    if entry["status"] == "unattempted":
        same(entry["results"], [], "unattempted output")
        return
    source, artifacts = project(unit)
    for key, value in sizes(source, artifacts).items():
        same(entry[key], value, key)
    if entry["status"] != "complete":
        return
    count = (512 if unit["task"] == "dispatch" else 64) if unit["case"] == "batch" else 1
    records = entry["results"]
    same(len(records), count, "record count")
    native = unit["method"] == "logibra"
    same(entry["children"], 1 + int(native), "child count")
    require(0 < entry["total_ns"] <= 12 * SECOND and
            0 < entry["prepare_ns"] <= entry["total_ns"] - sum(r["elapsed_ns"] for r in records)
            and 0 < entry["peak_kib"] <= LIMIT // 1024
            and 0 <= entry["native_kib"] <= LIMIT // 1024, "resource limits")
    for r in records:
        require(0 < r["elapsed_ns"] and 0 <= r.get("replay_ns", 0) <= r["elapsed_ns"], "elapsed time")
        if r["business"] == "accepted":
            require(type(r["comparisons"]) is int and 0 <= r["comparisons"] <= 262144, "subset budget")
    fresh = invoke(unit, exe, source, artifacts, deadline)
    same(fresh["status"], "complete", "offline reproduction")
    same(list(map(semantic, fresh["results"])), list(map(semantic, records)), "reproduced checks")


def grade(directory, exe, implementation=IMPLEMENTATION):
    deadline = monotonic_ns() + 1800 * SECOND
    env = decode((directory / "environment.json").read_bytes())
    same([env[k] for k in ("design", "implementation", "unit_seconds", "method_seconds",
                           "address_bytes", "work")],
         [DESIGN, implementation, 12, 1800, LIMIT, 8_000_000], "run metadata")
    stats = {m: dict(counts=defaultdict(Counter), challenges={}, attempts=Counter(),
                     batches=Counter(), execution_ns=0) for m in METHODS}
    with (directory / "attempts.jsonl").open() as stream:
        for unit, entry in zip(schedule(), map(decode, stream), strict=True):
            verify(unit, entry, exe, deadline)
            method, case = unit["method"], unit["case"]
            report = stats[method]
            report["attempts"][entry["status"]] += 1
            report["execution_ns"] += entry["total_ns"]
            group = unit["task"] if case == "batch" else unit.get("arm", case)
            counts = report["counts"][group]
            counts["assigned"] += (512 if group == "dispatch" else 64) if case == "batch" else 1
            if entry["status"] != "complete":
                counts[entry["status"]] += (512 if group == "dispatch" else 64) if case == "batch" else 1
                continue
            if case == "batch":
                costs = report["batches"]
                costs.update({k: entry[k] for k in ("total_ns", "prepare_ns", "artifact_bytes", "source_bytes")})
                costs["max_ns"] = max(costs["max_ns"], entry["total_ns"])
                costs["peak_kib"] = max(costs["peak_kib"], entry["peak_kib"], entry["native_kib"])
            for item in entry["results"]:
                reading = layers(item)
                counts[outcome(unit, reading)] += 1
                if group == "challenge":
                    report["challenges"][case] = reading
                if case == "batch":
                    costs["replay_ns"] += item.get("replay_ns", 0)
                    costs["record_ns"] += item["elapsed_ns"]
                    costs["max_comparisons"] = max(costs["max_comparisons"], item["comparisons"] or 0)
                    costs["work"] += item.get("replay", {}).get("expected", {}).get("work", 0)
    for report in stats.values():
        require(report["execution_ns"] <= 1800 * SECOND, "method budget")
        same({k: v["assigned"] for k, v in report["counts"].items()},
             dict(dispatch=1536, review=384, controls=256, challenge=9, control=9, after_update=1),
             "evidence population")
    return stats


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    signal.alarm(1800)
    print(encode(grade(Path(sys.argv[1]), Path(sys.argv[2]).resolve(), *sys.argv[3:])))
