"""Domain-specific checks against a separately supplied payment and revision.

No solver bindings. The parser checks the relevant projection of a saved
trace or derivation. Full Logibra envelope verification is a separate call.
"""
import json
from common import require
from payment import FLAGS, facts, request, rows


def same(actual, expected):
    # Keep false distinct from 0 and true distinct from 1.
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True),
            (actual, expected))


def expected(version, mask):
    # Fixed independent predicates, without reading either translated program.
    invoice, match, waiver, finance, director, hold, cleared, refuted = (
        bool(mask & (1 << i)) for i in range(8))
    standard = invoice and match
    exception = invoice and waiver and (version == 1 or director)
    block = hold and refuted
    release = finance and cleared and (standard or exception)
    return [i for i, yes in enumerate((standard, exception, block, release, block), 1) if yes]


def python_record(version, mask, obj):
    same(obj, dict(version=version, mask=mask, question="Release", fired=expected(version,mask)))
    return obj["fired"]


def zen_record(version, mask, obj):
    trace = obj["trace"]
    point = dict(facts(mask), version=version)
    same(trace["in"]["output"], point)
    same(trace["screen"]["input"], point)
    fired = []
    available = point.copy()
    for stage, offset in (("screen", 0), ("decision", 3)):
        node = trace[stage]
        hits = node["output"]["hits"] if not offset else node["output"]
        data = node["traceData"]
        same(len(data), len(hits))
        for detail, hit in zip(data, hits):
            i = detail["index"] + offset + 1
            require(1 <= i <= 3 if not offset else 4 <= i <= 5, i)
            body, head = rows(version)[i-1]
            guards, references = {"_id":f"R{i}"}, {}
            for name in (("Validated","Finance","Cleared","Blocked") if offset else FLAGS):
                expr = f"some(hits, #.result == '{name}')" if name in ("Validated","Blocked") else name
                guards[f"{expr}[{name}]"] = "true" if name in body else ""
                references[expr] = available.get(name,False)
            same(detail, dict(rule=guards, reference_map=references, index=i-offset-1))
            same(hit, dict(row=f"R{i}", result=head))
            available[head] = True
            fired.append(i)
        if not offset:
            same(node["output"], dict(point, hits=hits))
            same(trace["decision"]["input"], node["output"])
    same(trace["out"]["input"], hits)
    same(obj["result"], hits)
    same(fired, expected(version,mask))
    return fired


def key(name):
    symbol = {"Refuted":"Cleared", "Oppose":"Release"}.get(name, name)
    return dict(symbol=["Class", symbol], positive=name not in ("Refuted","Oppose"),
                names=[["pay", True]])


def native_record(version, mask, obj):
    req = request(version,mask)
    same(obj["request"], ["Selection", req["source"], req["rules"], ["±?x+Release"], ["?x"]])
    kind, selected = obj["evidence"]
    same(kind, "Groups")
    graph = selected["evidence"]
    same(graph["profile"], "named-support-0.1")
    same(graph["rules"], req["rules"])
    same(selected["conditions"], req["conditions"])
    same(selected["columns"], ["?x"])
    lines = req["source"].splitlines()
    same([(o["id"],o["text"]) for o in graph["inputs"]], list(enumerate(lines,1)))

    # Walk actual proof dependencies, not the list of potentially useful rules.
    names = ["Payment"] + [name for name in FLAGS if facts(mask)[name]]
    binding = [["?x", ["pay", True]]]
    steps = graph["steps"]
    conclusions, leaves = {}, {}
    for i, name in enumerate(names, 1):
        step = steps[i-1]
        same(step["id"], i)
        same(step["conclusion"], key(name))
        same(step["reason"], ["Written", graph["inputs"][len(lines)-len(names)+i-1]])
        conclusions[i] = name
        leaves[i] = 0 if i == 1 else 1 << FLAGS.index(name)

    start = len(names) + 1
    same(steps[start-1], dict(id=start, conclusion=dict(symbol=["Identity"], positive=True,
                                                       names=[["pay",True], ["pay",True]]),
                              reason=["Reflexive", ["pay",True]]))
    fired, roots = [], [[], []]
    for i, step in enumerate(steps[start:], start+1):
        tag, proof = step["reason"]
        same((step["id"], tag, proof["binding"], proof["assignment"]), (i, "Applied", binding, 0))
        rid = proof["rule_id"]
        require(type(rid) is int and 1 <= rid <= 5, rid)
        body, head = rows(version)[rid-1]
        same(proof["round"], 1 if rid <= 3 else 2)
        same(step["conclusion"], key(head))
        same(len(proof["parents"]), len(body))
        parents = 0
        for (premise, link), need in zip(proof["parents"], body):
            same(premise, key(need))
            require(type(link) is int and conclusions.get(link)==need, (link, need))
            parents |= leaves[link]
        leaves[i], conclusions[i] = parents, head
        fired.append(rid)
        if rid in (4,5):
            roots[rid-4].append(i)

    same(fired, expected(version, mask))
    yes, no = roots
    state = ["Neither","Supported_only","Opposed_only","Both"][bool(yes)+2*bool(no)]
    check = dict(question=key("Release"), support=yes, opposition=no, state=[state])
    same(selected["rows"], [dict(index=0, binding=binding, checks=[check], state=[state])])
    same(selected["groups"], [dict(values=[["pay",True]], members=[0], state=[state],
                                   witnesses=[0] if yes else [], opponents=[0] if no else [])])
    return fired, [[leaves[i] for i in ids] for ids in roots]


def check(tool, version, mask, wire, question="Release"):
    require(question == "Release", "different question")
    facts(mask)
    rows(version)
    reader = {"Logibra":native_record, "ZEN":zen_record, "Python":python_record}[tool]
    return reader(version, mask, json.loads(wire))
