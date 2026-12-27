"""Checks for the additional comparison across runs, after component grading."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from replicate import compare_cases, paired_decisions, repeat_evidence, replay_changes
from reproduce import COMPONENTS, ROOT
import study
from zen_graph import decode


def original(name):
    return decode((ROOT / COMPONENTS[name]).read_bytes())


class Replication(unittest.TestCase):
    def test_reader_rejects_different_units_at_the_same_total(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name, path in COMPONENTS.items():
                copyfile(ROOT / path, folder / (name + ".actual"))
            copyfile(ROOT / "graph-inputs.jsonl", folder / "graph-inputs.actual")
            copyfile(ROOT / "study-pins.json", folder / "study-pins.json")
            matrix = (ROOT / "tasks.csv").read_text()
            with patch.object(study, "ROOT", folder):
                (folder / "tasks.csv").write_text(matrix)
                study.read(folder)
                edited = matrix.replace("review,2,512,1024", "contract,4,256,1024")
                self.assertNotEqual(edited, matrix)
                (folder / "tasks.csv").write_text(edited)
                with self.assertRaisesRegex(ValueError, "tasks.csv"):
                    study.read(folder)

    def test_balanced_counts_can_hide_changed_orders(self):
        data = original("discovery-heldout")
        repeat = deepcopy(data)
        a, b = (next(c for c in repeat["cases"] if c["methods"]["property"]["counts"]["detected"] == n)
                for n in (0, 1))
        a["methods"]["property"], b["methods"]["property"] = b["methods"]["property"], a["methods"]["property"]
        differences = compare_cases("discovery", data, repeat)
        self.assertCountEqual([(d["id"], d["method"]) for d in differences],
                              [(a["id"], "property"), (b["id"], "property")])

    def test_stop_is_material_but_cost_is_separate(self):
        data = original("discovery-confirmation")
        repeat = deepcopy(data)
        result = repeat["cases"][0]["methods"]["logibra"]
        result["counts"]["elapsed_ns"] += 1
        result["counts"]["timed_replays"] -= 1
        self.assertEqual(compare_cases("discovery", data, repeat), [])
        result["status"] = "memory_limit"
        change, = compare_cases("discovery", data, repeat)
        self.assertEqual((change["original"]["status"], change["repeat"]["status"]),
                         ("timeout", "memory_limit"))

    def test_per_case_changes_do_not_invent_aggregate_counts(self):
        for task in ("discovery", "review"):
            data = original(task + "-heldout")
            repeat = deepcopy(data)
            result = repeat["cases"][0]["methods"]["logibra"]
            result["status"] = "process_failure"
            change, = compare_cases(task, data, repeat)
            for name in ("original", "repeat"):
                counts = change[name]["counts"]
                self.assertIn("correct_complete", counts)
                self.assertLessEqual(counts.keys(), result["counts"].keys())

    def test_specific_witness_and_review_obligations(self):
        for task, method, keys in (("discovery", "property", ("valid", "proposed", "invalid_witnesses")),
                                   ("review", "logibra", ("proof", "applications", "reverse"))):
            data = original(task + "-heldout")
            for key in keys:
                repeat = deepcopy(data)
                counts = repeat["cases"][0]["methods"][method]["counts"]
                before = counts[key]
                counts[key] += 1 if before == 0 else -1
                change, = compare_cases(task, data, repeat)
                self.assertEqual(change["original"]["counts"][key], before)
                self.assertEqual(change["repeat"]["counts"][key], counts[key])

    def test_opposite_deadline_changes_do_not_cancel(self):
        data = original("discovery-heldout")
        repeat = deepcopy(data)
        key = "breach_replayed_in_time"
        expected = []
        pair = [next(c for c in repeat["cases"] if c["methods"]["logibra"]["counts"].get(key) == n)
                for n in (0, 1)]
        for n, row in enumerate(pair):
            row["methods"]["logibra"]["counts"][key] = 1 - n
            expected.append(dict(id=row["id"], family=row["family"], original=n, repeat=1 - n))
        self.assertCountEqual(replay_changes(data, repeat), expected)

    def test_different_business_input_or_label_blocks_comparison(self):
        data = original("review-heldout")
        for key in ("fingerprint", "reference"):
            repeat = deepcopy(data)
            repeat["cases"][0][key] = repeat["cases"][1][key]
            with self.assertRaises(ValueError):
                compare_cases("review", data, repeat)
        pilot = original("maintenance")
        repeat = deepcopy(pilot)
        repeat["cases"][0]["changes"]["gained"] += 1
        with self.assertRaisesRegex(ValueError, "maintenance changes"):
            compare_cases("review", pilot, repeat)

class Eligibility(unittest.TestCase):
    def setUp(self):
        # A hypothetical timing win isolates the two eligibility checks. The
        # historical warm slowdown alone already withholds every verdict.
        self.grades = {k: original(k) for k in
                       ("timing", "review-heldout", "review-confirmation", "hybrid", "external")}
        self.original = deepcopy(self.grades)
        for split in ("heldout", "confirmation"):
            row = self.grades["timing"]["comparisons"][split]["families"]["dispatch"]
            row["cold"]["faster"] = True
            row["warm"]["slowdown"] = False

    def decision(self):
        return paired_decisions(self.original, self.grades)["dispatch"]["decision"]

    def test_coverage_loss_on_one_repeat_pair(self):
        self.assertEqual(self.decision(), "passes")
        pair = next(c for c in self.grades["review-confirmation"]["cases"] if c["family"] == "dispatch")
        pair["methods"]["zen-logibra"]["counts"]["correct_complete"] -= 1
        self.assertEqual(self.decision(), "withheld")

    def test_original_eligibility_is_still_required(self):
        self.assertEqual(self.decision(), "passes")
        self.original["timing"]["comparisons"]["heldout"]["families"]["dispatch"]["eligible"] = False
        self.assertEqual(self.decision(), "withheld")

    def test_failed_repeat_evidence_control(self):
        self.assertEqual(self.decision(), "passes")
        self.grades["hybrid"]["evidence"]["zen-python"]["challenge_correct"] -= 1
        self.assertEqual(self.decision(), "withheld")

    def test_repeated_external_observations_replace_the_inherited_nine(self):
        for method in ("python", "logibra", "zen-python"):
            counts = self.grades["external"][method]["counts"]
            for arm in ("challenge", "control"):
                with patch.dict(counts, {arm: dict(assigned=9, correct=8, timeout=1)}):
                    joined = repeat_evidence(self.original, self.grades)
                    self.assertEqual(joined[method][arm + "_correct"], 10)
                    self.assertEqual(joined["zen-logibra"][arm + "_correct"], 11)
                    self.assertEqual(self.grades["hybrid"]["evidence"][method][arm + "_correct"], 11)
                    if method == "zen-python":
                        self.assertEqual(self.decision(), "withheld")
        with patch.dict(self.grades["external"]["zen-python"]["counts"],
                        after_update=dict(assigned=1, rejected=1)):
            self.assertEqual(self.decision(), "withheld")

    def test_lost_hybrid_review_control(self):
        lost = next(iter(self.grades["hybrid"]["reviews"]["controls"].values()))
        lost["zen-logibra"]["complete"] = 0
        self.assertEqual(self.decision(), "withheld")

    def test_timing_requires_all_calls_including_warmups(self):
        for collection in (self.original, self.grades):
            family = collection["timing"]["comparisons"]["heldout"]["families"]["dispatch"]
            for method in ("zen-logibra", "zen-python"):
                for phase in ("cold", "warmup", "warm"):
                    calls = family["methods"][method][phase]
                    with patch.dict(calls, all_lanes={"complete": 215, "incorrect": 1}):
                        self.assertEqual(self.decision(), "withheld")
                    self.assertEqual(self.decision(), "passes")

    def test_failure_ledger_alone_blocks_a_win(self):
        self.assertEqual(self.decision(), "passes")
        unit = dict(family="dispatch", split="confirmation", method="zen-python")
        self.grades["timing"]["failures"].append(dict(unit=unit, temperature="warmup"))
        self.assertEqual(self.decision(), "withheld")


if __name__ == "__main__":
    unittest.main()
