"""Use the saved graph evidence, including all distinct start occurrences."""

from baseline_inputs import ROOT
from check_zen import require, same
from collect_graphs import filename
from graph_receipts import check, native_receipt
from reasons import cited_proofs, readings, reconstruct
from zen_graph import decode


def links(graph, wire):
    selection = decode(wire)["evidence"][1]
    first = graph["names"] + len(graph["flags"]) + len(graph["edges"]) + 2

    def written(step):
        if step["conclusion"]["symbol"] != ["Edge", "Authority"]:
            return 0  # The edges and context are fixed.
        position = step["reason"][1]["id"] - first
        require(0 <= position < len(graph["reports"]), "unknown occurrence")
        return 1 << position

    roots = cited_proofs(selection["evidence"]["steps"], written)
    return [roots(row["checks"][0]) for row in selection["rows"]]


def explain(graph, receipt, cited=None):
    check(graph, receipt)
    seeds = [((x, y, sign), 1 << i) for i, (_, x, y, sign) in enumerate(receipt["reports"])]
    rules = []
    for edge, x, sign in receipt["applications"]:
        a, b = graph["edges"][edge]
        rules.append(((x, b, sign), [(x, a, sign)]))
    solved = reconstruct(seeds, rules)
    n = graph["names"]
    pairs = []
    for x in range(n):
        for y in range(n):
            paths = cited[x*n + y] if cited is not None else None
            reading = readings(solved, [(x, y, 1), (x, y, 2)], paths)
            if any(any(side) for side in reading.values()):
                pairs.append([x, y, reading])
    # Omitted pairs in a complete record have two empty families in every reading.
    return dict(status="complete", pairs=pairs, applications=len(rules))


def graph_records():
    attempts = {}
    for folder in ("graph_run", "alternatives_run"):
        root = ROOT / folder
        for entry in map(decode, (root / "attempts.jsonl").read_bytes().splitlines()):
            key = entry["id"], entry["method"]
            require(key not in attempts, "duplicate graph attempt")
            attempts[key] = root, entry
    for case in map(decode, (ROOT / "graph-inputs.jsonl").read_bytes().splitlines()):
        graph = case["graph"]
        methods = {}
        for method in ("python", "logibra", "sqlite", "logic"):
            root, row = attempts.pop((graph["id"], method))
            if row["status"] != "complete":
                methods[method] = dict(status=row["status"])
                continue
            same(row["file"], filename(method, graph), "graph assignment")
            wire = (root / row["file"]).read_bytes()
            if method == "logibra":
                methods[method] = explain(graph, native_receipt(graph, wire), links(graph, wire))
            else:
                methods[method] = explain(graph, decode(wire))
        yield dict(task="graphs", id=graph["id"], methods=methods)
    require(not attempts, "unexpected graphs")
