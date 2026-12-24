"""Fresh instances for the frozen policy searches. See review_protocol.md."""
from random import Random
import sys

from common import require, save
from fixtures import FLAGS, document
from rules import source, translate
from withheld import oracle


def cases():
    rng = Random(371153)

    def row():
        cells = {rng.choice(("min", "max")): rng.randint(1, 9999)}
        for flag in FLAGS:
            if rng.randrange(2):
                cells[flag] = bool(rng.randrange(2))
        return rng.choice(("allow", "deny")), cells

    def normalized(table):
        return [dict(id=f"r{i}", effect=sign, **guard)
                for i, (sign, guard) in enumerate(table, 1)]

    for i in range(24):
        old = [row() for _ in range(4)]
        j = rng.randrange(4)
        sign, guard = old[j]
        bound = "min" if "min" in guard else "max"
        new = old.copy()
        op = ("rotate", "flip", "omit", "cent", "delete", "add")[i % 6]
        if op == "rotate":
            new = new[1:] + new[:1]
        elif op == "flip":
            new[j] = ("deny" if sign == "allow" else "allow", guard)
        elif op == "omit":
            new[j] = (sign, {k:v for k,v in guard.items() if k != bound})
        elif op == "cent":
            new[j] = (sign, dict(guard, **{bound:guard[bound]+1}))
        elif op == "delete":
            new.pop(j)
        else:
            new.append(row())
        case = dict(name=f"{op}/{i}", intent="same", flag="member",
                    before=document(old), after=document(new))
        yield case, [normalized(old), normalized(new)]


def expected(case, tables):
    counts = oracle(tables, FLAGS)
    if case["name"].startswith("rotate/"):
        require(not any(counts.values()), counts)
    return dict(counts, violation=counts["changed"])


def main(out):
    from policy import run_arm
    rows = []
    for i, (case, reference) in enumerate(cases(), 38):
        truth = expected(case, reference)
        tables = [translate(case[k]) for k in ("before", "after")]
        require(tables == reference, case["name"])
        engines = [source(case[k]) for k in ("before", "after")]
        arms = {tool:run_arm(tool, case, tables, engines, i, truth)
                for tool in ("examples", "Hypothesis", "Python", "ZEN", "Z3", "Logibra")}
        rows.append(dict(name=case["name"], counts=truth, arms=arms))
    save(out, "holdout.json", dict(cases=rows))


if __name__ == "__main__":
    main(sys.argv[1])
