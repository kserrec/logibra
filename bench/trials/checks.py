"""Small independent checks against the targets frozen before measurement."""
from itertools import product

PEOPLE = ("ada", "ben", "cal", "dia")


def require(condition, context):
    if not condition:
        raise ValueError(context)


def classes(stage, target):
    # Enumerate one person's possible memberships, including unknown bits.
    allowed = {person: set() for person in PEOPLE}
    for fellow, staff, reader, suspended, visitor, eligible in product((0, 1), repeat=6):
        if fellow > staff or reader > eligible or suspended + eligible > 1:
            continue
        if stage < 2 and staff > reader or stage >= 1 and visitor > reader:
            continue
        for person, fact in zip(PEOPLE, (fellow, suspended and (stage < 3 or reader), visitor, reader)):
            if fact:
                allowed[person].add(eligible)
    expected = dict(zip(PEOPLE, target))
    if all(allowed.values()):
        calculated = {p: "open" if len(bits) == 2 else "yes" if 1 in bits else "no"
                      for p, bits in allowed.items()}
    else:
        calculated = dict.fromkeys(PEOPLE, "conflict")
    require(len(target) == 4 and calculated == expected, (stage, target, calculated))
    return expected


def tuples(answers, arity, names):
    require(isinstance(answers, list) and len(answers) == 2, answers)
    for rows in answers:
        require(isinstance(rows, list) and all(isinstance(row, list) and len(row) == arity
                                              and set(row) <= set(names) for row in rows), rows)
        keys = {tuple(row) for row in rows}
        require(len(keys) == len(rows), "duplicate tuples")
        yield keys


def classify(answers):
    eligible, excluded = tuples(answers, 1, PEOPLE)
    if eligible & excluded:
        # Check the clash itself even though the global policy masks individual rows.
        require(eligible == {("dia",), ("cal",), ("ben",)} and excluded == {("ben",)}, answers)
        return dict.fromkeys(PEOPLE, "conflict")
    return {p: "yes" if (p,) in eligible else "no" if (p,) in excluded else "open"
            for p in PEOPLE}


TEAMS = {"d": "desk", "o": "ops", "l": "lead", "g": "legal"}


def routes(stage, target):
    # Test full walks against the edge list, with no reachability rules.
    edges = ["do ol dg gl", "do ol dg gl lo", "do dg gl lo", "do dg lo"][stage].split()
    positive = set()
    for length in range(1, 5):
        for walk in product(TEAMS, repeat=length+1):
            if all(x+y in edges for x, y in zip(walk, walk[1:])):
                positive.add(walk[0]+walk[-1])
    require(sorted(positive) == target, (stage, positive, target))
    expected = {a+" "+b: "neither" for a, b in product(TEAMS.values(), repeat=2)}
    for a, b in target:
        expected[TEAMS[a]+" "+TEAMS[b]] = "supported-only"
    expected["lead ops"] = "opposed-only" if stage == 0 else "both"
    return expected


def reach(answers):
    pos, neg = tuples(answers, 2, TEAMS.values())
    state = {(False, False): "neither", (False, True): "opposed-only",
             (True, False): "supported-only", (True, True): "both"}
    return {" ".join(pair): state[pair in pos, pair in neg]
            for pair in product(TEAMS.values(), repeat=2)}


def feasible(stage):
    return {(x, y, z) for x, y, z in product(range(6), repeat=3)
            if y + z <= 3 and (stage == 0 or z >= 1)
            and (stage < 2 or x + z == 5) and (stage == 2 or x + z <= 2)}


def counts(stage, target):
    require(all(n is None or type(n) is int for n in target[1:]), target)
    totals = {sum(row) for row in feasible(stage)}
    outcomes = {n <= 4 for n in totals}
    verdict = ("conflict" if not outcomes else "open" if len(outcomes) == 2
               else "yes" if True in outcomes else "no")
    require([verdict, min(totals, default=None), max(totals, default=None)] == target, target)
    return verdict


def optimize(stage, answers):
    allowed = feasible(stage)
    if not allowed:
        require(answers == [None, None], answers)
        return "conflict"
    require(len(answers) == 2, answers)
    for solution, bound in zip(answers, (min, max)):
        require(isinstance(solution, list) and len(solution) == 4 and
                all(type(n) is int for n in solution), solution)
        value, *triple = solution
        require(tuple(triple) in allowed and sum(triple) == value == bound(map(sum, allowed)), solution)
    return "yes" if answers[1][0] <= 4 else "no" if answers[0][0] > 4 else "open"


def regions(model):
    # Project a full class model onto the same three disjoint exception counts.
    sizes = [0, 0, 0]
    for region in model:
        names = region["classes"]
        if "Applicant" in names:
            badge, diploma = "Badge" in names, "Diploma" in names
            if not (badge and diploma):
                sizes[0 if diploma else 1 if badge else 2] += region["size"]
    return tuple(sizes)


def numerical_evidence(stage, program, request, answer):
    def statement(fields):
        op, value, body = fields
        if op == "exactly":
            return ["Exactly", dict(value=value, body=body)]
        return ["Count", dict(value=value, body=body, denied=False)]
    expected = dict(premises=list(map(statement, program["premises"])), goal=statement(program["goal"]))
    require(request == ["Numerical_exact", expected], request)
    allowed = feasible(stage)
    if not allowed:
        require(answer[0] == "Inconsistent", answer[0])
        return
    require(answer[0] == "Compared" and regions(answer[1]["base"]) in allowed, "base model")
    for key in ("positive", "negative"):
        # A positive check tries the denial, a negative check the question.
        alternatives = {row for row in allowed if (sum(row) > 4) == (key == "positive")}
        tag, evidence = answer[1][key]
        if alternatives:
            require(tag == "Model" and regions(evidence) in alternatives, (stage, key))
        else:
            require(tag == "Closed", (stage, key))


def explanations(stage, program, record):
    request = record["request"]
    result = record["evidence"][1]
    if program["task"] == "counts":
        numerical_evidence(stage, program, request, result["answer"])
    elif program["task"] == "classes":
        require(request == ["Signed_find", dict(source=program["source"], query=program["query"],
                                                limit=8000000)], request)
        require(result["coverage"] == ["Complete"], "partial classification")
        if stage == 0:
            rows = {r["candidate"]["key"][0]: r["evidence"]["result"]["answer"][1]
                    for r in result["rows"]}
            require(rows["ada"]["positive"][0] == "Closed", "missing refutation")
            require(all(rows["cal"][sign][0] == "Model" for sign in ("positive", "negative")),
                    "missing model for Cal")
    elif program["task"] == "routes":
        require(request == ["Selection", program["source"], program["rules"],
                            program["conditions"], program["columns"]], request)
        steps = {s["id"]: s for s in result["evidence"]["steps"]}
        row, = [r for r in result["rows"] if dict(r["binding"]) ==
                {"?from": ["desk", True], "?to": ["lead", True]}]
        via = []
        for step_id in row["checks"][0]["support"]:
            reason, proof = steps[step_id]["reason"]
            require(reason == "Applied" and proof["rule_id"] == 2 and len(proof["parents"]) == 2,
                    "missing rule parents")
            via.append(dict(proof["binding"])["?m"][0])
        require(sorted(via) == [["legal", "ops"], ["legal", "ops"], ["legal"], []][stage], via)


TARGETS = {"classes": classes, "routes": routes, "counts": counts}
NORMALIZE = {"classes": classify, "routes": reach}
