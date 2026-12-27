"""Independent controls for explanation scoring and its reference domains."""

from itertools import combinations
import unittest

from grade_reasons import changes, graph_pair_rows, graph_truth, score


class ScoreTests(unittest.TestCase):
    def test_valid_nonminimal_and_invalid_are_different(self):
        self.assertEqual(score([1, 2], [3], 3),
                         dict(match=0, recovered=0, missed=2, extra=1, invalid=0, wrong_presence=0))
        self.assertEqual(score([1], [5], 3)["invalid"], 1)  # includes an absent report
        self.assertEqual(score([1], [2], 3)["invalid"], 1)  # no sufficient subset
        self.assertEqual(score([0], [], 0)["wrong_presence"], 1)
        self.assertEqual(score([], [0], 0)["invalid"], 1)
        for family in ([True], [-1], [1, 1], [2, 1]):
            with self.assertRaises(ValueError):
                score([1], family, 1)

    def test_changes_behind_identical_signs(self):
        a = {"reference": [[1, 2], []], "path": [[1], []]}
        b = {"reference": [[1], []], "path": [[1], []]}
        c = {"reference": [[1, 2], []], "path": [[2], []]}
        d = {"reference": [[1], [2]], "path": [[1], [2]]}
        result = changes([(a, b), (a, c), (a, d)])
        self.assertEqual(result["reference"], dict(cases=3, state=1, permission=1, reasons_only=1))
        self.assertEqual(result["reasons_only"]["path"], dict(found=0, missed=1, false_alarm=1))

    def test_singleton_reference_against_every_subset(self):
        g = dict(names=4, edges=[[1, 2], [2, 1], [2, 3]],
                 reports=[["A", 0, 1, 1], ["B", 0, 1, 1], ["C", 0, 2, 2], ["D", 1, 3, 1]])
        # All reachability sets on a four-report graph by direct propagation.
        reached = {}
        for n in range(5):
            for subset in combinations(range(4), n):
                facts = {tuple(g["reports"][i][1:]) for i in subset}
                for _ in range(4):
                    facts |= {(x, b, s) for x, y, s in facts for a, b in g["edges"] if y == a}
                reached[sum(1 << i for i in subset)] = facts
        ref = graph_truth(g)
        for x in range(4):
            for y in range(4):
                for sign in (1, 2):
                    sufficient = {m for m, facts in reached.items() if (x, y, sign) in facts}
                    minimal = sorted(m for m in sufficient if not any(n != m and n & m == n for n in sufficient))
                    self.assertEqual(ref[x, y][sign - 1], minimal)

    def test_graph_coordinates(self):
        for bad in ([[0, 0, {}], [0, 0, {}]], [[0, 2, {}]], [[False, 1, {}]]):
            with self.assertRaises(ValueError):
                list(graph_pair_rows(dict(pairs=bad), 2, "python"))
        self.assertEqual(len(list(graph_pair_rows(dict(pairs=[]), 2, "logibra"))), 4)


if __name__ == "__main__":
    unittest.main()
