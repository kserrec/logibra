"""Offline adversarial checks on copies of the sealed comparison."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest

from grade_alternatives import METHODS, costs, raw_match, reconcile, trace_check
from graph_cases import assignments
from zen_graph import decode


class AlternativeScores(unittest.TestCase):
    def test_multiple_edges_under_one_authority(self):
        self.assertEqual(trace_check(TRACE)["paired_exits"], 6)
        for kind in ("authority", "edge", "report"):
            altered = deepcopy(TRACE)
            events = altered["logic"]["trace"]
            i = next(i for i, event in enumerate(events) if "Exit: " + kind + "(" in event)
            events.pop(i)
            with self.subTest(removed=kind), self.assertRaises(ValueError):
                trace_check(altered)

    def test_attempt_identity(self):
        reconcile(ROWS, METHODS)
        for altered in (ROWS[1:], ROWS[::-1], [ROWS[0], ROWS[0], *ROWS[2:]]):
            with self.assertRaises(ValueError):
                reconcile(altered, METHODS)
        for label in ("timeout", "work_refusal", "process_failure"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                reconcile([dict(ROWS[0], status=label), *ROWS[1:]], METHODS)

    def test_engine_rows_match_saved_certificate(self):
        schedule = list(assignments(METHODS))
        for i, row in enumerate(ROWS):
            if row["id"] != "irrelevant-4":
                continue
            graph = schedule[i][1]
            receipt = decode((RUN / row["file"]).read_bytes())
            for column in range(4):
                raw = deepcopy(row["producer"]["relations"])
                raw[column].pop()
                with self.subTest(method=row["method"], column=column), self.assertRaises(ValueError):
                    raw_match(graph, raw, receipt)

    def test_costs_retain_stops_without_inventing_stage_timings(self):
        complete = ROWS[0]
        stopped = dict(status="timeout", total_ns=12_000_000_000, children=1, source_bytes=80)
        omitted = dict(status="unattempted", children=0, source_bytes=80)
        for rows in ([complete, stopped, omitted], [stopped, omitted, complete]):
            measured = costs(rows)
            self.assertEqual(measured["children"], complete["children"] + 1)
            self.assertEqual(measured["producer"], costs([complete])["producer"])
            self.assertEqual(measured["median_ns"], (12_000_000_000 + complete["total_ns"]) / 2)
        self.assertNotIn("producer", costs([stopped]))
        self.assertIsNone(costs([omitted])["median_ns"])


if __name__ == "__main__":
    RUN = Path(sys.argv.pop())
    ROWS = [decode(line) for line in (RUN / "attempts.jsonl").read_bytes().splitlines()]
    TRACE = decode((RUN / "trace.json").read_bytes())
    unittest.main()
