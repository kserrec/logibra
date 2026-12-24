"""Negative controls for the offline projection and observation checks."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import receipts
import verify
from fixtures import fixtures


class RecordedChecks(unittest.TestCase):
    def setUp(self):
        self.doc = next(c["after"] for c in fixtures() if c["name"]=="shipping/exception")
        self.row = verify.load("trust")["exception"]["after"]
        self.point = dict(amount=5000, member=False, promo=True, approved=False)
        self.assertEqual(receipts.inspect(self.doc, self.point, self.row), 3)

    def test_signs(self):
        # Keep IDs, state and the number of supports. Swap which rule explains each sign.
        wire = json.loads(self.row["logibra"]["wire"])
        for step in wire["evidence"][1]["evidence"]["steps"]:
            if step["reason"][0] == "Applied":
                reason = step["reason"][1]
                reason["rule_id"] = 3 - reason["rule_id"]
        self.row["logibra"]["wire"] = json.dumps(wire)
        with self.assertRaises(ValueError):
            receipts.inspect(self.doc, self.point, self.row)

    def test_zen_effects(self):
        zen = self.row["zen"]["value"]
        for hits in (zen["result"], zen["trace"]["out"]["input"], zen["trace"]["t"]["output"]):
            hits[0]["effect"], hits[1]["effect"] = hits[1]["effect"], hits[0]["effect"]
        with self.assertRaises(ValueError):
            receipts.inspect(self.doc, self.point, self.row)

    def test_artifact(self):
        for path, new in (
            (("zen","value","trace","t","input","amount"), 5001),
            (("zen","value","trace","t","traceData",1,"rule","_id"), "r1"),
            (("z3","value","model","amount"), "4000"),
            (("reasons",1,"failed"), ["promo"]),
            (("python","value","point","member"), 0),
        ):
            row = deepcopy(self.row)
            target = row
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = new
            with self.subTest(path=path), self.assertRaises(ValueError):
                receipts.inspect(self.doc, self.point, row)

    def test_coverage(self):
        runs = verify.load("policies")
        runs["cases"][0]["arms"]["Hypothesis"]["examined"] = 0
        with patch.object(verify, "load", return_value=runs), self.assertRaises(ValueError):
            verify.policies()
        scale = verify.load("scale")
        series = next(r for r in scale["series"] if r["series"]=="people" and r["n"]==64)
        series["samples"][0]["answer_count"] = 64
        with patch.object(verify, "load", return_value=scale), self.assertRaises(ValueError):
            verify.scales()


if __name__ == "__main__":
    unittest.main()
