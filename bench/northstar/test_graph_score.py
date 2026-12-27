"""Scoring controls on copies of the original records."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

from grade_graphs import SECOND, compare, reconcile, validate_stop
from graph_cases import cases
from graph_reference import references
from zen_graph import decode


class TestScore(unittest.TestCase):
    def test_all_assignments_once(self):
        reconcile(ROWS)
        for changed in (ROWS[:-1], ROWS + ROWS[:1], ROWS[1:] + ROWS[:1], [ROWS[1]] + ROWS[1:]):
            with self.assertRaises(ValueError):
                reconcile(changed)

    def test_attempts_keep_stops_and_deadlines(self):
        for status in ("work_refusal", "complete"):
            for new in ("unattempted", "timeout", "complete" if status == "work_refusal" else "work_refusal"):
                altered = deepcopy(ROWS)
                row = next(r for r in altered if r["status"] == status)
                row["status"] = new
                with self.subTest(status=status, new=new), self.assertRaises(ValueError):
                    reconcile(altered)
                if status == "complete" and new != "unattempted":
                    row["stopped"] = "check"
                    with self.subTest(new=new, stage="check"), self.assertRaises(ValueError):
                        reconcile(altered)
        altered = deepcopy(ROWS)
        altered[0]["total_ns"] = 12_000_000_001
        with self.assertRaises(ValueError):
            reconcile(altered)

    def test_refusal_requires_native_diagnostic(self):
        altered = deepcopy(ROWS)
        row = next(r for r in altered if r["status"] == "work_refusal")
        row["producer"]["native"]["detail"] = "evidence limit"
        with self.assertRaisesRegex(ValueError, "unconfirmed work"):
            reconcile(altered)

    def test_coupled_label_changes_cannot_override_the_driver(self):
        original = next(r for r in ROWS if r["status"] == "work_refusal")
        for status in ("rejected", "unsupported", "invalid_input", "incomplete", "incorrect",
                       "unknown", "partial", "timeout", "memory_limit", "process_failure"):
            row = deepcopy(original)
            row["status"] = row["producer"]["status"] = status
            row["total_ns"] = 12 * SECOND
            with self.subTest(status=status), self.assertRaises(ValueError):
                validate_stop(row, 12 * SECOND)
        for phase in ("compile", "check", "export", "replay"):
            row = deepcopy(original)
            row["producer"]["native"]["phase"] = phase
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                validate_stop(row, 12 * SECOND)

    def test_native_error_exit_and_deadline_are_distinct(self):
        row = deepcopy(next(r for r in ROWS if r["status"] == "work_refusal"))
        row["status"] = row["producer"]["status"] = "process_failure"
        row["producer"]["native"].update(failure="internal", detail="internal failure")
        validate_stop(row, 12 * SECOND)
        row.update(code=1, detail="worker exited")
        with self.assertRaisesRegex(ValueError, "worker report"):
            validate_stop(row, 12 * SECOND)
        del row["producer"]
        validate_stop(row, 12 * SECOND)
        row.update(detail="MemoryError", status="memory_limit")
        validate_stop(row, 12 * SECOND)
        row.update(status="timeout", total_ns=12 * SECOND, code=-9, detail="")
        validate_stop(row, 12 * SECOND)

    def test_pairs_and_immediate_grounds_are_distinct(self):
        answer = references(cases())["shared-4"]
        changed = deepcopy(answer)
        changed["applications"].pop()
        self.assertEqual(compare(changed, answer),
                         dict(pairs_match=True, applications_match=False, status="incorrect"))
        changed = deepcopy(answer)
        changed["table"][0] = changed["table"][0].replace("3", "1")
        self.assertEqual(compare(changed, answer),
                         dict(pairs_match=False, applications_match=True, status="incorrect"))

    def test_reference_against_registration(self):
        altered = cases()
        item = next(c for c in altered if c["family"] == "empty")
        item["graph"]["reports"].append(["extra", 1, 1, 2])
        with self.assertRaisesRegex(ValueError, "unresolved reference"):
            references(altered)


if __name__ == "__main__":
    ROWS = [decode(line) for line in Path(sys.argv.pop()).read_bytes().splitlines()]
    unittest.main()
