"""Apply a separately versioned set of new rows without rewriting history."""

from challenge_cases import model
from history import END, OWNERS
from policy_map import FIELDS, parse_row, records


def extend(base, version, amendment):
    if not version or version == base.version:
        raise ValueError("expected a new policy version")
    rows = {r.id: r for stage in base.stages for r in stage}
    count = len(rows)
    for location, record in records(amendment.name, FIELDS, directory=amendment.parent):
        key = record["id"]
        if key in rows or key[:2] not in OWNERS:
            raise ValueError(f"duplicate or unowned rule at {location}")
        source = f"{amendment.parent.name}/{location}"
        rows[key] = parse_row(OWNERS[key[:2]], source, record, stop=END)
    if len(rows) == count:
        raise ValueError("empty amendment")
    return model(version, base.reports, rows)
