"""Unassigned proof and application controls for the offline extractor."""

from copy import deepcopy
from itertools import product
from pathlib import Path
import sys
from types import SimpleNamespace as Row
import unittest

from graph_methods import index, propagate, translate
from graph_receipts import native_receipt
from logibra_bridge import digest, driver
from reason_graphs import explain, links
from reason_tables import diagnosis, native
from reasons import cited_proofs, readings, reconstruct
from zen_graph import decode


class ReasonTests(unittest.TestCase):
    def test_shared_conjunction_late_and_redundant(self):
        seeds = [("a", 1), ("b", 2), ("c", 4), ("fixed", 0)]
        rules = [("x", ["a", "b"]), ("x", ["a"]), ("y", ["a"]), ("y", ["c"]),
                 ("goal", ["x", "y", "fixed"]), ("mid", ["b"]), ("x", ["mid"])]
        first, all_sets = reconstruct(seeds, rules)
        self.assertEqual(first["goal"], 3)
        self.assertEqual(all_sets["goal"], [1, 6])
        self.assertEqual(reconstruct(seeds, rules[::-1])[1], all_sets)

    def test_saturation_by_independent_subsets(self):
        # Include self-support, shared premises, circular alternatives and both signs.
        rules = [("x", ["y"]), ("y", ["x"]), ("x", ["b"]), ("y", ["a"]),
                 ("yes", ["x", "y"]), ("no", ["a", "b"]), ("never", ["never"])]
        for a, b in product((False, True), repeat=2):
            seeds = [("a", 1)] * a + [("b", 2)] * b
            _, result = reconstruct(seeds, rules)
            self.assertEqual(result.get("yes", []), [1]*a + [2]*b)
            self.assertEqual(result.get("no", []), [3] if a and b else [])
            self.assertNotIn("never", result)

    def test_empty_set_is_a_reason(self):
        solved = reconstruct([("a", 4)], [("x", ["a"]), ("x", []), ("y", ["x"])])
        self.assertEqual(readings(solved, ["y", "missing"]), dict(one=[[4], []], full=[[0], []]))

    def test_budget_withholds_answer(self):
        with self.assertRaises(OverflowError):
            reconstruct([("a", 1), ("a", 2)], [("x", ["a"])], limit=1)

    def test_wrong_and_circular_proof_ids(self):
        literal = dict(symbol=["Class", "X"], positive=True)
        steps = [dict(id=1, reason=["Written", {}], conclusion=literal),
                 dict(id=2, reason=["Applied", dict(parents=[[literal, 1]])], conclusion=literal)]
        for parent in (0, 2, True, 3):
            altered = deepcopy(steps)
            altered[1]["reason"][1]["parents"][0][1] = parent
            with self.assertRaisesRegex(ValueError, "parent"):
                cited_proofs(altered, lambda _: 1)
        roots = cited_proofs(steps, lambda _: 1)
        with self.assertRaisesRegex(ValueError, "signed root"):
            roots(dict(question=literal, support=[], opposition=[2]))

    def test_blocked_routes_and_bounds(self):
        table = {key: Row(id=key, conclusion=head, needs=set(needs), bounds=guards)
                 for key, head, needs, guards in [
                     ("A", "x.support", ["p", "q"], [("cents", ">=", 70)]),
                     ("B", "x.support", ["r"], []), ("C", "y.support", ["x.support"], []),
                     ("D", "other.support", ["r"], [])]}
        blocked, _ = diagnosis(table, dict(reports=dict(p=True), cents=69), [], ["y.support"])
        self.assertEqual(blocked, {"A": ["q", "cents >= 70"], "B": ["r"], "C": ["x.support"]})

    def test_native_single_parent_and_all_rules(self):
        # Two independent reports supply an intermediate. Only one goal application.
        source = "@term Mid\n@term Goal\n±o*+Here\n±o*+A\n±o*+B"
        query = dict(source=source, goal="±o*+Goal",
                     rules=[dict(body=["±?x+" + x], head="±?x+" + y)
                            for x, y in (("A", "Mid"), ("B", "Mid"), ("Mid", "Goal"))])
        mapping = dict(reports=dict(a="A", b="B"), decisions=dict(x="Mid", y="Goal"))
        rows = [Row(id=k, needs={x}, conclusion=y) for k, x, y in [
            ("R", "a", "x.support"), ("S", "b", "x.support"), ("T", "x.support", "y.support")]]
        with driver(SUPPORT) as call:
            _, wire = call(query)
            call(query, wire)
        data = native(wire, mapping, {"a": 1, "b": 2}, rows, ["R", "S", "T"],
                      ["y.support", "y.opposition"])
        self.assertEqual(data, dict(one=[[2], []], cited=[[2], []], full=[[1, 2], []]))

    def test_real_duplicate_starts_and_return_edge(self):
        g = dict(names=3, flags=[], id="sample", edges=[[0, 1], [1, 0]],
                 reports=[["a", 2, 0, 1], ["b", 2, 0, 1], ["c", 2, 0, 2]])
        with driver(GRAPH) as call:
            _, wire = call(translate(g))
        compact = dict(propagate(g, index(g)), request=digest(g))
        expected = [[1, 2], [4]]
        a = explain(g, native_receipt(g, wire), links(g, wire))
        b = explain(g, compact)
        for record in (a, b):
            self.assertEqual(record["applications"], 4)
            self.assertEqual([p[2]["full"] for p in record["pairs"]], [expected, expected])
        self.assertEqual(a["pairs"][1][2]["cited"], [[2], [4]])


if __name__ == "__main__":
    GRAPH = Path(sys.argv.pop()).resolve()
    SUPPORT = Path(sys.argv.pop()).resolve()
    unittest.main()
