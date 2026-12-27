"""Offline controls for the policy calendar, revisions and recorded trace checks."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace
from datetime import date
from itertools import islice
from pathlib import Path
import unittest

from check_history import checked_answer, check_orders, compare
from history import END, QUESTIONS, build, changes, check_selection, requests, revisions, select
from history_cases import CHANGES, assignments, catalog, points, seed
from history_reference import amendments, expected
from history_trace import expand, pack
import policy_map as policy
from zen_graph import decode, document, encode


RUN = Path(__file__).parent / "history_run"


class Calendar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models, cls.sizes = build()

    def test_versions_and_guards_are_separate(self):
        order = next(points(2, catalog()))
        old, new = requests(self.models, 2, "history", dict(order, day="2025-02-01"))
        self.assertEqual(self.models[1].point(old)["day_number"], date(2025, 2, 1).toordinal())
        self.assertEqual(new, dict(old, version="2025-02"))
        for day, index in (("2025-01-01", 1), ("2025-01-31", 1), ("2025-02-01", 2),
                           ("2025-02-02", 2), ("2025-12-31", 12)):
            self.assertEqual(select(day), index)
        for bad in ("2024-12-31", "2025-02-29", "2026-01-01", "20250101"):
            with self.assertRaises(ValueError):
                select(bad)
            with self.assertRaises(ValueError):
                self.models[1].point(dict(old, day=bad))
        rows = {r.id: r for s in self.models[1].stages for r in s}
        self.assertTrue(rows["FI01"].covers(5000, date(2025, 12, 31)))
        self.assertFalse(rows["MA01"].covers(5000, date(2025, 2, 1)))

    def test_snapshot_identity_and_locations(self):
        maps = [{r.id: r for s in model.stages for r in s} for model in self.models.values()]
        self.assertEqual([len(m) for m in maps], [100] * 6 + [101] * 3 + [102, 102, 103])
        self.assertEqual([maps[m]["MA01"].source for m in (0, 1, 5)],
                         ["management.csv:2", "changes.csv:2", "changes.csv:9"])
        self.assertEqual([maps[m]["MA01"].high for m in (0, 1, 5)], [7501, 7501, 6501])
        for i, (old, new) in enumerate(zip(maps, maps[1:]), 2):
            edited = set(CHANGES[i].rows.split())
            self.assertLessEqual(old.keys(), new.keys())
            self.assertEqual({key for key in new if new[key] != old.get(key)}, edited)
        for version, sizes in self.sizes.items():
            self.assertEqual(sizes["rules"], sizes["reachable"])
            self.assertEqual(sizes["bindings_per_order"], sizes["rules"])
            self.assertEqual(sizes["longest_chain"], 6)
            model = self.models[int(version[-2:])]
            # Count nonempty input columns and a single logical head in the
            # actual table shape. The second output column is the source ID.
            fields = sum(1 + sum(bool(rule[c["id"]]) for c in node["content"]["inputs"])
                         for node in document(model)["nodes"][1:-1]
                         for rule in node["content"]["rules"])
            self.assertEqual(sizes["fields"], fields)

    def test_malformed_or_stale_change_list(self):
        entries = list(changes())
        for bad in (entries[1:], entries[:-1], entries + entries[-1:], entries[:1] + entries):
            with self.assertRaises(ValueError):
                list(revisions(iter(bad)))
        for i, changeset in ((0, {"action": "add"}), (9, {"action": "replace"}),
                             (1, {"effective": "2025-02-02"}), (3, {"id": "MA01"}),
                             (2, {"conclusion": "delegated_purchase.opposition"}),
                             (4, {"min_cents": "5500.0"})):
            bad = deepcopy(entries)
            bad[i][1].update(changeset)
            with self.assertRaises(ValueError):
                list(revisions(iter(bad)))

    def test_first_bound_and_question_are_checked(self):
        (_, old), (reports, rows) = list(revisions(changes()))[1:3]
        parents, stages = policy.dependencies(reports, rows)[1], {}
        for i, group in enumerate(self.models[3].stages):
            stages.update({r.id: i for r in group})
        for change in (dict(threshold=5000), dict(question="escalation")):
            with self.assertRaises(ValueError):
                check_selection(replace(CHANGES[3], **change), old, rows, parents, stages)

    def test_intent_on_individual_requirements_and_boundaries(self):
        # Isolate each amendment even where an alternate route masks it.
        prices = {0, 10000}
        for cutoff in (1000, 4500, 5000, 5500, 6501, 7501, 8000, 8001, 9000, 9001):
            prices.update((cutoff - 1, cutoff, cutoff + 1))
        for month, contract in CHANGES.items():
            rows = {r.id: r for s in self.models[month].stages for r in s}
            for key in contract.rows.split():
                row = rows[key]
                sign, predicate = amendments(month)[key]
                self.assertEqual(sign, row.conclusion)
                required = set(row.requires)
                cases = [required] + [required - {k} for k in required]
                for day in ("2025-01-31", "2025-02-01", "2025-02-02", "2025-12-31"):
                    for cents in prices:
                        for present in cases:
                            applies = predicate(lambda names: present.issuperset(names.split()), cents, day)
                            actual = row.covers(cents, date.fromisoformat(day)) and required <= present
                            self.assertEqual(actual, applies, (month, key, day, cents, present))

    def test_registered_population(self):
        names = catalog()
        self.assertEqual(seed(0, "cases"), 10041366437271811073)
        first_draw = list(points(2, names))[6]
        mask = sum(1 << i for i, name in enumerate(names) if first_draw["reports"][name])
        self.assertEqual((first_draw["day"], first_draw["cents"], mask),
                         ("2025-02-02", 4759, 624313009435867263057))
        jobs = list(assignments())
        self.assertEqual(Counter(k for m, k, o in jobs), dict(history=176, control=39, calendar=39))
        for m, contract in CHANGES.items():
            group = list(points(m, names))
            self.assertEqual(len({(o["day"], o["cents"], tuple(o["reports"].values()))
                                  for o in group}), 16)
            if contract.threshold:
                self.assertEqual([o["cents"] for o in group[:6]],
                                 [contract.threshold + i for i in (-1, -1, 0, 0, 1, 1)])
                self.assertEqual([sum(o["reports"].values()) for o in group[:6]], [0, 71] * 3)

    def test_direction_and_permission(self):
        held = {"payment": "both"}
        clear = {"payment": "support-only"}
        self.assertEqual(compare(CHANGES[9], held, clear), ({"-!payment"}, {"payment"}))
        for old, new in ((clear, held), (held, {"payment": "opposition-only"})):
            with self.assertRaises(ValueError):
                compare(CHANGES[9], old, new)


class Recording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.models, _ = build()
        cls.graphs = {m: document(model) for m, model in cls.models.items()}
        with (RUN / "records.jsonl").open() as stream:
            cls.lines = list(islice(stream, 23))
        cls.entry = decode(cls.lines[-1])  # October's first full mask
        month, cls.kind, cls.order = next(islice(assignments(), 11, None))
        cls.index = month - 1
        cls.reference = expected(policy.load(stop=END)[1], cls.index, cls.order)

    def check(self, saved):
        return checked_answer(saved, {}, self.models[self.index], self.graphs[self.index],
                              self.kind, self.order, self.reference)

    def test_round_trip_and_inconsistent_copies(self):
        self.check(self.entry)
        entry = expand(self.entry["entry"], self.entry["guards"])
        guards = {}
        self.assertEqual(encode(pack(entry, guards)), encode(self.entry["entry"]))
        self.assertEqual(guards, self.entry["guards"])
        broken = decode(encode(entry))
        broken["response"]["trace"]["hits2"]["input"]["cents"] += 1
        with self.assertRaisesRegex(ValueError, "round-trip"):
            pack(broken, {})

    def test_tampered_trace_and_stale_binding(self):
        for kind in ("guard", "index", "stop", "day", "version", "mask", "assignment"):
            saved = deepcopy(self.entry)
            entry = saved["entry"]
            if kind == "guard":
                saved["guards"]["SA01"]["_id"] = "SA02"
            elif kind == "index":
                entry["response"]["nodes"]["hits1"]["matches"][0][0] = False
            elif kind == "stop":
                entry["failure"] = {"kind": "TimeoutError"}
            elif kind == "mask":
                entry["request"]["reports"]["signed_contract"] = False
            elif kind == "assignment":
                saved["kind"] = "calendar"
            else:
                entry["request"][kind] = {"day": "2025-11-02", "version": "2025-11"}[kind]
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.check(saved)

    def test_missing_repeated_and_swapped_versions(self):
        for lines in (self.lines[:1], [self.lines[0]] * 2, self.lines[1::-1]):
            with self.assertRaises(ValueError):
                check_orders(iter(lines), self.models, self.graphs)

    def test_direct_recount_from_final_outputs(self):
        # Bypass graph reconstruction, intent evaluation and trace expansion.
        results = {}
        with (RUN / "records.jsonl").open() as stream:
            for saved in map(decode, stream):
                output = saved["entry"]["response"]["result"]
                if saved["kind"] == "calendar":
                    self.assertEqual(output["version"], output["day"][:7])
                    continue
                if saved["kind"] == "control" and not output["day"].endswith("-01"):
                    continue
                flags = sum(output["reports"].values())
                group = ("control" if saved["kind"] == "control" else
                         "empty" if not flags else "full" if flags == 71 else "draw")
                hits = {h["row"]: h["result"] for k in output if k.startswith("hits")
                        for h in output[k]}
                final = {s for s in hits.values() if s.split(".")[0] in QUESTIONS}
                results.setdefault((group, output["order"]), []).append((hits, final))
        counts = Counter()
        for (group, _), ((a, x), (b, y)) in results.items():
            counts[group, "total"] += 1
            counts[group, "rows"] += a != b
            counts[group, "signs"] += x != y
        self.assertEqual([[counts[key, field] for field in ("total", "rows", "signs")]
                          for key in ("empty", "full", "draw", "control")],
                         [[54, 0, 0], [54, 18, 0], [68, 7, 0], [13, 12, 11]])


if __name__ == "__main__":
    unittest.main()
