"""Read the bounded collect language and check business claims using only stdlib."""

from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
import re


class Unsupported(Exception):
    pass


class Rejected(Exception):
    pass


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate field")
    return obj


def decode(data):
    return json.loads(data, object_pairs_hook=unique)


def digest(value):
    return sha256(encode(value).encode()).hexdigest()


def match(actual, expected, layer):
    if encode(actual) != encode(expected):
        raise Rejected(layer)


def syntax(condition, detail):
    if not condition:
        raise Unsupported(detail)


def read_tables(graph, guards, reports):
    """Check even unused input expressions. Never evaluate arbitrary expressions."""
    nodes = graph["nodes"]
    syntax(graph.keys() == {"nodes", "edges"} and len(nodes) >= 3
           and nodes[0] == dict(id="in", name="input", type="inputNode")
           and nodes[-1] == dict(id="out", name="output", type="outputNode"), "endpoints")
    edges = [dict(id=str(i), sourceId=a["id"], targetId=b["id"], type="edge")
             for i, (a, b) in enumerate(zip(nodes, nodes[1:]))]
    syntax(graph["edges"] == edges, "nonlinear graph")
    providers = defaultdict(list)
    locations, active = {}, {}
    for i, node in enumerate(nodes[1:-1], 1):
        label, table = f"hits{i}", node["content"]
        syntax(node == dict(id=label, name=label, type="decisionTableNode", content=table)
               and table.keys() == {"hitPolicy", "passThrough", "outputPath", "inputs", "outputs", "rules"}
               and table["hitPolicy"] == "collect" and table["passThrough"] is True
               and table["outputPath"] == label
               and table["outputs"] == [dict(id=k, field=k) for k in ("row", "result")], "table")
        columns = []
        for col in table["inputs"]:
            key = col["id"]
            if key in guards:
                field = guards[key][0]
            elif re.fullmatch("[a-z_]+", key):
                reports.add(key)
                field = "reports." + key
            else:
                syntax(key in providers, "unknown prerequisite")
                field = " or ".join(f"some({stage}, #.result == '{key}')" for stage in providers[key])
            syntax(col == dict(id=key, field=field) and key not in columns, "input expression")
            columns.append(key)
        heads = set()
        for offset, cell in enumerate(table["rules"]):
            row = cell["_id"]
            if not isinstance(row, str) or not row or row in locations:
                raise ValueError("missing or repeated rule")
            syntax(cell.keys() == set(columns) | {"_id", "row", "result"}
                   and cell["row"] == repr(row)
                   and re.fullmatch(r"'[a-z_]+\.(support|opposition)'", cell["result"]), "row")
            head = cell["result"][1:-1]
            heads.add(head)
            locations[row] = [label, offset]
            needs, eligible = [], True
            for key in columns:
                test = cell[key]
                if test == "":
                    continue
                if key in guards:
                    _, op, value = guards[key]
                    syntax(value is not None and re.fullmatch(op + " [0-9]{1,7}", test), "guard")
                    bound = int(test.split()[1])
                    eligible &= (value < bound) if op == "<" else (value >= bound)
                else:
                    syntax(test == "true", "presence")
                    needs.append(key)
            if eligible:
                active[row] = (needs, head)
        for head in heads:
            providers[head].append(label)
    return locations, active, sorted({h.split(".")[0] for h in providers})


def families(states, start, editable):
    """Partition source destinations, then remove strict supersets in numeric order."""
    work = 0

    def minima(candidates):
        nonlocal work
        keep = []
        for value in sorted(candidates):
            work += len(keep)
            if work > 262144:
                raise OverflowError("subset work")
            if not any(value & m == m for m in keep):
                keep.append(value)
        return keep

    reasons, withdraw, add, reverse = [[], []], [[], []], [[], []], []
    for end, state in enumerate(states):
        diff = end ^ start
        for i, bit in enumerate((1, 2)):
            if end & start == end and state & bit:
                reasons[i].append(end)
            if diff & ~editable:
                continue
            if start & end == end and states[start] & bit and not state & bit:
                withdraw[i].append(diff)
            if start & end == start and state & bit and not states[start] & bit:
                add[i].append(diff)
        if not diff & ~editable and (state == 1) != (states[start] == 1):
            reverse.append(diff)
    return dict(reasons=list(map(minima, reasons)), withdraw=list(map(minima, withdraw)),
                add=list(map(minima, add)), reverse=minima(reverse)), work


