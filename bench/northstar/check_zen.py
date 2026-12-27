"""Offline comparison of the recorded ZEN traces to the registered controls."""

from collections import Counter
import json
from pathlib import Path
import sys

import policy_map as policy
import zen_cases as cases
from zen_graph import VERSIONS, checked_document, decode, encode, source


def require(condition, message):
    if not condition:
        raise ValueError(message)


def same(actual, expected, field):
    # A numeric 1 and Boolean true compare equal in Python, but differ in JDM.
    require(encode(actual) == encode(expected), f"mismatch in {field}")


def expected_cases(version):
    if version == policy.VERSION:
        for request in cases.january_requests():
            hits, states = cases.january_expected(request)
            yield request, hits, states
        return
    with (cases.FIXTURES / "dispatch.jsonl").open() as stream:
        references = (r for r in map(decode, stream) if r["version"] == version)
        pairs = zip(cases.dispatch_requests(version), references, strict=True)
        for mask, (request, ref) in enumerate(pairs):
            same(ref["mask"], mask, "dispatch reference order")
            same(ref["dispatch"], ref["state"] == "support-only", "reference permission")
            yield request, cases.dispatch_hits(request, ref), {
                "dispatch": ref["state"], "credit": "support-only" if ref["credit"] else "neither"}


def reference_map(inputs, point, established):
    # Use the meaning of the named input, independently of ZEN's evaluation
    # of the field expression. Several bounds can read the same numeric field.
    refs = {}
    for column in inputs:
        key, expression = column["id"], column["field"]
        if key in ("min_cents", "before_cents"):
            value = point["cents"]
        elif key in ("from_day", "before_day"):
            value = point["day_number"]
        elif "." in key:
            value = key in established
        else:
            value = point["reports"][key]
        refs[expression] = value
    return refs


def check_node(node, definition, index, before, after, details):
    require(isinstance(node["performance"], str), "missing native node timing")
    expected = dict(id=definition["id"], name=definition["name"], order=index,
                    input=before, output=after, traceData=details, performance=node["performance"])
    same(node, expected, definition["id"])


def check_record(model, graph, entry, request, expected_hits, states):
    require("failure" not in entry, f"engine stopped: {entry.get('failure')}")
    require(entry.keys() == {"request", "response", "elapsed_ns"}, "unexpected record shape")
    require(type(entry["elapsed_ns"]) is int and 0 <= entry["elapsed_ns"] < 12_000_000_000,
            "execution outside deadline")
    same(entry["request"], request, "assigned request")
    point = model.point(request)
    response = entry["response"]
    require(response.keys() == {"trace", "result", "performance"}
            and isinstance(response["performance"], str), "unexpected response shape")
    trace = response["trace"]
    nodes = graph["nodes"]
    require(set(trace) == {node["id"] for node in nodes}, "wrong trace nodes")
    check_node(trace["in"], nodes[0], 0, None, point, None)
    established, fired = set(), set()
    for i, rows in enumerate(model.stages, 1):
        definition = nodes[i]
        key = definition["id"]
        content = definition["content"]
        refs = reference_map(content["inputs"], point, established)
        details, hits = [], []
        for index, row in enumerate(rows):
            if row.id not in expected_hits:
                continue
            rule = content["rules"][index]
            guards = {"_id": row.id}
            for column in content["inputs"]:
                label = f"{column['field']}[{column['id']}]"
                guards[label] = rule[column["id"]]
            details.append(dict(index=index, rule=guards, reference_map=refs))
            hits.append(dict(row=row.id, result=row.conclusion))
        after = {**point, key: hits}
        check_node(trace[key], definition, i, point, after, details)
        point = trace[key]["output"]
        for hit in point[key]:
            established.add(hit["result"])
            fired.add(hit["row"])
    require(fired == expected_hits, "missing or extra source rows")
    check_node(trace["out"], nodes[-1], len(nodes) - 1, point, None, None)
    same(response["result"], point, "engine result")
    actual = {}
    for question, expected in states.items():
        positive = question + ".support" in established
        negative = question + ".opposition" in established
        actual[question] = ("neither", "support-only", "opposition-only", "both")[positive + 2 * negative]
        same(actual[question], expected, question)
    return fired, actual


def check_population(model, graph, stream):
    counts, rows, orders = {}, Counter(), set()
    for expected, line in zip(expected_cases(model.version), stream, strict=True):
        request, hits, states = expected
        key = request["order"]
        require(key not in orders, "duplicate case")
        orders.add(key)
        try:
            fired, observed = check_record(model, graph, decode(line), request, hits, states)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"{model.version} {key}: {exc}") from exc
        rows.update(fired)
        for question, state in observed.items():
            counts.setdefault(question, Counter())[state] += 1
    require(rows.keys() == {r.id for table in model.stages for r in table},
            f"unseen source row in {model.version}")
    return dict(requests=len(orders), hits=sum(rows.values()), rows=rows, states=counts)


def verify(directory):
    environment = decode((directory / "environment.json").read_bytes())
    same(environment["zen"], "2.1.8", "ZEN version")
    same(environment["trace"], True, "trace option")
    same(environment["deadline_seconds"], 12, "deadline")
    same(environment["address_bytes"], 768 * 1024**2, "memory ceiling")
    summary = {}
    for version in VERSIONS:
        model = source(version)
        graph = checked_document(model, (directory / f"{version}.json").read_bytes())
        with (directory / f"{version}.jsonl").open() as stream:
            summary[version] = check_population(model, graph, stream)
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("supply a Northstar source recording directory")
    print(json.dumps(verify(Path(sys.argv[1])), indent=2, sort_keys=True))
