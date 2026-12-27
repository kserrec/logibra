"""Exercise registered boundaries, amendment validation and the archived assignment."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from challenge_cases import assignment, fingerprint, snapshots
from maintenance_cases import PILOT, archived, cases, check_distinct
from maintenance_policy import extend
from maintenance_reference import compare, predict


class Maintenance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = cases()

    def test_selection_and_prior(self):
        check_distinct(self.pairs)
        self.assertEqual(len(self.pairs), 10)
        self.assertEqual(len({fingerprint(p) for p in self.pairs}), 2)
        self.assertEqual([p.order for p in self.pairs], sorted({p.order for p in self.pairs}))
        old = archived()
        anchor, = (p for p in self.pairs if p.family == "dispatch" and p.index == 0)
        self.assertEqual(assignment(anchor)["sources"][0]["graph"], old["sources"][0]["graph"])
        for k in ("flags", "fixed", "days", "prices", "question"):
            self.assertEqual(anchor.domain[k], old["domain"][k])

    def test_additive_version(self):
        old, new = self.pairs[0].models
        def rows(model):
            return {r.id: r for stage in model.stages for r in stage}
        before, after = rows(old), rows(new)
        self.assertEqual(len(before), 100)
        self.assertEqual(set(after) - set(before), {"FI17", "MA19"})
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertEqual(after["MA19"].source, "maintenance/pilot.csv:2")
        self.assertEqual(after["FI17"].source, "maintenance/pilot.csv:3")

    def test_no_silent_replacements_or_dangling_inputs(self):
        base = snapshots()[4]
        header, manager, finance = PILOT.read_text().splitlines()
        with self.assertRaisesRegex(ValueError, "version"):
            extend(base, base.version, PILOT)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for body in ([], [manager, manager], [manager.replace("MA19", "MA01")],
                         [finance], [manager.replace("7501", "5000"), finance],
                         [manager.replace("MA19", "ZZ19"), finance]):
                path.write_text("\n".join([header, *body]) + "\n")
                with self.assertRaises(ValueError):
                    extend(base, "other", path)

    def test_scope_coverage_and_expiry(self):
        facts = {"waiver_scoped", "director_credit", "insurance_confirmed"}
        for day, cents, allowed in (("06-30", 5000, False), ("07-01", 4999, False),
                                    ("07-01", 5000, True), ("07-31", 7500, True),
                                    ("08-01", 7500, False)):
            value = predict(True, "2025-" + day, cents, facts)
            self.assertEqual(value["payment"], (allowed, False))
        self.assertEqual(predict(False, "2025-07-01", 7501, facts)["payment"], (True, False))
        for key in facts:
            value = predict(True, "2025-07-01", 5000, facts - {key})
            self.assertEqual(value["rows"]["MA19"], key == "insurance_confirmed")
            self.assertFalse(value["payment"][0])
        both = predict(True, "2025-07-01", 5000, facts | {"stock_reserved", "insurance_adverse"})
        self.assertEqual(both["dispatch"], (True, True))

    def test_expected_deltas(self):
        for p in self.pairs:
            d = p.domain
            tables = [[], []]
            for mask in range(64):
                present = set(d["fixed"]) | {k for i, k in enumerate(d["flags"]) if mask & 1 << i}
                for side in (0, 1):
                    tables[side].append(predict(bool(side), d["days"][0], d["prices"][0], present)[p.family])
            counts, _ = compare(tables)
            active = p.index in ({1, 2, 5, 6} if p.family == "payment" else {0})
            gains = 2 if p.family == "payment" else 4
            self.assertEqual(counts["new_support"], gains * active)
            self.assertEqual(counts["gained"], int(active))
            self.assertEqual(counts["reasons_only"], 3 * gains * active)
            self.assertEqual(counts["lost"] + counts["lost_support"] + counts["opposition_changes"], 0)
            if not active:
                self.assertEqual(counts["same_review"], 64)


if __name__ == "__main__":
    unittest.main()
