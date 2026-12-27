"""Apply the registered decision to nine complete eight-order paired sums."""

from fractions import Fraction
from statistics import median

from timing_cases import P, L, members, LANES


def ratios(split, rows):
    # A missing member invalidates the comparison, including either control.
    if len(rows) != 9 * 8 * 6:
        return None
    rounds = []
    for n in range(9):
        result = {}
        for lane in LANES:
            values = {}
            for pos, method in enumerate(members(split, n, lane)):
                calls = [rows[n, lane, pos, index, state] for index in (0, 1) for state in range(4)]
                if any(t is None or t < 0 for t in calls):
                    return None
                values[method if lane == "cross" else pos] = sum(calls)
            a, b = (values[P], values[L]) if lane == "cross" else (values[0], values[1])
            if a == 0:
                return None
            result[lane] = (a, b, Fraction(a - b, a))
        rounds.append(result)
    return rounds


def evaluate(split, rows):
    rounds = ratios(split, rows)
    if not rounds:
        return None
    noise = {lane: sorted(abs(r[lane][2]) for r in rounds)[7] for lane in LANES[1:]}
    margin = max(Fraction(1, 20), *noise.values())
    delta = [r["cross"][2] for r in rounds]
    reduction = median(delta)
    wins = sum(x > 0 for x in delta)
    return dict(sums_ns=[{k: v[:2] for k, v in r.items()} for r in rounds],
                noise={k: float(v) for k, v in noise.items()}, margin=float(margin),
                reductions=list(map(float, delta)), median=float(reduction), wins=wins,
                faster=reduction > margin and wins >= 8, slowdown=reduction < -margin)


def verdict(results):
    if len(results) != 2 or any(
           not r["eligible"] or not r["cold"] or not r["warm"] or r["warm"]["slowdown"]
           for r in results):
        return "withheld"
    if all(r["cold"]["faster"] for r in results):
        return "passes"
    return "no_gain"
