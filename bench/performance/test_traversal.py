"""Step 44.1 structural and semantic checks. No timing expectations."""
from copy import deepcopy
from pathlib import Path
from statistics import median
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import traversal_report as reader
from traversal_report import cases, report
from common import encode


class Traversal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = HERE/"traversal/samples.jsonl"
        cls.rows = report.read(cls.path)

    def test_reproduce(self):
        summary = reader.read(self.path)
        self.assertEqual(encode(summary)+"\n", self.path.with_name("report.json").read_text())
        self.assertEqual(len(summary["initial"]), len(cases.fixtures()))

    def test_pairs_from_launches(self):
        # Reconstruct from the recorded labels without the collector's schedule,
        # the shared calibration function or the Phase 40 ratio helper.
        runs = {tuple(row["key"]): row for row in self.rows[2:-1]}
        results = reader.summary(self.rows)
        for repeat, block in enumerate(("initial", "repeats")):
            for name, metrics in results[block].items():
                for metric, finding in metrics.items():
                    def value(arm, r, pair, side):
                        row = runs[name, repeat, arm, r, pair, side]
                        return row[metric] if metric in row else row["stage"][metric]

                    bands, ratios = [], []
                    for r in (0, 1):
                        deviations, series = [], []
                        for p in range(9):
                            fixed = value("control", r, p, "fixed")
                            parent = value("control", r, p, "parent")
                            deviations.append(abs(parent-fixed)/fixed)
                            series.append(value("trial", r, p, "trial") /
                                          value("trial", r, p, "parent"))
                        bands.append(sorted(deviations)[-2])
                        ratios.append(series)
                        self.assertEqual(median(series), finding["series"][r]["median_ratio"])
                    margin = max(.05, *bands)
                    if margin > .10:
                        expected = "inconclusive"
                    elif any(median(v) > 1+margin for v in ratios):
                        expected = "investigate"
                    elif all(median(v) < 1-margin and sorted(v)[7] < 1 for v in ratios):
                        expected = "gain"
                    else:
                        expected = "no confirmed gain"
                    self.assertEqual(expected, finding["decision"], (name, metric))

    def test_recording_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory)/"samples.jsonl"
            copy.write_bytes(self.path.read_bytes())
            reader.read(copy)
            rows = deepcopy(self.rows)
            rows[2]["peak_kib"] += 1
            copy.write_text("".join(encode(r)+"\n" for r in rows))
            with self.assertRaises(ValueError):
                reader.read(copy)

    def test_missing_reordered_and_truncated_observations(self):
        rows = self.rows
        for wrong in (rows[:-1], rows[:-2]+rows[-1:], rows[:2]+rows[3:],
                      rows[:2]+[rows[3], rows[2]]+rows[4:]):
            with self.assertRaises(ValueError):
                reader.summary(wrong)

    def test_assignment_and_envelope(self):
        for change in (dict(binary="a"*64), dict(batch=True), dict(process_ms=0.000001),
                       dict(peak_kib=768*1024+1), dict(live_words=-1), dict(error="stop"),
                       dict(stage=dict(self.rows[2]["stage"], cpu_ms=float("inf")))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.summary(self.rows[:2]+[dict(self.rows[2], **change)]+self.rows[3:])
        data = deepcopy(self.rows[1])
        data["builds"]["trial"]["private"] = data["builds"]["trace"]["private"]
        with self.assertRaises(ValueError):
            reader.controls(data, cases.fixtures())

    def test_external_answers_and_counters(self):
        fixtures = cases.fixtures()
        for name in ("errors", "astral", "stable", "ascii", "edits"):
            data = deepcopy(self.rows[1])
            check = data["checks"][name]
            if name == "errors":
                check["answer"].reverse()
            elif name == "astral":
                check["answer"]["range"]["start"]["character"] += 1
            elif name == "stable":
                check["answer"] = data["checks"]["format"]["answer"]
            elif name == "ascii":
                check["counts"]["trace"]["sparse"] = check["size"] - 1
            else:
                check["answer"][1]["hover"] = check["answer"][-1]["hover"]
            with self.subTest(name=name), self.assertRaises(ValueError):
                reader.controls(data, fixtures)

    def test_position_oracle(self):
        maps = {data["text"]: (data, expected) for data, expected in cases.position_checks()}
        data, (positions, cursors) = maps["😸\rX\nZ\r\n"]
        result = lambda row, col: cursors[data["cursors"].index(cases.point(row, col))]
        self.assertIsNone(result(0, 1))
        self.assertEqual(result(0, 19), 1)
        self.assertEqual(result(2, 18), 5)
        self.assertEqual(positions[5], positions[6])
        self.assertEqual(positions[7], cases.point(3, 0))

    def test_repeat_cannot_hide_adverse_results(self):
        def metrics():
            return {metric: dict(decision="gain") for metric in reader.METRICS}
        first, repeat = {"ascii": metrics()}, {"ascii": metrics()}
        first["ascii"]["cpu_ms"]["decision"] = "inconclusive"
        self.assertEqual(reader.noisy(first), ["ascii"])
        self.assertEqual(reader.verdict(first, repeat)["decision"], "reprofile")
        for earlier, later in (("investigate", "gain"), ("gain", "investigate"),
                               ("inconclusive", "gain")):
            first["ascii"]["allocated"]["decision"] = earlier
            repeat["ascii"]["allocated"]["decision"] = later
            self.assertEqual(reader.verdict(first, repeat)["decision"], "private")


if __name__ == "__main__":
    unittest.main()
