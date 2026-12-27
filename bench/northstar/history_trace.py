"""Factor repeated native trace fields for storage as ordinary JSON."""

from zen_graph import encode


def expand(entry, guards):
    """Restore the exact native object using recorded values only."""
    if "response" not in entry or "trace" in entry["response"]:
        return entry
    response = dict(entry["response"])
    nodes = response.pop("nodes")
    result = response["result"]
    point = {k: v for k, v in result.items() if k not in nodes}
    trace = {}
    for key, saved in sorted(nodes.items(), key=lambda pair: pair[1]["order"]):
        node = dict(saved)
        before = point
        if key == "in":
            before = None
        elif key == "out":
            point = None
        else:
            point = {**point, key: result[key]}
            refs = node.pop("references")
            node["traceData"] = [
                dict(index=i, rule=guards[row], reference_map=refs)
                for i, row in node.pop("matches")
            ]
        trace[key] = dict(node, input=before, output=point)
    return dict(entry, response=dict(response, trace=trace))


def pack(entry, guards):
    """Store a single copy of each hit's guard per graph and references per table."""
    response = dict(entry["response"])
    nodes = {}
    for key, raw in response.pop("trace").items():
        node = {k: v for k, v in raw.items() if k not in ("input", "output")}
        if key not in ("in", "out"):
            details = node.pop("traceData")
            node["references"] = details[0]["reference_map"] if details else None
            node["matches"] = []
            for item in details:
                row = item["rule"]["_id"]
                guards.setdefault(row, item["rule"])
                node["matches"].append([item["index"], row])
        nodes[key] = node
    saved = dict(entry, response=dict(response, nodes=nodes))
    # Compare typed JSON, including every handoff and copy of every guard.
    if encode(entry) != encode(expand(saved, guards)):
        raise ValueError("native trace did not round-trip")
    return saved
