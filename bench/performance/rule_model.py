"""Independent finite model for the signed binary fragment in rule-protocol.md."""
from dataclasses import dataclass
from itertools import product
from random import Random


@dataclass
class Case:
    family: str
    name: str
    names: list
    facts: list
    rules: list

    def request(self):
        lines = ["@object "+n+"*" for n in self.names]
        lines += ["@relation "+r+" 2" for r in ("Direct", "Reach", "Spare", "Missing")]
        lines += list(map(text, self.facts))
        return dict(source="\n".join(lines),
                    rules=[dict(body=list(map(text, body)), head=text(head)) for body, head in self.rules],
                    conditions=["±?x+(Reach±?y)"], columns=["?x", "?y"])


def text(key):
    def name(n):
        return n if n.startswith("?") else n+"*"
    rel, a, b = key
    rhs = name(b) if rel[1:] == "=" else f"({rel[1:]}±{name(b)})"
    return "±" + name(a) + ("+" if rel[0] == "+" else "−") + rhs


X, Y, Z = "?x", "?y", "?z"
DIRECT = ("+Direct", X, Y)
REACH = ("+Reach", X, Y)


def paths(sign="+"):
    head = (sign+"Reach", X, Y)
    return [([(sign+"Direct", X, Y)], head),
            ([(sign+"Reach", X, Z), (sign+"Direct", Z, Y)], head)]


def witnesses():
    a, b = "u0", "u1"
    loop = ("+Direct", a, a)
    yield Case("tiny", "missing", [a], [], paths())
    yield Case("tiny", "twins", [a], [loop, loop], [([DIRECT], REACH)])
    # Both source rules fire in round one. Only the second may be the
    # newest parent when the last rule first sees Reach in round two.
    yield Case("tiny", "competing", [a], [loop],
               [([DIRECT], REACH), ([DIRECT], REACH), ([REACH], ("+Spare", X, Y))])
    yield Case("tiny", "order", [b, a], [loop, ("+Direct", b, a)], paths())


def exhaustive():
    for n, signed in [(1, False), (2, False), (3, False), (2, True)]:
        names = [f"u{i}" for i in range(n)]
        family = "signed" if signed else f"graph{n}"
        edges = list(product(["+Direct", "-Direct"] if signed else ["+Direct"], names, names))
        rules = paths() + (paths("-") if signed else [])
        for mask in range(1 << len(edges)):
            facts = [edge for i, edge in enumerate(edges) if mask & 1 << i]
            yield Case(family, f"{family}-{mask}", names, facts, rules)


def seeded(seed):
    rng = Random(seed)
    names = ["u0", "longName", "u2", "third", "u4"]
    rng.shuffle(names)
    a, b, c, d, e = names
    edges = [("+Direct", a, b), ("+Direct", a, c), ("+Direct", b, d),
             ("+Direct", c, d), ("+Direct", d, e)]
    rng.shuffle(edges)
    yield Case("diamond", f"diamond-{seed}", names, edges, paths())
    same = [("+=", b, a), ("+=", c, b), ("-=", a, c)]
    rng.shuffle(same)
    yield Case("alias", f"alias-{seed}", names, same + edges + [("-Direct", e, a)],
               paths() + [([DIRECT, ("-=", Y, X)], ("-Reach", Y, X)),
                          ([DIRECT, ("+=", X, Y)], REACH)])
    yield Case("repeated", f"repeated-{seed}", names, edges + [("+Direct", c, c)],
               [([("+Direct", X, X)], ("+Reach", X, X)),
                ([("+Direct", a, c)], ("-Reach", c, a)),
                ([DIRECT, DIRECT], ("+Reach", a, Y))])
    star = [("+Direct", a, x) for x in names] + [("+Direct", x, a) for x in names]
    rng.shuffle(star)
    yield Case("skew", f"skew-{seed}", names, star, paths())
    empty = [([("+Missing", X, Y), DIRECT], ("+Spare", X, Y)) for _ in range(5)]
    rules = paths() + empty
    rng.shuffle(rules)
    yield Case("irrelevant", f"irrelevant-{seed}", names, edges, rules)


def fixtures():
    yield from witnesses()
    yield from exhaustive()
    for family in zip(*(seeded(seed) for seed in range(40031, 40039)), strict=True):
        yield from family


def adjacency(case):
    """Nonempty transitive paths for the two explicitly encoded signs."""
    truth = set()
    for sign in ("+", "-"):
        matrix = {(x, y) for r, x, y in case.facts if r == sign+"Direct"}
        for k in case.names:
            incoming = [x for x in case.names if (x, k) in matrix]
            outgoing = [y for y in case.names if (k, y) in matrix]
            matrix.update(product(incoming, outgoing))
        truth.update((sign+"Reach", x, y) for x, y in matrix)
    return truth


def consequences(case):
    """Unordered saturation by joining matching facts, never assigning all
    names to a rule in advance. Keep aliases expanded instead of choosing IDs."""
    equal = {(x, x) for x in case.names}
    for rel, x, y in case.facts:
        if rel == "+=":
            equal.update([(x, y), (y, x)])
    while True:
        more = {(x, z) for x, y in equal for w, z in equal if y == w} - equal
        if not more:
            break
        equal.update(more)

    def expand(key):
        rel, x, y = key
        for a, b in product(case.names, repeat=2):
            if (x, a) in equal and (y, b) in equal:
                yield rel, a, b
                if rel == "-=":
                    yield rel, b, a

    def extensions(env, pattern, facts):
        for fact in facts:
            new = env.copy()
            for field, actual in zip(pattern, fact):
                value = new.setdefault(field, actual) if field.startswith("?") else field
                if value != actual:
                    break
            else:
                yield new

    facts = {("+=", x, y) for x, y in equal}
    for fact in case.facts:
        facts.update(expand(fact))
    while True:
        previous = len(facts)
        for body, head in case.rules:
            bindings = [{}]
            for key in body:
                bindings = [e for b in bindings for e in extensions(b, key, facts)]
            for env in bindings:
                facts.update(expand(tuple(env.get(f, f) for f in head)))
        if len(facts) == previous:
            return facts