class Review:
    def __init__(self, job, side, intent):
        d = job["domain"]
        public = job["task"] == "dispatch"
        syntax(job["task"] in ("dispatch", "review", "controls") and
               job["method"] in ("logibra", "python", "zen-python"), "review scope")
        syntax(intent == "complete_review" and d.get("contract", None if not public else intent) == intent,
               "review intent")
        if type(side) is not int or not 0 <= side < len(job["sources"]):
            raise ValueError("source index")
        self.job, self.side = job, side
        self.assignment = digest(job)
        self.versions = [s["version"] for s in job["sources"]]
        self.version = self.versions[side]
        self.flags, self.fixed, self.question = d["flags"], set(d["fixed"]), d["question"]
        declared = self.flags + d["fixed"]
        if len(declared) != len(set(declared)) or len(set(self.versions)) != len(self.versions):
            raise ValueError("duplicate report or version")
        syntax(len(self.flags) == (9 if public else 6), "domain width")
        self.editable = 511 if public else 31
        self.day, = d["days"]
        self.price, = d["prices"]
        ordinal = None
        if public:
            syntax(self.day is None and self.price is None, "undated dispatch")
        else:
            parsed = date.fromisoformat(self.day)
            if (parsed.isoformat() != self.day or parsed.year != 2025 or type(self.price) is not int
                    or not 0 <= self.price <= 10000):
                raise ValueError("invalid review date or amount")
            ordinal = parsed.toordinal()
        guards = {"min_cents": ("cents", ">=", self.price), "before_cents": ("cents", "<", self.price),
                  "from_day": ("day_number", ">=", ordinal), "before_day": ("day_number", "<", ordinal)}
        self.reports = set(declared)
        graph = job["sources"][side]["graph"]
        self.locations, self.rules, self.heads = read_tables(graph, guards, self.reports)
        syntax(self.question in self.heads, "question")
        self.hits, self.states = [], []
        for mask in range(1 << len(self.flags)):
            known = self.present(mask)
            rows = []
            for row, (body, head) in self.rules.items():
                if known.issuperset(body):
                    rows.append(row)
                    known.add(head)
            self.hits.append(rows)
            self.states.append(int(self.question + ".support" in known)
                               + 2 * int(self.question + ".opposition" in known))

    def present(self, mask):
        return self.fixed | {key for i, key in enumerate(self.flags) if mask >> i & 1}

    def coordinate(self, request):
        flags = request["reports"]
        mask = sum(1 << i for i, key in enumerate(self.flags) if flags[key])
        present = self.present(mask)
        expected = dict(version=self.version, order=request["order"],
                        reports={k: k in present for k in self.reports})
        if self.day is not None:
            expected.update(day=self.day, cents=self.price)
        if (not isinstance(request["order"], str) or not request["order"]
                or encode(request) != encode(expected)):
            raise ValueError("invalid retained request")
        return [request["order"], self.day, self.price, mask]

    def check(self, artifact, point):
        match(artifact["side"], self.side, "version")
        match(artifact["versions"], self.versions, "version")
        match(artifact["assignment"], self.assignment, "assignment")
        match(artifact["point"][0], point[0], "order")
        match(artifact["point"], point, "observations")
        mask = point[-1]
        claim = artifact["claim"]
        hits = claim["rows"]
        if hits != self.hits[mask]:
            available = self.present(mask)
            for key in hits:
                if key not in self.rules or not available.issuperset(self.rules[key][0]):
                    raise Rejected("dependency")
                available.add(self.rules[key][1])
            raise Rejected("applications")
        state = self.states[mask]
        match(claim["state"], state, "sign")
        match(claim["permit"], state == 1, "permission")
        required, work = families(self.states, mask, self.editable)
        for key, expected in required.items():
            match(claim[key], expected, key)
        match(sorted(claim), sorted(["rows", "state", "permit", *required]), "claim fields")
        return work
