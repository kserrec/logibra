"""Audit the challenge construction and false-positive denominators."""

from copy import deepcopy
from pathlib import Path
import unittest

from external_cases import project, schedule
from grade_external import expected, layers, outcome, verify
from zen_graph import decode


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.units = list(schedule())

    def challenge(self, case):
        return next(u for u in self.units if u["method"] == "logibra"
                    and u["case"] == case and u.get("arm") == "challenge")

    def test_old_request_after_revision(self):
        for method in ("python", "zen-python", "logibra"):
            units = [u for u in self.units if u["method"] == method]
            self.assertEqual(len(units), 32)
            self.assertEqual(units[-1]["case"], "after_update")
            changed = next(u for u in units if u["case"] == "revision" and u["arm"] == "challenge")
            revised, old = project(changed)
            previous, again = project(units[-1])
            self.assertEqual(old, again)
            self.assertNotEqual(previous, revised)
            self.assertEqual(decode(previous)["orders"][0]["version"], "original")
            self.assertEqual(decode(revised)["orders"][0]["version"], "director")

    def test_consistent_omission_preserves_remaining_derivation(self):
        bad = self.challenge("uncited")
        source, raw = project(bad)
        control, good = project(dict(bad, arm="control"))
        self.assertEqual(source, control)
        record, original = decode(raw), decode(good)
        wire, intact = decode(record["wire"]), decode(original["wire"])
        self.assertEqual(wire["request"], intact["request"])
        report = wire["evidence"][1]
        steps = report["evidence"]["steps"]
        self.assertEqual(len(steps), len(intact["evidence"][1]["evidence"]["steps"]) - 1)
        self.assertEqual([step["id"] for step in steps], list(range(1, len(steps) + 1)))
        applied = [s["reason"][1] for s in steps if s["reason"][0] == "Applied"]
        self.assertEqual([a["rule_id"] for a in applied], [2, 3])
        self.assertEqual(report["result"]["support"], [len(steps)])
        for step in steps:
            if step["reason"][0] != "Applied":
                continue
            for literal, parent in step["reason"][1]["parents"]:
                self.assertTrue(0 < parent < step["id"])
                self.assertEqual(steps[parent-1]["conclusion"], literal)
        self.assertEqual(record["claim"]["permit"], original["claim"]["permit"])
        self.assertEqual(record["claim"]["reasons"], [[23], []])

    def test_no_credit_for_wrong_layer_or_refusal(self):
        unit = self.challenge("question")
        correct = expected(unit)
        self.assertEqual(outcome(unit, correct), "correct")
        self.assertEqual(outcome(unit, dict.fromkeys(correct, "accepted")), "accepted_false")
        self.assertEqual(outcome(unit, dict(correct, expected="invalid")), "wrong_layer")
        for stop in ("resource_limit", "unsupported", "incomplete_search"):
            self.assertEqual(outcome(unit, dict(correct, expected=stop)), "inconclusive")
        self.assertEqual(outcome(dict(unit, arm="control"), correct), "rejected_intact")
        del correct["proof"]
        with self.assertRaisesRegex(ValueError, "missing check"):
            outcome(unit, correct)

    def test_changed_receipt_or_assignment(self):
        with Path("external_run/attempts.jsonl").open() as stream:
            entry = decode(stream.readline())
        unit = self.units[0]
        with self.assertRaisesRegex(ValueError, "assignment order"):
            verify(self.units[1], entry, None, 0)
        for key in ("artifact_sha256", "source_sha256"):
            with self.assertRaisesRegex(ValueError, key):
                verify(unit, dict(entry, **{key: "0"*64}), None, 0)
        with self.assertRaisesRegex(ValueError, "record count"):
            verify(unit, dict(entry, results=[]), None, 0)

    def test_complete_proof_work_required(self):
        result = dict(business="accepted", proof="accepted", replay=dict(
            expected=dict(status="accepted", work=123)))
        self.assertEqual(layers(result)["expected"], "accepted")
        for value in (True, 0, 8_000_001):
            altered = deepcopy(result)
            altered["replay"]["expected"]["work"] = value
            with self.assertRaisesRegex(ValueError, "native work"):
                layers(altered)


if __name__ == "__main__":
    unittest.main()
