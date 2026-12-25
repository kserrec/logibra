"""Offline checks for Step 40.3. No elapsed-time acceptance test."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import report
import rule_model as model
import rule_oracle as oracle


class RuleOracle(unittest.TestCase):
    def test_empty_id_charges_and_fired_ground_instance(self):
        missing = model.predict(next(model.witnesses()))
        # After preparation and closure, the selection costs 1,454.
        # Each of the two empty reason lists still costs one unit.
        self.assertEqual(missing["after_index"]-missing["closure"]-missing["prepare"], 1454)
        repeated = next(c for c in model.seeded(40031) if c.family == "repeated")
        history = model.predict(repeated)["passes"]
        stable = [(end-start, reads) for rid, start, end, reads in history if rid == 2]
        self.assertEqual(len(stable), 2)
        self.assertEqual(stable[-1], (128, []))

    def test_every_mask_and_seed_is_present(self):
        cases = list(model.fixtures())
        self.assertEqual(len(cases), 830)
        self.assertEqual(len({c.name for c in cases}), 830)
        for family, size in [("graph1", 2), ("graph2", 16), ("graph3", 512), ("signed", 256)]:
            self.assertEqual(len({frozenset(c.facts) for c in cases if c.family == family}), size)
        for family in ("diamond", "alias", "skew", "irrelevant", "repeated"):
            self.assertEqual([c.name for c in cases if c.family == family],
                             [f"{family}-{seed}" for seed in range(40031, 40039)])

    def test_observations_are_frozen_across_both_comparisons(self):
        # The CLI can compare future candidates. These records specifically
        # claim the immediate parent and the reproducible Step 40.2 export.
        def comparison(name, commit, compiler):
            rows = report.read(HERE/name)
            self.assertEqual(rows[0]["builds"][1]["commit"], commit)
            self.assertEqual(rows[0]["candidate_compiler"], "logibra-sha256:"+compiler)
            return oracle.summarize(rows)

        a = comparison("rule-parent.jsonl", oracle.PARENT,
                       "3439320ba0b05bd1bad6443c342dcce479f995bf61b8ff5617294b7cb06cbdec")
        b = comparison("rule-private.jsonl", "4b678e7233aafc562c02149058b96c4e71947d3d",
                       "59d34680a84654b17c1cb1cea47071d720aeb27b3c509ed4aa3cce7286560474")
        self.assertTrue(a["strict_v1"])
        self.assertFalse(b["strict_v1"])
        self.assertEqual(a["deterministic"], b["deterministic"])
        self.assertEqual(a["families"], b["families"])

    def test_changed_work_proof_or_comparison_cannot_pass(self):
        rows = report.read(HERE/"rule-private.jsonl")
        for i, change in [
                (0, dict(strict_v1=True, difference=None)),
                (0, dict(candidate_compiler="logibra-sha256:"+"0"*64)),
                (1, dict(work=rows[1]["work"]+1)), (1, dict(records="f"*64)),
                (1, dict(native="0"*64)), (-1, dict(completed=False))]:
            broken = deepcopy(rows)
            broken[i].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                oracle.summarize(broken)
        with self.assertRaises(ValueError):
            oracle.summarize(rows[:1]+rows[2:])

    def test_recorded_peak_respects_each_process_limit(self):
        for side in (0, 1):
            rows = report.read(HERE/"rule-private.jsonl")
            rows[1]["metrics"][side]["peak_kib"] = 768*1024+1
            with self.subTest(side=side), self.assertRaisesRegex(ValueError, "invalid observations"):
                oracle.summarize(rows)


if __name__ == "__main__":
    unittest.main()
