"""Fast offline checks for the paired baseline, with no timing assertions."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report
import run


def read(name):
    return [json.loads(s) for s in (HERE / name).read_text().splitlines()]


class Baseline(unittest.TestCase):
    def test_independent_rebuilds(self):
        first = read("baseline.jsonl")
        second = read("reverse.jsonl")
        self.assertEqual([first[0]["reverse"], second[0]["reverse"]], [False, True])
        for series in (first, second):
            self.assertEqual([b["commit"] for b in series[1]["builds"]], [run.BASE]*3)
            self.assertEqual([b["instrumented"] for b in series[1]["builds"]], [False, False, True])
            self.assertEqual(series[2]["controls"]["frozen_per_build"], 53)
        self.assertEqual(first[2]["controls"], second[2]["controls"])
        a, b = report.summarize(first), report.summarize(second)
        # For these two universal rules the full scans include the last,
        # stable round. The dense graph also derives self edges.
        for case in a:
            self.assertEqual(a[case]["outcome"], b[case]["outcome"])
            profile = a[case]["profile"]
            if profile:
                kind, n = case.split("-")
                n = int(n)
                rounds = {"path": n, "cycle": n+1, "dense": 3}[kind]
                self.assertEqual(profile["rounds"], rounds)
                self.assertEqual(profile["visits"], rounds*(n**2+n**3))
                for key in ("visits", "parents", "missing", "renders", "text_bytes"):
                    self.assertEqual(profile[key], b[case]["profile"][key])

    def test_incomplete_or_reordered_series(self):
        rows = read("baseline.jsonl")
        i = next(i for i, r in enumerate(rows) if "pair" in r)
        for broken in [rows[:-1], rows[:i]+rows[i+1:], rows[:i]+rows[i:i+2][::-1]+rows[i+2:],
                       [r for r in rows if r.get("profile") != 1]]:
            with self.assertRaises(ValueError):
                report.summarize(broken)

    def test_coverage_and_cost_matters(self):
        target = dict(status="partial-work", work=8000000)
        rows = [[f"u{i}", "yes" if i%2 else "open"] for i in range(22)]
        tail = [f"u{i}" for i in range(22, 64)]
        base = dict(target, rows=rows, unchecked=tail)

        def validate(result):
            # This tests the projection only. The OCaml client checks the actual wire.
            run.validate("people", 64, target, dict(result=result, wire="example", below=None))

        validate(base)
        for change in [dict(rows=rows[::-1]), dict(rows=rows[:-1]), dict(unchecked=tail[1:]),
                       dict(status="ok"), dict(work=7999999)]:
            with self.assertRaises(ValueError):
                validate(dict(base, **change))

    def test_refusal_cannot_have_a_record(self):
        target = dict(status="resource_limit", reason="budget")
        refusal = dict(status="resource_limit", message="budget")
        with self.assertRaises(ValueError):
            run.validate("path", 16, target, dict(result=refusal, wire="proof", below=None))

    def test_noise_uses_paired_observations(self):
        pairs = [(100, 100+i) for i in range(9)]
        result = report.paired(pairs, True)
        self.assertAlmostEqual(result["margin"], .07)
        self.assertAlmostEqual(result["median_ratio"], 1.04)
        self.assertIsNone(report.paired(pairs, False)["margin"])
        self.assertIsNone(report.paired([(0, 1)]+pairs[1:], True)["median_ratio"])


if __name__ == "__main__":
    unittest.main()
