"""Synthetic controls for the Step 45.8 adapter, independent of study labels."""

from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from check_logibra import verify
from logibra_bridge import driver, Stopped, translations
from logibra_records import Archive, read, restore
from logibra_worker import run
from policy_map import Row, START
from python_search import request
from zen_graph import Source, UnsupportedGraph, decode, document, encode


EXE = Path(sys.argv.pop(1)).resolve()
DAY = "2025-05-01"


def toy():
    until = date(2026, 1, 1)
    flags = ["offer", "appeal", "block", "rush", "pause", "external"]

    def row(name, needs, sign, floor=0):
        return Row(name, name, tuple(needs.split()), sign, floor, 10001, START, until)

    stages = ((row("A", "offer", "sale.support"), row("B", "appeal", "sale.support"),
               row("C", "block", "sale.opposition")),
              (row("D", "sale.support", "release.support", 42),
               row("E", "sale.opposition", "release.opposition"),
               row("F", "rush sale.support", "release.support")))
    graph = document(Source("toy", frozenset(flags), stages, until))
    domain = dict(id="toy", flags=flags, fixed=[], question="release", days=[DAY], prices=[42])
    return dict(task="review", method="logibra", domain=domain,
                sources=[dict(version=v, graph=deepcopy(graph)) for v in ("a", "b")])


def translated(job, mask=7, side=0, cents=42):
    model = translations(job)[side]
    req = request(model.model, job["domain"], ["toy", DAY, cents, mask])
    query, rows = model.translate(req)
    return model, query, rows


class Native(unittest.TestCase):
    def setUp(self):
        self.call = self.enterContext(driver(EXE))

    def test_both_signs_fire_and_reordered_rows_keep_ids(self):
        job = toy()
        for order in (["A", "B", "C"], ["C", "B", "A"]):
            model, q, rows = translated(job)
            meta, wire = self.call(q)
            self.assertEqual(model.project(meta, rows), (order + ["D", "E"], 3))
            self.assertEqual(self.call(q, wire)[0]["work"], meta["work"])
            job["sources"][0]["graph"]["nodes"][1]["content"]["rules"].reverse()

    def test_missing_is_invalid_absence_is_neither(self):
        model, q, rows = translated(toy(), 0)
        self.assertEqual(model.project(self.call(q)[0], rows), ([], 0))
        with self.assertRaisesRegex(ValueError, "every declared"):
            model.translate(dict(order="toy", version="a", day=DAY, cents=1, reports={}))

    def test_duplicate_occurrences_and_reordering(self):
        facts = ["±o*+Claim", "±o*−Claim", "±o*+Claim"]
        for lines, ids in ((facts, [1, 3]), (sorted(facts), [1, 2])):
            q = dict(source="\n".join(lines), goal="±o*+Claim", rules=[])
            meta, wire = self.call(q)
            self.assertEqual(meta["state"], "both")
            report = decode(wire)["evidence"][1]
            self.assertEqual(report["result"]["support"], ids)
            self.assertEqual(len(report["result"]["opposition"]), 1)
            self.assertEqual(self.call(q, wire)[0]["state"], "both")
        job = toy()
        job["domain"]["flags"].append("offer")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            translations(job)

    def test_guard_and_explicit_opposition(self):
        for mask, price, expected in ((1, 41, 0), (1, 42, 1), (4, 41, 2), (5, 42, 3)):
            model, q, rows = translated(toy(), mask, cents=price)
            self.assertEqual(model.project(self.call(q)[0], rows)[1], expected)

    def test_no_requirements(self):
        job = toy()
        job["sources"][0]["graph"]["nodes"][1]["content"]["rules"][0]["offer"] = ""
        # Retain use of the offer column in another row of the same table.
        job["sources"][0]["graph"]["nodes"][1]["content"]["rules"][1]["offer"] = "true"
        model, q, rows = translated(job, 0)
        self.assertEqual(model.project(self.call(q)[0], rows), (["A", "D"], 1))

    def test_unsupported_table_and_duplicate_rule(self):
        job = toy()
        table = job["sources"][0]["graph"]["nodes"][1]["content"]
        table["hitPolicy"] = "first"
        with self.assertRaises(UnsupportedGraph):
            translations(job)
        table["hitPolicy"] = "collect"
        table["rules"][1]["_id"] = "A"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            translations(job)

    def test_order_version_goal_and_unused_row_change(self):
        job = toy()
        model, q, _ = translated(job)
        _, wire = self.call(q)
        req = request(model.model, job["domain"], ["another", DAY, 42, 7])
        wrong = [model.translate(req)[0], translated(job, side=1)[1],
                 dict(q, goal="±o*−" + model.signs["release"])]
        job["sources"][1]["graph"]["nodes"][1]["content"]["rules"][1]["offer"] = "true"
        wrong.append(translated(job)[1])
        for other in wrong:
            with self.assertRaises(Stopped) as exc:
                self.call(other, wire)
            self.assertEqual(exc.exception.report["failure"], "different_request")

    def test_changed_proof_binding_parent_sign_and_omission(self):
        _, q, _ = translated(toy())
        _, wire = self.call(q)
        for field in ("binding", "parents", "rule_id", "sign", "omission"):
            data = decode(wire)
            steps = data["evidence"][1]["evidence"]["steps"]
            proof = steps[-1]["reason"][1]
            if field == "binding":
                proof["binding"][0][1][0] = "z"
            elif field == "parents":
                proof["parents"] = []
            elif field == "rule_id":
                proof["rule_id"] = 1
            elif field == "sign":
                steps[-1]["conclusion"]["positive"] = True
            else:
                steps.pop()
            altered = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()
            self.assertNotEqual(altered, wire)
            with self.assertRaises(Stopped) as exc:
                self.call(q, altered)
            self.assertEqual(exc.exception.report["failure"], "invalid")

    def test_refuse_and_recover_in_same_process(self):
        _, q, _ = translated(toy())
        meta, wire = self.call(q)
        for phase, saved in (("ask", None), ("replay", wire)):
            with self.assertRaises(Stopped) as exc:
                self.call(dict(q, limit=1), saved)
            self.assertEqual((exc.exception.status, exc.exception.report["phase"]), ("work_refusal", phase))
            self.assertEqual(self.call(q, saved)[0]["work"], meta["work"])

    def test_archive_preserves_canonical_bytes(self):
        archive = Archive()
        for i in range(4):
            _, q, _ = translated(toy(), i)
            _, wire = self.call(q)
            refs = archive.pack(wire)["refs"]
            self.assertEqual(restore(archive.entries, refs), wire)
        for refs in ([], [-1], [True], [len(archive.entries)]):
            with self.assertRaises(ValueError):
                restore(archive.entries, refs)

    def test_review_file_and_replay(self):
        job = toy()
        root = Path(self.enterContext(TemporaryDirectory()))
        path = root / "toy.jsonl"
        with path.open("w") as stream:
            run(job, EXE, stream)
        result, counts = verify(job, path, self.call)
        self.assertEqual(counts["calls"], 128)
        item = result["records"][7]["outcomes"][0]
        self.assertEqual(item["reasons"], [[1, 2], [4]])
        self.assertEqual(item["reverse"], [4])
        self.assertEqual(len(list(read(path))), 130)
        original = path.read_text().splitlines()
        for line, key, value in ((1, "side", 1), (1, "work", 0), (0, "maps", [])):
            lines = original.copy()
            lines[line] = encode(dict(decode(lines[line]), **{key: value}))
            path.write_text("\n".join(lines) + "\n")
            with self.assertRaises(ValueError):
                verify(job, path, self.call)


if __name__ == "__main__":
    unittest.main()
