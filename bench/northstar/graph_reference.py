"""Independent finite reference. No producer, translator or receipt code."""

from time import monotonic


def closure(graph):
    # Warshall elimination on the delegation matrix. Row i is a bit set.
    n = graph["names"]
    paths = [1 << i for i in range(n)]
    for a, b in graph["edges"]:
        paths[a] |= 1 << b
    for k in range(n):
        for i in range(n):
            if paths[i] & (1 << k):
                paths[i] |= paths[k]

    def sign_table(sign):
        rows = [0] * n
        for _, issuer, holder, polarity in graph["reports"]:
            if polarity == sign:
                rows[issuer] |= paths[holder]
        return rows

    pos, neg = sign_table(1), sign_table(2)
    table = ["".join(str(((p >> i) & 1) + 2 * ((q >> i) & 1)) for i in range(n))
             for p, q in zip(pos, neg)]
    applications = [[e, x, sign] for e, (a, b) in enumerate(graph["edges"])
                    for x in range(n) for sign in (1, 2) if int(table[x][a]) & sign]
    return dict(table=table, applications=applications)


def counts(answer):
    text = "".join(answer["table"])
    return {name: text.count(str(i)) for i, name in enumerate(("neither", "support", "opposition", "both"))}


def predicted(family, n):
    return {
        "depth": (n+1, 2*n+1, n, 3*n-1),
        "branch": (2*n+1, 2*n+3, 2, 4*n+1),
        "shared": (n+2, n+4, 2, 4*n+1),
        "duplicates": (3, 5, 2, 5),
        "irrelevant": (3, 5, 2, 5),
        "started": (n, 0, 0, n),
        "empty": (0, 0, 0, 0),
    }[family]


def references(cases):
    start = monotonic()
    answers = {}
    for case in cases:
        graph = case["graph"]
        answer = closure(graph)
        c = counts(answer)
        actual = (c["support"] + c["both"], c["opposition"] + c["both"],
                  c["both"], len(answer["applications"]))
        if actual != predicted(case["family"], case["size"]):
            raise ValueError(f'unresolved reference for {graph["id"]}: {actual}')
        if monotonic() - start > 1800:
            raise TimeoutError("reference time limit")
        answers[graph["id"]] = answer
    return answers
