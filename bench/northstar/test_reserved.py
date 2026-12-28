"""Published assignments only. Protect deadlines, selection, obligations and denominators."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from challenge_cases import PUBLIC, generate
from check_python import check_points
from grade_hybrid import accounting
from grade_reserved import aggregate, roster
from reserved_cases import SEARCH, SECOND, digest, file_record, job_for, order, stages
from reserved_review import obligations
from reserved_search import adjudicate, attempt, enumerate_claims, grid, score
from zen_graph import decode, encode


class Reserved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = generate("discovery")[0]
        cls.job = job_for(cls.pair, PUBLIC)
        cls.name = cls.job["domain"]["id"]
        cls.root = Path("challenge_run")

    def test_disclosed_selection_and_method_schedule(self):
        for task in ("discovery", "review"):
            pair, = roster(task, "development", PUBLIC)
            with (self.root / task / "inputs.jsonl").open() as f:
                saved = decode(next(f))
            job = job_for(pair, PUBLIC)
            self.assertEqual(saved, {k: job[k] for k in ("sources", "domain")})
            self.assertEqual(set(job), {"sources", "domain", "task"} |
                             ({"seed"} if task == "discovery" else set()))
        self.assertCountEqual(order(self.job), SEARCH)
        self.assertEqual(decode(Path("property-draws.json").read_bytes())[self.name]["seed"],
                         self.job["seed"])

    def test_both_versions_share_one_deadline(self):
        pair = generate("review")[0]
        done, costs = {}, {}
        for stage, side, prior in stages(job_for(pair, PUBLIC), done):
            spent = sum(p["elapsed_ns"] for p in prior)
            entry = dict(elapsed_ns=SECOND, charged_ns=spent+SECOND, status="complete")
            done[stage, side] = entry
            if side:
                costs[stage] = entry["charged_ns"]//SECOND
        self.assertEqual(costs, dict(python=2, logibra=2, zen=2, index=4, replace=4, extra=6))
        stop = dict(version="new", stage="extra", status="unattempted", children=0)
        accounting(stop, {}, prior_stages=[dict(status="timeout")])
        with self.assertRaisesRegex(ValueError, "prerequisite"):
            accounting(stop, {}, prior_stages=[entry])

    def test_timeout_preserves_only_confirmed_discovery(self):
        for status in ("timeout", "process_failure", "memory_limit", "solver_timeout", "complete"):
            with self.subTest(status=status):
                result = score(True, "violation", status)
                self.assertEqual((result["correct"], result["detected"]), (1, 1))
                self.assertEqual((result["partial_detections"], result["correct_complete"]),
                                 (0, 1) if status == "complete" else (1, 0))
        for status in ("timeout", "unknown", "process_failure", "unattempted"):
            result = score(False, "preserved_on_grid", status)
            self.assertEqual((result["correct"], result["inconclusive_compliant"]), (0, 1))
            self.assertEqual(score(True, None, status)["misses"], 1)
        self.assertEqual(score(True, "violation", "complete", valid=False)["misses"], 1)
        self.assertEqual(score(False, "violation", "complete")["false_alarms"], 1)
        self.assertEqual(score(True, "preserved_on_grid", "complete")["false_preservation"], 1)

    def test_first_breach_needs_both_version_replays(self):
        # Isolate the reserved grader's replay accounting after the proof and
        # source checks. Other confirmed events can precede the first breach.
        records = [dict(point=[str(i), "2025-07-01", 5000, i]) for i in range(4)]
        job = dict(self.job, method="logibra")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "proofs.jsonl"
            path.write_bytes(b'{"summary":{}}\n')
            for index, needed in ((0, 2), (2, 6)):
                first = {"gain": 0, "violation": index}
                output = dict(records=records, decision="violation",
                              replays=[dict(index=i) for i in sorted(set(first.values()))])
                for count, expected in ((needed - 1, 0), (needed, 1), (needed + 1, 1)):
                    batch = output, dict(timed_replays=count)
                    with (
                        self.subTest(index=index, count=count),
                        patch("reserved_search.native", return_value=batch),
                        patch("reserved_search.enumerate_claims", return_value=first),
                    ):
                        _, _, _, totals = adjudicate(job, path, {"status": "timeout"},
                                                     None, None, None, None)
                        self.assertEqual(totals["breach_replayed_in_time"], expected)

    def test_common_subset_keeps_timeouts_and_unresolved(self):
        def example(status):
            methods = {m: dict(status="complete", counts={"evidence_bytes": 1}) for m in SEARCH}
            methods["logibra"]["status"] = status
            return dict(family="rewrite", methods=methods)
        cases = [example("timeout"), example("unsupported"), dict(example("complete"), unresolved="ZEN")]
        groups = aggregate("discovery", cases)["rewrite"]
        for m in SEARCH:
            self.assertEqual(groups["full"][m]["assigned"], 3)
            self.assertEqual(groups["common"][m]["assigned"], 2)
            self.assertEqual(groups["common"][m]["unresolved"], 1)
        self.assertEqual(groups["common"]["logibra"]["timeout"], 1)

    def test_intact_answer_does_not_excuse_a_missing_reason_or_edit(self):
        ref = dict(state="support-only", permit=True, reverse=[4],
                   support=dict(reasons=[1, 2], withdraw=[3], add=[]),
                   opposition=dict(reasons=[], withdraw=[], add=[4]))
        claim = dict(state=1, permit=True, reasons=[[1, 2], []], withdraw=[[3], []],
                     add=[[], [4]], reverse=[4])
        self.assertTrue(all(obligations(claim, ref).values()))
        for key, altered in dict(reasons=[[1], []], reverse=[], add=[[], []], withdraw=[[], []]).items():
            result = obligations(dict(claim, **{key: altered}), ref)
            self.assertTrue(result["answer"])
            self.assertFalse(result[key])
        self.assertFalse(obligations(dict(claim, state=True), ref)["answer"])

    def test_property_schedule_is_bound_to_its_request(self):
        job = dict(self.job, method="property")
        saved = decode(Path(f"python_run/discovery-property-{self.name}.json").read_bytes())
        draws = decode(Path("property-draws.json").read_bytes())
        check_points(job, saved["records"], draws)
        with self.assertRaisesRegex(ValueError, "schedule"):
            check_points(job, list(reversed(saved["records"])), draws)
        with self.assertRaisesRegex(ValueError, "schedule"):
            check_points(dict(job, seed=job["seed"]+1), saved["records"], draws)

    def test_missing_source_confirmation_or_grid_cell(self):
        with (self.root / "answers.jsonl").open() as stream:
            answers = next(r["answers"] for r in map(decode, stream) if r["id"] == self.name)
        cells = grid(self.job, self.pair.family, answers)
        with (self.root / "discovery" / (self.name + ".jsonl")).open() as stream:
            hits = {(r["version"], r["order"]): sum(r["matches"], []) for r in map(decode, stream)}
        saved = decode(Path(f"python_run/discovery-python-{self.name}.json").read_bytes())
        job = dict(self.job, method="python")
        enumerate_claims(job, saved, cells, hits, None)
        saved["replays"][0]["versions"].pop()
        with self.assertRaisesRegex(ValueError, "source version"):
            enumerate_claims(job, saved, cells, hits, None)
        with self.assertRaises(ValueError):
            grid(self.job, self.pair.family, answers[:-1])

    def test_artifact_and_timing_are_bound(self):
        job = dict(self.job, method="python")
        data = encode(job).encode()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.json"
            path.write_bytes(b"{}")
            row = dict(task="discovery", method="python", id=self.name, assignment=digest(data),
                       source_bytes=len(data), children=2, total_ns=10, producer_ns=6, check_ns=3,
                       status="complete", record=file_record(path))
            attempt(job, row, path)
            for change in (dict(id="elsewhere"), dict(assignment="stale"), dict(children=0),
                           dict(producer_ns=0), dict(total_ns=8), dict(status="timeout")):
                with self.assertRaises(ValueError):
                    attempt(job, dict(row, **change), path)
            path.write_bytes(b"[]")
            with self.assertRaisesRegex(ValueError, "retained bytes"):
                attempt(job, row, path)


if __name__ == "__main__":
    unittest.main()
