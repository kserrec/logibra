"""Check the authored January snapshot and emit its dependency map."""

import csv
from dataclasses import dataclass
from datetime import date
from graphlib import TopologicalSorter
from itertools import product
from pathlib import Path
import re
import sys


ROOT = Path(__file__).parent
VERSION = "2025-01"
DIRECTORY = ROOT / "policies" / VERSION
START, STOP = date(2025, 1, 1), date(2025, 2, 1)
OWNERS = {"Sales": "SA", "Finance": "FI", "Shipping": "SH",
          "Procurement": "PR", "Compliance": "CO", "Management": "MA"}
QUESTIONS = {"quote", "discount", "payment", "free_shipping", "dispatch",
             "replenishment", "escalation"}
FIELDS = ("id", "requires", "min_cents", "before_cents", "from_day",
          "before_day", "conclusion", "requirement")


@dataclass(frozen=True)
class Row:
    id: str
    source: str
    requires: tuple[str, ...]
    conclusion: str
    low: int
    high: int
    start: date
    stop: date

    def covers(self, cents, day):
        return self.low <= cents < self.high and self.start <= day < self.stop


def records(filename, fields, *, directory=DIRECTORY):
    with (directory / filename).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != list(fields):
            raise ValueError(f"wrong columns in {filename}")
        for record in reader:
            source = f"{filename}:{reader.line_num}"
            if None in record or any(v is None or v.strip() != v or "\n" in v or "\r" in v
                                     for v in record.values()):
                raise ValueError(f"malformed record at {source}")
            yield source, record


def parse_row(owner, source, record, *, stop=STOP):
    key = record["id"]
    needs = tuple(record["requires"].split())
    result = record["conclusion"]
    if not re.fullmatch(OWNERS[owner] + r"[0-9]{2,3}", key) or not record["requirement"]:
        raise ValueError(f"invalid requirement at {source}")
    if not needs or len(needs) != len(set(needs)):
        raise ValueError(f"empty or repeated condition at {source}")
    if not re.fullmatch(r"[a-z][a-z_]*\.(support|opposition)", result):
        raise ValueError(f"invalid signed conclusion at {source}")

    def cents(field, default):
        value = record[field]
        if value and not re.fullmatch(r"0|[1-9][0-9]{0,4}", value):
            raise ValueError(f"invalid cents at {source}")
        return int(value) if value else default

    def day(field, default):
        value = record[field]
        if not value:
            return default
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError(f"invalid calendar day at {source}")
        return parsed

    row = Row(key, source, needs, result, cents("min_cents", 0),
              cents("before_cents", 10001), day("from_day", START), day("before_day", stop))
    if not (0 <= row.low < row.high <= 10001 and row.start < row.stop):
        raise ValueError(f"invalid interval at {source}")
    return row


def load(*, stop=STOP):
    reports = set()
    for source, r in records("reports.csv", ("report", "owner", "meaning")):
        name = r["report"]
        if not re.fullmatch("[a-z][a-z_]*", name) or name in reports:
            raise ValueError(f"invalid or duplicate report at {source}")
        if r["owner"] not in OWNERS or not r["meaning"]:
            raise ValueError(f"missing report definition at {source}")
        reports.add(name)
    rows = []
    for owner in OWNERS:
        for source, r in records(owner.lower() + ".csv", FIELDS):
            rows.append(parse_row(owner, source, r, stop=stop))
    return reports, rows


def dependencies(reports, rows):
    producers = {}
    for row in rows:
        producers.setdefault(row.conclusion, set()).add(row.id)
    if len({r.id for r in rows}) != len(rows):
        raise ValueError("duplicate row ID")
    used = {key for row in rows for key in row.requires}
    missing = used - reports - producers.keys()
    if missing:
        raise ValueError(f"missing inputs or signed results {sorted(missing)}")
    if reports - used:
        raise ValueError(f"unused reports {sorted(reports - used)}")
    for question in sorted(QUESTIONS):
        if question + ".support" not in producers:
            raise ValueError(f"missing decision {question}")
    # An edge names a possible producer. Alternative routes remain separate.
    parents = {r.id: {p for key in r.requires for p in producers.get(key, ())}
               for r in rows}
    return list(TopologicalSorter(parents).static_order()), parents


def analyze(reports, rows, *, start=START, stop=STOP):
    order, parents = dependencies(reports, rows)
    by_id = {r.id: r for r in rows}
    # Guard truth is constant up to the next boundary. All reports present
    # maximizes reachability because every condition requires presence.
    prices = {0} | {v for r in rows for v in (r.low, r.high) if v <= 10000}
    days = {start} | {d for r in rows for d in (r.start, r.stop) if start <= d < stop}
    cells = set(product(prices, days))
    possible = {report: cells for report in reports}
    stages, enabled = {}, {}
    for key in order:
        row = by_id[key]
        stages[key] = 1 + max((stages[p] for p in parents[key]), default=0)
        active = {cell for cell in cells if row.covers(*cell)}
        for requirement in row.requires:
            active.intersection_update(possible[requirement])
        if not active:
            raise ValueError(f"unreachable row {key} at {row.source}")
        enabled[key] = active
        possible.setdefault(row.conclusion, set()).update(active)

    # A producer can fire in isolation while every consumer relies on an
    # alternative elsewhere. Carry the same cell all the way to a question.
    useful = {r.id: set() for r in rows}
    for key in reversed(order):
        if by_id[key].conclusion.split(".")[0] in QUESTIONS:
            useful[key].update(enabled[key])
        for parent in parents[key]:
            useful[parent].update(enabled[parent] & useful[key])
    stranded = sorted(key for key in useful if not useful[key])
    if stranded:
        raise ValueError(f"no path to a decision {stranded}")
    witnesses = {key: min(values) for key, values in useful.items()}
    return parents, stages, witnesses


def write_map(stream):
    reports, rows = load()
    parents, stages, witnesses = analyze(reports, rows)
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("id", "source", "stage", "conclusion", "reports",
                     "possible_parents", "witness_cents", "witness_day"))
    for row in sorted(rows, key=lambda r: (stages[r.id], r.id)):
        writer.writerow((row.id, row.source, stages[row.id], row.conclusion,
                         " ".join(k for k in row.requires if k in reports),
                         " ".join(sorted(parents[row.id])), *witnesses[row.id]))


if __name__ == "__main__":
    write_map(sys.stdout)
