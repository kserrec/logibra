"""Unassigned graph and real canonical proofs for testing the independent checker."""

from copy import deepcopy
from datetime import date
from pathlib import Path
import sys
import unittest

from check_external import examine, replayer
from external_cases import alter_wire
from logibra_bridge import driver, translations
from policy_map import Row, START
from review_native import Expected
from review_source import Rejected, Review, Unsupported, decode, encode
from zen_graph import Source, document


SUPPORT, REPLAY = map(lambda p: Path(p).resolve(), (sys.argv.pop(1), sys.argv.pop(1)))
INTENT = "complete_review"


def fixture():
    end = date(2026, 1, 1)
    flags = list("abcdef")

    def row(i, need, result, floor=0):
        return Row(f"R{i}", str(i), (need,), result, floor, 10001, START, end)

    stages = ((row(1, "a", "first.support"), row(2, "b", "first.support"),
               row(4, "f", "final.opposition", 5001)),
              (row(3, "first.support", "final.support"),))
    graph = document(Source("sample", frozenset(flags), stages, end))
    domain = dict(id="sample", flags=flags, fixed=[], days=["2025-07-01"], prices=[5000],
                  question="final", contract=INTENT)
    job = dict(method="logibra", task="review", domain=domain, sources=[dict(version="sample", graph=graph)])
    request = dict(order="sample-3", version="sample", day="2025-07-01", cents=5000,
                   reports={f: f in "ab" for f in flags})
    return job, request


class ExternalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        job, req = fixture()
        adapter, = translations(job)
        query, _ = adapter.translate(req)
        with driver(SUPPORT) as issue:
            _, wire = issue(query)
        cls.record = dict(side=0, versions=["sample"], assignment=adapter.context[0],
                          point=["sample-3", "2025-07-01", 5000, 3], mapping=adapter.key,
                          claim=dict(rows=["R1", "R2", "R3"], state=1, permit=True,
                                     reasons=[[1, 2], []], add=[[], []], withdraw=[[3], []], reverse=[3]),
                          wire=wire.decode())

    def setUp(self):
        self.job, self.request = fixture()
        self.item = deepcopy(self.record)
        self.reader = Review(self.job, 0, INTENT)
        self.proof = Expected(self.reader)
        self.query = self.proof.query(self.request)
        self.point = self.reader.coordinate(self.request)

    def test_independent_expected_and_embedded(self):
        with replayer(REPLAY) as replay:
            result = examine(self.reader, self.proof, replay, self.request, self.item, True)
            self.assertEqual([result["business"], result["proof"]], ["accepted"] * 2)
            self.assertEqual([v["status"] for v in result["replay"].values()], ["accepted"] * 2)
            self.assertEqual(replay(dict(self.query, goal="±o*+D1"), self.item["wire"], True)
                             ["expected"]["status"], "different_request")
            for out in replay(self.query, self.item["wire"], True, limit=1).values():
                self.assertEqual(out["status"], "resource_limit")

    def test_typed_forgery_keeps_request(self):
        with replayer(REPLAY) as replay:
            for case, layer in (("binding", "binding"), ("sign", "sign"), ("uncited", "applications")):
                with self.subTest(case=case):
                    wire = alter_wire(self.item["wire"], case)
                    with self.assertRaisesRegex(Rejected, layer):
                        self.proof.verify(dict(self.item, wire=wire), self.query, 3)
                    self.assertEqual([r["status"] for r in replay(self.query, wire, True).values()],
                                     ["invalid", "invalid"])

    def test_occurrence_numbers_include_declarations(self):
        data = decode(self.item["wire"])
        entries = data["evidence"][1]["evidence"]["inputs"]
        for index in (0, len(self.proof.declarations), len(entries) - 1):
            original = entries[index]["id"]
            entries[index]["id"] = original + 1
            with self.assertRaisesRegex(Rejected, "occurrence"):
                self.proof.verify(dict(self.item, wire=encode(data)), self.query, 3)
            entries[index]["id"] = original

    def test_parent_must_supply_the_named_condition(self):
        data = decode(self.item["wire"])
        parent = data["evidence"][1]["evidence"]["steps"][-1]["reason"][1]["parents"][0]
        for ref in (1, True, 0, 7):
            parent[1] = ref
            with self.assertRaisesRegex(Rejected, "dependency"):
                self.proof.verify(dict(self.item, wire=encode(data)), self.query, 3)

    def test_full_translation_including_inactive_row(self):
        table = self.job["sources"][0]["graph"]["nodes"][1]["content"]
        table["rules"][2]["min_cents"] = ">= 6000"
        other = Review(self.job, 0, INTENT)
        self.assertEqual(other.states, self.reader.states)
        with self.assertRaisesRegex(Rejected, "assignment"):
            other.check(self.item, self.point)
        with self.assertRaisesRegex(Rejected, "translation"):
            Expected(other).verify(self.item, Expected(other).query(self.request), 3)
        table["inputs"][0]["field"] = "order"
        with self.assertRaises(Unsupported):
            Review(self.job, 0, INTENT)

    def test_valid_proof_for_wrong_unused_condition_with_same_order_tag(self):
        # Only A supplies First. Swap the unused B condition for absent C.
        request = dict(self.request, reports=dict(self.request["reports"], b=False))
        expected = self.proof.query(request)
        altered = deepcopy(expected)
        altered["rules"][1]["body"] = ["±?x+F2"]
        with driver(SUPPORT) as issue:
            original, _ = issue(expected)
            changed, wire = issue(altered)
        self.assertEqual(original["applications"], changed["applications"])
        self.assertEqual(original["state"], changed["state"])
        self.assertEqual(decode(wire)["request"][1]["source"], expected["source"])
        with replayer(REPLAY) as replay:
            results = replay(expected, wire.decode(), True)
            self.assertEqual(results["embedded"]["status"], "accepted")
            self.assertEqual(results["expected"]["status"], "different_request")
        with self.assertRaisesRegex(Rejected, "translation"):
            self.proof.verify(dict(self.item, wire=wire.decode()), expected, 1)

    def test_raw_binding_and_metadata(self):
        for key, value in (("version", "other"), ("day", "2025-07-02"), ("cents", 5001),
                           ("reports", dict(self.request["reports"], a=1))):
            with self.assertRaises(ValueError):
                self.reader.coordinate(dict(self.request, **{key: value}))
        with self.assertRaises(Unsupported):
            Review(self.job, 0, "answer_only")
        self.job["domain"]["contract"] = "another_intent"
        with self.assertRaises(Unsupported):
            Review(self.job, 0, INTENT)
        self.item["mapping"]["locations"]["R4"][1] = 0
        with self.assertRaisesRegex(Rejected, "source map"):
            self.proof.verify(self.item, self.query, 3)

    def test_unchanged_state_with_wrong_explanation(self):
        for key, altered in (("rows", ["R2", "R3"]), ("reasons", [[2], []]),
                             ("withdraw", [[1], []]), ("reverse", []), ("add", [[], [32]]),
                             ("permit", 1), ("state", True)):
            with self.assertRaises(Rejected):
                self.reader.check(dict(self.item, claim=dict(self.item["claim"], **{key: altered})), self.point)
        with self.assertRaisesRegex(Rejected, "dependency"):
            self.reader.check(dict(self.item, claim=dict(self.item["claim"], rows=["R3"])), self.point)

    def test_exact_price_and_fixed_objection(self):
        self.job["domain"]["prices"] = [5001]
        other = Review(self.job, 0, INTENT)
        self.assertEqual(other.states[35], 3)
        self.assertTrue(all(other.states[i] & 2 for i in range(32, 64)))

    def test_duplicate_fields(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            decode('{"state":0,"state":1}')


if __name__ == "__main__":
    unittest.main()
