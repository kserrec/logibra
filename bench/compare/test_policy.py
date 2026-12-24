import unittest
from copy import deepcopy

from fixtures import document, fixtures, inputs
from policy import differential, unsupported
from rules import (Unsupported, execute, native, partition, python_rows, source,
                   translate, validate)


class TranslationTests(unittest.TestCase):
    def test_unsupported(self):
        case = next(fixtures())
        self.assertEqual(len(unsupported(case["after"])), 11)
        for point in ({}, dict(amount=50, member=None, promo=True, approved=False)):
            with self.assertRaises(Unsupported):
                validate(point)
        for change in ("duplicate", "other node", "expression"):
            bad = deepcopy(case["after"])
            rows = bad["nodes"][1]["content"]["rules"]
            if change == "duplicate":
                rows[1]["_id"] = rows[0]["_id"]
            elif change == "other node":
                bad["nodes"].append(bad["nodes"][0])
            else:
                rows[0]["effect"] = "customer.price"
            with self.assertRaises(Unsupported):
                translate(bad)

    def test_upper_bound_and_effects(self):
        doc = document([("deny", dict(max=5000)), ("allow", dict(member=True))])
        table, engine = translate(doc), source(doc)
        points = partition([table], adjacent=True)
        for p, (reply, _) in zip(points, native([table, table], points), strict=True):
            expected = int(p["member"]) + 2 * (p["amount"] < 5000)
            self.assertEqual(reply[0], expected)
            self.assertEqual(reply, execute(engine, p))
            self.assertEqual(reply, python_rows(table, p))

    def test_wrong_translation(self):
        case = next(fixtures())
        engines = [source(case[k]) for k in ("before", "after")]
        for error in (dict(min=4999), dict(promo=False), dict(effect="deny")):
            tables = [translate(case[k]) for k in ("before", "after")]
            tables[1][0].update(error)
            with self.subTest(error=error), self.assertRaises(ValueError):
                differential(case, tables, engines)

    def test_source_oracle(self):
        for case in fixtures():
            tables = [translate(case[k]) for k in ("before", "after")]
            engines = [source(case[k]) for k in ("before", "after")]
            self.assertGreater(differential(case, tables, engines), 0)


if __name__ == "__main__":
    unittest.main()
