"""Run from repository root with the optional comparison environment."""
from copy import deepcopy
from itertools import product
import subprocess
import sys

import z3 as z
from hypothesis import given, seed, settings, strategies as st

from common import require, save, timed
from fixtures import FLAGS, fixtures, specification
from rules import (Unsupported, execute, expressions, native, partition, python_rows,
                   source, translate, validate)

KEYS = ("new", "lost", "changed", "violation")
SIDES = ("before", "after")


def truth(case):
    family, edit = case["name"].split("/")
    counts = dict.fromkeys(KEYS, 0)
    for amount in range(10001):
        for flags in product((False, True), repeat=3):
            old, new, flag = specification(family, edit, amount, *flags)
            gain = old != 1 and new == 1
            loss = old == 1 and new != 1
            change = old != new
            # Derive violation directly from the scenario, not its translated intent.
            if edit in ("restrict", "correct", "bypass"):
                wrong = gain
            elif edit in ("expand", "missing"):
                wrong = loss
            elif edit in ("exception", "spill"):
                wrong = change and not flag
            else:
                wrong = change
            counts["new"] += gain
            counts["lost"] += loss
            counts["changed"] += change
            counts["violation"] += wrong
    return counts


def tests(case, old, new, p):
    gain, loss, change = old != 1 and new == 1, old == 1 and new != 1, old != new
    violation = dict(same=change, expand=loss, restrict=gain,
                     outside=change and not p[case["flag"]])[case["intent"]]
    return dict(new=gain, lost=loss, changed=change, violation=violation)


def search(case, points):
    hits = {}
    for p, (before, after) in points:
        for key, ok in tests(case, before[0], after[0], p).items():
            if ok:
                hits.setdefault(key, p)
    return hits


def symbolic(case, tables):
    amount, flags, ((a,b),(c,d)) = expressions(tables)
    old, new = z.And(a, ~b), z.And(c, ~d)
    gain, loss = z.And(~old, new), z.And(old, ~new)
    change = z.Or(a != c, b != d)
    bad = dict(expand=loss, restrict=gain, same=change,
               outside=z.And(change, ~flags[case["flag"]]))[case["intent"]]
    solver = z.Solver()
    solver.set(timeout=2000)
    solver.add(amount >= 0, amount <= 10000)
    hits = {}
    for key, formula in zip(KEYS, (gain, loss, change, bad)):
        result = solver.check(formula)
        if result == z.unknown:
            raise RuntimeError("unknown")
        if result == z.sat:
            m = solver.model()
            hits[key] = dict(amount=m[amount].as_long(),
                             **{k: z.is_true(m.eval(v, model_completion=True)) for k,v in flags.items()})
    return hits


def evaluate(engines, p):
    return tuple(execute(d, p) for d in engines)


def differential(case, tables, engines):
    family, edit = case["name"].split("/")
    points = partition(tables, adjacent=True)
    rows = native(tables, points)
    amount, flags, formulas = expressions(tables)
    for p, translated in zip(points, rows, strict=True):
        original = evaluate(engines, p)
        expect = specification(family, edit, **p)[:2]
        require(tuple(v for v, ids in original) == expect, (case["name"], p, original))
        require(original == translated == tuple(python_rows(t, p) for t in tables), (original, translated))
        values = [(amount, z.IntVal(p["amount"]))] + [(v, z.BoolVal(p[k])) for k,v in flags.items()]
        for (yes, no), state in zip(formulas, expect):
            for fm, bit in ((yes, 1), (no, 2)):
                test = z.simplify(z.substitute(fm, *values))
                require(z.is_true(test) if state & bit else z.is_false(test), (p, test, state))
    return len(points)


def property_points(index):
    points = []

    @seed(3708 + index)
    @settings(database=None, max_examples=64, deadline=None)
    @given(st.fixed_dictionaries(dict(amount=st.integers(0, 10000),
                                     **{f: st.booleans() for f in FLAGS})))
    def collect(p):
        points.append(p)

    collect()
    return points


def scan(tool, case, tables, engines, index):
    if tool == "Z3":
        return symbolic(case, tables), None
    if tool == "examples":
        points = [dict(amount=a, **dict.fromkeys(FLAGS, v))
                  for a, v in product((0,2500,7500,10000), (False,True))]
    elif tool == "Hypothesis":
        points = property_points(index)
    else:
        points = partition(tables)
    if tool == "Logibra":
        pairs = native(tables, points)
    elif tool == "Python":
        pairs = (tuple(python_rows(t, p) for t in tables) for p in points)
    else:
        pairs = (evaluate(engines, p) for p in points)
    return search(case, zip(points, pairs, strict=True)), len(points)


def run_arm(tool, case, tables, engines, index, expected):
    bounded = tool in ("examples", "Hypothesis")
    try:
        (hits, tested), ms = timed(lambda: scan(tool, case, tables, engines, index))
    except subprocess.TimeoutExpired:
        return dict(status="timeout")
    except RuntimeError as e:
        return dict(status=str(e))
    witnesses = {}
    for k, point in hits.items():
        before, after = evaluate(engines, point)
        require(tests(case, before[0], after[0], point)[k], (tool, k, point))
        witnesses[k] = dict(input=point, before=before, after=after)
    if not bounded:
        require(set(hits) == {k for k, n in expected.items() if n}, (case["name"], tool, hits))
    status = "detected" if "violation" in hits else "inconclusive" if bounded else "preserved"
    return dict(status=status, ms=ms, examined=tested, witnesses=witnesses)


def unsupported(doc):
    results = {}
    for field, value in (("hitPolicy","first"), ("extra",True)):
        altered = deepcopy(doc)
        altered["nodes"][1]["content"][field] = value
        results[field] = altered
    for field, value in (("amount","> 30"), ("member", None), ("_id","r2")):
        altered = deepcopy(doc)
        altered["nodes"][1]["content"]["rules"][0][field] = value
        results[field] = altered
    for name, candidate in results.items():
        try:
            translate(candidate)
        except Unsupported:
            continue
        raise ValueError(name)
    for amount in (-1, 10001, True, None, "50", 0.5):
        try:
            validate(dict(amount=amount, **dict.fromkeys(FLAGS, True)))
        except Unsupported:
            continue
        raise ValueError(amount)
    return list(results) + ["invalid amount"] * 6


def main(out):
    cases = list(fixtures())
    invalid = unsupported(cases[0]["after"])
    results = []
    for i, case in enumerate(cases):
        expected, oracle_ms = timed(lambda: truth(case))
        tables, translate_ms = timed(lambda: [translate(case[k]) for k in SIDES])
        engines, zen_ms = timed(lambda: [source(case[k]) for k in SIDES])
        checked, check_ms = timed(lambda: differential(case, tables, engines))
        arms = {tool: run_arm(tool, case, tables, engines, i, expected)
                for tool in ("examples", "Hypothesis", "Python", "ZEN", "Z3", "Logibra")}
        results.append(dict(name=case["name"], counts=expected, arms=arms, checked=checked,
                            oracle_ms=oracle_ms, translate_ms=translate_ms, load_ms=zen_ms,
                            check_ms=check_ms))
    require(len(results) == 38 and sum(r["counts"]["violation"] > 0 for r in results) == 17, "design")
    save(out, "policies.json", dict(cases=results, unsupported=invalid))


if __name__ == "__main__":
    main(sys.argv[1])
