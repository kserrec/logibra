"""Step 40.2 offline checks. Use --native for two-build selection tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ground_report as results
import ground
import run
import report
from common import encode

DATA = HERE/"ground"


class Ground(unittest.TestCase):
    def test_require_both_launch_orders_and_calibration(self):
        quiet = [(100, 99)]*9
        noisy = [(100, 89)]*2 + quiet[:7]
        good = [(100, 80)]*8 + [(100, 120)]
        mixed = good[1:] + [(100, 120)]
        adverse = [(100, 106)]*9
        decide = results.decision
        self.assertEqual(decide([quiet]*2, [good]*2)["decision"], "gain")
        for order in ((0, 1), (1, 0)):
            def both(a, b):
                return [(a, b)[i] for i in order]
            self.assertEqual(decide(both(quiet, noisy), [good]*2)["decision"], "inconclusive")
            self.assertEqual(decide([quiet]*2, both(good, mixed))["decision"], "no confirmed gain")
            self.assertEqual(decide([quiet]*2, both(good, quiet))["decision"], "no confirmed gain")
            self.assertEqual(decide([quiet]*2, both(good, adverse))["decision"], "investigate")
            self.assertEqual(decide([quiet]*2, both(good, [(0, 1)]*9))["decision"], "inconclusive")

    def test_blocks_keep_comparisons_and_launch_orders_separate(self):
        # Each side has its own mean, each pair its own offset. A shortcut
        # that pools samples or repeats a block must change the answer.
        data = report.read(DATA/"path.jsonl")
        _, samples, _ = results.validate(data, DATA)
        expected = {}
        for i, name in enumerate(("control", "prototype")):
            expected[name] = [[[1000*i + 100*s + 10*p + side + 4 for side in (0, 1)]
                               for p in range(9)] for s in (0, 1)]
        for row in samples:
            value = expected[row["comparison"]][row["series"]][row["pair"]][row["side"]]
            row["stages"]["solve"]["wall_ms"] = value + (-3, -2, 1, 4)[row["subpair"]]
        for name in expected:
            self.assertEqual(results.pairs(samples, name, "solve.wall_ms"), expected[name])

    def test_private_result_and_saved_record_integrity(self):
        summary = results.summarize(DATA)
        self.assertIs(summary["strict_v1"], False)
        self.assertEqual(summary["difference"]["old_pin"], "different_build")
        self.assertEqual(summary["grid"]["path-16"]["outcome"]["status"], "resource_limit")
        self.assertEqual(summary["grid"]["people-64"]["outcome"]["rows"], 22)
        for path, value in [
                ((0, "strict_v1"), True), ((0, "input_sha256"), "0"*64),
                ((0, "difference", "old_pin"), "yes"), ((1, "comparison"), "prototype"),
                ((2, "outcome", "work"), 1), ((2, "outcome", "wire_sha256"), "f"*64),
                ((9, "side"), False), ((9, "stages", "solve", "allocated"), -1),
                ((-2, "parents"), 0), ((-1, "completed"), False)]:
            rows = report.read(DATA/"path.jsonl")
            target = rows
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                results.validate(rows, DATA)
        rows = report.read(DATA/"path.jsonl")
        for altered in (rows[:1]+rows[2:], rows[:1]+rows[1:9][::-1]+rows[9:]):
            with self.assertRaises(ValueError):
                results.validate(altered, DATA)


class Selections(unittest.TestCase):
    roots = None

    @classmethod
    def setUpClass(cls):
        if cls.roots is None:
            raise unittest.SkipTest("use test_ground.py --native to build the two clients")

    def compare(self, source, conditions, rules=()):
        fixture = dict(task="routes", source=source, rules=rules, conditions=conditions,
                       columns=["?x", "?y"], batch=1)
        data = (encode(fixture) + "\n").encode()
        left, right = [json.loads(run.invoke(root, [run.PROBE, "sample"], data)[0])
                       for root in self.roots]
        for key in ("result", "wire", "below"):
            self.assertEqual(left[key], right[key])
        if left["wire"] is not None:
            request = data + left["wire"].encode() + b"\n"
            for root in self.roots:
                run.invoke(root, [run.PROBE, "cross"], request)
        self.assertEqual(left["wire"] is None, left["result"]["status"] == "resource_limit")
        return left["result"]

    def test_reversed_query_with_aliases_and_conflict(self):
        result = self.compare(
            '@term Flag\n±"A λ"*+(Knows±b*)\n±"A λ"*−(Knows±b*)\n±"A λ"*+c*',
            ["±?x+(Knows₂₁±?y)", "±?y+Flag", "±?y+?y"],
            [dict(body=["±?x−(Knows±?y)"], head="±?x+Flag")])
        self.assertEqual(result["status"], "ok")
        self.assertEqual([row for row in result["rows"] if row[1] != "neither"],
                         [["b A λ", "both"], ["b c", "both"]])

    def test_long_reversed_condition(self):
        # The renderer prints two participants of 32,761 bytes plus two
        # stars, two wild signs, a minus and parentheses. The role
        # suffix disappears when the parser reverses the participants.
        for n in (2, 3, 4):
            head = "R"*n
            field = f"±?x−({head}₂₁±?y)"
            result = self.compare("@object " + "a"*32761 + f"*\n@relation {head} 2", [field])
            if n < 4:
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["rows"][0][1], "neither")
            else:
                self.assertEqual(result, dict(status="resource_limit",
                    message="Source exceeds the 65536-byte limit", where="selection condition 1",
                    line=field, span=[[5, 1, 6], [11, 1, 12]], pos=5, end_pos=11))


if __name__ == "__main__" and "--native" in sys.argv:
    sys.argv.remove("--native")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        commit = ground.private_export(path/"fixture")
        Selections.roots = [path/"reference", path/"candidate"]
        run.prepare(Selections.roots[0], run.BASE)
        run.prepare(Selections.roots[1], commit)
        run.check_processes(Selections.roots, True)
        unittest.main(defaultTest="Selections")
elif __name__ == "__main__":
    unittest.main(defaultTest="Ground")
