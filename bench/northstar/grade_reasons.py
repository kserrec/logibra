"""Compare sealed readings with the independent subsets and one-start closures."""

from collections import Counter, defaultdict
from pathlib import Path
import sys

from baseline_inputs import ROOT, jobs
from check_zen import require, same
from graph_cases import cases
from graph_reference import closure
from zen_graph import decode, encode


SIGNS = ("support", "opposition")
TABLE = ("python", "zen", "logibra")
GRAPH = ("python", "logibra", "sqlite", "logic")


def lines(path):
    with path.open() as stream:
        yield from map(decode, stream)


def score(expected, actual, present):
    """The studied signs are monotone, so a sufficient set contains a minimal one."""
    require(type(actual) is list and all(type(m) is int and m >= 0 for m in actual)
            and actual == sorted(set(actual)), "malformed family")
    truth, got = set(expected), set(actual)
    invalid = sum(bool(m & ~present) or not any(m & r == r for r in truth) for m in got)
    return dict(match=int(truth == got), recovered=len(truth & got),
                missed=len(truth - got), extra=len(got - truth), invalid=invalid,
                wrong_presence=int(bool(truth) != bool(got)))


def accumulator():
    return dict(units=0, stops=Counter(), applications=0, shared=0,
                signs={sign: defaultdict(Counter) for sign in SIGNS})


def grade_pair(stats, method, expected, actual, present):
    modes = ("one", "cited", "full") if method == "logibra" else ("one", "full")
    require(actual.keys() == set(modes) and all(len(actual[k]) == 2 for k in modes),
            "missing or extra reading")
    for i, sign in enumerate(SIGNS):
        counts = stats["signs"][sign]
        ref = expected[i]
        counts["reference"].update(targets=1, present=int(bool(ref)), absent=int(not ref),
                                   multiple=int(len(ref) > 1), reasons=len(ref))
        require(len(actual["one"][i]) <= 1, "multiple single proofs")
        for mode in modes:
            counts[mode].update(score(ref, actual[mode][i], present))


def changes(comparisons):
    counts = Counter(cases=0, state=0, permission=0, reasons_only=0)
    detected = defaultdict(Counter)
    for before, after in comparisons:
        old, new = before["reference"], after["reference"]
        a, b = [list(map(bool, r)) for r in (old, new)]
        counts.update(cases=1, state=int(a != b),
                      permission=int((a == [True, False]) != (b == [True, False])),
                      reasons_only=int(a == b and old != new))
        if a == b:
            for key in before.keys() - {"reference"}:
                different = before[key] != after[key]
                detected[key].update(found=int(different and old != new),
                                     missed=int(not different and old != new),
                                     false_alarm=int(different and old == new))
    return dict(reference=counts, reasons_only=detected)


def policies(records, report):
    dispatch = {(e["version"], e["mask"]): e for e in lines(ROOT / "fixtures/dispatch.jsonl")}
    challenge = ROOT / "challenge_run"
    development = {row["id"]: row["answers"] for directory in (challenge, challenge / "controls")
                   for row in lines(directory / "answers.jsonl")}
    comparisons = defaultdict(list)
    for task in ("dispatch", "review", "controls"):
        section = report[task]
        for job in jobs(task):
            domain = job["domain"]
            name = domain["id"]
            for mask in range(1 << len(domain["flags"])):
                versions = []
                for side, source in enumerate(job["sources"]):
                    row = next(records)
                    same([row[k] for k in ("task", "id", "version", "side", "mask")],
                         [task, name, source["version"], side, mask], "policy coordinates")
                    if task == "dispatch":
                        ref = dispatch[source["version"], mask]
                    else:
                        pair = development[name][mask]
                        same(pair["mask"], mask, "reference coordinate")
                        ref = pair[("old", "new")[side]]
                    expected = [ref[k]["reasons"] for k in SIGNS]
                    require(row["methods"].keys() == set(TABLE), "missing policy method")
                    outputs = dict(reference=expected)
                    for method, data in row["methods"].items():
                        stats = section[method]
                        stats["units"] += 1
                        stats["applications"] += len(row["hits"])
                        stats["shared"] += bool(row["shared"])
                        grade_pair(stats, method, expected, data, mask)
                        for mode, value in data.items():
                            outputs[method + "/" + mode] = value
                    versions.append(outputs)
                for side, after in enumerate(versions[1:], 1):
                    key = job["sources"][side]["version"] if task == "dispatch" else task
                    comparisons[key].append((versions[0], after))
    return {key: changes(rows) for key, rows in comparisons.items()}


