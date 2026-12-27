"""Development controls. Never derive a held-out, confirmation or maintenance case."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch

import challenge_cases as cases
from challenge_reference import label, violates
from check_challenge import activation, check_attempts, check_pair
from zen_graph import decode, encode


RUN = Path(__file__).parent / "challenge_run"


def saved(path):
    with path.open() as stream:
        yield from map(decode, stream)


def minimal(values):
    return sorted(v for v in values if not any(u != v and u | v == v for u in values))


def recount(assigned, root):
    """Read final signs directly from returned row IDs and saved JDM literals."""
    domain = assigned["domain"]
    results = {}
    signs = {s["version"]: {row["_id"]: row["result"][1:-1]
                            for node in s["graph"]["nodes"][1:-1]
                            for row in node["content"]["rules"]} for s in assigned["sources"]}
    for record in saved(root / (domain["id"] + ".jsonl")):
        version = record["version"]
        known = {signs[version][key] for stage in record["matches"] for key in stage}
        cell = results.setdefault((record["day"], record["cents"]), {})
        flags = cell.setdefault(version, [])
        assert len(flags) == record["mask"]
        flags.append(tuple(domain["question"] + "." + side in known
                           for side in ("support", "opposition")))
    return results


class Generation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discovery = cases.generate("discovery")
        cls.review = cases.generate("review")

    def test_registered_counts_and_separation(self):
        self.assertEqual(Counter(p.family for p in self.discovery),
                         dict.fromkeys(cases.DISCOVERY, 2))
        self.assertEqual(Counter(p.family for p in self.review), dict.fromkeys(cases.REVIEW, 1))
        self.assertEqual(len(cases.distinct(self.discovery + self.review)), 19)
        self.assertEqual(self.discovery[0].domain["id"], "ns-09beb7fe10788279")
        for p in self.discovery + self.review:
            self.assertEqual(len(p.domain["flags"]), 6)
            self.assertFalse(set(p.domain["fixed"]) & set(p.domain["flags"]))
            for model in p.models:
                self.assertGreaterEqual(sum(map(len, model.stages)), 100)
                self.assertEqual(len(model.reports), 71)
        for item in saved(RUN / "discovery/inputs.jsonl"):
            self.assertEqual(set(item), {"domain", "sources"})
            self.assertEqual(set(item["domain"]), {"id", "base", "question", "contract",
                                                   "flags", "fixed", "prices", "days", "active_days"})
            for source in item["sources"]:
                self.assertEqual(set(source), {"version", "rows", "graph"})
                self.assertTrue(all(set(row) == {"owner", "location"} for row in source["rows"].values()))

    def test_duplicate_after_cosmetic_changes(self):
        pair = self.discovery[0]
        models = []
        for model in pair.models:
            stages = tuple(tuple(replace(r, id="copy-" + r.id, source="elsewhere",
                                         requires=r.requires[::-1]) for r in reversed(stage))
                           for stage in model.stages)
            models.append(replace(model, stages=stages, version="renamed"))
        other = replace(pair, models=tuple(models), domain=dict(pair.domain, id="different",
                        flags=pair.domain["flags"][::-1], fixed=pair.domain["fixed"][::-1]))
        with self.assertRaisesRegex(ValueError, "duplicate pair"):
            cases.distinct([pair, other])
        self.assertNotEqual(cases.fingerprint(pair),
                            cases.fingerprint(replace(other, models=other.models[::-1])))

    def test_shared_intermediate_must_reach_matching_consumers(self):
        controls = cases.generate("controls")
        self.assertEqual(len(cases.distinct(controls + self.review + self.discovery)), 21)
        for pair in controls + self.review:
            name = pair.domain["id"]
            directory = RUN / ("controls" if pair.index else "review")
            old, new = list(saved(directory / (name + ".jsonl")))[-2:]
            for record, model in zip((old, new), pair.models):
                paths = activation(model, pair.family, record["matches"])
                self.assertGreaterEqual(paths["depth"], 3)
                if pair.family == "dispatch":
                    self.assertIn("payment.support", paths["shared"])
                elif pair.index:
                    self.assertEqual(paths["shared"], ["sale.support" if pair.family == "replenishment"
                                                       else "quote.support"])
                else:
                    self.assertEqual(paths["shared"], [])

    def test_cannot_choose_a_later_freeze(self):
        with patch.object(cases.subprocess, "check_output", return_value=""):
            with self.assertRaisesRegex(ValueError, "freeze"):
                cases.generate("discovery", "heldout")
        lines = "a " + cases.FREEZE + " amended\nb " + cases.FREEZE + "\nc " + cases.FREEZE
        with patch.object(cases.subprocess, "check_output", return_value=lines):
            self.assertEqual(cases.first_freeze(), "b")

    def test_reserved_interval_slicing_on_an_unrelated_row(self):
        old = cases.extra("XX01", "clear", "weather.support")
        new = replace(old, requires=("warm",))
        for schedule, active in (("before", "100"), ("from", "011"), ("on", "010"), ("flanks", "101")):
            result = cases.apply({old.id: old}, [new], schedule)
            for day, bit in zip(cases.DAYS, active):
                enabled = [r.requires for r in result.values() if r.start.isoformat() <= day < r.stop.isoformat()]
                self.assertEqual(enabled, [new.requires if bit == "1" else old.requires])

    def test_missing_or_incomplete_is_never_preservation(self):
        self.assertEqual(label(0, 575, 576), "unresolved")
        self.assertEqual(label(1, 1, 576), "violation")
        info = decode((RUN / "discovery/environment.json").read_bytes())
        for status in ("memory", "process_failure", "timeout", "unattempted"):
            info["attempts"][1]["status"] = status
            with self.assertRaisesRegex(ValueError, "unresolved"):
                check_attempts(info, "discovery", self.discovery)

    def test_stale_or_missing_native_output(self):
        pair = self.review[0]
        records = list(saved(RUN / "review" / (pair.domain["id"] + ".jsonl")))
        extra = deepcopy(records[0]["matches"])
        extra[0].append("SA01")
        for field, value in (("version", records[1]["version"]), ("order", records[2]["order"]),
                             ("mask", False), ("day", "2025-06-30"), ("matches", extra),
                             ("failure", {"kind": "TimeoutError"})):
            first = dict(records[0], **{field: value})
            self.assertNotEqual(encode(first), encode(records[0]))
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "mismatch|incomplete"):
                check_pair(pair, iter([encode(first)]))
        for damaged in (records[:-1], records + records[:1], records[1:], [records[0]] + records):
            with self.assertRaises(ValueError):
                check_pair(pair, map(encode, damaged))

    def test_omitted_alternative_even_if_sign_survives(self):
        pair = next(p for p in self.review if p.family == "dispatch")
        records = list(saved(RUN / "review" / (pair.domain["id"] + ".jsonl")))
        old = records[-2]["matches"]
        self.assertIn("FI01", old[0])
        self.assertIn("SH13", old[4])
        old[1].remove("FI02")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            check_pair(pair, map(encode, records))

    def test_independent_predicate_disagreement_blocks_label(self):
        pair = next(p for p in self.discovery if p.family == "restriction")
        records = RUN / "discovery" / (pair.domain["id"] + ".jsonl")
        with records.open() as stream, self.assertRaisesRegex(ValueError, "unresolved predicate"):
            check_pair(replace(pair, variant=1 - pair.variant), stream)


class Reference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = decode((RUN / "summary.json").read_bytes())
        cls.answers = {row["id"]: row["answers"] for row in saved(RUN / "answers.jsonl")}

    def test_each_family_has_both_observed_labels(self):
        pairs = self.summary["discovery"]
        counts = Counter((p["family"], p["label"]) for p in pairs)
        self.assertEqual(counts, {(f, t): 1 for f in cases.DISCOVERY
                                  for t in ("violation", "preserved_on_grid")})
        swap = next(p for p in pairs if p["family"] == "restriction" and p["violations"])
        self.assertEqual((swap["gained"], swap["lost"], swap["violations"]), (6, 6, 6))
        self.assertEqual(sum(p["violations"] for p in pairs), 450)
        self.assertTrue(violates("same_states_and_reasons", True, 5000, set(),
                                 (True, False), (True, False), True))
        self.assertFalse(violates("no_new_permissions", True, 5000, set(),
                                  (False, True), (True, True), True))

    def test_discovery_bitmaps_from_native_outputs(self):
        root = RUN / "discovery"
        totals = Counter()
        for item, pair in zip(saved(root / "inputs.jsonl"), self.summary["discovery"], strict=True):
            native = recount(item, root)
            self.assertEqual(len(native), 9)
            violations = 0
            for cell in self.answers[pair["id"]]:
                versions = native[cell["day"], cell["cents"]]
                violations += int(cell["violations"], 16).bit_count()
                for key, table in zip(("old", "new"), versions.values(), strict=True):
                    self.assertEqual(len(table), 64)
                    for i, sign in enumerate(("support", "opposition")):
                        self.assertEqual([bool(int(cell[key][sign], 16) & (1 << m)) for m in range(64)],
                                         [s[i] for s in table])
                for a, b in zip(*versions.values()):
                    totals["states"] += a != b
                    totals["actions"] += (a == (True, False)) != (b == (True, False))
                bad, reasons_only = self.by_sets(item["domain"], pair["family"],
                                                cell["cents"], *versions.values())
                self.assertEqual(int(cell["violations"], 16), sum(1 << m for m in bad))
                totals["reasons_only"] += len(reasons_only)
            self.assertEqual(violations, pair["violations"])
        self.assertEqual(totals, {"states": 978, "actions": 186, "reasons_only": 1242})

    @staticmethod
    def by_sets(domain, family, cents, old, new):
        """Compute counterexamples as set differences over whole development cells."""
        masks = set(range(64))

        def present(name):
            weight = 1 << domain["flags"].index(name)
            return {m for m in masks if m & weight}

        def side(table, index):
            return {m for m in masks if table[m][index]}

        a, b = side(old, 0), side(new, 0)
        x, y = side(old, 1), side(new, 1)
        changed = (a ^ b) | (x ^ y)
        # For presence-only derivations a different sign on any subset
        # implies different minimal reasons on every superset and conversely.
        reasons = {m for m in masks if any(t | m == m for t in changed)}
        if family == "rewrite":
            bad = reasons
        elif family == "expansion":
            bad = (a - x) - (b - y)
        elif family == "restriction":
            bad = (b - y) - (a - x)
        elif family == "scoped":
            scope = present("framework_calloff") & present("case_pack") & present("campaign_approved")
            bad = changed - scope if cents < 4500 else changed
        elif family == "threshold":
            target = present("mainland_route")
            if cents < 5000:
                target &= present("freight_signed") & present("freight_scoped")
            bad = (target ^ b) | (x ^ y)
        elif family == "prerequisite":
            bad = b - a - present("bond_verified")
        elif family == "objection":
            bad = changed if cents >= 1000 else (a ^ b) | ((x ^ y) - present("invoice_disputed"))
        elif family == "approval":
            permitted = present("standing_mandate") | (present("director_purchase") & present("buyer_delegated"))
            bad = (b ^ (permitted & present("supplier_listed"))) | (x ^ y)
        else:
            raise AssertionError(family)
        return bad, reasons - changed

    def test_all_review_subsets_and_edit_destinations(self):
        root = RUN / "review"
        counts = Counter()
        for item in saved(root / "inputs.jsonl"):
            name = item["domain"]["id"]
            tables, = recount(item, root).values()
            for mask, answer in enumerate(self.answers[name]):
                self.assertEqual(answer["mask"], mask)
                for side, table in zip(("old", "new"), tables.values(), strict=True):
                    claim = answer[side]
                    action = table[mask] == (True, False)
                    self.assertEqual(claim["permit"], action)
                    flips = {edit for edit in range(32) if (table[mask ^ edit] == (True, False)) != action}
                    self.assertEqual(claim["reverse"], minimal(flips))
                    for i, sign in enumerate(("support", "opposition")):
                        reasons = {t for t in range(64) if t | mask == mask and table[t][i]}
                        remove = {e for e in range(32) if e | mask == mask and table[mask][i]
                                  and not table[mask - e][i]}
                        add = {e for e in range(32) if not e & mask and not table[mask][i]
                               and table[mask + e][i]}
                        self.assertEqual(claim[sign], dict(reasons=minimal(reasons),
                                                          withdraw=minimal(remove), add=minimal(add)))
                old, new = answer["old"], answer["new"]
                counts["orders"] += 1
                counts["actions"] += old["permit"] != new["permit"]
                counts["states"] += old["state"] != new["state"]
                counts["reasons_only"] += old["state"] == new["state"] and any(
                    old[s]["reasons"] != new[s]["reasons"] for s in ("support", "opposition"))
        self.assertEqual(counts, dict(orders=192, actions=4, states=16, reasons_only=24))


if __name__ == "__main__":
    unittest.main()
