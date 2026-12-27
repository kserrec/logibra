"""Negative controls on serialized measurements, without live timing thresholds."""

from io import StringIO
import unittest

from collect_timing import save, UNIT
from grade_timing import accounting, confirm, restore
from timing_cases import scale
from zen_graph import encode


class RecordTests(unittest.TestCase):
    def test_exact_trace_roundtrip(self):
        item = dict(trace=dict(response=dict(nodes={"out": dict(performance="1µs"),
                                                   "in": dict(performance="2µs")},
                                              performance="3µs"), elapsed_ns=123))
        out, seen, calls = StringIO(), set(), []
        for elapsed in (123, 456):
            item["trace"]["elapsed_ns"] = elapsed
            call = {}
            save((encode([item]) + "\n").encode(), call, seen, out)
            calls.append(call)
        self.assertEqual(len(out.getvalue().splitlines()), 1)
        self.assertNotEqual(calls[0]["sha256"], calls[1]["sha256"])
        self.assertEqual(restore(out.getvalue(), calls[1]), [item])
        for damaged in (dict(calls[1], trace_times=calls[0]["trace_times"]),
                        dict(calls[1], trace_times=[]), dict(calls[1], bytes=1)):
            with self.assertRaises(ValueError):
                restore(out.getvalue(), damaged)

    def test_budget_and_stop(self):
        measured = dict(elapsed_ns=UNIT + 1, children=1, peak_kib={"producer": [1000]})
        stop = dict(measured, status="timeout", stderr="")
        self.assertEqual(accounting(stop, UNIT, False), UNIT + 1)
        for wrong in (dict(measured, status="complete"), dict(stop, elapsed_ns=100),
                      dict(stop, children=2), dict(status="unattempted", detail="row cap")):
            with self.assertRaises(ValueError):
                accounting(wrong, UNIT, False)
        with self.assertRaises(ValueError):
            accounting(stop, UNIT, True)

    def test_minimal_is_not_checked(self):
        job = scale("chain", 5)
        unit = dict(method="minimal-python", family="chain", size=5, split="public", mask=1)
        items = [dict(side=i, versions=["original", "edited"],
                      point=["chain-2025-07-01-5000-1", "2025-07-01", 5000, 1],
                      claim=dict(rows=["R1", "R2", "R3", "R4"][:4-i], state=1-i, permit=not i))
                 for i in (0, 1)]
        self.assertEqual(confirm(unit, job, items, None), [])
        with self.assertRaises(KeyError):
            confirm(dict(unit, method="python"), job, items, None)
        items[1]["claim"]["permit"] = True
        with self.assertRaises(ValueError):
            confirm(unit, job, items, None)


if __name__ == "__main__":
    unittest.main()
