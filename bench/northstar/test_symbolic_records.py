"""Offline controls. Never invoke the optional engines or change a recording."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from baseline_inputs import ROOT
from check_symbolic import check, check_rows
import grade_symbolic as grade
from symbolic_cases import assignments, filename
from zen_graph import decode, encode


RUN = ROOT / "symbolic_run"


def case(name):
    job = next(j for j in assignments() if j["domain"]["id"] == name)
    path = RUN / filename(job)
    return job, list(grade.lines(path))


class Records(unittest.TestCase):
    def test_external_identity_and_schedule(self):
        job, records = case("shipping-1")
        altered = deepcopy(job)
        altered["domain"]["fixed"] = ["different"]
        with self.assertRaisesRegex(ValueError, "external request"):
            check_rows(altered, records[0], records[1:])
        for wrong in (records[1:-1], list(reversed(records[1:])), records[1:] + [records[1]]):
            with self.assertRaisesRegex(ValueError, "question order"):
                check_rows(job, records[0], wrong)

    def test_wrong_order_application_and_trace(self):
        job, records = case("shipping-1")
        for change in ("amount", "mask", "rows", "trace", "sign", "missing"):
            header, *rows = deepcopy(records)
            claim = rows[0]
            evidence = claim["fresh"][0]["versions"][1]
            if change == "amount":
                claim["point"][2] = 10001
            elif change == "mask":
                claim["point"][3] = True
            elif change == "rows":
                evidence["rows"].clear()
            elif change == "trace":
                evidence["trace"]["request"]["order"] = "other"
            elif change == "sign":
                evidence["state"] ^= 2
            else:
                claim["fresh"].clear()
            with self.assertRaises(ValueError, msg=change):
                check_rows(job, header, rows)

    def test_reasons_need_changed_subset_at_same_price(self):
        job, records = case("ns-8969f04d6f268d67")
        for change in ("absent", "wrong", "unchanged"):
            header, *rows = deepcopy(records)
            last = rows[-1]
            if change == "absent":
                last.pop("subset")
            elif change == "wrong":
                last["subset"][2] += 1
            else:
                last["subset"] = last["point"]
            with self.assertRaises(ValueError):
                check_rows(job, header, rows)

    def test_unsat_rechecked_from_truth_table_without_solver(self):
        job, _ = case("ns-9bc47e8ceaaf3d63")
        _, rows, checked = check(job, RUN / filename(job))
        rows[0] = dict(name="violation", status="unsat")
        with self.assertRaisesRegex(ValueError, "false absence"):
            grade.exhaustive(job, "restriction", rows, checked)

    def test_unknown_timeout_and_replay_drift(self):
        job, records = case("shipping-0")
        for status, reason in (("unknown", "canceled"), ("solver_timeout", "timeout")):
            first = dict(name="violation", status=status, reason=reason, elapsed_ns=1, work=1)
            check_rows(job, records[0], [first], partial=True)
            with self.assertRaisesRegex(ValueError, "solver reason"):
                check_rows(job, records[0], [dict(first, reason="timeout" if status == "unknown"
                                                  else "canceled")], partial=True)
        entry = next(grade.lines(RUN / "attempts.jsonl"))
        _, rows, _ = check(next(assignments()), RUN / entry["file"])
        entry["check"]["checks"][0]["status"] = "unknown"
        with self.assertRaisesRegex(ValueError, "replay status"):
            grade.check_attempt(entry, rows)

    def test_timeout_preserves_confirmed_witness_never_preservation(self):
        for name, detected in (("ns-9bc47e8ceaaf3d63", 1), ("ns-47dc91280a86bb39", 0)):
            job, records = case(name)
            entry = next(r for r in grade.lines(RUN / "attempts.jsonl") if r["id"] == name)
            with TemporaryDirectory() as root:
                dest = Path(root)
                (dest / "environment.json").write_bytes((RUN / "environment.json").read_bytes())
                path = dest / filename(job)
                path.write_text("".join(encode(r) + "\n" for r in records[:2]) + '{"unfinished"')
                entry.update(status="timeout", stopped="producer", total_ns=12_000_000_001,
                             evidence_bytes=path.stat().st_size)
                with patch.object(grade, "assignments", return_value=[job]), \
                     patch.object(grade, "lines", return_value=[entry]), \
                     patch.object(grade, "shipping_reference", return_value={}):
                    group = grade.summarize(dest)["totals"]["discovery"]
                self.assertEqual((group["timeout"], group["complete"], group["preserved_on_grid"]),
                                 (1, 0, 0))
                self.assertEqual((group["partial_detections"], group["misses"], group["inconclusive"]),
                                 (detected, 0, 1 - detected))

    def test_later_confirmed_gain_can_disprove_restriction(self):
        job, records = case("shipping-1")
        records[2] = dict(records[1], name="gain")
        records[1] = dict(name="violation", status="solver_timeout", reason="canceled",
                          elapsed_ns=2_000_000_000, work=100)
        with TemporaryDirectory() as root:
            path = Path(root) / filename(job)
            path.write_text("".join(encode(r) + "\n" for r in records[:3]))
            entry = dict(file=path.name, evidence_bytes=path.stat().st_size, status="timeout")
            score = grade.partial(job, path.parent, entry, "shipping")
            self.assertEqual(score, dict(questions=2, confirmations=1, detected=True))
            records[1]["elapsed_ns"] = 1
            with self.assertRaisesRegex(ValueError, "solver reason"):
                check_rows(job, records[0], records[1:3], partial=True)

    def test_solver_stop_must_match_the_actual_calls(self):
        job = next(assignments())
        entry = next(grade.lines(RUN / "attempts.jsonl"))
        _, rows, _ = check(job, RUN / entry["file"])
        for status, reason in (("unknown", "canceled"), ("solver_timeout", "timeout")):
            altered = dict(entry, status=status, stopped="check")
            with self.assertRaisesRegex(ValueError, "solver outcome"):
                grade.partial(job, RUN, altered, "approval")
            # A genuine stop on replay keeps only the completed prefix.
            first = dict(entry["check"]["checks"][0], status=status, reason=reason)
            altered["check"] = dict(status=status, checks=[first])
            grade.check_attempt(altered, rows)
            # An unknown in the producer skips only that question on replay.
            changed = [dict(rows[0], status=status, reason=reason)] + rows[1:]
            altered["check"] = dict(status=status, checks=entry["check"]["checks"][1:])
            grade.check_attempt(altered, changed)


if __name__ == "__main__":
    unittest.main()
