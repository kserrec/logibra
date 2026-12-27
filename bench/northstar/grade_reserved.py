"""Reconstruct a frozen split offline, with separate denominators and preserved stops."""

from collections import Counter, defaultdict
from pathlib import Path
import resource
import sys

from challenge_cases import PUBLIC, assignment, distinct, fingerprint, regenerate
from check_challenge import check_pair
from check_zen import require, same
from reserved_cases import (DESIGN, LIMIT, PINS, REVIEW, SEARCH, SECOND, SPLITS,
                            file_record, job_for, lines)
from reserved_review import review
from reserved_search import search
from zen_graph import decode, encode


STATES = ("complete", "invalid_input", "unsupported", "unattempted", "unknown", "timeout",
          "solver_timeout", "work_refusal", "incomplete", "process_failure", "memory_limit",
          "missing_tool", "unavailable", "rejected")
GENERAL = ("assigned", "attempted", "unresolved", "partial", "incorrect", "correct", "correct_complete")
FIELDS = dict(discovery=("violating", "compliant", "detected", "misses", "partial_detections",
                         "false_alarms", "false_preservation", "inconclusive", "preserved",
                         "proposed", "valid", "invalid_witnesses"),
              review=("answer", "proof", "applications", "reasons", "withdraw", "add",
                      "reverse", "incomplete_explanations"))


def roster(task, split, revision):
    if split == "development":
        same(revision, PUBLIC, "development revision")
        return regenerate(task, split, revision)[:1]
    require(split in SPLITS and revision != PUBLIC and len(revision) == 40 and
            all(c in "0123456789abcdef" for c in revision), "frozen revision")
    groups = {(s, t): regenerate(t, s, revision) for s in ("development", *SPLITS)
              for t in ("discovery", "review")}
    groups["development", "controls"] = regenerate("controls", "development", PUBLIC)
    same(len(distinct(p for group in groups.values() for p in group)), 97, "distinct cases")
    pairs = groups[split, task]
    same(len(pairs), 32 if task == "discovery" else 6, "assignment count")
    return pairs


def environment(directory, revision, task, split, source, count):
    info = decode((directory / "environment.json").read_bytes())
    for key, value in dict(design=DESIGN, revision=revision, task=task, split=split, source=source,
                           seconds=12, row_seconds=1800, work=8_000_000, address_bytes=LIMIT,
                           ocaml="4.14.5", dune="3.25.0", packages=PINS, query_ms=2000,
                           inputs=file_record(directory / "inputs.jsonl"),
                           records=file_record(directory / "attempts.jsonl"), attempts=count).items():
        same(info[key], value, key)
    require(info["python"].startswith("3.12.") and 0 < info["peak_kib"] <= LIMIT//1024
            and 0 < info["peak_child_kib"] <= LIMIT//1024, "environment")
    if source:
        require(info["elapsed_ns"] <= 1800 * SECOND, "reference cap")
    return info["executables"]


def reference(directory, pair, row):
    name = pair.domain["id"]
    same(row["id"], name, "reference order")
    require(row["status"] in STATES, "reference outcome")
    if row["status"] != "complete":
        return None, row["status"]
    require(0 < row["elapsed_ns"] <= 12 * SECOND and row["children"] == 1, "reference budget")
    file = directory / (name + ".jsonl")
    same(row["record"], file_record(file), "source results")
    try:
        with file.open() as stream:
            result, table = check_pair(pair, stream)
    except (KeyError, ValueError, IndexError, StopIteration) as exc:
        return None, str(exc)
    matches = {(r["version"], r["order"]): sum(r["matches"], []) for r in lines(file)}
    same(len(matches), 2 * result["orders"], "native coverage")
    return (result, table["answers"], matches), None


def aggregate(task, cases):
    units = 1 if task == "discovery" else 64
    methods = SEARCH if task == "discovery" else REVIEW
    def counts():
        return {m: Counter(dict.fromkeys((*STATES, *GENERAL, *FIELDS[task]), 0)) for m in methods}
    groups = defaultdict(counts)
    for case in cases:
        common = all(r["status"] != "unsupported" for r in case["methods"].values())
        case["common"] = common
        for method in methods:
            result = case["methods"][method]
            status = result["status"]
            require(status in STATES, "unknown execution status")
            for family in (case["family"], "all"):
                for population in (("full", "common") if common else ("full",)):
                    total = groups[family, population][method]
                    total.update(assigned=units, attempted=units * (status != "unattempted"),
                                 unresolved=units * ("unresolved" in case),
                                 partial=units * (status not in ("complete", "unattempted", "unsupported")
                                                  and result["counts"]["evidence_bytes"] > 0))
                    total[status] += units
                    total.update(result["counts"])
    result = {f: {s: groups[f, s] for s in ("full", "common")}
              for f in sorted({k["family"] for k in cases} | {"all"})}
    for counts in result["all"]["full"].values():
        same(counts["assigned"], len(cases) * units, "roster total")
        require(counts["elapsed_ns"] <= 1800 * SECOND, "method budget")
    return result


def grade(root, task, split, revision, replay):
    pairs = roster(task, split, revision)
    directory, source = root / task / split, root / ("reference-" + task) / split
    tools = environment(directory, revision, task, split, False, len(pairs)*(5 if task == "discovery" else 12))
    same(environment(source, revision, task, split, True, len(pairs)), tools, "reference build")
    attempts = lines(directory / "attempts.jsonl")
    if task == "discovery":
        draws = decode((directory / "draws.json").read_bytes())
        same(sorted(draws), sorted(p.domain["id"] for p in pairs), "property assignments")
    cases = []
    for pair, job, original, row in zip(pairs, lines(directory / "inputs.jsonl"),
                                         lines(source / "inputs.jsonl"), lines(source / "attempts.jsonl"),
                                         strict=True):
        same(job, job_for(pair, revision), "frozen request")
        same(original, assignment(pair), "reference request")
        ref, stop = reference(source, pair, row)
        case = dict(id=pair.domain["id"], family=pair.family, fingerprint=fingerprint(pair),
                    index=pair.index, schedule=pair.schedule, variant=pair.variant)
        if ref is None:
            case["unresolved"] = stop
        else:
            case["reference"] = ref[0]
        if task == "discovery":
            case["methods"] = search(job, directory, attempts, ref, draws, replay)
        else:
            case["methods"] = review(pair, job, directory, attempts, ref, replay)
        cases.append(case)
    require(next(attempts, None) is None, "extra attempts")
    return dict(revision=revision, split=split, task=task, results=aggregate(task, cases), cases=cases)


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    root, task, split, replay = sys.argv[1:]
    root = Path(root)
    revision = PUBLIC if split == "development" else (root / "freeze.txt").read_text().strip()
    print(encode(grade(root, task, split, revision, Path(replay).resolve())))
