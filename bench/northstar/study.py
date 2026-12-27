"""Join freshly graded Northstar records to the registered task matrix."""

import csv
from hashlib import sha256
from pathlib import Path

from challenge_cases import PUBLIC
from check_zen import require, same
from maintenance_cases import DESIGN, FREEZE
from reproduce import COMPONENTS, ROOT, formatted
from reserved_cases import SPLITS
from study_cases import MAINTENANCE, TIMER, early, final_cases, graphs, maintenance, paired, roster, scale
from zen_graph import decode


REVISIONS = dict(compiler="631163e83052d3238acaf9b11c6273553bd9491b",
                 development=PUBLIC, implementations=FREEZE, timer=TIMER,
                 maintenance_brief=DESIGN, maintenance_runner=MAINTENANCE,
                 archive="4bfcac6cde3a9a343995ab271319ee35a2187986")


def checked_bytes(path, expected):
    raw = path.read_bytes()
    same(sha256(raw).hexdigest(), expected, path.name)
    return raw


def read(folder=ROOT):
    """The saved study and saved component grades are never inputs to this join."""
    pins = decode((ROOT / "study-pins.json").read_bytes())
    roster(pins["components"], COMPONENTS, "component pins")
    data = {}
    for name, path in COMPONENTS.items():
        entry = pins["components"][name]
        same(entry["path"], path, "component path")
        data[name] = decode(checked_bytes(folder / (name + ".actual"), entry["sha256"]))
    matrix = checked_bytes(ROOT / "tasks.csv", pins["inputs"]["tasks.csv"])
    inputs = checked_bytes(folder / "graph-inputs.actual", pins["inputs"]["graph-inputs.jsonl"])
    return data, list(csv.DictReader(matrix.decode().splitlines())), [
        decode(line)["graph"]["id"] for line in inputs.splitlines()]


def reconcile(matrix, populations):
    keyed = [(f'{r["task"]}/{r["split"]}', r) for r in matrix]
    roster((k for k, _ in keyed), populations, "registered populations")
    rows = {}
    for key, row in keyed:
        groups, size, assigned = (int(row[k]) for k in ("groups", "units_per_group", "assigned_per_method"))
        same(groups * size, assigned, key + " matrix")
        methods = populations[key]
        roster(row["methods"].split(), methods, key + " implementations")
        for method, score in methods.items():
            same(score["assigned"], assigned, f"{key} {method} denominator")
        rows[key] = dict(role=row["role"], unit=row["unit"], groups=groups,
                         units_per_group=size, assigned_per_method=assigned, methods=methods)
    return rows


def assemble(data, matrix, graph_ids):
    roster(data, COMPONENTS, "component grades")
    populations, controls = early(data)
    populations["graphs/public"] = graphs(data, graph_ids)
    for task in ("review", "discovery"):
        for split in SPLITS:
            populations[f"{task}/{split}"] = final_cases(data[f"{task}-{split}"], task, split)
    populations["maintenance/reserved"] = maintenance(data["maintenance"])
    measurements, timing = paired(data["timing"])
    populations.update(measurements)
    diagnostic = scale(data["timing"]["scale"])
    minimal = {m: diagnostic.pop(m) for m in ("minimal-python", "minimal-zen")}
    populations["scale/public"] = diagnostic
    pilot = data["maintenance"]
    return dict(
        schema="northstar-study-1", revisions=REVISIONS, components=COMPONENTS,
        tasks=reconcile(matrix, populations), timing=timing,
        diagnostics=dict(
            activation_reviews=controls, history=data["history"]["counts"],
            shipping=data["baseline"]["shipping"], graphs_common=len(data["alternatives"]["common"]),
            minimal_scale=minimal, maintenance_changes=pilot["changes"],
            maintenance_stale=pilot["replay"]["stale"], lines_added=pilot["lines_added"],
            dispatch_support=data["reasons"]["dispatch"]["logibra"]["signs"]["support"],
            dispatch_withdrawals=data["edits"]["dispatch"]["shortcuts"]["support"],
            prior_challenges={m: v["counts"]["challenge"] for m, v in data["external"].items()},
            hybrid_stops=data["hybrid"]["stops"],
        ),
    )


if __name__ == "__main__":
    from study_report import render
    study = assemble(*read())
    Path("study.actual.json").write_text(formatted(study))
    Path("study.actual.md").write_text(render(study))
