"""Exercise the join separately from archive integrity and from the individual graders."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import reproduce
import study
import study_cases as cases
from study_report import render
from zen_graph import decode, encode


class Archive(unittest.TestCase):
    def test_names_and_contents_bound(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            group = root / "run"
            group.mkdir()
            a, b = group / "before.json", group / "after.json"
            a.write_text("alpha")
            b.write_text("bravo")
            before = reproduce.inventory(root, "run")
            a.write_text("bravo")
            b.write_text("alpha")
            self.assertNotEqual(before, reproduce.inventory(root, "run"))
            a.write_text("alpha")
            b.write_text("bravo")
            self.assertEqual(before, reproduce.inventory(root, "run"))
            a.rename(group / "renamed.json")
            self.assertNotEqual(before, reproduce.inventory(root, "run"))

    def test_opaque_names(self):
        for name in (".env", "x.env", ".env.local", "record.env.old"):
            self.assertFalse(reproduce.include(name))

    def test_unexpected_link(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "run").mkdir()
            (root / "run" / "extra.json").symlink_to(root)
            with self.assertRaisesRegex(ValueError, "unexpected link"):
                reproduce.inventory(root, "run")


class Study(unittest.TestCase):
    folder = study.ROOT

    @classmethod
    def setUpClass(cls):
        cls.data, cls.matrix, cls.ids = study.read(cls.folder)
        cls.summary = study.assemble(cls.data, cls.matrix, cls.ids)

    def test_roundtrip(self):
        self.assertEqual(len(self.data), 19)
        self.assertEqual(len(self.summary["tasks"]), 15)
        raw = reproduce.formatted(self.summary)
        self.assertEqual(reproduce.formatted(decode(raw)), raw)
        self.assertEqual(render(self.summary), render(decode(raw)))

    def test_missing_and_repeated_matrix_rows(self):
        for matrix in (self.matrix[:-1], self.matrix[:-1] + [self.matrix[0]]):
            with self.assertRaisesRegex(ValueError, "registered populations"):
                study.reconcile(matrix, self.scores())

    def scores(self):
        return {k: r["methods"] for k, r in self.summary["tasks"].items()}

    def test_wrong_method_or_unit(self):
        for field, value in (("methods", "python logibra zen-python zen-both zen-both"),
                             ("units_per_group", "511")):
            matrix = deepcopy(self.matrix)
            matrix[0][field] = value
            with self.assertRaisesRegex(ValueError, "dispatch/public"):
                study.reconcile(matrix, self.scores())

    def test_missing_and_duplicate_cases(self):
        for duplicate in (False, True):
            result = deepcopy(self.data["review-heldout"])
            result["cases"].pop()
            if duplicate:
                result["cases"].append(result["cases"][0])
            with self.assertRaises(ValueError):
                cases.final_cases(result, "review", "heldout")

    def test_stale_revision_or_crossed_set(self):
        for field, value in (("revision", study.PUBLIC), ("split", "confirmation"), ("task", "discovery")):
            result = dict(self.data["review-heldout"], **{field: value})
            with self.assertRaisesRegex(ValueError, "reserved versions"):
                cases.final_cases(result, "review", "heldout")

    def test_changed_policy_with_same_id(self):
        result = deepcopy(self.data["discovery-heldout"])
        result["cases"][0]["fingerprint"] = result["cases"][1]["fingerprint"]
        with self.assertRaisesRegex(ValueError, "assignment"):
            cases.final_cases(result, "discovery", "heldout")

    def test_swapped_implementations(self):
        result = deepcopy(self.data["discovery-confirmation"])
        methods = result["cases"][0]["methods"]
        methods["python"], methods["logibra"] = methods["logibra"], methods["python"]
        with self.assertRaisesRegex(ValueError, "reserved counts"):
            cases.final_cases(result, "discovery", "confirmation")

    def test_swapped_methods_with_recomputed_totals(self):
        # Both reviews finished. Swapping entire columns preserves the success rate.
        result = deepcopy(self.data["review-heldout"])
        for row in result["cases"]:
            methods = row["methods"]
            methods["python"], methods["logibra"] = methods["logibra"], methods["python"]
        result["results"] = cases.aggregate("review", result["cases"])
        cases.final_cases(result, "review", "heldout")
        pins = decode((study.ROOT / "study-pins.json").read_bytes())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "review-heldout.actual"
            path.write_text(encode(result) + "\n")
            with self.assertRaisesRegex(ValueError, "review-heldout.actual"):
                study.checked_bytes(path, pins["components"]["review-heldout"]["sha256"])

    def test_wrong_graph_assignment_balanced_counts(self):
        data = deepcopy(self.data["alternatives"])
        a = data["results"][0]
        b = next(r for r in data["results"] if r["method"] != a["method"] and r["id"] != a["id"])
        a["method"], b["method"] = b["method"], a["method"]
        with self.assertRaisesRegex(ValueError, "graph assignments"):
            cases.graphs(dict(self.data, alternatives=data), self.ids)

    def test_partial_discovery_and_sampled_inconclusive(self):
        results = self.scores()
        for split in cases.SPLITS:
            methods = results["discovery/" + split]
            lb = methods["logibra"]
            self.assertEqual((lb["timeout"], lb["partial_detections"], lb["correct_complete"],
                              lb["preserved"], lb["inconclusive"]), (32, 16, 0, 0, 16))
            self.assertEqual(methods["examples"]["complete"], 32)
            self.assertGreater(methods["examples"]["inconclusive"], 0)
        self.assertEqual(results["shipping/public"]["examples"]["detected"], 0)

    def test_failure_cannot_become_success(self):
        for status in ("process_failure", "unknown", "unsupported", "complete"):
            result = deepcopy(self.data["discovery-heldout"])
            result["cases"][0]["methods"]["logibra"]["status"] = status
            with self.assertRaises(ValueError):
                cases.final_cases(result, "discovery", "heldout")

    def test_missing_self_comparison_and_false_decision(self):
        timing = deepcopy(self.data["timing"])
        row = timing["comparisons"]["heldout"]["families"]["dispatch"]
        row["methods"]["zen-python"]["cold"]["all_lanes"]["complete"] -= 1
        with self.assertRaisesRegex(ValueError, "paired calls"):
            cases.paired(timing)
        timing = deepcopy(self.data["timing"])
        timing["decisions"]["dispatch"] = "passes"
        with self.assertRaisesRegex(ValueError, "timing rule"):
            cases.paired(timing)

    def test_unattempted_warm_calls_do_not_add_policies(self):
        result = self.scores()["scale/public"]["zen-logibra"]
        self.assertEqual(result["assigned"], 10)
        self.assertEqual(result["states"]["cold"], {"complete": 8, "work_refusal": 2})
        self.assertEqual(result["states"]["warm"]["unattempted"], 2)
        scale = deepcopy(self.data["timing"]["scale"])
        scale["chain-200"]["zen-logibra"]["cold"]["status"] = "complete"
        with self.assertRaisesRegex(ValueError, "scale outcome"):
            cases.scale(scale)

    def test_maintenance_needs_fresh_and_old_results(self):
        maintenance = deepcopy(self.data["maintenance"])
        maintenance["replay"]["methods"]["python"]["original"] -= 1
        with self.assertRaisesRegex(ValueError, "maintenance requirement"):
            cases.maintenance(maintenance)


if __name__ == "__main__":
    unittest.main()
