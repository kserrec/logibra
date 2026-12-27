"""Regrade the sealed Step 45.20 observations without running any optional engines."""

import argparse
import csv
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from check_zen import require, same
from grade_reserved import FIELDS
from maintenance_cases import FREEZE
from reproduce import COMPONENTS, ROOT, digest, formatted, inventory, verify
from reserved_cases import SPLITS
from study import assemble
from study_cases import MAINTENANCE, TIMER
from timing_cases import CALLS, L, P
from timing_rule import verdict
from zen_graph import decode, encode


RUN = ROOT / "replication"
ORIGINAL = "558f5537887d5e3acd0ad838150e2f374bace42e"


def matched_inputs():
    """Hold inputs and sampling schedules fixed, including both reference executions."""
    same(digest(RUN / "draws.json"), digest(ROOT / "property-draws.json"), "development draws")
    for split in SPLITS:
        for task in ("discovery", "review", "reference-discovery", "reference-review"):
            name = Path(task) / split
            for field in (("inputs.jsonl", "draws.json") if task == "discovery" else ("inputs.jsonl",)):
                same(digest(RUN / "reserved" / name / field),
                     digest(ROOT / "reserved_run" / name / field), f"{name}/{field}")
            env = decode((RUN / "reserved" / name / "environment.json").read_bytes())
            same(env["checkout"], FREEZE, "collector checkout")
    for split in (*SPLITS, "public"):
        same(digest(RUN / "timing" / split / "inputs.jsonl"),
             digest(ROOT / "timing_run" / split / "inputs.jsonl"), "timed requests")
    for stage in ("review", "reference-review"):
        name = Path(stage) / "reserved" / "inputs.jsonl"
        same(digest(RUN / "maintenance" / name), digest(ROOT / "maintenance_run" / name), "pilot requests")
    binaries = decode((ROOT / "timing_run/environment.json").read_bytes())["executables"]
    for stage in ("review", "reference-review"):
        env = decode((RUN / "maintenance" / stage / "reserved/environment.json").read_bytes())
        same(env["executables"], binaries, "historical binary identity")


def grade(binary, output):
    """Use the original graders. Keep every regenerated component for inspection."""
    output.mkdir(exist_ok=False)
    grades = {}

    def run(name, script, *args):
        print(f"Grading {name}", file=sys.stderr, flush=True)
        path = output / f"{name}.json"
        with path.open("xb") as stream:
            subprocess.run([sys.executable, "-ESB", ROOT / script, *args],
                           cwd=ROOT, check=True, stdout=stream)
        grades[name] = decode(path.read_bytes())

    support, replay = binary / "support_driver.exe", binary / "review_replay.exe"
    for task in ("discovery", "review"):
        for split in SPLITS:
            run(f"{task}-{split}", "grade_reserved.py", RUN / "reserved", task, split, replay)
    run("timing", "grade_timing.py", RUN / "timing", replay, TIMER)
    run("maintenance", "grade_maintenance.py", RUN / "maintenance", replay, MAINTENANCE)
    run("zen", "check_zen.py", RUN / "zen")
    run("history", "check_history.py", RUN / "history")
    run("challenge", "check_challenge.py", RUN / "challenge", output / "answers.jsonl")
    run("controls", "check_challenge.py", "--controls", RUN / "challenge", output / "controls.jsonl")
    same(digest(output / "answers.jsonl"), digest(ROOT / "challenge_run/answers.jsonl"), "answer tables")
    same(digest(output / "controls.jsonl"), digest(ROOT / "challenge_run/controls/answers.jsonl"),
         "activation tables")
    run("baseline", "grade_python.py", RUN / "python")
    run("logibra", "grade_logibra.py", RUN / "logibra", support)
    run("symbolic", "grade_symbolic.py", RUN / "symbolic")
    run("graphs", "grade_graphs.py", RUN / "graphs", binary / "graph_driver.exe")
    run("alternatives", "grade_alternatives.py", RUN / "alternatives", output / "graphs.json")
    run("reasons", "grade_reasons.py", ROOT / "reason_run")
    run("edits", "grade_edits.py", RUN / "edits", FREEZE)
    run("external", "grade_external.py", RUN / "external", replay, FREEZE)
    run("hybrid", "grade_hybrid.py", RUN / "hybrid", replay, FREEZE)
    return grades


def compare_cases(task, old, new):
    """Compare individual outcomes before aggregation. Treat time and replay depth separately."""
    changes = []
    # Status and denominators become numeric counts only during aggregation.
    fields = ("correct", "correct_complete", "incorrect", *FIELDS[task],
              "inconclusive_compliant", "unverified_records")

    def outcome(item):
        counts = item["counts"]
        return dict(status=item["status"], counts={k: counts[k] for k in fields if k in counts})

    for a, b in zip(old["cases"], new["cases"], strict=True):
        same([a[k] for k in ("id", "family", "fingerprint")],
             [b[k] for k in ("id", "family", "fingerprint")], "assignment identity")
        same(a.get("reference"), b.get("reference"), "independent reference")
        same(a.get("changes"), b.get("changes"), "maintenance changes")
        same(sorted(a["methods"]), sorted(b["methods"]), "assigned methods")
        for method, first in a["methods"].items():
            second = b["methods"][method]
            if encode(outcome(first)) != encode(outcome(second)):
                changes.append(dict(id=a["id"], method=method,
                                    original=outcome(first), repeat=outcome(second)))
    return changes


