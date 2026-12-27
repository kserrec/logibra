"""Checks of the authored Northstar snapshot, including the hand trace."""

from collections import Counter
from dataclasses import replace
from datetime import date
from graphlib import CycleError
import json
import unittest

import policy_map as policy


class January(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports, cls.rows = policy.load()
        cls.index = {r.id: r for r in cls.rows}
        fixtures = policy.ROOT / "fixtures"
        cls.order = json.loads((fixtures / "order_1042.json").read_text())
        cls.trace = json.loads((fixtures / "order_1042_expected.json").read_text())

    def edited(self, key, **changes):
        self.assertIn(key, self.index)
        return [replace(r, **changes) if r.id == key else r for r in self.rows]

    def test_sources_and_shared_requirements(self):
        self.assertEqual(len(self.reports), 71)
        self.assertEqual(Counter(r.id[:2] for r in self.rows),
                         {"SA": 18, "FI": 16, "SH": 20, "PR": 16, "CO": 13, "MA": 17})
        parents, stages, witnesses = policy.analyze(self.reports, self.rows)
        self.assertEqual(Counter(stages.values()), {1: 55, 2: 18, 3: 10, 4: 10, 5: 5, 6: 2})
        self.assertEqual(sum(map(len, parents.values())), 128)
        self.assertEqual(sum(key[:2] != p[:2] for key in parents for p in parents[key]), 81)
        self.assertEqual(parents["FI06"], {"SA09", "FI01", "FI02"})
        self.assertEqual(parents["PR08"], {"PR01", "PR02", "PR05", "PR06"})
        self.assertEqual(parents["SA14"] & parents["SA15"], {"SA04", "SA05"})
        self.assertEqual({key for key, ids in parents.items() if "SA09" in ids},
                         {"FI06", "SH08", "SH09", "SH19", "SH20"})
        self.assertEqual(witnesses["SA14"], (5000, policy.START))
        self.assertEqual(witnesses["MA03"], (0, date(2025, 1, 10)))
        self.assertEqual(witnesses["MA02"], (7501, policy.START))
        self.assertEqual(policy.analyze(self.reports, self.rows[::-1]),
                         (parents, stages, witnesses))

    def test_missing_or_missigned_inputs(self):
        with self.assertRaisesRegex(ValueError, "missing inputs.*buyer_verified"):
            policy.analyze(self.reports - {"buyer_verified"}, self.rows)
        with self.assertRaisesRegex(ValueError, "missing inputs.*credit_waiver.opposition"):
            policy.analyze(self.reports, self.edited("FI02", requires=("credit_waiver.opposition",)))
        with self.assertRaisesRegex(ValueError, "unused reports"):
            policy.analyze(self.reports | {"extra"}, self.rows)

    def test_duplicates_and_disconnected_rows(self):
        with self.assertRaisesRegex(ValueError, "duplicate row"):
            policy.analyze(self.reports, self.rows + [self.rows[0]])
        with self.assertRaisesRegex(ValueError, "no path.*SA05"):
            policy.analyze(self.reports, self.edited("SA05", conclusion="unused.support"))

    def test_cycle_on_one_of_two_credit_routes(self):
        requirements = ("credit_waiver.support", "dispatch.support")
        with self.assertRaises(CycleError):
            policy.analyze(self.reports, self.edited("FI02", requires=requirements))

    def test_incompatible_guards_through_alternative_parents(self):
        # Below 7501 only the temporary waiver can work. From January 21
        # only the large-order waiver can work. Both dimensions matter.
        late = date(2025, 1, 21)
        with self.assertRaisesRegex(ValueError, "unreachable row FI02"):
            policy.analyze(self.reports, self.edited("FI02", high=7501, start=late))

    def test_reachable_producer_with_no_usable_consumer(self):
        # FI02 can still use the other waiver, so checking only that the
        # consumer can fire misses the stranded producer.
        for change, stranded in (({"low": 7501}, "MA01"), ({"high": 7501}, "MA02"),
                                 ({"start": date(2025, 1, 21)}, "MA01")):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "no path.*" + stranded):
                policy.analyze(self.reports, self.edited("FI02", **change))
        _, _, examples = policy.analyze(self.reports, self.edited("FI02", low=7500))
        self.assertEqual(examples["MA01"], (7500, policy.START))

    def test_input_contract(self):
        source, record = next(policy.records("management.csv", policy.FIELDS))
        for mutation in ({"min_cents": "7501"}, {"before_cents": "2.5"},
                         {"before_day": "2025-01-01"}, {"from_day": "2025-02-29"},
                         {"id": "FI01"}, {"requires": ""}, {"requirement": ""},
                         {"conclusion": "credit_waiver"}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                policy.parse_row("Management", source, {**record, **mutation})

    def check_trace(self, reports, claimed, states):
        # Verify the proposed set of hits against every row, including
        # non-hits. Acyclicity rules out a self-justifying collection.
        policy.dependencies(self.reports, self.rows)
        self.assertEqual(reports.keys(), self.reports)
        self.assertTrue(all(type(value) is bool for value in reports.values()))
        self.assertEqual(len(claimed), len(set(claimed)))
        self.assertTrue(set(claimed) <= self.index.keys())
        present = {name for name, value in reports.items() if value}
        present.update(self.index[key].conclusion for key in claimed)
        day = date.fromisoformat(self.order["day"])
        amount = self.order["cents"]
        for r in self.rows:
            matches = (r.low <= amount < r.high and r.start <= day < r.stop
                       and all(key in present for key in r.requires))
            self.assertEqual(r.id in claimed, matches, r.id)
        self.assertEqual(states.keys(), policy.QUESTIONS)
        for question, state in states.items():
            sides = (question + ".support" in present, question + ".opposition" in present)
            self.assertEqual(state, {(False, False): "neither", (True, False): "support-only",
                                     (False, True): "opposition-only", (True, True): "both"}[sides],
                             question)

    def test_hand_trace(self):
        for item in (self.trace, self.order):
            self.assertEqual((item["version"], item["order"]), ("2025-01", "NS-1042"))
        self.assertEqual((self.order["cents"], self.order["day"]), (6500, "2025-01-15"))
        self.assertEqual(len(self.trace["rows"]), 30)
        self.check_trace(self.order["reports"], self.trace["rows"], self.trace["states"])

    def test_lift_only_the_hold(self):
        reports = dict(self.order["reports"], manual_hold=False)
        claimed = set(self.trace["rows"]) - {"FI09", "SH14", "MA13", "MA15"}
        states = dict(self.trace["states"], payment="support-only", dispatch="support-only",
                      escalation="neither")
        self.check_trace(reports, claimed, states)

    def test_omitted_alternatives_and_spurious_hits(self):
        claimed = set(self.trace["rows"])
        for key in ("SA15", "FI02", "PR06", "FI07"):
            with self.subTest(key=key), self.assertRaisesRegex(AssertionError, key):
                self.check_trace(self.order["reports"], claimed ^ {key}, self.trace["states"])


if __name__ == "__main__":
    unittest.main()
