"""Protect the integrated comparison without a wall-clock test."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adoption_report as report


class Adoption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.run.report.read(report.ARCHIVE/"samples.jsonl")
        cls.builds, cls.expected = report.controls(report.ARCHIVE)

    def test_archive(self):
        actual = report.compare(report.ARCHIVE)
        self.assertEqual(actual, report.load(report.ARCHIVE/"report.json"))
        self.assertEqual(actual["gates"]["generated"], 884000)

    def test_measurements(self):
        for case in ("short", "order", "stamp", "work", "proof", "refused", "cpu", "clock", "batch", "end"):
            with self.subTest(case=case):
                rows = deepcopy(self.rows)
                head, row = rows[:2]
                if case == "short":
                    rows.pop()
                elif case == "order":
                    rows[-2], rows[-3] = rows[-3], rows[-2]
                elif case == "stamp":
                    head["builds"]["both"]["stamp"] = head["builds"]["base"]["stamp"]
                elif case == "work":
                    row["path"]["answer"]["work"] -= 1
                elif case == "proof":
                    row["path"]["answer"]["wire_sha256"] = "f"*64
                elif case == "refused":
                    row["search"]["args"][1]["refusal"] = False
                elif case == "cpu":
                    row["search"]["args"][1]["cpu"] = row["search"]["wall"]
                elif case == "clock":
                    row["path"]["process_ms"] = row["path"]["stages"]["full"]["cpu_ms"]
                elif case == "batch":
                    head["batch"] = 1
                else:
                    rows[-1]["seconds"] = 1
                with self.assertRaises(ValueError):
                    report.series(rows, self.builds, self.expected)

    def test_controls(self):
        with TemporaryDirectory() as d:
            folder = Path(d)
            for file in ("builds.json","rules.jsonl","controls.json","installed.json"):
                shutil.copyfile(report.ARCHIVE/file, folder/file)
            builds = deepcopy(self.builds)
            for key in ("base", "both"):
                builds[key]["probe"] = self.builds["both" if key == "base" else "base"]["probe"]
            (folder/"builds.json").write_text(json.dumps(builds))
            with self.assertRaisesRegex(ValueError, "binary digest"):
                report.controls(folder)
            builds["base"]["probe"], builds["both"]["probe"] = "0"*64, "1"*64
            (folder/"builds.json").write_text(json.dumps(builds))
            report.controls(folder)
            controls = report.load(folder/"controls.json")
            controls["projects"][1]["pins"][2] = controls["projects"][0]["pins"][2]
            (folder/"controls.json").write_text(report.encode(controls)+"\n")
            with self.assertRaisesRegex(ValueError, "different controls"):
                report.controls(folder)

    def test_exact_decision(self):
        samples = dict(base=[100]*9, repeat=[100]*9, writer=[95]*9, both=[90]*7+[100]*2)
        def check(key):
            return report.comparison(samples, "base", key)
        self.assertFalse(check("writer")["gain"])
        self.assertFalse(check("both")["gain"])
        samples["both"][7] = 99
        self.assertTrue(check("both")["gain"])
        samples["repeat"][-2:] = [90, 80]
        self.assertFalse(check("both")["gain"])
        samples["both"] = [110]*9
        self.assertFalse(check("both")["adverse"])
        samples["both"] = [111]*9
        self.assertTrue(check("both")["adverse"])

    def test_incomplete_gates(self):
        for name in ("oracle","differential","runtest","standing"):
            with self.subTest(name=name):
                result = report.load(report.ARCHIVE/"gates.json")
                lines = result["checks"][name]["output"]
                if name == "runtest":
                    lines.remove("infer unit tests: 27 passed, 0 failed")
                else:
                    lines.pop(next(i for i,s in enumerate(lines) if "✓" in s))
                with self.assertRaises(ValueError):
                    report.gate_results(result)


if __name__ == "__main__":
    unittest.main()
