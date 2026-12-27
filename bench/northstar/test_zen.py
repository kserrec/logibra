"""Offline controls against the actual ZEN graphs and trace records."""

from copy import deepcopy
from itertools import islice
from pathlib import Path
import unittest

from check_zen import check_population, check_record, expected_cases
from zen_graph import UnsupportedGraph, checked_document, decode, encode, source


RUN = Path(__file__).parent / "zen_run"


def rows(response, stage):
    return [hit["row"] for hit in response["result"][stage]]


class January(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = source("2025-01")
        cls.graph = checked_document(cls.model, (RUN / "2025-01.json").read_bytes())
        cls.expected = next(expected_cases(cls.model.version))
        with (RUN / "2025-01.jsonl").open() as stream:
            cls.first, cls.second = list(islice(stream, 2))

    def test_reject_other_graph_semantics(self):
        for edit in ({"hitPolicy": "first"}, {"defaultValue": False},
                     {"passThrough": False}, {"outputPath": "hits2"}):
            graph = deepcopy(self.graph)
            graph["nodes"][1]["content"].update(edit)
            with self.subTest(edit=edit), self.assertRaises(UnsupportedGraph):
                checked_document(self.model, encode(graph))
        for label in ("convert", "expression", "unused row", "duplicate", "cycle"):
            graph = deepcopy(self.graph)
            first = graph["nodes"][1]["content"]
            if label == "convert":
                first["inputs"][0]["field"] = "number(cents)"
            elif label == "expression":
                first["rules"][0]["result"] = "reports.signed_contract"
            elif label == "unused row":
                next(r for r in first["rules"] if r["_id"] == "SA02")["framework_calloff"] = ""
            elif label == "duplicate":
                first["rules"][1]["_id"] = first["rules"][0]["_id"]
            else:
                graph["edges"][-1]["targetId"] = "hits1"
            with self.subTest(label=label), self.assertRaises(UnsupportedGraph):
                checked_document(self.model, encode(graph))

    def test_no_coercion_or_implicit_inputs(self):
        request = self.expected[0]
        self.assertEqual(self.model.point(request)["day_number"], 739266)
        for field, values in (("day", ["2024-12-31", "2025-02-01", "2025-02-02", "20250115", 15]),
                              ("cents", [-1, 10001, True, "6500", 6500.0]),
                              ("version", ["original", "2025-02"])):
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.model.point({**request, field: value})
        for value in (0, None, "false"):
            with self.assertRaises(ValueError):
                self.model.point(dict(request, reports=dict(request["reports"], manual_hold=value)))
        missing = deepcopy(request)
        del missing["reports"]["manual_hold"]
        for invalid in (missing, dict(request, hits1=[]), dict(request, day_number=1)):
            with self.assertRaises(ValueError):
                self.model.point(invalid)
        with self.assertRaises(ValueError):
            decode('{"order":"NS-1042","order":"other"}')

    def test_alternatives_and_propagated_objection(self):
        entry = decode(self.first)
        fired, states = check_record(self.model, self.graph, entry, *self.expected)
        self.assertEqual(len(fired), 30)
        self.assertEqual(states["dispatch"], "both")
        self.assertEqual(states["replenishment"], "support-only")
        response = entry["response"]
        self.assertIn("FI01", rows(response, "hits1"))
        self.assertIn("FI02", rows(response, "hits2"))
        self.assertIn("SH14", rows(response, "hits5"))
        self.assertEqual(rows(response, "hits6"), ["MA15"])
        inputs = self.graph["nodes"][4]["content"]["inputs"]
        field = next(c["field"] for c in inputs if c["id"] == "credit.support")
        self.assertEqual(field, "some(hits1, #.result == 'credit.support') or "
                                "some(hits2, #.result == 'credit.support')")

    def test_omitted_alternative_with_consistent_handoffs(self):
        entry = decode(self.first)
        response = entry["response"]
        # Remove FI02 from every copy. FI01 still supports the same payment.
        for node in response["trace"].values():
            for point in (node["input"], node["output"]):
                if point and "hits2" in point:
                    point["hits2"] = [h for h in point["hits2"] if h["row"] != "FI02"]
        details = response["trace"]["hits2"]["traceData"]
        details[:] = [t for t in details if t["rule"]["_id"] != "FI02"]
        response["result"] = response["trace"]["out"]["input"]
        with self.assertRaisesRegex(ValueError, "hits2"):
            check_record(self.model, self.graph, entry, *self.expected)

    def test_reject_changed_trace_fields_and_stops(self):
        for label in ("handoff", "input", "rule", "position", "binding", "result", "stop"):
            entry = decode(self.first)
            response = entry["response"]
            step = response["trace"]["hits1"]["traceData"][0]
            if label == "handoff":
                response["trace"]["hits2"]["input"]["hits1"].pop()
            elif label == "input":
                step["reference_map"]["cents"] = 6499
            elif label == "rule":
                step["rule"]["_id"] = "SA02"
            elif label == "position":
                step["index"] = False  # Must not compare equal to index zero.
            elif label == "binding":
                entry["request"]["order"] = "NS-1043"
            elif label == "result":
                response["result"]["hits6"] = []
            else:
                entry["failure"] = {"kind": "TimeoutError"}
            with self.subTest(label=label), self.assertRaises(ValueError):
                check_record(self.model, self.graph, entry, *self.expected)

    def test_exact_assignments(self):
        for stream in ([self.first], [self.first, self.first], [self.second, self.first]):
            with self.assertRaises(ValueError):
                check_population(self.model, self.graph, stream)

    def test_boundary_hits_from_the_recording(self):
        with (RUN / "2025-01.jsonl").open() as stream:
            records = {r["request"]["order"]: r["response"] for r in map(decode, stream)}
        self.assertEqual(len(records), 62)
        for kind, cutoff, row, expected in (
                ("temporary", 5000, "SA12", [False, True, True]),
                ("temporary", 7501, "MA01", [True, False, False]),
                ("temporary", 8000, "SA12", [True, False, False]),
                ("director", 9001, "MA10", [False, True, True])):
            actual = [row in rows(records[f"{kind}-{cutoff+i}-5"], "hits1") for i in (-1, 0, 1)]
            self.assertEqual(actual, expected, row)
        for cutoff, row in ((10, "MA03"), (21, "MA01"), (25, "MA03"), (26, "MA09")):
            actual = [row in rows(records[f"temporary-4000-{cutoff+i}"], "hits1")
                      for i in (-1, 0, 1)]
            self.assertEqual(actual, [False, True, True] if cutoff == 10 else [True, False, False])


class Dispatch(unittest.TestCase):
    def test_credit_and_promotion_are_different(self):
        for version, mask, credit, decisions in (
                ("original", 31, ["D01", "D02"], ["D03"]),
                ("director", 31, ["D01"], ["D03"]),
                ("bypass", 263, [], ["D06"]),
                ("bypass", 511, ["D01", "D02"], ["D03", "D04", "D05", "D06"])):
            with (RUN / f"{version}.jsonl").open() as stream:
                response = decode(next(islice(stream, mask, None)))["response"]
            self.assertEqual(rows(response, "hits1"), credit)
            self.assertEqual(rows(response, "hits2"), decisions)


if __name__ == "__main__":
    unittest.main()
