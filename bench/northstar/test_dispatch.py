"""Cross-check the public dispatch fixture using hand-written sufficient routes."""

from collections import Counter
from itertools import product
import json
from pathlib import Path
import unittest

import dispatch_oracle as oracle


# Each member of a set is the weight of one observation, not an encoded path.
CURRENT = {1, 2, 4, 8}
WAIVER = {1, 2, 4, 16}
ROUTES = {
    "original": (CURRENT, WAIVER),
    "director": (CURRENT, WAIVER | {32}),
    "bypass": (CURRENT, WAIVER, {1, 2, 4, 256}),
}
OBJECTIONS = ({64}, {128})
FIXTURE = Path(__file__).parent / "fixtures" / "dispatch.jsonl"


def smallest(sets):
    unique = set(map(frozenset, sets))
    return sorted(sum(s) for s in unique if not any(other < s for other in unique))


def pathways(routes, observed):
    active = [path for path in routes if path <= observed]
    if not active:
        missing = smallest(path - observed for path in routes)
        return dict(reasons=[], withdraw=[], add=missing)
    # Choose a blocker from each active path. A shared blocker counts once.
    return dict(reasons=sorted(map(sum, active)), withdraw=smallest(product(*active)), add=[])


def by_routes(version, mask):
    """Construct edits algebraically without traversing the truth table."""
    observed = {bit for bit in (1, 2, 4, 8, 16, 32, 64, 128, 256) if bit & mask}
    credit = 8 in observed or ({16, 32} if version == "director" else {16}) <= observed
    pro = pathways(ROUTES[version], observed)
    con = pathways(OBJECTIONS, observed)
    if pro["reasons"]:
        state = "both" if con["reasons"] else "support-only"
    else:
        state = "opposition-only" if con["reasons"] else "neither"
    if state == "support-only":
        reverse = sorted(pro["withdraw"] + con["add"])
    else:
        # Objections are independent singleton routes. Remove every active
        # one and supply exactly the missing parts of one positive route.
        remove = sum(con["reasons"])
        reverse = [remove + added for added in pro["add"] or [0]]
    return dict(version=version, mask=mask, credit=credit, state=state,
                dispatch=state == "support-only", support=pro, opposition=con,
                reverse=reverse)


def differences(record, version, mask):
    expected = by_routes(version, mask)
    changed = record.keys() ^ expected.keys()
    for field in record.keys() & expected.keys():
        # JSON distinguishes true from 1, which Python equality would accept.
        if json.dumps(record[field], sort_keys=True) != json.dumps(expected[field], sort_keys=True):
            changed.add(field)
    return changed


class Dispatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(line) for line in FIXTURE.read_bytes().splitlines()]
        cls.original, cls.director, cls.bypass = (
            cls.rows[i:i + 512] for i in (0, 512, 1024)
        )

    def test_all_orders_against_independent_routes(self):
        self.assertEqual(len(self.rows), 1536)
        for record, (version, mask) in zip(self.rows, product(ROUTES, range(512)), strict=True):
            self.assertEqual(differences(record, version, mask), set(), (version, mask))

    def test_registered_counts_and_directions(self):
        states = ("support-only", "opposition-only", "both", "neither")
        for rows, counts in ((self.original, (12, 348, 36, 116)),
                             (self.director, (10, 354, 30, 118)),
                             (self.bypass, (14, 342, 42, 114))):
            self.assertEqual(Counter(r["state"] for r in rows), dict(zip(states, counts)))
        losses = {("support-only", "neither"): 2, ("both", "opposition-only"): 6}
        gains = {("neither", "support-only"): 2, ("opposition-only", "both"): 6}
        for revised, expected in ((self.director, losses), (self.bypass, gains)):
            transitions = Counter()
            reasons_only = actions = 0
            for a, b in zip(self.original, revised, strict=True):
                if a["state"] != b["state"]:
                    transitions[a["state"], b["state"]] += 1
                elif any(a[s]["reasons"] != b[s]["reasons"] for s in ("support", "opposition")):
                    reasons_only += 1
                actions += a["dispatch"] != b["dispatch"]
            self.assertEqual(transitions, expected)
            self.assertEqual((actions, reasons_only), (2, 24))

    def test_waiver_and_director(self):
        # Current and waiver both suffice. The director is absent.
        self.assertEqual(self.original[31]["support"]["reasons"], [15, 23])
        self.assertEqual(self.director[31]["support"]["reasons"], [15])
        self.assertEqual(self.original[31]["support"]["withdraw"], [1, 2, 4, 24])
        self.assertEqual(self.director[31]["support"]["withdraw"], [1, 2, 4, 8])
        self.assertTrue(self.original[23]["dispatch"])
        self.assertEqual(self.director[23]["state"], "neither")
        # Waiver, director and hold. Same dispute, larger positive reason.
        self.assertEqual([rows[119]["state"] for rows in (self.original, self.director)],
                         ["both", "both"])
        self.assertEqual(self.original[119]["support"]["reasons"], [23])
        self.assertEqual(self.director[119]["support"]["reasons"], [55])

    def test_insurance_and_unrelated_observations(self):
        for rows in (self.original, self.director, self.bypass):
            self.assertEqual(rows[11]["state"], "neither")  # No insurance.
            self.assertEqual(rows[139]["state"], "opposition-only")
            self.assertEqual(rows[143]["state"], "both")
            self.assertEqual(rows[143]["reverse"], [128])
            self.assertTrue(rows[15]["dispatch"])
        # A promotion is irrelevant to the original and director policies.
        for rows in (self.original, self.director):
            for m in range(256):
                self.assertEqual(dict(rows[m], mask=m + 256), rows[m + 256])
        self.assertEqual(self.original[263]["state"], "neither")
        self.assertTrue(self.bypass[263]["dispatch"])
        self.assertFalse(self.bypass[263]["credit"])
        self.assertEqual(self.original[327]["state"], "opposition-only")
        self.assertEqual(self.bypass[327]["state"], "both")

    def test_mixed_edits_and_unchanged_reasons(self):
        # Waiver and hold. Must withdraw Hold AND add Current or Director.
        self.assertEqual(self.original[87]["reverse"], [64])
        self.assertEqual(self.director[87]["reverse"], [72, 96])
        self.assertEqual(self.director[87]["support"]["add"], [8, 32])
        self.assertEqual(self.director[87]["opposition"]["withdraw"], [64])
        for change in (8, 32, 64):
            self.assertFalse(self.director[87 ^ change]["dispatch"])
        # No credit route yet. The ways to qualify still depend on the policy.
        for rows, edits in ((self.original, [8, 16]), (self.director, [8, 48]),
                            (self.bypass, [8, 16, 256])):
            self.assertEqual(rows[7]["state"], "neither")
            self.assertEqual(rows[7]["reverse"], edits)

    def test_exploratory_change_in_available_edits(self):
        # Observed after generation. Keep separate from the registered predictions.
        for revised in (self.director, self.bypass):
            changes = Counter()
            for old, new in zip(self.original, revised, strict=True):
                if old["reverse"] == new["reverse"]:
                    continue
                if old["state"] != new["state"]:
                    changes["state"] += 1
                elif any(old[s]["reasons"] != new[s]["reasons"] for s in ("support", "opposition")):
                    changes["reasons"] += 1
                else:
                    changes["neither changed"] += 1
            self.assertEqual(changes, {"state": 8, "reasons": 6, "neither changed": 120})

    def test_detect_dropped_condition_despite_same_action(self):
        # Dropping the signature yields the original predicate. At 55 it
        # changes reasons only. At 87 the hold masks the change of sign.
        for m in (55, 87):
            faulty = dict(self.original[m], version="director")
            self.assertEqual(faulty["dispatch"], self.director[m]["dispatch"])
            errors = differences(faulty, "director", m)
            self.assertIn("support", errors)
            self.assertEqual("state" in errors, m == 87)

    def test_detect_incomplete_or_nonminimal_sets(self):
        # Leave a valid route, the correct state and the correct action.
        row = self.original[223]
        for sign in ("support", "opposition"):
            for kept in row[sign]["reasons"]:
                faulty = {**row, sign: dict(row[sign], reasons=[kept])}
                self.assertEqual(differences(faulty, "original", 223), {sign})
        row = self.director[87]
        for edits in ([72], [72, 96, 104], [64]):
            self.assertEqual(differences(dict(row, reverse=edits), "director", 87), {"reverse"})

    def test_domain_and_strict_subsets(self):
        for version, mask in (("other", 0), ("original", -1), ("director", 512),
                              ("bypass", False), ("original", 1.0)):
            with self.assertRaises(ValueError):
                oracle.decide(version, mask)
        for m in range(512):
            self.assertEqual(sorted(oracle.proper_subsets(m)), [s for s in range(m) if s & m == s])
        self.assertEqual(oracle.minimal({0, 1, 2, 4}), [0])
        self.assertEqual(oracle.minimal({1, 6, 15}), [1, 6])


if __name__ == "__main__":
    unittest.main()
