"""The closed Step 45.4 JDM subset. No ZEN import or reference answers."""

from dataclasses import dataclass
from datetime import date
import json

import policy_map as policy


VERSIONS = ("original", "director", "bypass", policy.VERSION)


class UnsupportedGraph(ValueError):
    pass


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON member")
    return obj


def decode(text):
    return json.loads(text, object_pairs_hook=unique)


@dataclass(frozen=True)
class Source:
    version: str
    reports: frozenset
    stages: tuple
    # None for the undated dispatch example. History comparisons may
    # explicitly select an old version outside its effective month.
    until: date | None = None

    def point(self, request):
        keys = {"version", "order", "reports"}
        if self.until is not None:
            keys.update(("cents", "day"))
        if type(request) is not dict or request.keys() != keys or request["version"] != self.version:
            raise ValueError("wrong request fields or version")
        if type(request["order"]) is not str or not request["order"]:
            raise ValueError("missing order ID")
        flags = request["reports"]
        if (type(flags) is not dict or flags.keys() != self.reports
                or not all(type(flag) is bool for flag in flags.values())):
            raise ValueError("expected every declared Boolean report exactly once")
        if self.until is None:
            return dict(request)
        if type(request["cents"]) is not int or not 0 <= request["cents"] <= 10000:
            raise ValueError("expected integer cents from 0 through 10000")
        if type(request["day"]) is not str:
            raise ValueError("expected ISO calendar day")
        day = date.fromisoformat(request["day"])
        if day.isoformat() != request["day"] or not policy.START <= day < self.until:
            raise ValueError("outside the evaluation window")
        return dict(request, day_number=day.toordinal())


def source(version):
    if version == policy.VERSION:
        reports, rows = policy.load()
        _, levels, _ = policy.analyze(reports, rows)
        stages = tuple(tuple(r for r in rows if levels[r.id] == level)
                       for level in range(1, max(levels.values()) + 1))
        return Source(version, frozenset(reports), stages, policy.STOP)
    if version not in VERSIONS:
        raise UnsupportedGraph("unregistered policy")

    def row(key, requires, conclusion):
        return policy.Row(key, "zen-controls.md:14-18", tuple(requires.split()),
                          conclusion, 0, 10001, policy.START, policy.STOP)

    reports = "sale stock insurance current waiver director hold adverse promotion"
    waiver = "waiver director" if version == "director" else "waiver"
    credit = (row("D01", "current", "credit.support"),
              row("D02", waiver, "credit.support"))
    dispatch = [row("D03", "sale stock insurance credit.support", "dispatch.support"),
                row("D04", "hold", "dispatch.opposition"),
                row("D05", "adverse", "dispatch.opposition")]
    if version == "bypass":
        dispatch.append(row("D06", "sale stock insurance promotion", "dispatch.support"))
    return Source(version, frozenset(reports.split()), (credit, tuple(dispatch)))


def bounds(row, until):
    tests = {}
    if row.low:
        tests["min_cents"] = f">= {row.low}"
    if row.high < 10001:
        tests["before_cents"] = f"< {row.high}"
    if row.start > policy.START:
        tests["from_day"] = f">= {row.start.toordinal()}"
    if until is not None and row.stop < until:
        tests["before_day"] = f"< {row.stop.toordinal()}"
    return tests


def document(model):
    """Emit a linear sequence. A later stage reads the earlier hit lists."""
    nodes = [dict(id="in", name="input", type="inputNode")]
    producers = {}
    for number, rows in enumerate(model.stages, 1):
        node = f"hits{number}"
        columns = {}
        for key in sorted({k for row in rows for k in row.requires}):
            if key in model.reports:
                columns[key] = "reports." + key
            else:
                columns[key] = " or ".join(
                    f"some({stage}, #.result == '{key}')" for stage in producers[key])
        for key in sorted({k for row in rows for k in bounds(row, model.until)}):
            columns[key] = "cents" if key.endswith("cents") else "day_number"

        rules = []
        for row in rows:
            cells = {k: "true" if k in row.requires else "" for k in columns}
            cells.update(bounds(row, model.until))
            rules.append(dict(_id=row.id, row=f"'{row.id}'", result=f"'{row.conclusion}'", **cells))
        content = dict(hitPolicy="collect", passThrough=True, outputPath=node,
                       inputs=[dict(id=k, field=v) for k, v in columns.items()],
                       outputs=[dict(id=k, field=k) for k in ("row", "result")], rules=rules)
        nodes.append(dict(id=node, name=node, type="decisionTableNode", content=content))
        for key in {r.conclusion for r in rows}:
            producers.setdefault(key, []).append(node)
    nodes.append(dict(id="out", name="output", type="outputNode"))
    edges = [dict(id=str(i), sourceId=a["id"], targetId=b["id"], type="edge")
             for i, (a, b) in enumerate(zip(nodes, nodes[1:]))]
    return dict(nodes=nodes, edges=edges)


def checked_document(model, serialized):
    # Only the exact registered graphs. This also covers unused guards, edge
    # order, expressions, defaults and node options invisible on a given run.
    graph = decode(serialized)
    if encode(graph) != encode(document(model)):
        raise UnsupportedGraph(f"outside the registered {model.version} graph")
    return graph
