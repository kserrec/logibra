"""Offline Step 40.5 checks. No performance assertions on machine time."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import joins_report as reader
import report

DATA = HERE/"joins"


class Joins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.read(DATA/"samples.jsonl")
        cls.rules = report.read(DATA/"rules.jsonl")
        cls.baseline = report.baseline()
        cls.outcomes = {r["case"]: {k: v for k, v in r.items()
                                    if k not in ("case", "batch", "input_sha256")}
                        for r in cls.baseline if "wire_sha256" in r}

    def test_indexed_comparison(self):
        result = reader.validate(DATA, self.rows)
        self.assertIs(result["strict_v1"], False)
        self.assertEqual(result["extra"]["count"], 272)

    def test_build_pair_and_deliberate_failures(self):
        for key in ("strict_v1", "builds", "change", "restored", "mismatch"):
            header = deepcopy(self.rows[0])
            if key == "strict_v1":
                header[key] = True
            elif key == "builds":
                header[key]["indexed"] = header[key]["combined"]
            else:
                header["negative"][-1][key] = False if key == "restored" else "unchanged"
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.check_header(header, self.rules[0], self.baseline)

    def test_independent_operation_counts(self):
        profiles = self.rows[0]["profiles"]
        for build, case in (("combined", "path-8"), ("indexed", "path-8"),
                            ("indexed", "dense-8"), ("indexed", "path-2")):
            for field in ("reads", "visits", "scans", "joins", "probes", "keys", "inserts",
                          "branches", "diagonal", "rows_max"):
                changed = deepcopy(profiles)
                # Corrupt all three repeats together. Self-agreement is insufficient.
                for row in changed:
                    if row["case"] == case and row["build"] == build:
                        row[field] += 1
                with self.subTest(case=case, build=build, field=field), self.assertRaises(ValueError):
                    reader.counts(changed, self.baseline, self.outcomes)

    def test_snapshot_matches_the_locked_table_layout(self):
        for size in (1, 8*28, 5*8*28, 2312, 2319, 2328, 768*1024**2+8):
            changed = deepcopy(self.rows[0]["profiles"])
            for row in changed:
                if row["case"] == "path-8" and row["build"] == "indexed":
                    row["peak"] = size
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, "snapshot size"):
                reader.counts(changed, self.baseline, self.outcomes)

    def test_refusal_partial_and_replay_observations(self):
        for case, field, change in (("path-16", "status", "ok"), ("people-64", "rows", 64),
                                    ("path-8", "wire_sha256", "0"*64)):
            changed = deepcopy(self.rows[1:73])
            for sample in changed:
                if sample["case"] == case:
                    sample["outcome"][field] = change
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "changed outcome"):
                reader.grid(changed, self.outcomes)
        extra = report.read(DATA/"extra.jsonl")
        extra[-1]["records"] = "0"*64
        with self.assertRaisesRegex(ValueError, "additional observations"):
            reader.extra(extra)

    def test_paired_comparison_checks_each_side_and_launch_order(self):
        for kind in ("prototype", "control"):
            for side in (0, 1):
                for field in ("side", "proof"):
                    samples = deepcopy(self.rows[73:-1])
                    row = next(r for r in reversed(samples) if r["comparison"] == kind and r["side"] == side)
                    if field == "side":
                        row["side"] = 1-side
                    else:
                        row["outcome"]["wire_sha256"] = "0"*64
                    with self.subTest(kind=kind, side=side, field=field), self.assertRaises(ValueError):
                        reader.grouped(samples, self.outcomes)


if __name__ == "__main__":
    unittest.main()
