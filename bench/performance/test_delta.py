"""Recorded Step 40.6 controls. No assertions about host speed."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import delta_report as reader
import report

DATA = HERE/"delta"


class Propagation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.read(DATA/"samples.jsonl")
        cls.rules = report.read(DATA/"rules.jsonl")
        cls.baseline = report.baseline()
        cls.outcomes = {r["case"]: {k: v for k, v in r.items()
                                    if k not in ("case", "batch", "input_sha256")}
                        for r in cls.baseline if "wire_sha256" in r}

    def test_complete_comparison(self):
        result = reader.validate(DATA, self.rows)
        self.assertIs(result["strict_v1"], False)
        self.assertEqual(result["arrivals"]["count"], 64)
        self.assertEqual(result["profiles"]["path-8"]["logical_visits"], 4608)

    def test_controls_bind_passes_to_their_builds_and_witnesses(self):
        for key in ("strict_v1", "control", "partial_db", "target", "mismatch", "restored"):
            header = deepcopy(self.rows[0])
            if key == "strict_v1":
                header[key] = True
            elif key == "control":
                header["builds"]["control"] = header["builds"]["delta"]
            elif key == "partial_db":
                header["controls"]["direct"]["delta"][key] -= 1
            else:
                edit = header["negative"][0]
                edit[key] = dict(target=5, mismatch=edit["mismatch"]+"; unrelated failure",
                                 restored=False)[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.check_header(header, self.rules[0], self.baseline)

    def test_arrivals_bind_misses_aliases_and_proof_bytes(self):
        records = report.read(DATA/"arrivals.jsonl")
        for field in ("inputs", "model", "missing", "applications", "records", "native", "metrics"):
            changed = deepcopy(records)
            row = changed[-1]
            if field == "metrics":
                row[field].pop()
            elif isinstance(row[field], int):
                row[field] -= 1
            else:
                row[field] = "0"*64
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.arrivals(changed)

    def test_independent_predictions_reject_consistent_counter_errors(self):
        profiles = self.rows[0]["profiles"]
        for build, case in (("indexed", "path-8"), ("delta", "path-8"),
                            ("delta", "cycle-8"), ("delta", "dense-8"), ("delta", "path-2")):
            sample = next(r for r in profiles if r["case"] == case and r["build"] == build)
            for field in ("visits", "reads", "keys", "inserts", "branches", "peak", "rows_max",
                          "probes", "scans", "joins", "diagonal", "idle"):
                if field not in sample:
                    self.assertEqual((field, build), ("idle", "indexed"))
                    continue
                changed = deepcopy(profiles)
                for row in changed:
                    if row["case"] == case and row["build"] == build:
                        row[field] += 8 if field == "peak" else 1
                with self.subTest(case=case, build=build, field=field), self.assertRaises(ValueError):
                    reader.counts(changed, self.baseline, self.outcomes)

    def test_grid_keeps_refusals_partial_results_and_charges(self):
        for case, key, value in (("path-16", "status", "ok"), ("people-64", "rows", 64),
                                 ("path-8", "work", 28), ("cycle-8", "wire_sha256", "0"*64)):
            rows = deepcopy(self.rows[1:73])
            for row in rows:
                if row["case"] == case and row["build"] == "delta":
                    row["outcome"][key] = value
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "changed outcome"):
                reader.grid(rows, self.outcomes)

    def test_alert_uses_the_indexed_median_and_strict_five_percent_cutoff(self):
        # Synthetic values separate the control builds, means, and
        # medians. Rotate the triples to rule out a fixed sample.
        rows = deepcopy(self.rows[1:73])
        fields = ("solve.allocated", "peak_kib", "live_words")
        for rotation in range(3):
            for above in (None, *fields):
                values = {"reference": [10000]*3, "indexed": [900, 1300, 1000],
                          "delta": [1050, 1040, 1300]}
                for row in rows:
                    if row["case"] != "path-8":
                        continue
                    v = values[row["build"]][(row["pair"]+rotation) % 3]
                    for i, field in enumerate(fields, 1):
                        value = i*v + int(v == 1050 and above == field)
                        if field == "solve.allocated":
                            row["stages"]["solve"]["allocated"] = value
                        else:
                            row[field] = value
                alerts = [a for a in reader.grid(rows, self.outcomes)[1]
                          if a[0] == "path-8" and a[1] in fields]
                expected = [["path-8", k, 1000*i, 1050*i+1]
                            for i, k in enumerate(fields, 1) if k == above]
                with self.subTest(rotation=rotation, above=above):
                    self.assertCountEqual(alerts, expected)

    def test_no_missing_calibration_or_reversed_pair(self):
        for comparison in ("control", "prototype"):
            rows = deepcopy(self.rows[73:-1])
            row = next(r for r in reversed(rows) if r["comparison"] == comparison)
            with self.subTest(comparison=comparison), self.assertRaises(ValueError):
                reader.grouped([r for r in rows if r is not row], self.outcomes)
            row["side"] = 1-row["side"]
            with self.subTest(comparison=comparison), self.assertRaisesRegex(ValueError, "sample order"):
                reader.grouped(rows, self.outcomes)

    def test_process_ceiling_includes_unmeasured_time(self):
        for check, samples in ((reader.grid, self.rows[1:73]), (reader.grouped, self.rows[73:-1])):
            rows = deepcopy(samples)
            rows[-1]["process_ms"] = 12000.1
            with self.subTest(series=check.__name__), self.assertRaisesRegex(ValueError, "child duration"):
                check(rows, self.outcomes)


if __name__ == "__main__":
    unittest.main()
