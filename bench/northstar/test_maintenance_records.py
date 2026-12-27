"""Offline negative controls for archived decisions and source regressions."""

from copy import deepcopy
import unittest

from grade_maintenance import generated, reference, replay_charge, stale_checks
from maintenance_cases import ROOT, cases
from reserved_cases import SECOND, lines
from zen_graph import decode


RUN = ROOT / "maintenance_run"


class RestoredRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = decode((RUN / "replay.json").read_bytes())["results"]

    def test_unchanged_decision_does_not_excuse_stale_receipt(self):
        rows = self.results["stale"]["check"]["results"]
        stale_checks(rows)
        for i in range(0, len(rows), 2):
            edited = deepcopy(rows)
            edited[i]["business"] = "accepted"
            with self.assertRaisesRegex(ValueError, "stale receipt"):
                stale_checks(edited)

    def test_native_request_is_mandatory(self):
        rows = self.results["stale"]["check"]["results"]
        for i, row in enumerate(rows):
            if "replay" in row:
                edited = deepcopy(rows)
                replay = edited[i]["replay"]
                replay["expected"] = replay["embedded"]
                with self.assertRaisesRegex(ValueError, "stale proof"):
                    stale_checks(edited)

    def test_stale_replay_cannot_change_the_input(self):
        from maintenance_cases import archived
        replay = self.results["python"]
        replay_charge(replay, None, [archived(), 0], False)
        with self.assertRaisesRegex(ValueError, "original input"):
            replay_charge(replay, None, [archived(), 1], False)
        late = dict(replay, elapsed_ns=13 * SECOND, charged_ns=13 * SECOND)
        with self.assertRaisesRegex(ValueError, "deadline"):
            replay_charge(late, None, [archived(), 0], False)

    def test_missing_or_invented_source_rows(self):
        pair, = (p for p in cases() if p.family == "payment" and p.index == 1)
        rows = list(lines(RUN / "reference-review" / "reserved" / (pair.domain["id"] + ".jsonl")))
        changes, _, _ = reference(pair, iter(rows))
        self.assertEqual(changes["gained"], 1)
        for bad in (rows[:-1], rows + rows[:1], rows[::-1]):
            with self.assertRaises(ValueError):
                reference(pair, iter(bad))
        for key in ("FI17", "MA19"):
            bad = deepcopy(rows)
            stage = next(s for row in bad for s in row["matches"] if key in s)
            stage.remove(key)
            with self.assertRaises(ValueError):
                reference(pair, iter(bad))

    def test_application_and_edit_changes_are_distinct(self):
        pair, = (p for p in cases() if p.family == "dispatch" and p.index == 0)
        recorded = RUN / "reference-review" / "reserved" / (pair.domain["id"] + ".jsonl")
        changes, _, _ = reference(pair, lines(recorded))
        self.assertEqual(sum(v for k, v in changes.items() if k.startswith("first_")), 64)
        self.assertEqual(changes["first_permission"], 1)
        self.assertEqual(changes["first_sign"], 3)
        self.assertEqual(changes["first_reasons"], 12)
        self.assertEqual(changes["first_edits"], 12)
        shape = generated(pair)
        self.assertEqual(shape["added"], ["FI17", "MA19"])
        self.assertEqual(shape["moved"], 0)


if __name__ == "__main__":
    unittest.main()
