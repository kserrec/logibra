"""Offline Step 40.7 controls. Timings are observations, never speed assertions."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capacity as trial
import capacity_memory as memory
import capacity_model as model
import capacity_report as reader
import report

DATA = HERE/"capacity"


class Predictions(unittest.TestCase):
    def test_five_complete_original_graph_proofs(self):
        checked = []
        for row in report.baseline():
            if not row.get("wire_sha256"):
                continue
            kind, n = row["case"].split("-")
            if kind not in model.GRAPHS:
                continue
            with self.subTest(case=row["case"]):
                before, _ = model.predict(kind, int(n), 0)
                result, wire = model.predict(kind, int(n), row["work"]-before["total"])
                self.assertEqual(result["wire_sha256"], row["wire_sha256"])
                self.assertEqual(len(wire), row["bytes"])
                checked.append(row["case"])
        self.assertCountEqual(checked, ["path-2", "path-4", "path-8", "cycle-8", "dense-8"])

    def test_proof_edits_and_intact_wrong_request(self):
        for n in (4, 8):
            _, wire = model.predict("dense", n, 1)
            _, stale = model.predict("cycle", n, 1)
            trial.verify_wire(wire, wire)
            edited = dict(trial.mutations(wire))
            self.assertEqual(set(edited), {"older", "missing", "binding", "round",
                                           "alternative", "order", "work"})
            self.assertEqual(len(set(edited.values())), len(edited))
            original = json.loads(wire)
            for key, changed in edited.items():
                self.assertEqual(json.loads(changed)["request"], original["request"])
            last = json.loads(edited["older"])["evidence"][1]["evidence"]["steps"][-1]
            parent, earlier = last["reason"][1]["parents"][0]
            steps = original["evidence"][1]["evidence"]["steps"]
            self.assertEqual(steps[earlier-1]["conclusion"], parent)
            self.assertLess(earlier, steps[-1]["reason"][1]["parents"][0][1])
            for key, changed in dict(edited, stale=stale, truncated=wire[:-1], extra=wire+b" ").items():
                with self.subTest(edit=key), self.assertRaisesRegex(ValueError, "mismatch at byte"):
                    trial.verify_wire(changed, wire)

    def test_chain_open_row_and_last_dependency(self):
        for kind, state, witness in (("chain", "Supported_only", [0]), ("broken", "Neither", [])):
            result, wire = model.predict(kind, 16, 1)
            selection = json.loads(wire)["evidence"][1]
            self.assertEqual(selection["groups"][0]["witnesses"], witness)
            self.assertEqual(selection["rows"][0]["state"], [state])
            self.assertEqual(result["shape"]["rounds"], 16+len(witness))
            self.assertEqual(result["shape"]["applications"], 15+len(witness))
            self.assertEqual(selection["rows"][0]["checks"][0]["opposition"], [])
            self.assertEqual(selection["evidence"]["rules"][-1]["body"],
                             ["±?x+C14" if witness else "±?x+Absent"])

    def test_limits_are_checked_before_expanding(self):
        for kind, size, expected in (("path", 64, {"visits", "rows"}),
                                     ("cycle", 64, {"visits", "rows"}),
                                     ("dense", 64, {"entries", "applications", "rows"}),
                                     ("chain", 1024, {"entries", "fields"}),
                                     ("broken", 1024, {"entries", "fields"})):
            self.assertEqual(model.bounds(kind, size//2)["stops"], [])
            self.assertEqual(set(model.bounds(kind, size)["stops"]), expected)
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "shape limit"):
                model.fixture(kind, size)

    def test_comparison_completion_includes_operational_failures_and_child_costs(self):
        tail = dict(completed=True, seconds=1, load=[1, 1, 1])
        rows = [dict(parent=trial.PARENT), dict(sample=dict(process_ms=850)),
                dict(sqlite=[dict(wall=150)])]
        self.assertEqual(reader.completed(rows+[tail]), rows)
        for change in (dict(error="timeout"), dict(timeout=True), dict(completed=False),
                       dict(seconds=.99), dict(seconds=901)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.completed(rows+[dict(tail, **change)])
        with self.assertRaisesRegex(ValueError, "missing capacity record"):
            reader.capacity([])

    def test_sqlite_projection_rejects_missing_or_failed_children(self):
        row = dict(status="ok", compile=1, first=2, warm=[2, 2], peak_kib=1024, wall=8)
        reader.check_sqlite([row]*3, True)
        for change in (dict(timeout=True), dict(warm=[2]), dict(wall=6), dict(status="unknown")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.check_sqlite([row, row, dict(row, **change)], True)
        with self.assertRaises(ValueError):
            reader.check_sqlite([row]*2, True)

    def test_cumulative_alert_compares_against_original(self):
        for key in ("solve.allocated", "peak_kib", "live_words"):
            for value in (1050, 1051):
                grid = {"case": {"reference": {key: 1000}, "indexed": {key: 1400}, "delta": {key: value}}}
                self.assertEqual(reader.reference_alerts(grid), [["case", key, 1000, 1051]] if value > 1050 else [])


class Recorded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = report.read(DATA/"capacity.jsonl")
        cls.rules = report.read(DATA/"rules.jsonl")

    def test_complete_private_comparison(self):
        result = reader.validate(DATA)
        self.assertIs(result["strict_v1"], False)
        self.assertEqual(result["holdout"]["count"], 21)
        self.assertEqual(result["profiles"]["path-8"]["logical_visits"], 4608)
        self.assertEqual({k for k, v in result["capacity"].items() if not v["verified"]}, {"dense-32"})
        self.assertEqual(len(result["stops"]), 4)

    def test_different_build_changed_evidence_or_wrong_request(self):
        for field in ("strict_v1", "fingerprint", "compiler", "stale", "rejected", "seed"):
            header = deepcopy(self.rows[0])
            dense = next(r for r in header["anchors"] if r["kind"] == "dense")
            if field == "strict_v1":
                header[field] = True
            elif field == "seed":
                header[field] += 1
            elif field in ("fingerprint", "compiler"):
                header["builds"]["funded"][field] = header["builds"]["delta"][field]
            elif field == "rejected":
                del dense[field]["older"]
            else:
                dense[field] = dense["model"]["wire_sha256"]
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader.check_header(header, self.rules[0], report.baseline(),
                                    {r["case"]: r for r in report.baseline() if "wire_sha256" in r})

    def test_holdout_rejects_changed_results_and_missing_comparisons(self):
        for key in ("model", "inputs", "missing", "native", "records", "work", "metrics"):
            rows = report.read(DATA/"holdout.jsonl")
            row = rows[-1]
            if key == "metrics":
                row[key].pop()
            elif type(row[key]) is int:
                row[key] -= 1
            else:
                row[key] = "0"*64
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.holdout(rows)

    def test_no_public_answer_no_private_export_on_node_refusal(self):
        end = next(r for r in self.rows if r.get("kind") == "dense" and r["n"] == 32 and "profile" in r)
        prediction = end["model"]
        self.assertLess(prediction["bytes"], model.BYTES)
        self.assertGreater(prediction["nodes"], model.NODES)
        self.assertEqual(end["profile"]["evidence_nodes"], model.NODES)
        self.assertEqual(end["matrix_sha256"], prediction["matrix_sha256"])
        self.assertIs(end["verified"], False)
        for build in ("reference", "delta", "funded"):
            row = next(r for r in self.rows if r.get("build") == build and r["kind"] == "dense" and r["n"] == 32)
            sample, limit = row["sample"], row["limit"]
            reader.check_sample(sample, prediction, limit)
            self.assertEqual(sample["bytes"], 0)
            self.assertIsNone(sample["wire_sha256"])
            for change in (dict(status="complete"), dict(bytes=prediction["bytes"]),
                           dict(wire_sha256=prediction["wire_sha256"]), dict(process_ms=12001)):
                with self.subTest(build=build, change=change), self.assertRaises(ValueError):
                    reader.check_sample(dict(sample, **change), prediction, limit)

    def test_consistently_relabelled_refusal_is_still_wrong(self):
        rows = deepcopy(self.rows[1:-1])
        for r in rows:
            if r["kind"] == "path" and r["n"] == 16 and r.get("limit") == model.STRICT:
                r["sample"]["diagnostic"]["where"] = "rule 2 condition 2"
        with self.assertRaisesRegex(ValueError, "changed refusal"):
            reader.capacity(rows)

    def test_memory_followup_keeps_each_order_and_comparator(self):
        rows = report.read(DATA/"memory.jsonl")
        with self.assertRaises(ValueError):
            memory.summarize(rows[:-2]+rows[-1:])
        for comparator in memory.NAMES[:-1]:
            for order in (0, 1):
                for row in rows[1:-1]:
                    # Four high outliers must not move the median.
                    value = 1000 if row["build"] == comparator else 1200
                    if row["build"] == "delta":
                        value = 1500 if row["group"] < 4 else 1050+int(row["order"] == order)
                    row["peak_kib"] = value
                alerts = memory.summarize(rows)["alerts"]
                with self.subTest(comparator=comparator, order=order):
                    self.assertEqual([r for r in alerts if r[2] == "peak_kib"],
                                     [[order, comparator, "peak_kib", 1000, 1051]])

    def test_fixed_schedule_exact_work_proof_and_physical_visits(self):
        rows = self.rows[1:-1]
        first_end = next(i for i, r in enumerate(rows) if "model" in r)
        for key in ("build", "limit", "trial", "work", "wire_sha256", "visits", "evidence_nodes",
                    "matrix_sha256", "audits"):
            changed = deepcopy(rows)
            if key in ("build", "limit", "trial"):
                changed[0][key] = changed[1][key] if key == "build" else changed[0][key]+1
            elif key in ("work", "wire_sha256"):
                for r in changed[:first_end]:
                    if r["limit"] == model.PRIVATE:
                        sample = r["sample"]
                        sample[key] = "0"*64 if key == "wire_sha256" else sample[key]+1
            elif key == "audits":
                del changed[first_end]["audits"]["delta"]
            elif key == "matrix_sha256":
                changed[first_end][key] = "0"*64
            else:
                changed[first_end]["profile"][key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                reader.capacity(changed)


if __name__ == "__main__":
    unittest.main()
