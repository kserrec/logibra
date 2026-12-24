"""Experimental translators for fixtures.py's canonical JDM subset only."""
import json
import re
import subprocess
from common import NATIVE, encode, require
from fixtures import FLAGS, document, inputs

STATES = ("neither", "supported-only", "opposed-only", "both")


class Unsupported(ValueError):
    pass


def validate(point):
    if (set(point) != {"amount", *FLAGS} or type(point["amount"]) is not int
            or not 0 <= point["amount"] <= 10000 or any(type(point[k]) is not bool for k in FLAGS)):
        raise Unsupported("outside declared case domain")


def translate(doc):
    try:
        rows = []
        for item in doc["nodes"][1]["content"]["rules"]:
            guard = {}
            if item["amount"]:
                relation, bound = re.fullmatch(r"(>=|<) ([0-9]{1,5})", item["amount"]).groups()
                if int(bound) > 10001:
                    raise Unsupported("amount")
                guard["min" if relation == ">=" else "max"] = int(bound)
            for key in FLAGS:
                if item[key]:
                    guard[key] = {"true": True, "false": False}[item[key]]
            rows.append(({"'allow'": "allow", "'deny'": "deny"}[item["effect"]], guard))
        if not rows or doc != document(rows):
            raise Unsupported("noncanonical JDM")
    except (TypeError, AttributeError, IndexError, KeyError) as exc:
        raise Unsupported("outside JDM grammar") from exc
    return [dict(id=f"r{i}", effect=sign, **guard) for i, (sign, guard) in enumerate(rows, 1)]


def partition(tables, adjacent=False):
    amounts = {0}
    for table in tables:
        for row in table:
            for key in ("min", "max"):
                if key in row:
                    amounts.add(row[key])
    if adjacent:
        amounts = {a + d for a in amounts for d in (-1, 0, 1)} | {10000}
    return list(inputs(sorted(a for a in amounts if 0 <= a <= 10000)))


def outcome(hits):
    signs = {hit["effect"] for hit in hits}
    require(signs <= {"allow", "deny"}, hits)
    return int("allow" in signs) + 2 * ("deny" in signs), [h["row"] for h in hits]


def python_rows(table, point):
    return outcome([dict(effect=r["effect"], row=r["id"]) for r in table
                    if r.get("min", 0) <= point["amount"] < r.get("max", 10001)
                    and all(point[f] == r[f] for f in FLAGS if f in r)])


def source(doc):
    import zen
    return zen.ZenEngine().create_decision(encode(doc))


def execute(engine, point):
    validate(point)
    return outcome(engine.evaluate(point)["result"])


def policy(table, point):
    validate(point)
    # Evaluate only member flags and ordered threshold predicates in the host.
    # Rule conjunctions, firing, opposition and parent links are Logibra's.
    facts = ["@term Grant", "±case*+Active"]
    names = {f: f.title() for f in FLAGS}
    for k, term in names.items():
        facts.append("±case*" + ("+" if point[k] else "−") + term)
    bounds = sorted({r[k] for r in table for k in ("min", "max") if k in r})
    terms = {v: "Cut" + str(i) for i, v in enumerate(bounds)}
    for value, term in terms.items():
        facts.append("±case*" + ("+" if point["amount"] >= value else "−") + term)
    rules = []
    for r in table:
        body = ["±?x+Active"]
        body.extend("±?x" + ("+" if r[f] else "−") + names[f] for f in FLAGS if f in r)
        body.extend("±?x" + sign + terms[r[k]] for k, sign in (("min", "+"), ("max", "−")) if k in r)
        head = "±?x" + ("+" if r["effect"] == "allow" else "−") + "Grant"
        rules.append(dict(body=body, head=head))
    return dict(task="routes", source="\n".join(facts), rules=rules,
                conditions=["±?x+Grant"], columns=["?x"])


def native(tables, points):
    payload = "".join(encode(dict(mode="policy", **policy(table, p))) + "\n"
                      for p in points for table in tables)
    proc = subprocess.run([NATIVE], input=payload.encode(), capture_output=True, timeout=12)
    require(proc.returncode == 0 and not proc.stderr, proc.stderr[:300])
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    require(len(replies) == len(points)*len(tables), "partial native stream")
    result = []
    for r in replies:
        if r["status"] != "ok":
            raise RuntimeError(r["status"])
        result.append((STATES.index(r["state"]), ["r"+str(i) for i in sorted(r["ids"])]))
    return list(zip(result[::2], result[1::2], strict=True))


def expressions(tables):
    import z3 as z
    amount = z.Int("amount")
    flags = dict(zip(FLAGS, z.Bools(" ".join(FLAGS))))

    def state(table):
        clauses = {"deny": [], "allow": []}
        for r in table:
            tests = [amount >= r.get("min", 0), amount < r.get("max", 10001)]
            tests += [flags[k] == r[k] for k in FLAGS if k in r]
            clauses[r["effect"]].append(z.And(tests))
        return z.Or(clauses["allow"]), z.Or(clauses["deny"])

    return amount, flags, [state(table) for table in tables]
