"""Independent answers, ordered derivations and post-index costs for the fixed 40.7 families."""
from collections import defaultdict, deque
from hashlib import sha256
from itertools import product

import run
from common import encode, require

STRICT = 8_000_000
PRIVATE = 2_000_000_000
BYTES = 16 * 1024 * 1024
NODES = 1_000_000
GRAPHS = ("path", "cycle", "dense")
STARTS = {**dict.fromkeys(GRAPHS, 16), "chain": 128, "broken": 128}


def bounds(kind, n):
    """Stop before allocating the fixture, including its potential derivations."""
    require(kind in STARTS and type(n) is int and n >= 2, "shape")
    if kind in GRAPHS:
        edges = {"path": n-1, "cycle": n, "dense": n*(n-1)}[kind]
        apps = {"path": n*(n-1)//2, "cycle": n+n*n, "dense": n**3-n}[kind]
        rounds = {"path": n, "cycle": n+1, "dense": 3}[kind]
        rows, entries, fields = n*n, 1+edges, 5
        visits = rounds*(n*n+n**3)
        cost = rounds*(192*n*n+224*n**3)
    else:
        apps = n - int(kind == "broken")
        rounds = apps+1
        rows, entries, fields = 1, n+2, 2*n
        visits = n*rounds
        cost = 160*visits
    stops = [name for name, actual, maximum in (
        ("entries", entries, 1024), ("fields", fields, 1024), ("visits", cost, PRIVATE),
        ("applications", apps, 32768), ("rows", rows, 1024)) if actual > maximum]
    return dict(entries=entries, fields=fields, applications=apps, rows=rows,
                rounds=rounds, visits=visits, visit_cost=cost, stops=stops)


def fixture(kind, n):
    require(not bounds(kind, n)["stops"], "shape limit")
    if kind in GRAPHS:
        return run.fixture(kind, n)
    query = run.fixture("chain", n)
    replacement = query.pop("replacement")
    return replacement if kind == "broken" else query


def sources(source):
    """The fixed generator uses one unindented, nonempty field per line."""
    inputs, declarations = [], []
    start = 0
    for line, text in enumerate(source.split("\n"), 1):
        def pos(i):
            return dict(codepoint_offset=start+i, line=line, column=i+1)

        def span(a, b):
            return dict(start_pos=pos(a), end_pos=pos(b))

        whole = span(0, len(text))
        relation = text == "@relation Reach 2"
        if not relation:
            inputs.append(dict(id=len(inputs)+1, text=text, span=whole))
        if text.startswith("@"):
            name = text.split()[1]
            offset = text.index(name)
            declarations.append(dict(
                kind=["Relation", 2] if relation else ["Term"], key=[name, False],
                text=text, span=whole, name_span=span(offset, offset+len(name)),
                arity_span=[span(len(text)-1, len(text))] if relation else [],
                statement_id=[] if relation else [len(inputs)]))
        start += len(text)+1
    return inputs, declarations


def distances(n, edges):
    """Breadth first from the outgoing edges, so self needs a nonempty cycle."""
    outgoing = defaultdict(list)
    for i, j in edges:
        outgoing[i].append(j)
    result = {}
    for i in range(n):
        queue = deque((j, 1) for j in outgoing[i])
        while queue:
            j, length = queue.popleft()
            if (i, j) not in result:
                result[i, j] = length
                queue.extend((z, length+1) for z in outgoing[j])
    return result


def atom(i):
    return ["u"+str(i), True]


def key(term):
    name, *args = term
    symbol = ["Identity"] if name == "=" else ["Edge" if len(args) == 2 else "Class", name]
    return dict(symbol=symbol, positive=True, names=[atom(i) for i in args])


def weight(term):
    return 64+len(term[0])+sum(len(atom(i)[0]) for i in term[1:])


def binding(variables, values):
    return [[v, atom(i)] for v, i in zip(variables, values, strict=True)]


def binding_cost(pairs):
    return sum(64+4*(len(v)+len(name)) for v, (name, _) in pairs)


def fields(body, head):
    # All names in these families represent themselves.
    return 6*sum(map(weight, body))+4*weight(head)


def nodes(proof, rows):
    """Count typed values and list elements, not JSON tokens.
    This fragment has one condition and one group per row."""
    def key_nodes(k):
        return 2+2*len(k["names"])  # key, symbol and listed atoms

    # Request, Groups, selection, support evidence. Rules, condition
    # and projection columns occur on both sides of the envelope.
    arity = len(rows[0]["binding"])
    count = 4+2*(1+arity+sum(2+len(r["body"]) for r in proof["rules"]))
    count += 5*len(proof["inputs"])+4*len(proof["identities"])
    count += sum(10+3*len(d["arity_span"]) for d in proof["declarations"])
    for step in proof["steps"]:
        count += 3+key_nodes(step["conclusion"])
        reason, detail = step["reason"]
        if reason == "Applied":
            count += 1+2*len(detail["binding"])
            count += sum(1+key_nodes(k) for k, _ in detail["parents"])
        else:
            count += 4 if reason == "Written" else 1
    for row in rows:
        check, = row["checks"]
        count += 6+2*arity+key_nodes(check["question"])+len(check["support"])
        count += 4+2*arity+int(bool(check["support"]))
    return count


def plan(kind, n):
    """Derive the enabled round of every instance from path length or chain position."""
    if kind not in GRAPHS:
        initial = [("Active", 0)]
        rules = []
        for i in range(n):
            parent = "Active" if i == 0 else "C"+str(i-1)
            if i == n-1 and kind == "broken":
                parent = "Absent"
            rules.append(([(parent, 0)], ("C"+str(i), 0)))
        matches = [(r, r, 0, ["?x"], (0,), body, head)
                   for r, (body, head) in enumerate(rules, 1) if body[0][0] != "Absent"]
        return initial, matches, {rules[-1][1]: kind == "chain"}, sum(fields(*r) for r in rules)

    arcs = [(i, j) for i in range(n) for j in range(n)
            if (i != j if kind == "dense" else j == i+1 or (kind == "cycle" and (i, j) == (n-1, 0)))]
    reach = distances(n, arcs)
    initial = [("Direct", i, j) for i, j in arcs]
    truth = {("Reach", i, j): (i, j) in reach for i in range(n) for j in range(n)}
    matches = []
    price = 0
    for i, j in product(range(n), repeat=2):
        body, head = [("Direct", i, j)], ("Reach", i, j)
        price += fields(body, head)
        if (i, j) in reach and reach[i, j] == 1:
            matches.append((1, 1, i*n+j, ["?x", "?y"], (i, j), body, head))
    links = set(arcs)
    for i, m, j in product(range(n), repeat=3):
        body, head = [("Reach", i, m), ("Direct", m, j)], ("Reach", i, j)
        price += fields(body, head)
        if (i, m) in reach and (m, j) in links:
            matches.append((reach[i, m]+1, 2, (i*n+m)*n+j, ["?x", "?m", "?y"], (i, m, j), body, head))
    return initial, sorted(matches), truth, price


def predict(kind, n, index):
    """Reconstruct the complete canonical record. The measured initial
    index charge is the only native cost input. No proof IDs are supplied."""
    shape = bounds(kind, n)
    request = fixture(kind, n)
    source, rules = request["source"], request["rules"]
    conditions, columns = request["conditions"], request["columns"]
    inputs, declarations = sources(source)
    written, matches, truth, price = plan(kind, n)
    require(len(matches) == shape["applications"] and len(truth) == shape["rows"], "model shape")
    ids = defaultdict(list)
    steps = []

    def add(conclusion, reason):
        number = len(steps)+1
        ids[conclusion].append(number)
        steps.append(dict(id=number, conclusion=key(conclusion), reason=reason))

    for term, origin in zip(written, inputs[:len(written)], strict=True):
        add(term, ["Written", origin])
    identities = []
    for i in sorted(range(n if kind in GRAPHS else 1), key=lambda i: atom(i)[0]):
        add(("=", i, i), ["Reflexive", atom(i)])
        identities.append([atom(i), dict(root=atom(i), via=[])])

    rounds = shape["rounds"]
    setup = sum(128+4*len(s.encode()) for rule in rules for s in rule["body"]+[rule["head"]])
    setup += sum(128+4*len(s.encode()) for s in conditions) + sum(64+len(v) for v in columns)
    work = dict(index=index, setup=setup, visits=shape["visit_cost"], fields=rounds*price,
                bindings=0, commit=0, answers=0)
    last_new = 0
    for turn, rid, assignment, variables, values, body, head in matches:
        # Select the latest eligible ID strictly before this round.
        pairs = binding(variables, values)
        parents = []
        for term in body:
            def eligible(number):
                reason = steps[number-1]["reason"]
                return reason[0] == "Written" or reason[1]["round"] < turn
            parent = next(p for p in reversed(ids[term]) if eligible(p))
            parents.append([key(term), parent])
        if not ids[head]:
            last_new = turn
        add(head, ["Applied", dict(round=turn, rule_id=rid, assignment=assignment,
                                   binding=pairs, parents=parents)])
        work["fields"] -= (rounds-turn)*fields(body, head)
        work["bindings"] += binding_cost(pairs)
        work["commit"] += 4*weight(head)
    require(last_new+1 == rounds, "stable round")
    rows, groups = [], []
    for i, (term, yes) in enumerate(truth.items()):
        support = ids[term]
        require(bool(support) == yes, "graph closure disagrees with reasons")
        pairs = binding(columns, term[1:])
        state = ["Supported_only" if yes else "Neither"]
        check = dict(question=key(term), support=support, opposition=[], state=state)
        rows.append(dict(index=i, binding=pairs, checks=[check], state=state))
        groups.append(dict(values=[a for _, a in pairs], members=[i],
                           witnesses=[i] if yes else [], opponents=[], state=state))
        work["answers"] += (2*(128+32*len(columns)) + binding_cost(pairs) +
                            8*weight(term) + max(1, 32*len(support)) + 1)

    query = ["Selection", source, rules, conditions, columns]
    proof = dict(profile="named-support-0.1", inputs=inputs, declarations=declarations,
                 rules=rules, steps=steps, identities=identities)
    selection = dict(evidence=proof, conditions=conditions, columns=columns,
                     rows=rows, groups=groups, work=sum(work.values()))
    schema = "logibra-evidence-1"
    digest = sha256((schema+"\0"+encode(query)).encode()).hexdigest()
    record = dict(schema=schema, source_id="sha256:"+digest, request=query, evidence=["Groups", selection])
    wire = encode(record).encode()
    matrix = [[i, [atom(k)[0] for k in term[1:]], "supported-only" if yes else "neither"]
              for i, (term, yes) in enumerate(truth.items())]
    summary = dict(shape=shape, supported=sum(truth.values()), steps=len(steps), work=work,
                   matrix_sha256=run.digest(encode(matrix).encode()),
                   nodes=nodes(proof, rows),
                   total=sum(work.values()), bytes=len(wire), wire_sha256=run.digest(wire),
                   steps_bytes=len(encode(steps).encode()),
                   rows_bytes=sum(len(encode(part).encode()) for part in (rows, groups)))
    return summary, wire
