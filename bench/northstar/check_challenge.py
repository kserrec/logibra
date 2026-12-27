"""Verify recorded ZEN collect results and derive bounded reference labels."""

from datetime import date
from io import StringIO
import json
from pathlib import Path
import sys

from challenge_cases import DESIGN, assignment, distinct, fingerprint, generate
from challenge_reference import decide, explain, label, violates
from check_zen import require, same
from zen_graph import decode, encode


def check_record(record, model, domain, day, cents, mask, present):
    """Check every source row, including rows omitted from a native table."""
    require("failure" not in record, f"incomplete execution {record.get('failure')}")
    require(type(record["elapsed_ns"]) is int and 0 <= record["elapsed_ns"] < 12_000_000_000,
            "invalid elapsed time")
    require(isinstance(record["performance"], str), "missing native timing")
    known, stages = set(present), []
    when = date.fromisoformat(day)
    for rows in model.stages:
        hits = [r for r in rows if r.low <= cents < r.high and r.start <= when < r.stop
                and known.issuperset(r.requires)]
        stages.append([r.id for r in hits])
        known.update(r.conclusion for r in hits)
    name = f'{domain["id"]}-{day}-{cents}-{mask}'
    same(record, dict(day=day, cents=cents, order=name, mask=mask, version=model.version,
                      elapsed_ns=record["elapsed_ns"], performance=record["performance"],
                      matches=stages), name + " " + model.version)
    q = domain["question"]
    return (q + ".support" in known, q + ".opposition" in known)


def read_tables(pair, stream, day, cents):
    d = pair.domain
    # Derive the active day independently of the generator's interval slicing.
    active = {"all": True, "before": day < "2025-07-01", "from": day >= "2025-07-01",
              "on": day == "2025-07-01", "flanks": day != "2025-07-01"}[pair.schedule]
    require(active == (day in d["active_days"]), "incorrect schedule")
    tables, reports = ([], []), []
    hits = 0
    for mask in range(64):
        present = set(d["fixed"]) | {key for i, key in enumerate(d["flags"]) if mask >> i & 1}
        reports.append(present)
        for side, model in enumerate(pair.models):
            line = next(stream, None)
            require(line is not None, f'missing native result for {d["id"]} mask {mask}')
            record = decode(line)
            signs = check_record(record, model, d, day, cents, mask, present)
            predicted = decide(pair.family, pair.split, pair.variant, bool(side and active),
                               cents, present)
            same(signs, predicted, f'unresolved predicate for {record["order"]} {model.version}')
            tables[side].append(signs)
            hits += sum(map(len, record["matches"]))
    return tables, reports, hits


def bits(indices):
    return f"{sum(1 << i for i in indices):016x}"


def check_pair(pair, stream):
    d = pair.domain
    review = pair.task == "review"
    result = dict(id=d["id"], fingerprint=fingerprint(pair), family=pair.family,
                  index=pair.index, orders=0, matches=0, gained=0, lost=0, changed_states=0,
                  changed_reasons=0, reasons_only=0)
    answers = []
    violations = 0
    for day in d["days"]:
        for cents in d["prices"]:
            tables, reports, hits = read_tables(pair, stream, day, cents)
            result["matches"] += hits
            if review:
                require(len(set(tables[0])) == 4, "missing original state")
                require(len(explain(tables[0], 63)["support"]["reasons"]) >= 2,
                        "missing independent positive route")
            failed = []
            for mask, (old, new) in enumerate(zip(*tables, strict=True)):
                a, b = (explain(table, mask) for table in tables)
                changed = any(a[s]["reasons"] != b[s]["reasons"] for s in ("support", "opposition"))
                result["orders"] += 1
                result["gained"] += b["permit"] and not a["permit"]
                result["lost"] += a["permit"] and not b["permit"]
                result["changed_states"] += old != new
                result["changed_reasons"] += changed
                result["reasons_only"] += changed and old == new
                if review:
                    answers.append(dict(mask=mask, old=a, new=b))
                elif violates(d["contract"], day in d["active_days"], cents, reports[mask],
                              old, new, changed):
                    failed.append(mask)
                    result.setdefault("first_violation", dict(day=day, cents=cents, mask=mask))
            if not review:
                violations += len(failed)
                cell = dict(day=day, cents=cents, violations=bits(failed))
                for side, table in zip(("old", "new"), tables):
                    cell[side] = {sign: bits(i for i, state in enumerate(table) if state[k])
                                  for k, sign in enumerate(("support", "opposition"))}
                answers.append(cell)
    require(next(stream, None) is None, "extra result for " + d["id"])
    require(result["orders"] == (64 if review else 576), "incomplete grid")
    if not review:
        result.update(violations=violations, label=label(violations, result["orders"], 576))
    return result, dict(id=d["id"], answers=answers)


def check_attempts(info, task, pairs):
    for key, value in dict(design=DESIGN, split="development", task=task, zen="2.1.8",
                           deadline_seconds=12, row_seconds=1800, address_bytes=768 * 1024**2,
                           children=len(pairs)).items():
        same(info[key], value, key)
    for attempt, pair in zip(info["attempts"], pairs, strict=True):
        same(attempt["id"], pair.domain["id"], "attempted pair")
        require(attempt["status"] == "complete", f"unresolved attempt {attempt}")
        require(type(attempt["elapsed_ns"]) is int and 0 < attempt["elapsed_ns"] < 12_000_000_000,
                "pair timeout")


def verify(root, answers):
    groups = {t: generate(t) for t in ("discovery", "review")}
    require(len(distinct(groups["discovery"] + groups["review"])) == 19, "missing pair")
    summary = {}
    for task, pairs in groups.items():
        directory = root / task
        check_attempts(decode((directory / "environment.json").read_bytes()), task, pairs)
        summary[task] = []
        with (directory / "inputs.jsonl").open() as inputs:
            for pair, raw in zip(pairs, inputs, strict=True):
                same(decode(raw), assignment(pair), "assigned source and domain")
                with (directory / (pair.domain["id"] + ".jsonl")).open() as stream:
                    result, details = check_pair(pair, stream)
                summary[task].append(result)
                answers.write(encode(details) + "\n")
    return summary


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: check_challenge.py RECORDING [NEW_ANSWER_FILE]")
    root = Path(sys.argv[1])
    output = StringIO()
    summary = verify(root, output)
    if len(sys.argv) == 3:
        with Path(sys.argv[2]).open("x") as stream:
            stream.write(output.getvalue())
    else:
        require((root / "answers.jsonl").read_bytes() == output.getvalue().encode(),
                "saved answer tables differ")
    print(json.dumps(summary, indent=2, sort_keys=True))
