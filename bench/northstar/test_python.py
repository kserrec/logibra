"""Offline regression controls for Step 45.7. No optional engines required."""

from copy import deepcopy
import unittest

from baseline_inputs import ROOT, assignments
from check_python import check, check_points
from grade_python import grade
from python_model import Index, edits, read, receipt
from python_search import candidates, events, request
from zen_graph import UnsupportedGraph, decode


RUN = ROOT / "python_run"


def example(task, method, name):
    job = next(j for j in assignments(task) if j["domain"]["id"] == name and j["method"] == method)
    return job, decode((RUN / f"{task}-{method}-{name}.json").read_bytes())


class Evaluation(unittest.TestCase):
    def test_reject_non_collect_and_unused_guard_changes(self):
        source = next(assignments("review"))["sources"][0]
        for field, value in (("hitPolicy", "first"), ("passThrough", False), ("defaultValue", {})):
            bad = deepcopy(source)
            bad["graph"]["nodes"][1]["content"][field] = value
            with self.assertRaises(UnsupportedGraph):
                read(bad)
        bad = deepcopy(source)
        bad["graph"]["nodes"][1]["content"]["inputs"][0]["field"] = "reports.wrong"
        with self.assertRaises(UnsupportedGraph):
            read(bad)
        bad = deepcopy(source)
        rows = bad["graph"]["nodes"][1]["content"]["rules"]
        rows[1]["_id"] = rows[0]["_id"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            read(bad)

    def test_shared_dependency_keeps_alternatives_and_opposition(self):
        job = next(assignments("dispatch"))
        d = job["domain"]
        model = read(job["sources"][0], False, d["flags"])
        index = Index(model)
        rows = {r.id: r for r in index.rows}
        for mask, state, reasons in ((31, 1, [[15, 23], []]), (95, 3, [[15, 23], [64]]),
                                     (0, 0, [[], []]), (192, 2, [[], [64, 128]])):
            req = request(model, d, ["order", None, None, mask])
            hits = index.evaluate(model.point(req))
            item = receipt(rows, hits, d, mask)
            self.assertEqual((item["state"], item["reasons"]), (state, reasons))
            self.assertEqual(item["permit"], state == 1)
            if mask & 31 == 31:
                self.assertEqual(hits[:3], ["D01", "D02", "D03"])

    def test_fixed_context_and_price_boundary(self):
        job, _ = example("shipping", "python", "shipping-1")
        d = job["domain"]
        models = [read(s, declared=d["flags"]) for s in job["sources"]]
        self.assertEqual([p[2] for p in candidates(job, models)], [0] * 8 + [5000] * 8)
        idx = Index(models[0])
        for cents in (4999, 5000, 5001):
            req = request(models[0], d, ["order", "2025-07-01", cents, 0])
            hits = idx.evaluate(models[0].point(req))
            item = receipt({r.id: r for r in idx.rows}, hits, d, 0)
            self.assertEqual(item["reasons"][0], [0] if cents >= 5000 else [])

    def test_external_adverse_report_has_no_edit(self):
        # The second bit can oppose. Only the first bit may be edited.
        table = [dict(state=m, permit=m == 1) for m in range(4)]
        self.assertEqual(edits(table, 2, 1), dict(reverse=[], withdraw=[[], []], add=[[1], []]))
        self.assertEqual(edits(table, 2, 2)["reverse"], [3])

    def test_rewrite_can_fail_on_reasons_alone(self):
        domain = dict(flags=["a", "b"], fixed=[], active_days=["day"], contract="same_states_and_reasons")
        old = dict(state=1, reasons=[[1, 2], []])
        new = dict(state=1, reasons=[[2], []])
        self.assertEqual(events(domain, ["order", "day", 0, 3], old, new), ["reasons_only", "violation"])


class Receipts(unittest.TestCase):
    def test_verdict_must_follow_coverage_and_contract(self):
        for method, name, expected in (("examples", "shipping-1", "inconclusive"),
                                       ("python", "shipping-0", "preserved_on_grid"),
                                       ("python", "shipping-1", "violation")):
            job, result = example("shipping", method, name)
            check(job, result)
            for wrong in {"violation", "preserved_on_grid", "inconclusive"} - {expected}:
                with self.subTest(method=method, name=name, wrong=wrong), self.assertRaisesRegex(
                        ValueError, "contract verdict"):
                    check(job, dict(result, decision=wrong))

    def test_removing_witnesses_cannot_hide_a_violation(self):
        job, result = example("shipping", "python", "shipping-1")
        with self.assertRaisesRegex(ValueError, "first violating"):
            check(job, dict(result, first={}, replays=[], decision="preserved_on_grid"))
        with self.assertRaisesRegex(ValueError, "missing source"):
            result["replays"][0]["versions"].pop()
            check(job, result)

    def test_wrong_request_and_native_trace(self):
        job, result = example("shipping", "python", "shipping-1")
        for field, value in (("question", "payment"), ("flags", job["domain"]["flags"][::-1]),
                             ("contract", "retain_permissions")):
            altered = deepcopy(job)
            altered["domain"][field] = value
            with self.assertRaisesRegex(ValueError, "assignment"):
                check(altered, result)
        changed = deepcopy(job)
        changed["sources"][0]["graph"]["nodes"][1]["content"]["rules"][0]["min_cents"] = ">= 5001"
        with self.assertRaisesRegex(ValueError, "assignment"):
            check(changed, result)
        result["replays"][0]["versions"][0]["request"]["cents"] = 1
        with self.assertRaisesRegex(ValueError, "assigned request"):
            check(job, result)

    def test_omitted_unneeded_producer_and_forged_decision(self):
        job, result = example("dispatch", "python", "dispatch")
        for field, value in (("rows", ["D01", "D03"]), ("state", True), ("permit", False)):
            altered = deepcopy(result)
            altered["records"][31]["outcomes"][0][field] = value
            with self.assertRaisesRegex(ValueError, "mismatch"):
                check(job, altered)

    def test_incomplete_duplicate_or_out_of_domain(self):
        job, result = example("shipping", "python", "shipping-0")
        records = result["records"]
        for changed in (records[:-1], records[::-1], [records[0]] + records[:-1]):
            with self.assertRaisesRegex(ValueError, "coverage"):
                check_points(job, changed)
        records[0]["point"][-1] = False
        with self.assertRaisesRegex(ValueError, "mask"):
            check_points(job, records)

    def test_missing_price_partition(self):
        job, result = example("shipping", "python", "shipping-0")
        job["sources"][1]["graph"]["nodes"][1]["content"]["rules"][0]["min_cents"] = ">= 5001"
        with self.assertRaisesRegex(ValueError, "boundary"):
            check_points(job, result["records"])

    def test_seeded_sample_cannot_be_shortened_or_substituted(self):
        job, result = example("shipping", "property", "shipping-1")
        sample = result["records"]
        check(job, result)
        for altered in (sample[:1], sample[::-1], [sample[0]] * len(sample)):
            with self.assertRaisesRegex(ValueError, "property schedule"):
                grade(job, dict(result, records=altered, decision="inconclusive",
                                first={}, replays=[]), True)
        with self.assertRaisesRegex(ValueError, "property schedule"):
            check_points(dict(job, seed=job["seed"] + 1), sample)

    def test_grade_separately_checks_reasons_and_reversals(self):
        job, result = example("review", "python", "ns-e28111bfc2d27210")
        for key in ("reasons", "reverse", "withdraw", "add"):
            original = result["records"][0]["outcomes"][0][key]
            for value in (original + [99], original[:-1], [[99], original[1]]):
                changed = deepcopy(result)
                changed["records"][0]["outcomes"][0][key] = value
                with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "mismatch"):
                    grade(job, changed, None)


if __name__ == "__main__":
    unittest.main()
