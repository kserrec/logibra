"""Fixed five-vertex cases and complete budget sweeps for Step 46.2."""

from collections import Counter

from ordinary import LIMIT, Stop, Work, build, check, encode


ORIGINAL = dict(operation="reach", version=1, vertices="ABCXY", entry="A",
                edges=["AB", "AC", "BC", "CB", "XY", "YX"], rule="forward", question="all")
EDIT = dict(ORIGINAL, edges=["AB", "BC", "CB", "XY", "YX"])
ROOT = [None, 0]
SHORT = [ROOT, ["A", 1], ["A", 1]]
LONG = [ROOT, ["A", 1], ["B", 2]]


def controls(mode, expect):
    results = {}

    def record(q=ORIGINAL, answer="ABC", rows=SHORT):
        return [q, answer, rows] if mode == "parent" else [q, answer]

    def probe(name, data, wanted, request=ORIGINAL):
        try:
            status = check(encode(request), data, mode, Work())
        except Stop as error:
            status = str(error)
        expect(name, status, wanted)
        results[name] = status

    request = encode(ORIGINAL)
    intact = encode(record())
    edited = encode(record(EDIT, rows=LONG))
    for name, data, expected in (("original", intact, ORIGINAL), ("edited", edited, EDIT)):
        try:
            actual = build(encode(expected), mode, Work())
            expect(name + " production", actual == data, True)
        except Stop as error:
            expect(name + " production", str(error), "built")
        probe(name, data, "accepted", expected)
    probe("stale", intact, "different_request", EDIT)
    probe("substituted", edited, "different_request")
    for field, replacement in dict(operation="classify", version=2, entry="B",
                                   rule="reverse", question="C").items():
        variant = dict(ORIGINAL, **{field: replacement})
        probe("changed " + field, encode(record(variant)), "different_request")
        if field != "entry":
            probe("unsupported " + field, encode(record(variant)), "unsupported", variant)
    # Change only an isolated vertex, keeping all edges and the true set fixed.
    isolated = dict(ORIGINAL, vertices="ABCX", edges=ORIGINAL["edges"][:4])
    probe("changed vertices", encode(record(dict(isolated, vertices="ABCY"))),
          "different_request", isolated)
    probe("omitted", encode(record(answer="AB", rows=SHORT[:2])), "rejected")
    probe("cycle", encode(record(answer="ABCXY", rows=SHORT + [["Y", 2], ["X", 3]])), "rejected")
    probe("no entry", encode(record(answer="BC", rows=[["C", 1], ["B", 2]])), "rejected")
    probe("empty", encode(record(answer="", rows=[])), "rejected")
    for answer in ("AAC", "ACB", "ABZ"):
        probe("invalid " + answer, encode(record(answer=answer)), "malformed")
    probe("truncated", intact[:-1], "malformed")
    probe("extra field", encode(record() + [None]), "malformed")
    probe("duplicate key", intact.replace(b'"entry":', b'"entry":"A","entry":'), "malformed")
    probe("invalid version", encode(record(dict(ORIGINAL, version=True))), "malformed")
    probe("oversize", b" " * 4097, "limit")
    if mode == "parent":
        probe("longer", encode(record(rows=LONG)), "accepted")
        probe("nonminimal rank", encode(record(rows=SHORT[:2] + [["A", 4]])), "accepted")
        probe("missing edge", encode(record(EDIT, rows=SHORT)), "rejected", EDIT)
        for name, rows in {
            "circular": [ROOT, ["C", 1], ["B", 2]],
            "missing parent": SHORT[:2] + [["X", 2]],
            "wrong root": [["A", 0]] + SHORT[1:],
            "root rank": [[None, 1]] + SHORT[1:],
            "tied ranks": SHORT[:2] + [["B", 1]],
            "too deep": SHORT[:2] + [["A", 5]],
            "negative": SHORT[:2] + [["A", -1]],
        }.items():
            probe(name, encode(record(rows=rows)), "rejected")
        for name, rows in {"missing row": SHORT[:2], "broken row": [ROOT, [], ["A", 1]],
                           "boolean": SHORT[:2] + [["A", True]]}.items():
            probe(name, encode(record(rows=rows)), "malformed")

    def sweep(name, fn, args, target):
        def run(budget, wanted):
            work = Work(budget)
            try:
                value = fn(*args, work)
                status = "complete" if value == target else "unexpected result"
            except Stop as error:
                status = str(error)
            expect([name, budget], status, wanted)
            return status, sum(work.counts.values())

        _, required = run(LIMIT, "complete")
        outcomes = Counter(run(b, "limit")[0] for b in range(required))
        run(required, "complete")
        run(LIMIT, "complete")
        return dict(required=required, smaller=outcomes)

    return dict(cases=results, build=sweep("build", build, (request, mode), intact),
                check=sweep("check", check, (request, intact, mode), "accepted"))
