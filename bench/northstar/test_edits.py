"""Unassigned controls for the source search and withdrawal diagnostic."""

from itertools import product
import unittest

from edits import blockers, search


class EditTests(unittest.TestCase):
    def test_either_sign_can_change_without_permission(self):
        # Bit 1 supports, bit 2 opposes. Neither change alone permits.
        edits, work = search([0, 1, 2, 3], 2, 3)
        self.assertEqual(edits, dict(add=[[1], []], withdraw=[[], [2]], reverse=[3]))
        self.assertEqual(work, 5)
        self.assertEqual(search([0, 1, 2, 3], 1, 3)[0]["reverse"], [1, 2])

    def test_different_sizes_and_alternative_routes(self):
        states = [int(bool(i & 1) or i & 6 == 6) for i in range(8)]
        self.assertEqual(search(states, 0, 7)[0]["add"], [[1, 6], []])
        self.assertEqual(search(states, 7, 7)[0]["withdraw"], [[3, 5], []])
        self.assertEqual(blockers([1, 6], 7), [3, 5])
        self.assertEqual(blockers([1], 7), [1])
        self.assertEqual(states[7 ^ 1], 1)

    def test_strict_subset_below_all_immediate_predecessors(self):
        states = [0, 1, 0, 3, 0, 3, 3, 1]
        self.assertTrue(all(states[i] != 1 for i in (3, 5, 6)))
        self.assertEqual(search(states, 0, 7)[0]["reverse"], [1])

    def test_fixed_opposition_prevents_reversal(self):
        edits, _ = search([0, 1, 2, 3], 2, 1)
        self.assertEqual(edits, dict(add=[[1], []], withdraw=[[], []], reverse=[]))
        self.assertEqual(blockers([2], 0), [])
        self.assertEqual(blockers([0], 3), [])
        with self.assertRaises(ValueError):
            blockers([], 1)

    def test_invalid_or_unfinished_is_not_impossible(self):
        for states in ([0, 1, 2], [0, 1, 2, None], [True, 1, 2, 3], [0, 1, 4, 3]):
            with self.assertRaises(ValueError):
                search(states, 2, 3)
        with self.assertRaises(OverflowError):
            search([0, 1, 2, 3], 2, 3, limit=4)

    def test_every_two_report_action_table(self):
        # Independent classification including nonmonotone tables and
        # the case in which only the first observation may change.
        for table in product(range(4), repeat=4):
            for start in range(4):
                for allowed in (1, 3):
                    edits, _ = search(table, start, allowed)
                    outcomes = {start ^ end for end, state in enumerate(table)
                                if (start ^ end) <= allowed and (state == 1) != (table[start] == 1)}
                    if outcomes & {1, 2}:
                        outcomes.discard(3)
                    self.assertEqual(edits["reverse"], sorted(outcomes))


if __name__ == "__main__":
    unittest.main()