def canonicalizer(case):
    # Positive identity unites components. Select the first declared
    # member even when its spelling sorts after another member.
    roots = dict(zip(case.names, case.names))
    for rel, a, b in case.facts:
        if rel == "+=":
            pair = {roots[a], roots[b]}
            root = min(pair, key=case.names.index)
            roots = {n: root if r in pair else r for n, r in roots.items()}

    def canonical(key):
        rel, x, y = key
        a, b = roots[x], roots[y]
        if rel[1:] == "=" and b < a:
            a, b = b, a
        return rel, a, b
    return canonical, sorted(set(roots.values()))


def size(s):
    return len(s.encode())


def weight(key):
    rel, x, y = key
    return 64 + size(x) + size(y) + (0 if rel[1:] == "=" else size(rel[1:]))


def binding_cost(pairs):
    return sum(64 + 4*(size(v)+size(x)) for v, x in pairs)


def instances(case, rule):
    body, head = rule
    variables = list(dict.fromkeys(v for pattern in body for v in pattern if v.startswith("?")))
    for i, values in enumerate(product(case.names, repeat=len(variables))):
        env = dict(zip(variables, values))

        def ground(pattern):
            return tuple(env.get(s, s) for s in pattern)

        yield i, list(env.items()), list(map(ground, body)), ground(head)


def predict(case):
    """Ordered snapshot model. Work excludes only the initial native index."""
    canonical, roots = canonicalizer(case)
    reasons = {}
    steps, passes = [], []

    def add(key, reason):
        number = len(steps)+1
        steps.append([number, key, reason])
        reasons.setdefault(canonical(key), []).append(number)

    def lookup(key):
        return weight(key) + weight(canonical(key))

    for fact in case.facts:
        add(fact, ["written", text(fact)])
    for root in roots:
        add(("+=", root, root), ["reflexive", root])

    todo = [list(instances(case, r)) for r in case.rules]
    # A rule's price is fixed even when earlier rounds consumed all
    # its enabled assignments. Every fixture has a nonempty catalog.
    prices = [128 + 32*len(items[0][1]) for items in todo]
    spent = 0
    for turn in range(1, 2+sum(map(len, todo))):
        staged = []
        for rid, assignments in enumerate(todo, 1):
            start = spent
            reads = []
            for index, instance in enumerate(assignments):
                spent += prices[rid-1]
                if instance is None:
                    continue
                assignment, binding, body, head = instance
                parents = []
                for key in body:
                    spent += 4*weight(key) + lookup(key)
                    ids = reasons.get(canonical(key))
                    reads.append([key, ids[-1] if ids else None, spent])
                    if ids:
                        parents.append([key, ids[-1]])
                spent += 4*weight(head)
                if len(parents) == len(body):
                    spent += binding_cost(binding)
                    staged.append((head, ["applied", turn, rid, assignment, binding, parents]))
                    assignments[index] = None
            passes.append([rid, start, spent, reads])
        before = len(reasons)
        for key, reason in staged:
            spent += 2*lookup(key)
            add(key, reason)
        if len(reasons) == before:
            break
    else:
        raise ValueError("closure did not stabilize")

    truth = consequences(case)
    if set(reasons) != set(map(canonical, truth)):
        raise ValueError(case.name+" ordered and unordered closures disagree")
    if case.family.startswith("graph") or case.family == "signed":
        if adjacency(case) != {k for k in truth if k[0][1:] == "Reach"}:
            raise ValueError(case.name+" adjacency mismatch")

    def parse_cost(field):
        return 128 + 4*size(field)

    fields = [text(key) for body, head in case.rules for key in [*body, head]]
    preparation = sum(map(parse_cost, fields))
    request = case.request()
    total = preparation + spent + parse_cost(request["conditions"][0])
    total += sum(64+size(column) for column in request["columns"])
    rows, groups = [], []
    for i, (a, b) in enumerate(product(case.names, repeat=2)):
        binding = [(X, a), (Y, b)]
        k, opposite = ("+Reach", a, b), ("-Reach", a, b)
        yes, no = k in truth, opposite in truth
        state = ("neither", "supported-only", "opposed-only", "both")[yes + 2*no]
        support = reasons.get(canonical(k), [])
        opposition = reasons.get(canonical(opposite), [])
        rows.append([i, binding, [[k, support, opposition, state]], state])
        groups.append([[a, b], [i], [i] if yes else [], [i] if no else [], state])
        total += 2*(128 + 32*2) + binding_cost(binding) + 4*weight(k)
        # inspect pays separately on each side. consume_work charges at
        # least one unit even for an empty list.
        total += lookup(k) + lookup(opposite)
        total += max(1, 32*len(support)) + max(1, 32*len(opposition))
    return dict(steps=steps, passes=passes, closure=spent, prepare=preparation, rows=rows,
                groups=groups, after_index=total)
