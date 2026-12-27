"""Unassigned controls. Exercise the collectors without observing assigned outcomes."""

from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from collect_graphs import ROW, attempt
from graph_cases import FAMILIES, SIZES, cases, graph
from graph_methods import index, propagate, translate
from graph_receipts import check, native_receipt
from graph_reference import closure
from logibra_bridge import Stopped, digest, driver
from zen_graph import decode


def sample():
    return dict(id="control", names=4, edges=[[0, 1], [1, 2], [2, 1], [0, 2]],
                reports=[["A", 3, 0, 1], ["B", 3, 0, 1], ["C", 3, 2, 2]],
                flags=["Flag0", "Flag1"])


def python_record(g):
    return dict(propagate(g, index(g)), request=digest(g))


class TestGraphs(unittest.TestCase):
    def test_schedule_and_matched_graphs(self):
        inputs = cases()
        self.assertEqual(len(inputs), 35)
        self.assertEqual(len({item["order"] for item in inputs}), 35)
        self.assertEqual({(c["family"], c["size"]) for c in inputs},
                         {(f, n) for f in FAMILIES for n in SIZES})
        for n in SIZES:
            branch, shared = graph("branch", n), graph("shared", n)
            self.assertEqual(branch["names"], shared["names"])
            self.assertEqual(branch["edges"][:n], shared["edges"][:n])
            self.assertEqual(len(branch["edges"]), len(shared["edges"]))
            self.assertEqual({b for _, b in shared["edges"][n:]}, {n+1})
            self.assertEqual(len({b for _, b in branch["edges"][n:]}), n)
            started, empty = graph("started", n), graph("empty", n)
            self.assertEqual(started["reports"], [["R0", 0, 0, 1]])
            self.assertEqual(dict(started, id=empty["id"], reports=[]), empty)
            duplicate = graph("duplicates", n)
            self.assertEqual(len({r[0] for r in duplicate["reports"]}), 2*n+1)
            self.assertEqual(len(graph("irrelevant", n)["flags"]), n)

    def test_off_axis_example(self):
        g = sample()
        expected = dict(table=["0000", "0000", "0000", "1330"],
                        applications=[[0, 3, 1], [1, 3, 1], [1, 3, 2],
                                      [2, 3, 1], [2, 3, 2], [3, 3, 1]])
        self.assertEqual(closure(g), expected)
        record = python_record(g)
        check(g, record)
        for key, value in expected.items():
            self.assertEqual(record[key], value)

    def test_complete_but_unfounded_cycle(self):
        g = dict(sample(), reports=[])
        record = python_record(g)
        record.update(facts=[[3, 1, 1], [3, 2, 1]], applications=[[1, 3, 1], [2, 3, 1]])
        record["table"][3] = "0110"
        with self.assertRaisesRegex(ValueError, "unfounded"):
            check(g, record)

    def test_native_empty_and_opposed_cycles(self):
        with driver(EXE) as call:
            for starts, row in (([], "0000"), ([["D", 3, 2, 2]], "0220")):
                g = dict(sample(), reports=starts)
                query = translate(g)
                _, wire = call(query)
                call(query, wire)
                receipt = native_receipt(g, wire)
                check(g, receipt)
                self.assertEqual(receipt["table"], ["0000"] * 3 + [row])
                self.assertEqual(receipt["table"], closure(g)["table"])

    def test_certificate_coverage(self):
        g = sample()
        original = python_record(g)
        for key in ("facts", "applications", "reports", "flags", "table"):
            record = deepcopy(original)
            record[key].pop()
            with self.subTest(key=key), self.assertRaises(ValueError):
                check(g, record)
        with self.assertRaisesRegex(ValueError, "different graph"):
            check(dict(g, edges=list(reversed(g["edges"]))), original)
        with self.assertRaises(ValueError):
            check(g, dict(original, facts=[[False, 1, 1]]))

    def test_native_proof_and_external_request(self):
        g = sample()
        query = translate(g)
        with driver(EXE) as call:
            _, wire = call(query)
        with driver(EXE) as call:
            call(query, wire)
            proof = native_receipt(g, wire)
            check(g, proof)
            self.assertEqual(proof["applications"], closure(g)["applications"])
            self.assertEqual(proof["table"], closure(g)["table"])
            for altered in (dict(query, columns=["?issuer"]),
                            translate(dict(g, reports=g["reports"][1:])),
                            translate(dict(g, id="another"))):
                with self.assertRaises(Stopped) as caught:
                    call(altered, wire)
                self.assertEqual(caught.exception.report["failure"], "different_request")
            for old, new in ((b'"assignment":3', b'"assignment":2'),
                             (b'"positive":false', b'"positive":true')):
                changed = wire.replace(old, new, 1)
                self.assertNotEqual(changed, wire)
                with self.assertRaises(Stopped) as caught:
                    call(query, changed)
                self.assertEqual(caught.exception.report["failure"], "invalid")
            with self.assertRaises(Stopped) as refused:
                call(dict(query, limit=5))
            self.assertEqual(refused.exception.status, "work_refusal")

    def test_cold_workers(self):
        with TemporaryDirectory() as tmp:
            for method, children in (("python", 2), ("logibra", 4)):
                r = attempt(method, sample(), Path(tmp), EXE, ROW)
                self.assertEqual(r["status"], "complete", r)
                self.assertEqual(r["children"], children)
                self.assertTrue(r["check"]["verify_ns"])
                data = decode((Path(tmp) / r["file"]).read_bytes())
                self.assertTrue(data)
                self.assertEqual(attempt(method, sample(), Path(tmp), EXE, 0)["status"], "unattempted")


if __name__ == "__main__":
    EXE = Path(sys.argv.pop()).resolve()
    unittest.main()
