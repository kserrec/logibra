"""Inspect signed selections and check certificates against the supplied graph."""

from collections import defaultdict

from logibra_bridge import digest
from zen_graph import decode, encode


def require(test, message):
    if not test:
        raise ValueError(message)


def check(graph, receipt):
    """Prove both inclusions, without running the producer's worklist."""
    require(receipt["request"] == digest(graph), "different graph")
    require(encode(receipt["reports"]) == encode(graph["reports"]), "wrong occurrences")
    require(receipt["flags"] == graph["flags"], "wrong auxiliary rules")
    nodes = range(graph["names"])
    seeds = {(x, y, s) for _, x, y, s in graph["reports"]}
    allowed = set(seeds)
    reached = set()
    forward = defaultdict(list)
    for a, b in graph["edges"]:
        forward[a].append(b)
    for x, y, s in receipt["facts"]:
        fact = x, y, s
        require(all(type(t) is int for t in fact) and fact in allowed and fact not in reached,
                "duplicate or unfounded fact")
        reached.add(fact)
        allowed.update((x, z, s) for z in forward[y])
    require(reached == allowed, "missing start or successor")
    apps = [[i, x, s] for i, (y, _) in enumerate(graph["edges"])
            for x in nodes for s in (1, 2) if (x, y, s) in reached]
    require(encode(receipt["applications"]) == encode(apps), "missing or wrong application")
    table = ["".join(str(sum(s for s in (1, 2) if (x, y, s) in reached)) for y in nodes)
             for x in nodes]
    require(receipt["table"] == table, "wrong signed pairs")


def native_receipt(graph, wire):
    """Read the actual proof and per-pair results after request-bound native replay."""
    kind, selection = decode(wire)["evidence"]
    require(kind == "Groups", "expected selection")
    n = graph["names"]
    atoms = [[f"P{i}", True] for i in range(n)]
    count = len(graph["edges"])
    # Relation declarations don't consume premise IDs. Context does.
    first = n + len(graph["flags"]) + 1 + count + 1
    proofs = defaultdict(list)
    facts, reports, applications, flags = [], [], [], []
    for step in selection["evidence"]["steps"]:
        kind, reason = step["reason"]
        key = step["conclusion"]
        if key["symbol"] != ["Edge", "Authority"]:
            if kind == "Applied":
                flag = graph["flags"][len(flags)]
                require(reason["rule_id"] == 2 * count + len(flags) + 1
                        and not reason["binding"] and key["symbol"] == ["Class", flag]
                        and key["positive"] and key["names"] == [atoms[0]], "wrong flag")
                flags.append(flag)
            continue
        x, y = map(atoms.index, key["names"])
        sign = 1 if key["positive"] else 2
        if kind == "Written":
            require(reason["id"] == first + len(reports), "wrong report position")
            reports.append([graph["reports"][len(reports)][0], x, y, sign])
        else:
            edge, polarity = divmod(reason["rule_id"] - 1, 2)
            a, b = graph["edges"][edge]
            require(kind == "Applied" and polarity + 1 == sign and b == y
                    and reason["assignment"] == x and reason["binding"] == [["?issuer", atoms[x]]]
                    and reason["parents"][0][1] in proofs[x, a, sign], "wrong transfer")
            applications.append([edge, x, sign])
        if not proofs[x, y, sign]:
            facts.append([x, y, sign])
        proofs[x, y, sign].append(step["id"])

    states = ["Neither", "Supported_only", "Opposed_only", "Both"]
    table = [""] * n
    require(len(selection["rows"]) == n * n, "incomplete selection")
    for i, (row, group) in enumerate(zip(selection["rows"], selection["groups"], strict=True)):
        x, y = divmod(i, n)
        question, = row["checks"]
        positive, negative = proofs[x, y, 1], proofs[x, y, 2]
        bits = int(bool(positive)) + 2 * bool(negative)
        require(row["binding"] == [["?issuer", atoms[x]], ["?holder", atoms[y]]]
                and row["index"] == i and group["values"] == [atoms[x], atoms[y]]
                and group["members"] == [i] and group["witnesses"] == ([i] if positive else [])
                and group["opponents"] == ([i] if negative else [])
                and row["state"] == question["state"] == group["state"] == [states[bits]]
                and question["support"] == positive and question["opposition"] == negative,
                "wrong binding, state or evidence links")
        table[x] += str(bits)
    return dict(request=digest(graph), facts=facts, reports=reports,
                applications=sorted(applications), flags=flags, table=table)
