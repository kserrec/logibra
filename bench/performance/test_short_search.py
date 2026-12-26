"""Step 44.4b. Test the comparison independently of machine speed."""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import short_report as report


class Series(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.run.report.read(report.ARCHIVE / "cpu.jsonl")

    def test_recordings(self):
        for name, path in (("cache", report.ARCHIVE), ("writer", report.ARCHIVE / "writer")):
            rows = report.run.report.read(path / "cpu.jsonl")
            data = report.series(rows, name)
            self.assertEqual(len(data["conditions"]), 4)
            self.assertEqual(data["posthoc"]["all"]["B"]["pairs"], 72)
            with self.assertRaisesRegex(ValueError, "trial identity"):
                report.series(rows, "writer" if name == "cache" else "cache")

    def test_roles_and_costs(self):
        for what in ("image", "claim", "order", "worker", "refusal", "cpu", "duration", "series"):
            with self.subTest(what=what):
                rows = deepcopy(self.rows)
                head, row = rows[:2]
                if what == "image":
                    head["images"]["C"][report.trial.EXE] = head["images"]["A"][report.trial.EXE]
                elif what == "claim":
                    head["controls"][1]["old_pin"] = "yes"
                elif what == "order":
                    rows[-2], rows[-3] = rows[-3], rows[-2]
                elif what == "worker":
                    row["worker"] = head["sibling"]
                elif what == "refusal":
                    row["args"][2]["refusal"] = False
                elif what == "cpu":
                    row["args"][2]["cpu"] = row["wall"]
                elif what == "duration":
                    rows[-1]["seconds"] = 1
                else:
                    rows.pop()
                with self.assertRaises(ValueError):
                    report.series(rows, "cache")

    def test_swapped_roles_and_fresh_linker(self):
        a, b = deepcopy(self.rows), report.run.report.read(report.ARCHIVE / "writer/cpu.jsonl")
        x, y = a[0]["images"], b[0]["images"]
        exe = report.trial.EXE
        x["A"][exe], x["B"][exe], x["C"][exe] = x["C"][exe], x["C"][exe], x["A"][exe]
        with self.assertRaisesRegex(ValueError, "image roles"):
            report.series(a, "cache")
        for images in (x,y):
            images["A"][exe] = images["B"][exe] = "1"*64
            images["C"][exe] = "2"*64
        with patch.object(report.run.report, "read", side_effect=[a,b]), self.assertRaisesRegex(
                ValueError, "comparison builds"):
            report.compare(Path("/unused"))

    def test_cpu_counters_and_telemetry(self):
        for what in ("all", "one", "status", "flag", "load", "core", "index", "empty"):
            rows = deepcopy(self.rows)
            head, row = rows[:2]
            first,last = head["placement"]["ticks"]
            if what == "all":
                head["placement"]["ticks"].reverse()
            elif what == "one":
                key = next(k for k in first if int(k) != head["cpu"])
                first[key],last[key] = last[key],first[key]
            elif what == "status":
                head["failed"] = True
            elif what == "flag":
                row["args"][0]["failed"] = True
            elif what == "load":
                row["before"]["load"][0] = -1
            elif what == "core":
                row["after"]["core_count"] = row["before"]["core_count"] - 1
            elif what == "index":
                row["group"] = False
            else:
                head["platform"] = ""
            with self.subTest(what=what), self.assertRaises(ValueError):
                report.series(rows, "cache")

    def test_noise_and_direction(self):
        def score(y, z):
            rows = [dict(side=s, value=v) for s,costs in zip("ABC", [[100]*9,y,z]) for v in costs]
            return report.metric(rows, lambda r:r["value"])
        steady = [100]*9
        noisy = [100]*7 + [140,160]
        self.assertTrue(score(steady, [80]*8 + [101])["gain"])
        self.assertFalse(score(steady, [80]*7 + [101]*2)["gain"])
        self.assertFalse(score(steady, [96]*9)["gain"])
        self.assertTrue(score(steady, [110]*9)["adverse"])
        for amount in (5, 7, 10, 17):
            controls = steady if amount == 5 else [100 + amount]*9
            self.assertFalse(score(controls, [100 - amount]*9)["gain"])
            self.assertFalse(score(controls, [100 + amount]*9)["adverse"])
            self.assertTrue(score(controls, [99 - amount]*9)["gain"])
            self.assertTrue(score(controls, [101 + amount]*9)["adverse"])
        self.assertFalse(score(noisy, [80]*9)["gain"])
        self.assertAlmostEqual(score(noisy, [80]*9)["margin"], .4)

    def test_replay_consistency(self):
        raw = (report.ARCHIVE / "replay.jsonl").read_text().splitlines()
        launches = [json.loads(s) for s in raw[1:]]
        report.trial.check_replays(launches)
        for index, field, value in [(0,3,"0"), (0,5,"1"), (1,2,"4"), (1,4,"false")]:
            changed = deepcopy(launches)
            line = changed[1][index].split()
            line[field] = value
            changed[1][index] = " ".join(line)
            with self.assertRaises(ValueError):
                report.trial.check_replays(changed)

    def test_maintained_checks(self):
        tests = report.run.report.read(report.ARCHIVE / "checks.jsonl")[1:]
        report.trial.check_exits(tests)
        for i in range(len(tests)):
            failing = deepcopy(tests)
            failing[i]["exit"] = 1
            with self.assertRaises(ValueError):
                report.trial.check_exits(failing)
        tests[4]["output"].append("✗ failed comparison")
        with self.assertRaises(ValueError):
            report.trial.check_exits(tests)

    def test_hardware_pair_and_profile(self):
        self.assertEqual(report.trial.paired_cpu("0-1\n", 1, [0,1]), 0)
        self.assertEqual(report.trial.paired_cpu("2,6\n", 2, [2,6]), 6)
        with self.assertRaises(ValueError):
            report.trial.paired_cpu("2,6", 2, [2,3])
        with patch.object(report.trial.subprocess, "run") as run:
            report.trial.build(Path("."), "short/client.exe")
            args = run.call_args.args[0]
            self.assertEqual(args[args.index("--profile")+1], "dev")

    @unittest.skipUnless(sys.platform == "linux" and shutil.which("taskset") and
                         Path("/usr/bin/time").is_file(), "Linux measurement tools")
    def test_timeout_reaches_measured_child(self):
        cpu = min(os.sched_getaffinity(0))
        script = "import os,time;print(os.getpid(),flush=True);time.sleep(3)"
        with self.assertRaises(subprocess.TimeoutExpired) as failure:
            report.trial.timed(Path("."), cpu, [sys.executable, "-IB", "-c", script], 1)
        pid = int(failure.exception.stdout)
        status = Path(f"/proc/{pid}/status")
        for _ in range(20):
            try:
                if "State:\tZ" in status.read_text():
                    return
            except FileNotFoundError:
                return
            time.sleep(.01)
        self.fail("measured child still active")


if __name__ == "__main__":
    unittest.main()
