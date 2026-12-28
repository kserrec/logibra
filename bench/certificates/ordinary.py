"""Two bounded recipients for the finite graph experiment. No TFL semantics."""

from collections import Counter, deque
import json

LIMIT = 16_384
MAX_BYTES = 4096
PROFILE = dict(operation="reach", version=1, rule="forward", question="all")
FIELDS = PROFILE.keys() | {"vertices", "edges", "entry"}


class Stop(Exception):
    """The operation produced no answer or record."""


class Work:
    def __init__(self, limit=LIMIT):
        self.left = limit
        self.counts = Counter()

    def charge(self, name, amount=1):
        if amount > self.left:
            raise Stop("limit")
        self.left -= amount
        self.counts[name] += amount


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def require(ok):
    if not ok:
        raise Stop("malformed")


def decode(data, work, kind):
    if len(data) > MAX_BYTES:
        raise Stop("limit")
    work.charge(kind, len(data))
    try:
        value = json.loads(data)
        require(encode(value) == data)
        return value
    except (ValueError, RecursionError) as error:
        raise Stop("malformed") from error


def domain(names):
    return (isinstance(names, str) and len(names) <= 5
            and all("A" <= v <= "Z" for v in names)
            and names == "".join(sorted(set(names))))


def validate(q):
    require(isinstance(q, dict) and q.keys() == FIELDS)
    require(type(q["version"]) is int and
            all(isinstance(q[k], str) for k in ("operation", "rule", "question")))
    vertices, edges, root = q["vertices"], q["edges"], q["entry"]
    require(domain(vertices) and isinstance(root, str) and len(root) == 1 and root in vertices)
    require(isinstance(edges, list) and len(edges) <= len(vertices) ** 2)
    require(all(isinstance(e, str) and len(e) == 2 and e[0] in vertices
                and e[1] in vertices for e in edges) and edges == sorted(set(edges)))


def trusted(data, work):
    q = decode(data, work, "request_bytes")
    validate(q)
    if any(q[k] != v for k, v in PROFILE.items()):
        raise Stop("unsupported")
    return q


def build(request, mode, work):
    """Producer. Breadth first, retaining discovery edges only in parent mode."""
    q = trusted(request, work)
    outgoing = {v: [] for v in q["vertices"]}
    for src, dst in q["edges"]:
        work.charge("scan")
        outgoing[src].append(dst)
    root = q["entry"]
    queue = deque([root])
    seen = {root}
    if mode == "parent":
        rows = {root: (None, 0)}
    elif mode != "direct":
        raise Stop("unsupported")
    while queue:
        work.charge("visit")
        src = queue.popleft()
        for dst in outgoing[src]:
            work.charge("edge")
            if dst not in seen:
                seen.add(dst)
                queue.append(dst)
                if mode == "parent":
                    rows[dst] = (src, rows[src][1] + 1)
    work.charge("answer", len(seen))
    answer = "".join(sorted(seen))
    record = [q, answer]
    if mode == "parent":
        record.append([rows[v] for v in answer])
    data = encode(record)
    if len(data) > MAX_BYTES:
        raise Stop("limit")
    work.charge("record_bytes", len(data))
    return data


def direct(q, answer, work):
    """Recipient one. Independently reconstruct the set by depth-first search."""
    index = {}
    for edge in q["edges"]:
        work.charge("scan")
        index.setdefault(edge[0], []).append(edge[1])
    pending, reached = [q["entry"]], set()
    while pending:
        v = pending.pop()
        if v in reached:
            continue
        work.charge("visit")
        reached.add(v)
        for child in index.get(v, ()):
            work.charge("edge")
            pending.append(child)
    return reached == set(answer)


def parent(q, answer, rows, work):
    """Recipient two. Check decreasing ranks and closure without searching."""
    require(isinstance(rows, list) and len(rows) == len(answer))
    for row in rows:
        require(isinstance(row, list) and len(row) == 2 and type(row[1]) is int)
        require(row[0] is None or isinstance(row[0], str) and len(row[0]) == 1)
    root = q["entry"]
    if root not in answer:
        return False
    edges = set()
    for edge in q["edges"]:
        work.charge("scan")
        edges.add(edge)
        if edge[0] in answer and edge[1] not in answer:
            return False
    links = dict(zip(answer, rows))
    for v, (p, depth) in links.items():
        work.charge("visit")
        if v == root:
            if p is not None or depth != 0:
                return False
        elif not (0 < depth < len(q["vertices"]) and p in links
                  and p + v in edges and links[p][1] < depth):
            return False
    return True


def check(request, data, mode, work):
    q = trusted(request, work)
    if mode not in ("direct", "parent"):
        raise Stop("unsupported")
    record = decode(data, work, "record_bytes")
    require(isinstance(record, list) and len(record) == (3 if mode == "parent" else 2))
    validate(record[0])
    if encode(record[0]) != request:
        raise Stop("different_request")
    answer = record[1]
    require(domain(answer) and set(answer) <= set(q["vertices"]))
    work.charge("answer", len(answer))
    if mode == "direct":
        valid = direct(q, answer, work)
    else:
        valid = parent(q, answer, record[2], work)
    return "accepted" if valid else "rejected"
