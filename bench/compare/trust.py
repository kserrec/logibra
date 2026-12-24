"""Receipts for three concrete changed decisions and their original versions."""
from copy import deepcopy
import json
import subprocess
import sys
import z3 as z

from common import NATIVE, encode, require, samples, save
from fixtures import FLAGS, fixtures
from rules import STATES, execute, expressions, outcome, policy, python_rows, source, translate

CASES = {"bypass": (4900, True, 1), "exception": (5000, True, 3), "correct": (5000, False, 0)}


def receipt(table, p):
    state, ids = python_rows(table, p)
    return dict(point=p, rows=ids, state=state)


def inspect(doc, p, result):
    """Evaluate the original canonical cells again without using a translated table."""
    ids, reasons = [], []
    yes = no = False
    for i, row in enumerate(doc["nodes"][1]["content"]["rules"]):
        failed = []
        if row["amount"]:
            op, value = row["amount"].split()
            require(op in ("<", ">="), row)
            if (p["amount"] < int(value)) != (op == "<"):
                failed.append("amount")
        for name in FLAGS:
            if row[name] and row[name] != ("true" if p[name] else "false"):
                failed.append(name)
        reasons.append(dict(path=f"/nodes/1/content/rules/{i}", failed=failed))
        if not failed:
            ids.append(row["_id"])
            yes |= row["effect"] == "'allow'"
            no |= row["effect"] == "'deny'"
    expected = dict(point=p, rows=ids, state=int(yes)+2*no)
    require(json.dumps(result, sort_keys=True) == json.dumps(expected, sort_keys=True), result)
    return reasons


def proof(table, point):
    # A model for the signs and an inconsistency proof for the opposite answer.
    amount, flags, [(allow, deny)] = expressions([table])
    s = z.Solver()
    s.set(timeout=2000)
    s.assert_and_track(amount == point["amount"], "cents")
    for key, v in flags.items():
        s.assert_and_track(v == point[key], "given_" + key)
    require(s.check() == z.sat, "no point model")
    m = s.model()
    a, d = (z.is_true(m.eval(expr, model_completion=True)) for expr in (allow, deny))
    s.assert_and_track(z.Or(allow != a, deny != d), "different_answer")
    require(s.check() == z.unsat, "could not rule out another state")
    return dict(state=int(a)+2*d, model={str(v): str(m[v]) for v in [amount, *flags.values()]},
                core=sorted(map(str, s.unsat_core())), proof=s.proof().sexpr())


def native_record(table, p):
    request = policy(table, p)
    data = encode(dict(request, mode="bench", detail=True)) + "\n"
    row = json.loads(subprocess.check_output([NATIVE], input=data.encode(), timeout=12))
    require(row["status"] == "ok", row)
    record = json.loads(row["wire"])
    evidence = record["evidence"][1]
    checks = evidence["rows"][0]["checks"][0]
    used = checks["support"] + checks["opposition"]
    ids = sorted(s["reason"][1]["rule_id"] for s in evidence["evidence"]["steps"] if s["id"] in used)
    return row, dict(point=p, state=STATES.index(row["answer"]["case"]), rows=["r"+str(i) for i in ids])


def measured(make, validate):
    times = samples(make, validate)
    value = make()
    validate(value)
    wire = encode(value)
    serialize = samples(lambda: encode(value), lambda x: require(x == wire, "serialization"))
    validate(json.loads(wire))
    return dict(generate=times, serialize=serialize, bytes=len(wire.encode()), value=value)


def example(doc, p, state):
    table, engine = translate(doc), source(doc)
    expected = receipt(table, p)
    reasons = inspect(doc, p, expected)
    require(expected["state"] == state, expected)
    # Substitutions must disagree even if another row has the same effect.
    wrong = deepcopy(doc)
    wrong["nodes"][1]["content"]["rules"][0]["amount"] = ">= 9999" if p["amount"] >= 5000 else ""
    for source_doc, candidate in [(doc, dict(expected, rows=["wrong"])),
                                  (doc, dict(expected, point=dict(p, amount=1))),
                                  (doc, dict(expected, state=state ^ 1))]:
        try:
            inspect(source_doc, p, candidate)
        except ValueError:
            continue
        raise ValueError("wrong receipt accepted")
    if receipt(translate(wrong), p) != expected:
        try:
            inspect(wrong, p, expected)
        except ValueError:
            pass
        else:
            raise ValueError("changed source with different result")

    direct = measured(lambda: receipt(table, p), lambda x: inspect(doc, p, x))
    serialized = encode(direct["value"])
    direct["check"] = samples(lambda: inspect(doc, p, json.loads(serialized)),
                              lambda v: require(v == reasons, v))

    def trace_check(value):
        node = value["trace"]["t"]
        require(node["input"] == p and node["output"] == value["result"], node)
        ids = [item["rule"]["_id"] for item in node["traceData"] or []]
        s, rows = outcome(value["result"])
        require(rows == ids, ids)
        inspect(doc, p, dict(point=p, state=s, rows=rows))

    zen = measured(lambda: engine.evaluate(p, {"trace": True}), trace_check)
    zen["answer"] = samples(lambda: execute(engine, p),
                            lambda r: require(r == (state, expected["rows"]), r))
    trace = encode(zen["value"])
    zen["check"] = samples(lambda: trace_check(json.loads(trace)), lambda _: None)
    native, projected = native_record(table, p)
    inspect(doc, p, projected)

    def model_check(value):
        m = value["model"]
        require(m == {"amount":str(p["amount"]), **{k:str(p[k]) for k in FLAGS}}, m)
        require(value["state"] == state and "different_answer" in value["core"] and value["proof"], value)

    solver = measured(lambda: proof(table, p), model_check)
    return dict(point=p, expected=expected, reasons=reasons, python=direct,
                zen=zen, logibra=native, z3=solver)


def main(out):
    z.set_param(proof=True)
    rows = {}
    for edit, (amount, promo, state) in CASES.items():
        case = next(c for c in fixtures() if c["name"] == "shipping/" + edit)
        p = dict(amount=amount, member=False, promo=promo, approved=False)
        rows[edit] = dict(before=example(case["before"], p, int(amount >= 5000)),
                          after=example(case["after"], p, state))
    save(out, "trust.json", rows)


if __name__ == "__main__":
    main(sys.argv[1])
