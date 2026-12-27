"""Offline grading of engine rows, compact certificates and the untimed trace."""

from collections import Counter
from pathlib import Path
import re
from statistics import median
import sys

from collect_alternatives import DESIGN
from collect_graphs import LIMIT
from grade_graphs import grade, reconcile, totals
from graph_alternatives import METHODS
from graph_cases import FAMILIES, assignments, cases
from graph_receipts import require
from graph_reference import closure, counts, references
from zen_graph import decode, encode


def raw_match(graph, raw, receipt):
    """Compare every returned row without the producer's ordering or ID conversion."""
    facts, apps, reports, flags = raw
    require(encode(sorted(facts)) == encode(sorted(receipt["facts"])), "raw facts disagree")
    require(encode(sorted(apps)) == encode(receipt["applications"]), "raw applications disagree")
    expected = [[i, x, y, s] for i, (_, x, y, s) in enumerate(graph["reports"])]
    require(encode(reports) == encode(expected), "wrong report positions")
    require(encode(flags) == encode(list(range(len(graph["flags"])))), "wrong flag positions")


def trace_check(record):
    # Inspect this recording only. A run of edge exits can share one authority.
    graph = record["graph"]
    require(graph == dict(id="trace", names=4, edges=[[0, 1], [1, 2], [2, 1], [0, 2]],
                          reports=[["A", 3, 0, 1], ["B", 3, 0, 1], ["C", 3, 2, 2]],
                          flags=[]), "different trace request")
    answer = closure(graph)
    facts = [[3, 0, 1], [3, 1, 1], [3, 1, 2], [3, 2, 1], [3, 2, 2]]
    sql, logic = record["sqlite"], record["logic"]
    require(sql["plan"] and sql["statements"] and sorted(logic["facts"]) == facts,
            "missing trace or wrong answer")
    raw_match(graph, sql["relations"], dict(facts=facts, applications=answer["applications"]))
    reports, applications, exits = [], [], []
    parent = None
    for line in logic["trace"]:
        event = re.search(r"Exit: (report|authority|edge)\(([\d, ]+)\)$", line)
        if event:
            values = [int(s) for s in event[2].split(",")]
            if event[1] == "report":
                reports.append(values)
            if event[1] == "edge":
                a, b, idx = values
                require(parent and parent[1] == a and graph["edges"][idx] == [a, b],
                        "edge without preceding matching authority")
                applications.append([idx, parent[0], parent[2]])
                continue
            if event[1] == "authority":
                exits.append(values)
                parent = values
                continue
        parent = None
    require(sorted(exits[-5:]) == facts, "wrong authority exits")
    raw_match(graph, [logic["facts"], applications, reports, []],
              dict(facts=facts, applications=answer["applications"]))
    return dict(facts=len(facts), reports=len(reports), paired_exits=len(applications),
                authority_exits=len(exits), sql_statements=len(sql["statements"]))


def costs(rows):
    def sum_fields(stage):
        return {field: sum(row[stage][field] for row in complete) for field in complete[0][stage]
                if field.endswith("_ns")}

    times = [row["total_ns"] for row in rows if row["status"] != "unattempted"]
    result = dict(median_ns=median(times) if times else None,
                  children=sum(row["children"] for row in rows),
                  source_bytes=sum(row["source_bytes"] for row in rows))
    complete = [r for r in rows if r["status"] == "complete"]
    if complete:
        result["peak_worker_kib"] = max(r[k][f] for r in complete for k in ("producer", "check")
                                        for f in ("peak_kib", "native_peak_kib"))
        result["raw_bytes"] = sum(len(encode(r["producer"]["relations"]).encode()) for r in complete)
        for stage in ("producer", "check"):
            result[stage] = sum_fields(stage)
        if complete[0]["method"] == "logic":
            result["prolog"] = {
                k: dict(sum((Counter(r["producer"]["prolog"][k]) for r in complete), Counter()))
                for k in ("load", "answer", "explain")}
    return result


def summary(directory, prior):
    env = decode((directory / "environment.json").read_bytes())
    require(env["design"] == DESIGN and env["address_bytes"] == LIMIT
            and env["deadline_seconds"] == 12 and env["row_seconds"] == 1800
            and env["logic"].startswith("SWI-Prolog version ") and env["sqlite"], "wrong protocol")
    trace = trace_check(decode((directory / "trace.json").read_bytes()))
    rows = [decode(line) for line in (directory / "attempts.jsonl").read_bytes().splitlines()]
    reconcile(rows, METHODS)
    answers = references(cases())
    ref = {k: dict(counts(a), applications=len(a["applications"])) for k, a in answers.items()}
    require(ref == prior["reference"], "previous reference mismatch")
    results = []
    for (_, graph), row in zip(assignments(METHODS), rows, strict=True):
        result = grade(graph, row, answers[graph["id"]], directory, None)
        if row["status"] == "complete":
            info = row["producer"]
            require(("prolog" in info) == (row["method"] == "logic"), "wrong engine metadata")
            raw_match(graph, info["relations"], decode((directory / row["file"]).read_bytes()))
        results.append(result)

    # The prior summary is independently regenerated by the graphs alias.
    combined = prior["results"] + results
    common = set(answers)
    methods = ("python", "logibra", *METHODS)
    for method in methods:
        common &= {r["id"] for r in combined if r["method"] == method and "pairs" in r}
    report = {}
    for method in methods:
        population = [r for r in combined if r["method"] == method]
        matched = [r for r in population if r["id"] in common]
        report[method] = dict(all=totals(population), common=totals(matched),
                              families={f: totals([r for r in population if r["id"].startswith(f + "-")])
                                        for f in FAMILIES})
        if method in METHODS:
            attempts = [r for r in rows if r["method"] == method]
            report[method]["costs"] = costs(attempts)
    return dict(results=results, methods=report, common=sorted(common), trace=trace)


if __name__ == "__main__":
    print(encode(summary(Path(sys.argv[1]), decode(Path(sys.argv[2]).read_bytes()))))
