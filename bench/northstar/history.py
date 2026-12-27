"""Reconstruct Step 45.5 monthly sources. Keep version selection separate from row guards."""

from datetime import date

from history_cases import CHANGES
import policy_map as policy
from zen_graph import Source, bounds


END = date(2026, 1, 1)
QUESTIONS = ("quote", "discount", "payment", "free_shipping", "dispatch",
             "replenishment", "escalation")
OWNERS = {prefix: owner for owner, prefix in policy.OWNERS.items()}


def select(day):
    when = date.fromisoformat(day)
    if when.isoformat() != day or not policy.START <= when < END:
        raise ValueError("outside the policy year")
    return when.month


def changes():
    fields = ("effective", "action", *policy.FIELDS)
    return policy.records("changes.csv", fields, directory=policy.ROOT / "policies")


def revisions(entries):
    """Keep the source row order. A replacement retains its slot."""
    reports, base = policy.load(stop=END)
    rows = {r.id: r for r in base}
    if len(rows) != len(base):
        raise ValueError("duplicate January ID")
    yield reports, tuple(base)
    for month, contract in CHANGES.items():
        for key in contract.rows.split():
            entry = next(entries, None)
            if entry is None:
                raise ValueError(f"missing amendment {key}")
            location, edit = entry
            if edit["effective"] != f"2025-{month:02}-01" or edit["id"] != key:
                raise ValueError(f"unexpected amendment at {location}, expected {month}/{key}")
            if edit["action"] != ("replace" if key in rows else "add"):
                raise ValueError(f"wrong amendment action for {key}")
            row = policy.parse_row(OWNERS[key[:2]], location, edit, stop=END)
            if key in rows and rows[key].conclusion != row.conclusion:
                raise ValueError(f"changed signed output for {key}")
            rows[key] = row
        yield reports, tuple(rows.values())
    if next(entries, None) is not None:
        raise ValueError("unregistered amendment")


def check_selection(contract, prior, rows, parents, stages):
    old = {r.id: r for r in prior}
    current = {r.id: r for r in rows}
    affected = {r.id for r in rows if old.get(r.id) != r}
    if sorted(affected) != contract.rows.split():
        raise ValueError("unexpected changed rows")
    amounts = []
    for key in sorted(affected):
        row = current[key]
        before = old.get(key)
        for field, default in (("low", 0), ("high", 10001)):
            if getattr(before, field, default) != getattr(row, field):
                amounts.append(getattr(row, field))
    if next(iter(amounts), None) != contract.threshold:
        raise ValueError("wrong first threshold")
    for key in sorted(stages, key=stages.get):
        if parents[key] & affected:
            affected.add(key)
    possible = {current[key].conclusion.split(".")[0] for key in affected}
    if next((q for q in QUESTIONS if q in possible), None) != contract.question:
        raise ValueError("wrong first affected question")


def build():
    models, sizes = {}, {}
    prior = ()
    for month, (reports, rows) in enumerate(revisions(changes()), 1):
        start = date(2025, month, 1)
        stop = date(2025, month + 1, 1) if month < 12 else END
        parents, levels, witnesses = policy.analyze(reports, rows, start=start, stop=stop)
        if month > 1:
            check_selection(CHANGES[month], prior, rows, parents, levels)
        version = start.isoformat()[:7]
        stages = tuple(tuple(r for r in rows if levels[r.id] == level)
                       for level in range(1, max(levels.values()) + 1))
        models[month] = Source(version, frozenset(reports), stages, END)
        fields = sum(1 + len(r.requires) + len(bounds(r, END)) for r in rows)
        sizes[version] = dict(rules=len(rows), fields=fields, bindings_per_order=len(rows),
                              reports=len(reports), reachable=len(witnesses), longest_chain=len(stages),
                              links=sum(map(len, parents.values())), above_1024=fields > 1024)
        prior = rows
    return models, sizes


def requests(models, month, kind, order):
    pair = (select(order["day"]),) if kind == "calendar" else (month - 1, month)
    for index in pair:
        yield dict(order, version=models[index].version)
