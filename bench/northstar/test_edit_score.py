"""Challenge completeness, source freshness and edit permissions offline."""

from copy import deepcopy
from pathlib import Path
import unittest

from check_edits import source_table, verify_family, verify_search
from collect_edits import assignments
from grade_edits import diagnose, grade, lines, population


class EditScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.job = next(j for j in assignments() if j["source"]["version"] == "director")
        entries = list(lines(Path("edit_run/director.jsonl")))
        cls.sources, cls.searches = entries[:512], entries[512:]
        cls.states = source_table(cls.job, cls.sources)

    def test_exhaustion_is_required_for_absence_or_completeness(self):
        self.assertEqual(verify_family([], set(), True, False), "incomplete")
        self.assertEqual(verify_family([], set(), True, True), "no_permitted_solution")
        self.assertEqual(verify_family([], set(), False, True), "inapplicable")
        self.assertEqual(verify_family([1], {1}, True, False), "witness_only")
        self.assertEqual(verify_family([1], {1, 2}, True, True), "witness_only")
        self.assertEqual(verify_family([1], {1, 3}, True, True), "complete")
        with self.assertRaisesRegex(ValueError, "incomplete source"):
            source_table(self.job, self.sources[:-1])

    def test_missing_mixed_edit_and_wrong_effect(self):
        self.assertEqual(self.searches[87]["edits"]["reverse"], [72, 96])
        self.assertEqual([self.states[87 ^ m] for m in (64, 8, 32, 72, 96)], [0, 3, 3, 1, 1])
        for family, message in (([72], "omitted"), ([64, 72, 96], "ineffective"),
                                ([72, 96, 104], "nonminimal"), ([72, 72, 96], "invalid")):
            altered = deepcopy(self.searches[87])
            altered["edits"]["reverse"] = family
            with self.assertRaisesRegex(ValueError, message):
                verify_search(self.states, 87, 511, altered)

    def test_incomparable_larger_solution_and_work_count(self):
        row = deepcopy(self.searches[7])
        self.assertEqual(row["edits"]["add"][0], [8, 48])
        row["comparisons"] -= 1
        with self.assertRaisesRegex(ValueError, "proper subset"):
            verify_search(self.states, 7, 511, row)
        row["comparisons"] += 1
        row["edits"]["add"][0].pop()
        with self.assertRaisesRegex(ValueError, "omitted"):
            verify_search(self.states, 7, 511, row)

    def test_non_neighbor_and_noneditable_withdrawals(self):
        with self.assertRaisesRegex(ValueError, "nonminimal"):
            verify_family([1, 7], {1, 7}, True, True)
        with self.assertRaisesRegex(ValueError, "invalid edit"):
            verify_family([True], {1}, True, True)
        row = dict(mask=2, state=2, candidates=2, comparisons=1,
                   edits=dict(reverse=[], add=[[1], []], withdraw=[[], [2]]))
        with self.assertRaisesRegex(ValueError, "inadmissible"):
            verify_search([0, 1, 2, 3], 2, 1, row)

    def test_stale_intermediate_or_different_order(self):
        altered = list(self.sources)
        altered[0] = deepcopy(self.sources[0])
        altered[0]["response"]["result"]["hits1"] = self.sources[8]["response"]["result"]["hits1"]
        with self.assertRaisesRegex(ValueError, "native context"):
            source_table(self.job, altered)
        altered[0] = self.sources[1]
        with self.assertRaisesRegex(ValueError, "fresh input"):
            source_table(self.job, altered)

    def test_fresh_run_requires_its_own_revision(self):
        with self.assertRaisesRegex(ValueError, "recording environment"):
            grade(Path("edit_run"), "0" * 40)

    def test_immutable_alternative_survives_cited_withdrawal(self):
        stats = population()["shortcuts"]
        routes = dict(one=[[1], []], cited=[[1], []], full=[[1, 2], []])
        diagnose(stats, [0, 1, 1, 1], 3, 1, dict(withdraw=[[], []]), routes)
        self.assertEqual(stats["support"]["cited"]["ineffective"], 1)
        self.assertEqual(stats["support"]["full"]["proposed"], 0)
        self.assertEqual(stats["support"]["full"]["exact"], 1)


if __name__ == "__main__":
    unittest.main()
