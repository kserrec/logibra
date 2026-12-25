"""Fast offline checks for the paired baseline, with no timing assertions."""
import json
from pathlib import Path
import sys
import unittest
from copy import deepcopy
from itertools import permutations

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report
import run
import study


def read(name):
    return [json.loads(s) for s in (HERE / name).read_text().splitlines()]


class Baseline(unittest.TestCase):
    def test_live_completion_is_valid_before_serialization(self):
        for name in ("reverse.jsonl", "study.jsonl", "blocks.jsonl"):
            rows = read(name)
            rows[-1] = run.completion(rows[-1]["seconds"])
            if name == "reverse.jsonl":
                report.summarize(rows)
            else:
                study.summarize(rows, name == "blocks.jsonl")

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

    def test_saved_results_require_the_build_and_process_controls(self):
        rows = read("reverse.jsonl")
        for i in (1, 2):
            with self.assertRaises(ValueError):
                report.summarize(rows[:i]+rows[i+1:])
        for path, value in [
                ((0, "candidate"), "a"*40),
                ((0, "platform"), True),
                ((0, "affinity"), "absent"),
                ((1, "builds", 1, "instrumented"), True),
                ((1, "builds", 2, "locked", "ocaml"), "other"),
                ((2, "controls", "cli_exits", 0), 0),
                ((2, "controls", "cli_exits", 2), False),
                ((2, "controls", "fingerprint"), "sha256:"+"0"*64),
                ((-1, "seconds"), .0001),
                ((-1, "completed"), 1)]:
            data = deepcopy(rows)
            parent = data
            for k in path[:-1]:
                parent = parent[k]
            parent[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                report.summarize(data)

    def test_saved_outcomes_match_the_original_even_if_both_sides_agree(self):
        for case, key, value in [
                ("path-16", "status", "ok"), ("path-8", "work", 0),
                ("people-64", "rows", 64), ("cycle-8", "steps", 0),
                ("dense-8", "bytes", 1), ("people-32", "input_sha256", "a"*64),
                ("path-4", "wire_sha256", "b"*64), ("path-2", "result_sha256", "c"*64)]:
            data = read("reverse.jsonl")
            next(r for r in data if r.get("case") == case and "status" in r)[key] = value
            with self.subTest(case=case), self.assertRaises(ValueError):
                report.summarize(data)

    def test_bad_measurements_cannot_contribute_to_a_ratio(self):
        for key, value in [("wall_ms", -1), ("cpu_ms", float("nan")),
                           ("allocated", float("inf")), ("major_gc", False),
                           ("minor_gc", 0.1), ("wall_ms", 1000000), ("cpu_ms", 1000000)]:
            data = read("reverse.jsonl")
            next(r for r in data if "pair" in r)["stages"]["solve"][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                report.summarize(data)
        for value in (1.5, 0):
            data = read("reverse.jsonl")
            profile = next(r for r in data if r.get("case") == "path-8" and "profile" in r)
            profile["render_alloc"] = value
            with self.subTest(render_alloc=value), self.assertRaises(ValueError):
                report.summarize(data)

    def test_private_compiler_results_never_qualify_as_strict(self):
        rows = read("reverse.jsonl")
        rows[0]["comparison"] = "private-compiler"
        rows[0]["candidate"] = rows[1]["builds"][1]["commit"] = "cd4509a2a5c2e826d9ab211393b72517e6323b6d"
        for name in ("report.py", "identity.py"):
            rows[0]["sources"][name] = run.digest((HERE/name).read_bytes())
        # A measured comment-only change from mutations.py.
        diff = dict(compiler="logibra-sha256:06bb60a1221651d180bcfc2811f8715a76166cd13793bd31b7baa427df76eb73",
                    fingerprint="sha256:846429eeaa878aa2597dd7630eb6ef6699841a18a4cd5beb9c0fe1a7c310760b",
                    old_pin="different_build")
        rows[1]["candidate_compiler"] = diff["compiler"]
        rows[2]["difference"] = diff
        for result in report.summarize(rows).values():
            self.assertIs(result["strict_v1"], False)
            self.assertEqual(result["difference"], diff)
            self.assertIsNone(result["metrics"]["solve.wall_ms"]["margin"])
        for change in [dict(compiler="logibra-sha256:"+"0"*64), dict(old_pin="yes")]:
            rows[2]["difference"] = dict(diff, **change)
            with self.assertRaises(ValueError):
                report.summarize(rows)
        rows[2]["difference"] = diff
        del rows[0]["comparison"]
        with self.assertRaises(ValueError):
            report.summarize(rows)
        del rows[2]["difference"]
        with self.assertRaises(ValueError):
            report.summarize(rows)
        rows[0]["comparison"] = "strict"
        with self.assertRaises(ValueError):
            report.summarize(rows)

    def test_calibration_preserves_every_pair_and_profile(self):
        for path, blocks in [("study.jsonl", False), ("blocks.jsonl", True)]:
            rows = read(path)
            study.summarize(rows, blocks)
            for broken in [rows[:-2]+rows[-1:], rows[:1]+rows[2:],
                           rows[:-3]+rows[-3:-1][::-1]+rows[-1:]]:
                with self.assertRaises(ValueError):
                    study.summarize(broken, blocks)
            for i, key, value in [(0, "platform", ""), (0, "affinity", []),
                                  (0, "platform", True), (0, "affinity", "absent"),
                                  (0, "probe", "0"*64), (-1, "seconds", .001)]:
                broken = deepcopy(rows)
                broken[i][key] = value
                with self.assertRaises(ValueError):
                    study.summarize(broken, blocks)
            for metric in ("wall_ms", "cpu_ms"):
                for solve, full in [(12006, 100), (7200, 7200)]:
                    broken = deepcopy(rows)
                    sample = next(row for row in broken if "pair" in row)
                    sample["solve"][metric] = solve / sample["batch"]
                    sample["full"][metric] = full / sample["batch"]
                    with self.subTest(metric=metric, solve=solve), self.assertRaises(ValueError):
                        study.summarize(broken, blocks)
            rows[1]["wire_sha256"] = "f"*64
            with self.assertRaises(ValueError):
                study.summarize(rows, blocks)

    def test_allocation_uses_median_of_usable_process_shares(self):
        rows = read("study.jsonl")
        for samples in permutations([(1000, 10000), (4500, 5000), (6000, 20000)]):
            for row, counts in zip(rows[1:4], samples):
                row["render"], row["words"] = counts
            self.assertEqual(study.summarize(rows, False)["render_share"]["path-8"], .3)
        for key, value in [("profile", False), ("words", 4999), ("unknown", 1)]:
            broken = deepcopy(rows)
            broken[1]["render"] = 1000
            broken[1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                study.summarize(broken, False)

    def test_both_sides_use_all_four_subpairs(self):
        rows = read("blocks.jsonl")
        deviations = [(0, 1, 2, 3, -4, 5, 5, -6, 50), (0, 1, 1, 2, 3, -3, 3, 4, 50)]
        # Give every block a turn determining the eighth deviation.
        for shift in range(9):
            for row in rows[1:-1]:
                order, pair = row["series"], row["pair"]
                scale = 1 + order + pair/10
                delta = deviations[order][(pair + shift) % 9] / 100
                # Unequal subpairs with means scale and scale * (1 + delta).
                sides = [(.67, .85, 1.08, 1.40), (.5, 1., 1.2, 1.3 + 4*delta)]
                row["solve"]["wall_ms"] = scale * sides[row["side"]][row["subpair"]]
            result = study.summarize(rows, True)["path-8.6.solve.wall_ms"]
            for series, (middle, eighth) in zip(result["series"], [(.04, .06), (.03, .04)], strict=True):
                self.assertAlmostEqual(series["median"], middle)
                self.assertAlmostEqual(series["eighth"], eighth)
            self.assertAlmostEqual(result["noise"], .06)
            self.assertAlmostEqual(result["margin"], .06)

    def test_noisy_second_order_cannot_raise_the_acceptance_margin(self):
        quiet = [(100, 101)]*9
        noisy = [(100, 111)]*2 + quiet[:7]
        self.assertEqual(study.calibration([quiet, quiet])["margin"], .05)
        self.assertEqual(study.calibration([quiet, quiet[:8]+[(100, 150)]])["margin"], .05)
        self.assertEqual(study.calibration([quiet, [(100, 110)]*9])["margin"], .10)
        for series in ([quiet, noisy], [noisy, quiet], [quiet, [(100, 89)]*2+quiet[:7]]):
            self.assertIsNone(study.calibration(series)["margin"])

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