def graph_truth(graph):
    # In this single-transmitted-premise fragment every proof starts at
    # exactly one report. Use separate reference matrices for occurrences.
    expected = defaultdict(lambda: [[], []])
    for i, report in enumerate(graph["reports"]):
        result = closure(dict(graph, reports=[report]))
        for x, row in enumerate(result["table"]):
            for y, bits in enumerate(row):
                for sign in (0, 1):
                    if int(bits) & (1 << sign):
                        expected[x, y][sign].append(1 << i)
    return expected


def graph_pair_rows(record, n, method):
    result = {}
    for x, y, reading in record["pairs"]:
        require(type(x) is int and type(y) is int and 0 <= x < n and 0 <= y < n
                and (x, y) not in result, "invalid graph coordinates")
        result[x, y] = reading
    empty = dict(one=[[], []], full=[[], []])
    if method == "logibra":
        empty["cited"] = [[], []]
    for x in range(n):
        for y in range(n):
            yield (x, y), result.get((x, y), empty)


def graphs(records, report):
    combined = decode((ROOT / "alternatives_run/summary.json").read_bytes())
    earlier = decode((ROOT / "graph_run/summary.json").read_bytes())
    prior = {(r["id"], r["method"]): r for r in earlier["results"] + combined["results"]}
    for case in cases():
        graph = case["graph"]
        key = graph["id"]
        row = next(records)
        same([row["task"], row["id"]], ["graphs", key], "graph order")
        require(row["methods"].keys() == set(GRAPH), "missing graph method")
        expected = graph_truth(graph)
        for method, data in row["methods"].items():
            baseline = prior.pop((key, method))
            sections = [report["graphs"][method]]
            if key in combined["common"]:
                sections.append(report["common"][method])
            if baseline["status"] != "correct":
                same(data, dict(status=baseline["status"]), "prior stop")
                for stats in sections:
                    stats["stops"][data["status"]] += 1
                continue
            same([data["status"], data["applications"]], ["complete", baseline["applications"]],
                 "graph completion and applications")
            for stats in sections:
                stats["units"] += 1
                stats["applications"] += data["applications"]
            for pair, reading in graph_pair_rows(data, graph["names"], method):
                for stats in sections:
                    grade_pair(stats, method, expected.get(pair, [[], []]), reading,
                               (1 << len(graph["reports"])) - 1)
    require(not prior, "ungraded graph assignments")


def summary(directory):
    path = directory / "records.jsonl"
    env = decode((directory / "environment.json").read_bytes())
    require(env["status"] == "complete" and env["bytes"] == path.stat().st_size
            and len(env["elapsed_ns"]) == 41
            and all(0 < x <= 12_000_000_000 for x in env["elapsed_ns"].values()),
            "incomplete or over-budget extraction")
    records = lines(path)
    report = {task: {method: accumulator() for method in methods}
              for task, methods in (("dispatch", TABLE), ("review", TABLE), ("controls", TABLE),
                                    ("graphs", GRAPH), ("common", GRAPH))}
    report["changes"] = policies(records, report)
    graphs(records, report)
    require(next(records, None) is None, "extra record")
    return report


if __name__ == "__main__":
    print(encode(summary(Path(sys.argv[1]))))
