"""Step 44.4d checks over recordings. Do not assert host speed."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rollout_report as report


class Rollout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = {}
        cls.duration = {}
        for name in report.MODES:
            _,cls.data[name],cls.duration[name] = report.read(report.ARCHIVE,name)

    def test_archive(self):
        actual = report.compare(report.ARCHIVE)
        self.assertEqual(actual, report.json.loads((report.ARCHIVE/"report.json").read_bytes()))
        self.assertEqual(actual["controls"]["outcomes"], {"ok":240,"partial-work":4,"resource_limit":10})
        self.assertEqual(actual["controls"]["histories"], 536)

    def test_identity_and_behavior(self):
        for case in ("package", "stale", "guard", "application", "order", "build"):
            with self.subTest(case=case):
                data = deepcopy({k:self.data[k] for k in ("packages","clean","builds","applications")})
                if case == "package":
                    data["packages"][1]["archive"] = "a"*64
                elif case == "stale":
                    data["packages"][3]["rejected"][0] = "different_request"
                elif case == "guard":
                    data["builds"][-1]["processes"][1]["old_pin"] = "yes"
                elif case == "application":
                    data["applications"][-1]["result"] = "0"*64
                elif case == "order":
                    data["applications"].reverse()
                else:
                    data["builds"][1]["tests"]["short/client.exe"] = data["builds"][0]["tests"]["short/client.exe"]
                with self.assertRaises(ValueError):
                    report.controls(data)

    def test_grid_and_boundaries(self):
        for case in ("partial", "limit", "wire", "batch", "cold", "clock", "order", "count"):
            with self.subTest(case=case):
                info,*rows = deepcopy(self.data["grid"])
                if case in {"partial","limit"}:
                    name = "people-64" if case == "partial" else "path-16"
                    next(r for r in rows if r.get("case") == name)["answer"]["status"] = "ok"
                elif case == "wire":
                    rows[0]["answer"]["wire_sha256"] = "0"*64
                elif case == "batch":
                    rows[0]["batch"] = 1
                elif case == "cold":
                    rows[0]["process_ms"] = rows[0]["stages"]["full"]["cpu_ms"]
                elif case == "clock":
                    rows[-1]["seconds"] = 0
                elif case == "order":
                    rows[-2],rows[-3] = rows[-3],rows[-2]
                else:
                    rows.pop()
                with self.assertRaises(ValueError):
                    report.series(rows,info,False,self.duration["grid"])

    def test_contention_and_overrun(self):
        for case in ("sibling", "worker", "failure", "cpu", "reverse", "missing"):
            with self.subTest(case=case):
                info,*rows = deepcopy(self.data["search"])
                if case == "sibling":
                    next(r for r in rows if r["condition"] == "sibling")["worker"] = info["cpu"]
                elif case == "worker":
                    rows[0]["worker"] = info["cpu"]
                elif case == "failure":
                    rows[0]["args"][1]["refusal"] = False
                elif case == "cpu":
                    rows[0]["args"][1]["cpu"] = rows[0]["wall"]
                elif case == "reverse":
                    rows[-2]["reverse"] = False
                else:
                    rows.pop()
                with self.assertRaises(ValueError):
                    report.series(rows,info,True,self.duration["search"])
        batch = deepcopy([r for r in self.data["search"] if r.get("condition") == "ambient" and not r["reverse"]])
        for r in batch:
            for arg in r["args"]:
                arg["cpu"] = 0.99
        next(r for r in batch if r["side"] == "C")["args"][0]["cpu"] = 1.0
        self.assertEqual(report.prior.summarize(batch)["overruns"], {"A":0,"B":0,"C":1})

    def test_failed_run_remains_visible(self):
        runs = deepcopy(self.data["tests"])
        runs[0]["exit"] = 1
        self.assertIn(0, report.safety(runs))
        runs[1]["exit"] = 0
        runs[1]["output"] = ["resource_limits: 7 passed, 0 failed"]
        with self.assertRaises(ValueError):
            report.safety(runs)


if __name__ == "__main__":
    unittest.main()
