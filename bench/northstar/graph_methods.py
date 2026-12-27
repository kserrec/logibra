"""Two ways to answer the same all-pairs delegation request."""

from collections import defaultdict, deque

from logibra_bridge import digest


def index(graph):
    outgoing = defaultdict(list)
    for edge, (a, b) in enumerate(graph["edges"]):
        outgoing[a].append((edge, b))
    return outgoing


def propagate(graph, outgoing):
    table = [[0] * graph["names"] for _ in range(graph["names"])]
    queue = deque()
    facts = []
    applications = []

    def add(x, y, sign):
        if not table[x][y] & sign:
            table[x][y] |= sign
            facts.append([x, y, sign])
            queue.append((x, y, sign))

    for _, x, y, sign in graph["reports"]:
        add(x, y, sign)
    while queue:
        x, y, sign = queue.popleft()
        for edge, z in outgoing[y]:
            applications.append([edge, x, sign])
            add(x, z, sign)
    # Context(P0) is fixed. Each auxiliary rule fires exactly once.
    return dict(facts=facts, applications=sorted(applications), flags=list(graph["flags"]),
                reports=graph["reports"], table=["".join(map(str, row)) for row in table])


def translate(graph):
    def authority(x, y, sign):
        op = {1: "+", 2: "−"}[sign]
        return f"±{x}{op}(Authority±P{y}*)"

    source = [f"@object P{i}*" for i in range(graph["names"])]
    source += ["@relation Authority 2", "@relation Delegate 2"]
    source += ["@term " + flag for flag in graph["flags"]]
    source.append("±P0*+Context")
    rules = []
    for a, b in graph["edges"]:
        edge = f"±P{a}*+(Delegate±P{b}*)"
        source.append(edge)
        for sign in (1, 2):
            rules.append(dict(body=[authority("?issuer", a, sign), edge],
                              head=authority("?issuer", b, sign)))
    for flag in graph["flags"]:
        rules.append(dict(body=["±P0*+Context"], head="±P0*+" + flag))
    for occurrence, x, y, sign in graph["reports"]:
        source.append(authority(f"P{x}*", y, sign) + " -- " + occurrence)
    source.append("-- " + digest(graph))
    return dict(source="\n".join(source), rules=rules,
                conditions=["±?issuer+(Authority±?holder)"], columns=["?issuer", "?holder"])
