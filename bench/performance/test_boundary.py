"""Step 44.2 recording tests. No CI threshold on machine speed."""
from copy import deepcopy
from pathlib import Path
from statistics import median
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import boundary_report as reader
import boundary_memory as memory
from boundary_report import report, trial, builds
from common import encode


class Boundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = HERE/"boundary/samples.jsonl"
        cls.rows = report.read(cls.path)
        cls.result = reader.read(cls.path)

    def test_reproduce(self):
        self.assertEqual(encode(self.result)+"\n", self.path.with_name("report.json").read_text())
        self.assertEqual(len(self.rows), 3+72*len(trial.BATCHES))

    def test_cross_check_launch_pairs(self):
        # Group by recorded arm, order, pair and executable directly. Do
        # not use the schedule, shared pairing, or calibration functions.
        obs = {tuple(r["key"]): dict(r, **r.get("stage", {})) for r in self.rows[2:-1]}
        for name, metrics in self.result["metrics"].items():
            for field, record in metrics.items():
                bands, ratios = [], []
                for r in (0, 1):
                    gaps, actual = [], []
                    for i in range(9):
                        a = obs[name, "control", r, i, "fixed"][field]
                        b = obs[name, "control", r, i, "parent"][field]
                        x = obs[name, "trial", r, i, "parent"][field]
                        y = obs[name, "trial", r, i, "trial"][field]
                        gaps.append(abs(a-b)/a)
                        actual.append(y/x)
                    bands.append(sorted(gaps)[-2])
                    ratios.append(actual)
                    self.assertEqual(record["series"][r]["median_ratio"], median(actual))
                    self.assertEqual(record["series"][r]["lower"], sum(v < 1 for v in actual))
                margin = max(.05, *bands)
                if margin > .10:
                    expected = "inconclusive"
                elif any(median(series) > 1+margin for series in ratios):
                    expected = "investigate"
                elif all(median(series) < 1-margin and sorted(series)[7] < 1 for series in ratios):
                    expected = "gain"
                else:
                    expected = "no confirmed gain"
                self.assertEqual(expected, record["decision"], (name, field))

    def test_order_and_completeness(self):
        rows = self.rows
        for changed in (rows[:-1], rows[:-2]+rows[-1:], rows[:2]+rows[3:],
                        rows[:2]+[rows[3], rows[2]]+rows[4:], rows+[rows[-1]]):
            with self.assertRaises(ValueError):
                reader.summary(changed)

    def test_memory_summary(self):
        path = self.path.with_name("memory.jsonl")
        cells = reader.read(path, memory=True)
        self.assertEqual(encode(cells)+"\n", path.with_name("medians.json").read_text())
        grouped = {}
        for row in report.read(path)[1:-1]:
            rotation, name, n, side = row["key"]
            grouped.setdefault((name, n, side), {})[rotation] = row["peak_kib"]
        self.assertEqual(len(grouped), 54)
        for cell in cells:
            values = grouped[cell["case"], cell["batch"], cell["side"]]
            self.assertEqual(set(values), {0, 1, 2})
            self.assertEqual(sorted(values.values())[1], cell["peak_kib"])

    def test_memory_build_order_and_inputs(self):
        rows = report.read(self.path.with_name("memory.jsonl"))
        for changed in (rows[:2]+rows[3:], rows[:1]+[rows[2], rows[1]]+rows[3:],
                        [dict(rows[0], checks="0"*64)]+rows[1:],
                        [rows[0], dict(rows[1], batch=8)]+rows[2:]):
            with self.assertRaises(ValueError):
                memory.summarize(changed)

    def test_copy_integrity(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory)/"samples.jsonl"
            copy.write_bytes(self.path.read_bytes())
            reader.read(copy)
            rows = deepcopy(self.rows)
            rows[2]["peak_kib"] += 1
            copy.write_text("".join(encode(r)+"\n" for r in rows))
            with self.assertRaises(ValueError):
                reader.read(copy)

    def test_build_or_role_substitution(self):
        data = deepcopy(self.rows[1])
        data["builds"]["trial"]["runtime"] = reader.ORIGINAL
        with self.assertRaises(ValueError):
            reader.controls(data)
        for name, wrong in (("render-tiny", trial.run.ENGINE), ("engine-large", builds.CLIENT),
                            ("repl-human", trial.run.ENGINE), ("pipe-tiny", trial.run.CLI)):
            rows = self.rows.copy()
            index = next(i for i, r in enumerate(rows) if r.get("key", [""])[0] == name)
            rows[index] = dict(rows[index], binary=data["builds"]["fixed"]["binaries"][wrong])
            with self.subTest(name=name), self.assertRaises(ValueError):
                reader.summary(rows)

    def test_budget_evidence_and_response_binding(self):
        for path, change in ((("search",), dict(work=1)), (("search",), dict(evidence_bytes=0)),
                             (("wires", "cap"), dict(size=2**25)),
                             (("wires", "scalar"), dict(stdout="0"*64)),
                             (("wires", "bad-human"), dict(code=0)),
                             (("wires", "limits"), dict(input="1"*64))):
            data = deepcopy(self.rows[1])
            entry = data["checks"]
            for field in path:
                entry = entry[field]
            entry.update(change)
            with self.subTest(path=path), self.assertRaises(ValueError):
                reader.controls(data)

    def test_backpressure_requires_a_stalled_frame(self):
        for change in (dict(pause_ms=74), dict(queued=0), dict(queued=4097),
                       dict(capacity=2**20), dict(bytes=4096), dict(process_ms=1)):
            data = deepcopy(self.rows[1])
            data["paused"]["parent"]["engine-large"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.controls(data)

    def test_resource_measurement_consistency(self):
        for change in (dict(peak_kib=768*1024+1), dict(batch=False), dict(bytes=0),
                       dict(calls_per_second=1), dict(process_ms=.00001),
                       dict(stage=dict(self.rows[2]["stage"], allocated=float("nan")))):
            row = dict(self.rows[2], **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.summary(self.rows[:2]+[row]+self.rows[3:])

    def test_uncertainty_and_adverse_signals(self):
        metrics = deepcopy(self.result["metrics"])
        for values in metrics.values():
            for entry in values.values():
                entry["decision"] = "gain"
        self.assertEqual(reader.decision(metrics)["decision"], "reprofile")
        for name, field, outcome in (("render-tiny", "allocated", "no confirmed gain"),
                                     ("render-large", "wall_ms", "no confirmed gain"),
                                     ("repl-json", "peak_kib", "inconclusive"),
                                     ("engine-tiny", "wall_ms", "inconclusive"),
                                     ("once-human", "wall_ms", "investigate")):
            altered = deepcopy(metrics)
            altered[name][field]["decision"] = outcome
            self.assertEqual(reader.decision(altered)["decision"], "private")


if __name__ == "__main__":
    unittest.main()