def replay_changes(old, new):
    """Which first breaches gained or lost two checked native proofs in time?"""
    changes = []
    for a, b in zip(old["cases"], new["cases"], strict=True):
        same(a["id"], b["id"], "discovery pair")
        before, after = (c["methods"]["logibra"]["counts"].get("breach_replayed_in_time")
                         for c in (a, b))
        if before != after:
            changes.append(dict(id=a["id"], family=a["family"], original=before, repeat=after))
    return changes


def repeat_evidence(original, grades):
    """Replace the nine inherited pairs in the frozen hybrid totals with the new observations."""
    evidence = {m: dict(v) for m, v in grades["hybrid"]["evidence"].items()}
    for method in ("python", "logibra", P):
        for arm in ("challenge", "control"):
            prior = original["external"][method]["counts"][arm]
            current = grades["external"][method]["counts"][arm]
            same([prior["assigned"], current["assigned"]], [9, 9], "external records")
            column = arm + "_correct"
            additional = evidence[method].get(column, 0) - prior["correct"]
            require(0 <= additional <= 2, "inconsistent additional evidence count")
            evidence[method][column] = current.get("correct", 0) + additional
    return evidence


def eligible(grades, split, family):
    """Warm-ups do not contribute time, but must still produce checked answers."""
    timing = grades["timing"]
    row = timing["comparisons"][split]["families"][family]
    if not row["eligible"] or any(f["unit"]["split"] == split and f["unit"]["family"] == family
                                  for f in timing["failures"]):
        return False
    cases = [r for r in grades["review-" + split]["cases"] if r["family"] == family]
    if len(cases) != 2:
        return False
    # The hybrid grade alone imports nine historical pairs for ZEN + Python.
    external = grades["external"][P]["counts"]
    for sample, n in (("challenge", 9), ("control", 9), ("after_update", 1)):
        if external[sample] != dict(assigned=n, correct=n):
            return False
    for method in (P, L):
        calls = row["methods"][method]
        if any(calls[t]["all_lanes"] != {"complete": 8 * 9 * 3} for t in CALLS):
            return False
        if not all(c["common"] and "reference" in c and
                   c["methods"][method]["counts"].get("correct_complete") == 64 for c in cases):
            return False
        evidence = grades["hybrid"]["evidence"][method]
        if not all(evidence.get(k) == 11 for k in ("challenge_correct", "challenge_assigned",
                                                   "control_correct", "control_assigned")):
            return False
        for group, n in (("dispatch", 1024), ("controls", 128), ("review", 192)):
            reviews = grades["hybrid"]["reviews"][group]
            if sum(r[method]["complete"] for r in reviews.values()) != n:
                return False
    return True


def paired_decisions(original, grades):
    """Require checked calls, coverage and evidence controls in both collections."""
    decisions = {}
    for family in grades["timing"]["decisions"]:
        pairs = []
        for split in SPLITS:
            row = grades["timing"]["comparisons"][split]["families"][family]
            ok = eligible(original, split, family) and eligible(grades, split, family)
            pairs.append(dict(row, eligible=ok))
        decisions[family] = dict(fresh_and_original_eligible=[r["eligible"] for r in pairs],
                                 decision=verdict(pairs))
    return decisions


def report(grades):
    original = {k: decode((ROOT / path).read_bytes()) for k, path in COMPONENTS.items()}
    matrix = list(csv.DictReader((ROOT / "tasks.csv").read_text().splitlines()))
    ids = [decode(line)["graph"]["id"] for line in (ROOT / "graph-inputs.jsonl").read_bytes().splitlines()]
    first = assemble(original, matrix, ids)
    hybrid = dict(grades["hybrid"], evidence=repeat_evidence(original, grades))
    repeat = assemble(dict(grades, hybrid=hybrid), matrix, ids)
    same(first, decode((ROOT / "study.json").read_bytes()), "original scores")
    for key in ("zen", "history", "challenge", "controls", "reasons"):
        same(grades[key], original[key], key + " reference")
    same(grades["timing"]["timer"], TIMER, "timing revision")
    changes = {}
    for task in ("review", "discovery"):
        for split in SPLITS:
            name = f"{task}-{split}"
            changes[name] = compare_cases(task, original[name], grades[name])
    changes["maintenance"] = compare_cases("review", original["maintenance"], grades["maintenance"])
    replay = {s: replay_changes(original["discovery-" + s], grades["discovery-" + s]) for s in SPLITS}
    return dict(schema="northstar-repeat-1", original=ORIGINAL, revisions=repeat["revisions"],
                recorded=inventory(ROOT, "replication"),
                grade_sha256={k: sha256(encode(g).encode()).hexdigest() for k, g in grades.items()},
                outcome_changes=changes, breach_replay_changes=replay,
                external_counts={m: row["counts"] for m, row in grades["external"].items()},
                tasks=repeat["tasks"], diagnostics=repeat["diagnostics"],
                original_decisions=first["timing"]["decisions"], timing=repeat["timing"],
                paired_decisions=paired_decisions(original, grades))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binaries", type=Path, help="directory containing all three native drivers")
    parser.add_argument("output", type=Path, help="new directory for grades and summary.json")
    args = parser.parse_args()
    verify(ROOT)
    matched_inputs()
    grades = grade(args.binaries.resolve(), args.output.resolve())
    result = report(grades)
    (args.output / "summary.json").write_text(formatted(result))


if __name__ == "__main__":
    main()
