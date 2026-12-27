"""Closed Northstar graph reader, indexed evaluation and grounded explanations."""

from collections import defaultdict
from datetime import date
from itertools import product
import re

from policy_map import Row, START
from zen_graph import Source, UnsupportedGraph, document, encode


END = date(2026, 1, 1)
BOUNDS = {"min_cents": (">= ", 0), "before_cents": ("< ", 10001),
          "from_day": (">= ", START.toordinal()), "before_day": ("< ", END.toordinal())}


def read(source, dated=True, declared=()):
    """Read only the exact graph grammar used by the source controls."""
    stages, reports, ids, prior = [], set(), set(), set()
    graph = source["graph"]
    for node in graph["nodes"][1:-1]:
        content = node["content"]
        fields = [c["id"] for c in content["inputs"]]
        rows = []
        for cell in content["rules"]:
            key = cell["_id"]
            if not isinstance(key, str) or not key or key in ids:
                raise ValueError("duplicate or missing row ID")
            ids.add(key)
            conclusion = cell["result"][1:-1]
            if not re.fullmatch(r"[a-z_]+\.(support|opposition)", conclusion):
                raise UnsupportedGraph("unsigned output")
            needs = tuple(f for f in fields if cell[f] == "true" and f not in BOUNDS)
            for field in needs:
                if "." in field:
                    if field not in prior:
                        raise ValueError("dependency must refer to an earlier table")
                else:
                    reports.add(field)
            limits = []
            for field, (prefix, default) in BOUNDS.items():
                raw = cell.get(field, "")
                if raw and not re.fullmatch(prefix + r"[0-9]{1,7}", raw):
                    raise UnsupportedGraph("unsupported numeric guard")
                limits.append(int(raw[len(prefix):]) if raw else default)
            low, high, start, stop = limits
            if not (0 <= low < high <= 10001 and START.toordinal() <= start < stop <= END.toordinal()):
                raise ValueError("empty or out-of-domain interval")
            location = source.get("rows", {}).get(key, {}).get("location", key)
            rows.append(Row(key, location, needs, conclusion, low, high,
                            date.fromordinal(start), date.fromordinal(stop)))
        stages.append(tuple(rows))
        prior.update(r.conclusion for r in rows)
    # A public pair can declare flags unused by one side of the edit.
    model = Source(source["version"], frozenset(reports.union(declared)), tuple(stages),
                   END if dated else None)
    # Check inactive rows too, including the actual trigger expressions, node
    # options, pass-through, duplicate columns, result literals and edges.
    if not stages or encode(document(model)) != encode(graph):
        raise UnsupportedGraph("outside the registered collect grammar")
    return model


class Index:
    """A sign unlocks dependents once. Retain every alternative producer."""

    def __init__(self, model):
        self.rows = [r for stage in model.stages for r in stage]
        self.counts = [len(r.requires) for r in self.rows]
        self.waiting = defaultdict(list)
        for i, row in enumerate(self.rows):
            for need in row.requires or (None,):
                self.waiting[need].append(i)

    def evaluate(self, point):
        price = point.get("cents", 0)
        day = date.fromordinal(point["day_number"]) if "day_number" in point else START
        remaining = self.counts.copy()
        agenda = [None] + [key for key, present in point["reports"].items() if present]
        established, hits = set(), []
        while agenda:
            for i in self.waiting.get(agenda.pop(), ()):
                remaining[i] -= 1
                row = self.rows[i]
                if remaining[i] > 0 or not row.covers(price, day):
                    continue
                hits.append(i)
                if row.conclusion not in established:
                    established.add(row.conclusion)
                    agenda.append(row.conclusion)
        return [self.rows[i].id for i in sorted(hits)]


def minimal(values):
    result = []
    for value in sorted(set(values)):
        if not any(old & value == old for old in result):
            result.append(value)
    return result


def receipt(rows, hits, domain, mask, explain=True):
    """Reasons are sets of variable reports. Fixed context contributes zero."""
    evidence = {key: [0] for key in domain["fixed"]}
    for i, flag in enumerate(domain["flags"]):
        if mask & (1 << i):
            evidence[flag] = [1 << i]
    work = 0
    for key in hits:
        row = rows[key]
        routes = [0]
        if explain:
            for need in row.requires:
                work += len(routes) * len(evidence[need])
                if work > 262144:
                    raise OverflowError("reason combinations")
                routes = minimal(a | b for a, b in product(routes, evidence[need]))
        sign = row.conclusion
        evidence[sign] = minimal(evidence.get(sign, []) + routes)
    q = domain["question"]
    sides = [evidence.get(q + suffix, []) for suffix in (".support", ".opposition")]
    state = int(bool(sides[0])) + 2 * int(bool(sides[1]))
    item = dict(rows=hits, state=state, permit=state == 1)
    if explain:
        item["reasons"] = sides
    return item


def edits(table, mask, editable):
    """Scan all destinations including mixed additions and withdrawals."""
    original = table[mask]
    reverse, withdrawals, additions = [], [[], []], [[], []]
    for change in range(1, 1 << editable):
        target = table[mask ^ change]
        if target["permit"] != original["permit"]:
            reverse.append(change)
        for side in (0, 1):
            bit = 1 << side
            if change & mask == change and original["state"] & bit and not target["state"] & bit:
                withdrawals[side].append(change)
            if not change & mask and not original["state"] & bit and target["state"] & bit:
                additions[side].append(change)
    return dict(reverse=minimal(reverse), withdraw=list(map(minimal, withdrawals)),
                add=list(map(minimal, additions)))
