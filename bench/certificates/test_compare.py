"""Cross-check the experiment's coverage and accounting without trusting its totals."""

from collections import Counter
import json
from pathlib import Path
import unittest

import compare
import controls
import ordinary


class Comparison(unittest.TestCase):
    def test_paths_and_coverage(self):
        seen = set()
        sizes = Counter()
        for mask, q in compare.fixtures():
            root, edges = q["entry"], q["edges"]
            bits = sum(1 << (3 * (ord(a) - 65) + ord(b) - 65) for a, b in edges)
            self.assertEqual(mask, bits)
            seen.add((root, tuple(edges)))
            # With three vertices every reachable target is within two steps.
            one = {b for a, b in edges if a == root}
            reached = {root} | one | {b for a, b in edges if a in one}
            self.assertEqual(set(compare.simple_paths(q)), reached)
            sizes[len(reached)] += 1
        self.assertEqual(len(seen), 512 * 3)
        self.assertEqual(sizes, {1: 384, 2: 384, 3: 768})

    def test_proof_space(self):
        for root in "ABC":
            total = 0
            answers = ["".join(compare.subset("ABC", i)) for i in range(8)]
            self.assertEqual(set(answers), {"", "A", "B", "C", "AB", "AC", "BC", "ABC"})
            for answer in answers:
                records = [tuple(rows) for rows in compare.assignments(root, answer)]
                self.assertEqual(len(records), len(set(records)))
                expected = (2 * len(answer)) ** (len(answer) - 1) if root in answer else 1
                self.assertEqual(len(records), expected)
                for rows in records:
                    self.assertEqual(len(rows), len(answer))
                    for v, (p, rank) in zip(answer, rows):
                        if v == root:
                            self.assertEqual((p, rank), (None, 0))
                        else:
                            self.assertIn(p, answer)
                            self.assertIn(rank, (1, 2))
                total += expected
            self.assertEqual(total, 49)

    def test_saved_counts(self):
        result = json.loads(Path(__file__).with_name("results.json").read_bytes())
        # Per entry, 128 graphs have only the entry, 128 have one other
        # vertex (two ranks). Two direct children need two fixed edges
        # with four rank pairs. Each of two chains needs two fixed edges
        # with one rank pair. The remaining seven edge bits are free.
        valid = 3 * (128 + 128 * 2 + (4 + 2) * 2**7)
        self.assertEqual(result["parent"]["records"], {"accepted": valid, "rejected": 75264 - valid})
        self.assertEqual(result["direct"]["records"], {"accepted": 1536, "rejected": 10752})
        for mode, data in result.items():
            self.assertFalse(data["discrepancies"])
            self.assertEqual(data["roundtrips"], {"accepted": 1536})
            self.assertEqual(data["sets"], result["direct"]["records"])
            hist = data["record_size_histogram"]
            self.assertEqual(sum(hist.values()), 1536)
            for phase in ("build", "check"):
                work = data[phase]
                self.assertEqual(work["record_bytes"], sum(int(k) * v for k, v in hist.items()))
                self.assertEqual(work["scan"], 9 * 3 * 256)
                self.assertEqual(work["visit"], 384 + 384 * 2 + 768 * 3)
                self.assertEqual(work["answer"], work["visit"])
                # A vertex's own outgoing edges cannot affect its reachability.
                follows = phase == "build" or mode == "direct"
                self.assertEqual(work.get("edge", 0), work["visit"] * 3 // 2 if follows else 0)

    def test_distinct_requests_at_fixed_answer(self):
        original = ordinary.encode(controls.ORIGINAL)
        edited = ordinary.encode(controls.EDIT)
        for mode in compare.MODES:
            wire = ordinary.build(edited, mode, ordinary.Work())
            self.assertEqual(ordinary.check(edited, wire, mode, ordinary.Work()), "accepted")
            with self.assertRaisesRegex(ordinary.Stop, "^different_request$"):
                ordinary.check(original, wire, mode, ordinary.Work())

    def test_real_edge_from_unlisted_parent(self):
        # X and Y can call a reachable procedure without being reachable.
        for outside in "XY":
            for target in "BC":
                with self.subTest(edge=outside + target):
                    edges = sorted(controls.ORIGINAL["edges"] + [outside + target])
                    graph = dict(controls.ORIGINAL, edges=edges)
                    request = ordinary.encode(graph)
                    for source, expected in (("A", "accepted"), (outside, "rejected")):
                        rows = list(controls.SHORT)
                        rows["ABC".index(target)] = [source, 2]
                        data = ordinary.encode([graph, "ABC", rows])
                        self.assertEqual(ordinary.check(request, data, "parent", ordinary.Work()),
                                         expected)

    def test_reject_invalid_trusted_graph_before_use(self):
        for changes in (dict(edges=["AZ"]), dict(edges=["AB", "AB"]),
                        dict(entry=""), dict(vertices="ABCXYZ"), dict(version=True)):
            invalid = ordinary.encode(dict(controls.ORIGINAL, **changes))
            for mode in compare.MODES:
                with self.assertRaisesRegex(ordinary.Stop, "^malformed$"):
                    ordinary.build(invalid, mode, ordinary.Work())
                with self.assertRaisesRegex(ordinary.Stop, "^malformed$"):
                    ordinary.check(invalid, b"[]", mode, ordinary.Work())

    def test_exact_budget_at_last_unit(self):
        request = ordinary.encode(controls.ORIGINAL)
        for mode in compare.MODES:
            wire = ordinary.build(request, mode, ordinary.Work())
            # Six edges, three answers, three visits, four outgoing
            # edges followed only by search. All wire bytes count.
            common = len(request) + len(wire) + 6 + 3 + 3
            for fn, args, n, expected in (
                (ordinary.build, (request, mode), common + 4, wire),
                (ordinary.check, (request, wire, mode), common + (4 if mode == "direct" else 0),
                 "accepted"),
            ):
                with self.assertRaisesRegex(ordinary.Stop, "^limit$"):
                    fn(*args, ordinary.Work(n - 1))
                work = ordinary.Work(n)
                self.assertEqual(fn(*args, work), expected)
                self.assertEqual(work.left, 0)


if __name__ == "__main__":
    unittest.main()
