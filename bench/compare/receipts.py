"""Check projected policy explanations against canonical source cells.

Only used on registered offline examples. No engine, translator or proof search.
"""
import json
from common import require
from fixtures import FLAGS


def same(actual, expected):
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), actual)


def signed_steps(wire):
    evidence = json.loads(wire)["evidence"][1]
    steps = {s["id"]:s for s in evidence["evidence"]["steps"]}
    check = evidence["rows"][0]["checks"][0]
    found = []
    for field, positive in (("support", True), ("opposition", False)):
        for key in check[field]:
            step = steps[key]
            require(step["conclusion"]["positive"] is positive, key)
            reason, detail = step["reason"]
            require(reason == "Applied", reason)
            found.append((detail["rule_id"], positive))
    return sorted(found)


def inspect(doc, point, row):
    cells = doc["nodes"][1]["content"]["rules"]
    hits, matched, signed, reasons = [], [], [], []
    for i, r in enumerate(cells):
        failed = []
        if r["amount"]:
            op, bound = r["amount"].split()
            if not {">=":point["amount"] >= int(bound), "<":point["amount"] < int(bound)}[op]:
                failed.append("amount")
        for flag in FLAGS:
            if r[flag] and r[flag] != str(point[flag]).lower():
                failed.append(flag)
        reasons.append(dict(path=f"/nodes/1/content/rules/{i}", failed=failed))
        if not failed:
            action = {"'allow'":"allow", "'deny'":"deny"}[r["effect"]]
            hits.append(dict(row=r["_id"], effect=action))
            signed.append((i+1, action == "allow"))
            guards = {f"{k}[{k}]":r[k] for k in ("amount", *FLAGS)}
            matched.append(dict(index=i, reference_map=point, rule=dict(guards, _id=r["_id"])))
    effects = {h["effect"] for h in hits}
    state = int("allow" in effects) + 2*("deny" in effects)
    receipt = dict(point=point, state=state, rows=[h["row"] for h in hits])
    same(row["point"], point)
    same(row["reasons"], reasons)
    same(row["expected"], receipt)
    same(row["python"]["value"], receipt)

    zen = row["zen"]["value"]
    trace = zen["trace"]
    for value in (trace["in"]["output"], trace["t"]["input"]):
        same(value, point)
    for value in (zen["result"], trace["t"]["output"], trace["out"]["input"]):
        same(value, hits)
    same(trace["t"]["traceData"], matched)
    solver = row["z3"]["value"]
    same(solver["state"], state)
    same(solver["model"], {k:str(v) for k,v in point.items()})
    require("different_answer" in solver["core"] and solver["proof"], "incomplete Z3 artifact")
    same(signed_steps(row["logibra"]["wire"]), signed)
    return state
