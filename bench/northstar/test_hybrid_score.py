"""Threats to the matched comparison, including missing work and partial evidence."""

from copy import deepcopy
from pathlib import Path
import unittest

from grade_hybrid import SECOND, accounting, detected, evidence_accounting, lines, right_layer
from hybrid_cases import archive, evidence_input, evidence_units
from hybrid_check import model_for, original, trace_check


ROOT = Path("hybrid_run")


class HybridScore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.done = {(r["version"], r["stage"]): r for r in lines(ROOT / "attempts.jsonl")}

    def test_cost_includes_zen_once_and_only_addition_needs_baseline(self):
        records = {k: self.done["director", k] for k in ("zen", "index", "replace", "extra")}
        for stage in ("index", "replace", "extra"):
            entry = records[stage]
            shared = records["zen"]["elapsed_ns"]
            if stage == "extra":
                shared += records["index"]["elapsed_ns"]
            self.assertEqual(entry["charged_ns"], entry["elapsed_ns"] + shared)
            for charge in (entry["elapsed_ns"], entry["charged_ns"] + shared):
                with self.assertRaisesRegex(ValueError, "shared cost"):
                    accounting(dict(entry, charged_ns=charge), self.done)

    def test_completed_addition_needs_completed_baseline(self):
        bad = self.done.copy()
        bad["director", "index"] = dict(status="timeout")
        with self.assertRaisesRegex(ValueError, "prerequisite"):
            accounting(bad["director", "extra"], bad)
        skipped = dict(version="director", stage="extra", children=0, status="unattempted")
        accounting(skipped, bad)
        with self.assertRaisesRegex(ValueError, "prerequisite"):
            accounting(skipped, self.done)
        with self.assertRaisesRegex(ValueError, "prerequisite"):
            accounting(dict(skipped, children=1), bad)
        accounting(bad["director", "replace"], bad)

    def test_completion_requires_each_worker_and_the_expected_native_processes(self):
        for stage in ("index", "replace", "extra"):
            row = self.done["director", stage]
            for role in ("producer", "check"):
                for duration in (0, -1, True, row["elapsed_ns"]):
                    changed = dict(row[role], elapsed_ns=duration)
                    with self.assertRaisesRegex(ValueError, "timing|unlaunched"):
                        accounting(dict(row, **{role: changed}), self.done)
                changed = dict(row[role], native_kib=800 if stage == "index" else 0)
                count = row["children"] + (1 if stage == "index" else -1)
                with self.assertRaisesRegex(ValueError, "native process"):
                    accounting(dict(row, children=count, **{role: changed}), self.done)

    def test_expired_budget_before_launch_or_after_production(self):
        row = self.done["director", "extra"]
        shared = row["charged_ns"] - row["elapsed_ns"]
        deadline = 12 * SECOND
        expired = dict(status="timeout", elapsed_ns=0, results=[])
        late = dict(row, status="timeout", elapsed_ns=deadline-shared+1, charged_ns=deadline+1)
        accounting(late, self.done)
        stopped = dict(late, check=expired, children=2)
        accounting(stopped, self.done)
        with self.assertRaisesRegex(ValueError, "process count"):
            accounting(dict(stopped, children=4), self.done)
        with self.assertRaisesRegex(ValueError, "shared cost"):
            accounting(dict(stopped, charged_ns=stopped["elapsed_ns"]), self.done)
        with self.assertRaisesRegex(ValueError, "early timeout"):
            accounting(dict(row, status="timeout", check=expired, children=2), self.done)
        skipped = dict(late, producer=expired, children=0, artifact_bytes=0)
        del skipped["check"]
        accounting(skipped, self.done)
        with self.assertRaisesRegex(ValueError, "unlaunched artifact"):
            accounting(dict(skipped, artifact_bytes=1), self.done)

    def test_interrupted_worker_and_replay_refusal_are_distinct(self):
        row = self.done["director", "replace"]
        killed = dict(status="memory_limit", elapsed_ns=row["check"]["elapsed_ns"], results=[],
                      code=-9, detail="MemoryError", partial="")
        stopped = dict(row, status="memory_limit", check=killed, children=3)
        accounting(stopped, self.done)
        with self.assertRaisesRegex(ValueError, "stage outcome"):
            accounting(dict(stopped, status="timeout"), self.done)
        refused = deepcopy(row)
        refused["check"]["results"][1]["replay"]["status"] = "resource_limit"
        accounting(dict(refused, status="work_refusal"), self.done)
        with self.assertRaisesRegex(ValueError, "stage outcome"):
            accounting(refused, self.done)

    def test_native_reply_proves_launch_even_when_worker_stops(self):
        row = self.done["director", "replace"]
        partial = dict(row["check"], status="rejected", detail="later row",
                       results=row["check"]["results"][:1])
        stopped = dict(row, status="rejected", check=partial)
        accounting(stopped, self.done)
        with self.assertRaisesRegex(ValueError, "native process"):
            accounting(dict(stopped, check=dict(partial, native_kib=0), children=3), self.done)
        # Rejection before the first replay can precede native startup.
        accounting(dict(stopped, check=dict(partial, native_kib=0, results=[]), children=3), self.done)
        producer = dict(row["producer"], status="incomplete",
                        detail=dict(failure="incomplete_search", detail="incomplete"))
        halted = dict(row, status="incomplete", producer=producer, children=2)
        del halted["check"]
        accounting(halted, self.done)
        with self.assertRaisesRegex(ValueError, "native process"):
            accounting(dict(halted, producer=dict(producer, native_kib=0), children=1), self.done)

    def test_evidence_worker_counts_and_deadlines(self):
        for raw in lines(ROOT / "evidence.jsonl"):
            evidence_accounting(raw)
            with self.assertRaisesRegex(ValueError, "process count"):
                evidence_accounting(dict(raw, children=raw["children"]+1))
            with self.assertRaisesRegex(ValueError, "evidence outcome"):
                evidence_accounting(dict(raw, elapsed_ns=12*SECOND+1))
            stopped = dict(raw, status="timeout", children=0, elapsed_ns=12*SECOND+1,
                           check=dict(status="timeout", elapsed_ns=0, results=[]))
            evidence_accounting(stopped)

    def test_every_challenge_has_one_control_and_no_double_counting(self):
        units = evidence_units()
        self.assertEqual(len(units), 56)
        pairs = {(u["method"], u["case"]) for u in units}
        self.assertEqual(len(pairs), 28)
        for pair in pairs:
            self.assertEqual(sorted(u["arm"] for u in units if (u["method"], u["case"]) == pair),
                             ["challenge", "control"])

    def test_unchanged_claim_but_wrong_unused_body(self):
        unit = dict(method="zen-both", case="drop-same", arm="challenge")
        before = evidence_input(ROOT, dict(unit, arm="control"))
        after = evidence_input(ROOT, unit)
        for key in ("job", "request", "trace"):
            self.assertEqual(before[key], after[key])
        for name in ("index", "native"):
            expected, changed = before["parts"][name], after["parts"][name]
            self.assertEqual(expected["claim"], changed["claim"])
            self.assertEqual(expected["assignment"], changed["assignment"])
        self.assertNotEqual(before["parts"]["index"]["eligible"], after["parts"]["index"]["eligible"])
        self.assertNotEqual(before["parts"]["native"]["wire"], after["parts"]["native"]["wire"])

    def test_trace_handoff_even_when_permission_matches(self):
        data = evidence_input(ROOT, dict(method="zen-both", case="drop-change", arm="control"))
        review = original(data["job"], 1, True)
        model = model_for(review)
        trace = data["trace"]
        # Restored nodes share pass-through values. Change just one copy.
        second = trace["response"]["trace"]["hits2"]
        second["input"] = deepcopy(second["input"])
        second["input"]["reports"]["director"] = True
        with self.assertRaisesRegex(ValueError, "hits2"):
            trace_check(review, model, data["request"], trace)

    def test_right_answer_wrong_layer_or_interrupted_check(self):
        unit = dict(method="zen-logibra", case="drop-same", arm="challenge")
        part = dict(business="accepted", translation="translation", trace="accepted",
                    replay=dict(embedded=dict(status="accepted"), expected=dict(status="different_request")))
        self.assertTrue(right_layer(unit, "native", part))
        part["replay"]["expected"]["status"] = "invalid"
        self.assertTrue(detected(part))
        self.assertFalse(right_layer(unit, "native", part))
        part["replay"]["expected"]["status"] = "resource_limit"
        self.assertIsNone(detected(part))

    def test_fresh_addition_keeps_only_the_new_derivation(self):
        _, extra = archive(ROOT, "director", "extra")
        _, complete = archive(ROOT, "director", "replace")
        for a, b in zip(extra, complete, strict=True):
            self.assertEqual(set(a["claim"]), {"rows", "state"})
            self.assertEqual(a["wire"], b["wire"])


if __name__ == "__main__":
    unittest.main()
