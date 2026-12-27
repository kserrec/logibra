"""Unassigned graph controls. Pass the SWI-Prolog path to exercise both engines."""

from copy import deepcopy
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
import unittest

from collect_graphs import LIMIT, ROW, attempt
from graph_alternatives import normalize, sqlite, trace_control
from graph_receipts import check
from graph_reference import closure
from logibra_bridge import digest
from zen_graph import decode


def control():
    return dict(id="dispute", names=4, edges=[[0, 1], [1, 2], [2, 1], [0, 2]],
                reports=[["A", 3, 0, 1], ["B", 3, 0, 1], ["C", 3, 2, 2]],
                flags=["Flag0", "Flag1"])


def direct(g):
    return sqlite(g, lambda _, fn: fn())


def receipt(g, raw):
    return dict(normalize(g, raw), request=digest(g))


class AlternativeTests(unittest.TestCase):
    def test_recursive_sql_and_grounds(self):
        g = control()
        result = receipt(g, direct(g))
        check(g, result)
        self.assertEqual(result["table"], ["0000"] * 3 + ["1330"])
        self.assertEqual(result["applications"], [[0, 3, 1], [1, 3, 1], [1, 3, 2],
                                                   [2, 3, 1], [2, 3, 2], [3, 3, 1]])

    def test_normalization_preserves_wrong_answers(self):
        g = control()
        original = direct(g)
        for i in range(4):
            for duplicate in (True, False):
                raw = deepcopy(original)
                if duplicate:
                    raw[i].append(raw[i][0])
                else:
                    raw[i].pop()
                with self.subTest(relation=i, duplicate=duplicate), self.assertRaises(ValueError):
                    check(g, receipt(g, raw))
        original[2][0][0] = -1
        with self.assertRaisesRegex(ValueError, "unknown source"):
            receipt(g, original)

    def test_unfounded_cycle_survives_normalization_for_rejection(self):
        g = dict(control(), reports=[], flags=[])
        raw = [[[3, 1, 1], [3, 2, 1]], [[1, 3, 1], [2, 3, 1]], [], []]
        result = receipt(g, raw)
        self.assertEqual(result["table"][3], "0110")
        with self.assertRaisesRegex(ValueError, "unfounded"):
            check(g, result)

    def test_renamed_occurrences_and_reordered_answers(self):
        g = control()
        raw = direct(g)
        raw[0].reverse()
        raw[1].reverse()
        result = receipt(g, raw)
        check(g, result)
        renamed = deepcopy(g)
        renamed["reports"][0][0] = "D"
        with self.assertRaisesRegex(ValueError, "different graph"):
            check(renamed, result)
        raw[2][0], raw[2][1] = raw[2][1], raw[2][0]
        with self.assertRaisesRegex(ValueError, "wrong occurrences"):
            check(g, receipt(g, raw))

    def test_cold_processes(self):
        for method in (("sqlite", "logic") if EXE else ("sqlite",)):
            for reports in ([], [["D", 2, 1, 2]], control()["reports"]):
                g = dict(control(), reports=reports)
                expected = closure(g)
                with self.subTest(method=method, reports=reports), TemporaryDirectory() as temp:
                    row = attempt(method, g, Path(temp), EXE or "-", ROW)
                    self.assertEqual(row["status"], "complete", row)
                    self.assertEqual(row["children"], 3 if method == "logic" else 2)
                    saved = decode((Path(temp) / row["file"]).read_bytes())
                    self.assertEqual(receipt(g, row["producer"]["relations"]), saved)
                    self.assertEqual(saved["table"], expected["table"])
                    self.assertEqual(saved["applications"], expected["applications"])


if __name__ == "__main__":
    EXE = Path(sys.argv.pop()).resolve() if len(sys.argv) > 1 else None
    resource.setrlimit(resource.RLIMIT_AS, (LIMIT, LIMIT))
    if EXE:
        record = trace_control(EXE)
        if (sorted(record["logic"]["facts"]) != sorted(record["sqlite"]["relations"][0])
                or len(record["logic"]["facts"]) != 5 or not record["logic"]["trace"]
                or not record["sqlite"]["plan"] or not record["sqlite"]["statements"]):
            raise ValueError("unexpected trace control")
    unittest.main()
