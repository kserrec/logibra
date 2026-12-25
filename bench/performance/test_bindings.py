"""Offline controls for the private slot experiment. No timing assertions."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bindings_report as reader
import report

DATA = HERE/"bindings"


class Bindings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.read(DATA/"samples.jsonl")
        cls.base = report.baseline()
        cls.expected = {r["case"]: {k: v for k, v in r.items()
                                    if k not in ("case", "batch", "input_sha256")}
                        for r in cls.base if "wire_sha256" in r}

    def test_saved_compilers_and_proofs(self):
        self.assertIs(reader.validate(DATA, self.rows)["strict_v1"], False)
        for change in ("identity", "order", "restoration"):
            header = deepcopy(self.rows[0])
            if change == "identity":
                header["strict_v1"] = True
            elif change == "order":
                header["builds"]["combined"] = header["builds"]["slots"]
            else:
                header["controls"]["negative"][0]["restored"] = False
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.check_header(DATA, header, self.base)

    def test_instrumented_solve_preserves_visits_and_grounding(self):
        profiles = self.rows[0]["profiles"]
        for i, profile in enumerate(profiles):
            if profile["case"] != "path-8":
                continue
            for field in ("visits", "calls", "lists", "plans"):
                rows = deepcopy(profiles)
                rows[i][field] += 1
                with self.subTest(index=i, field=field), self.assertRaisesRegex(ValueError, "profile path-8"):
                    reader.counts(rows, self.base, self.expected)

    def test_preparation_is_included_and_batches_share_a_deadline(self):
        sweep = self.rows[1:54]
        for offset in (0, 8, 32):
            rows = deepcopy(sweep)
            rows[offset]["slots"]["allocated"] = rows[offset]["prepare"]["allocated"]-1
            with self.assertRaisesRegex(ValueError, "omitted preparation"):
                reader.sweep(rows)
        # Each individual batch fits. The enclosing process cannot.
        for metric in ("cpu_ns", "wall_ns"):
            for offset, first, last in ((0, "old", "slots"), (8, "slots", "prepare"),
                                        (40, "prepare", "old"), (48, "prepare", "prepare")):
                rows = deepcopy(sweep)
                for i, stage in ((offset, first), (52 if offset == 48 else offset+7, last)):
                    batch = rows[i][stage]
                    batch[metric] = 7e9/batch["calls"]
                with self.subTest(offset=offset, metric=metric), self.assertRaisesRegex(ValueError, "child limit"):
                    reader.sweep(rows)

    def test_crossing_requires_every_larger_size(self):
        rows = deepcopy(self.rows[1:54])
        for row in rows[:48]:
            row["old"]["allocated"] = 4000
            row["slots"]["allocated"] = 4100 if row["width"] == 4 else 3000
        self.assertEqual(reader.sweep(rows)["crossings"]["allocated"], 36)
        rows[0]["work"] += 1
        with self.assertRaisesRegex(ValueError, "micro order or cost"):
            reader.sweep(rows)

    def test_grid_preserves_build_order_refusal_and_partial_coverage(self):
        grid = self.rows[54:150]
        for case, field, value in [("path-16", "status", "ok"), ("people-64", "rows", 64),
                                    ("path-8", "work", 1), ("cycle-8", "wire_sha256", "0"*64)]:
            changed = deepcopy(grid)
            for row in changed:
                if row["case"] == case:
                    row["outcome"][field] = value
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, "changed outcome"):
                reader.grid(changed, self.expected)
        with self.assertRaisesRegex(ValueError, "sample order"):
            reader.grid([grid[1], grid[0], *grid[2:]], self.expected)

    def test_paired_path_checks_the_candidate_proof_separately(self):
        rows = deepcopy(self.rows)
        sample = next(r for r in reversed(rows)
                      if r.get("comparison") == "prototype" and r["side"] == 1)
        sample["outcome"]["wire_sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "changed outcome"):
            reader.validate(DATA, rows)


if __name__ == "__main__":
    unittest.main()
