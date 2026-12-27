"""Small controls for the timing design, independent of a measured machine."""

from io import StringIO
import unittest

from collect_timing import sequence
from review_source import Rejected
from timing_cases import LANES, L, P, SPLITS, members, scale, selection
from timing_check import check
from timing_rule import evaluate, verdict
from timing_worker import Version


def trial(reduction=10, wins=9, noise=0, split="heldout"):
    rows = {}
    for n in range(9):
        for lane in LANES:
            for pos, method in enumerate(members(split, n, lane)):
                if lane == "cross":
                    t = 100 - reduction if method == L and n < wins else 100
                else:
                    t = 100 + noise if pos and n < 8 and lane == "logibra" else 100
                for i in (0, 1):
                    for state in range(4):
                        rows[n, lane, pos, i, state] = t
    return rows


class Protocol(unittest.TestCase):
    def test_order_and_direction(self):
        for s in SPLITS:
            self.assertEqual(members(s, 0, "cross"), (P, L) if s == "heldout" else (L, P))
            self.assertEqual(members(s, 0, "cross"), members(s, 1, "cross")[::-1])
            self.assertEqual(evaluate(s, trial(split=s))["median"], .1)

    def test_calibration(self):
        for reduction, noise, wins, expected in [(5, 0, 9, False), (10, 10, 9, False),
                                                 (11, 10, 8, True), (11, 10, 7, False)]:
            r = evaluate("heldout", trial(reduction, wins, noise))
            self.assertEqual(r["margin"], max(5, noise) / 100)
            self.assertEqual(r["faster"], expected)
        outliers = trial()
        for n in (8, 7):
            outliers[n, "python", 1, 0, 0] = 900
            self.assertEqual(evaluate("heldout", outliers)["margin"], .05 if n == 8 else 1)

    def test_fail_closed(self):
        for bad in (None, 0):
            self.assertIsNone(evaluate("heldout", dict.fromkeys(trial(), bad)))
        a = dict(eligible=True, cold=evaluate("heldout", trial()), warm=evaluate("heldout", trial(-5)))
        self.assertEqual(verdict([a, a]), "passes")
        self.assertEqual(verdict([a]), "withheld")
        for b in (dict(a, cold=None), dict(a, eligible=False), dict(a, warm=evaluate("heldout", trial(-6)))):
            self.assertEqual(verdict([a, b]), "withheld")
        self.assertEqual(verdict([a, dict(a, cold=evaluate("heldout", trial(5)))]), "no_gain")

    def test_lowest_mask_from_source_only(self):
        job = scale("chain", 6)
        records = [dict(version="original", mask=m, matches=[["R5"] * (m % 2) + ["R6"] * (m // 8 % 2)])
                   for m in reversed(range(64))]
        self.assertEqual(selection(job, records), [0, 1, 8, 9])
        with self.assertRaises(ValueError):
            selection(job, records[:-1])
        with self.assertRaises(ValueError):
            selection(job, records + records[:1])

    def test_edit_and_stale_order(self):
        for series in ("chain", "unrelated"):
            job = scale(series, 7)
            items = [Version(job, side, True, False, None).run(1, None, False, {}) for side in (0, 1)]
            self.assertEqual([i["claim"]["reverse"] for i in items], [[1, 8], [2]])
            check(job, "python", 1, items, None, [])
            with self.assertRaises(Rejected):
                check(job, "python", 3, items, None, [])
            items[1]["claim"] = items[0]["claim"]
            with self.assertRaises(Rejected):
                check(job, "python", 1, items, None, [])

    def test_exhaustion(self):
        job = scale("chain", 7)
        run = sequence(job, dict(mask=1, method=L), None, None, 0, set(), StringIO())
        self.assertEqual([r["status"] for r in run["calls"]], ["unattempted"] * 3)


if __name__ == "__main__":
    unittest.main()
