"""The paired Term Logibra programs. Edits are cumulative, indexed from zero."""
import json


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def classes(stage):
    lines = [
        ("±ada*+Fellow", '"fellow"(ada).'),
        ("±ben*+Suspended", '"suspended"(ben).'),
        ("±cal*+Visitor", '"visitor"(cal).'),
        ("±dia*+Reader", '"reader"(dia).'),
        ("−Fellow+Staff", '"staff"(X) :- "fellow"(X).'),
        ("−Staff+Reader", '"reader"(X) :- "staff"(X).'),
        ("−Reader+Eligible", '"eligible"(X) :- "reader"(X).'),
        ("−Suspended−Eligible", '"ineligible"(X) :- "suspended"(X).'),
    ]
    if stage >= 1:
        lines.append(("−Visitor+Reader", '"reader"(X) :- "visitor"(X).'))
    if stage >= 2:
        del lines[5]
    if stage >= 3:
        lines.append(("±ben*+Reader", '"reader"(ben).'))
    tfl, clauses = zip(*lines)
    request = dict(task="classes", source="\n".join(tfl), query="±?who+Eligible")
    datalog = "\n".join((*clauses, '"eligible"(X)?', '"ineligible"(X)?'))
    return encode(request), [datalog]


def routes(stage):
    edges = [("desk", "ops"), ("ops", "lead"), ("desk", "legal"), ("legal", "lead")]
    if stage >= 1:
        edges.append(("lead", "ops"))
    if stage >= 2:
        edges.remove(("ops", "lead"))
    if stage >= 3:
        edges.remove(("legal", "lead"))

    facts = [f"±{a}*+(Direct±{b}*)" for a, b in edges] + ["±lead*−(Reach±ops*)"]
    rules = [
        dict(body=["±?x+(Direct±?y)"], head="±?x+(Reach±?y)"),
        dict(body=["±?x+(Reach±?m)", "±?m+(Direct±?y)"], head="±?x+(Reach±?y)"),
    ]
    request = dict(task="routes", source="\n".join(facts), rules=rules,
                   conditions=["±?from+(Reach±?to)"], columns=["?from", "?to"])
    clauses = [f'"direct"({a},{b}).' for a, b in edges] + [
        '"denied"(lead,ops).',
        '"reach"(X,Y) :- "direct"(X,Y).',
        '"reach"(X,Y) :- "reach"(X,M), "direct"(M,Y).',
        '"reach"(X,Y)?',
        '"denied"(X,Y)?',
    ]
    return encode(request), ["\n".join(clauses)]


def counts(stage):
    badge = (["count", 2, "−Applicant+Badge"], "x + z <= 2;")
    limits = [badge, (["count", 3, "−Applicant+Diploma"], "y + z <= 3;")]
    if stage >= 1:
        limits.append((["count", 1, "+Applicant+(−Badge−Diploma)"], "z >= 1;"))
    if stage >= 2:
        limits[0] = (["exactly", 5, "+Applicant−Badge"], "x + z = 5;")
    if stage >= 3:
        limits.append(badge)
    premises, constraints = zip(*limits)
    request = dict(task="counts", premises=premises, goal=["count", 4, "−Applicant+(+Badge+Diploma)"])
    shared = "\n".join((*constraints, "int x, y, z;"))
    return encode(request), [f"{op}: x + y + z;\n{shared}\n" for op in ("min", "max")]


PROGRAMS = {"classes": classes, "routes": routes, "counts": counts}
