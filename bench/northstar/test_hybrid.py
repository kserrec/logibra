"""Unassigned source, altered models and live native proofs. No engine wheels."""

from copy import deepcopy
from datetime import date
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from collect_hybrid import arm, prerequisites
from hybrid_cases import archive, artifact, path
from hybrid_check import challenge, original, requests, verify_batch
from hybrid_worker import omit_director, produce
from policy_map import START, Row
from zen_graph import Source, document


def fixture():
    flags = "waiver director pending clear block external".split()
    stop = date(2026, 1, 1)
    domain = dict(id="sample", question="release", flags=flags, fixed=[], days=["2025-07-01"],
                  prices=[5000], contract="complete_review")
    def row(key, body, conclusion):
        return Row(key, key, tuple(body.split()), conclusion, 0, 10001, START, stop)
    stages = ((row("D01", "clear", "credit.support"),
               row("D02", "waiver director", "credit.support"),
               row("D04", "block", "release.opposition")),
              (row("D03", "credit.support", "release.support"),))
    model = Source("sample", frozenset(flags), stages, stop)
    return dict(task="review", domain=domain, sources=[dict(version=model.version, graph=document(model))])


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.job = fixture()

    def write(self, stage, destination=None):
        with path(self.directory, "sample", destination or stage).open("x") as stream:
            produce(self.job, 0, stage, self.directory, stream, SUPPORT)

    def test_omission_only_changes_imported_copy(self):
        before = deepcopy(self.job)
        revised = omit_director(self.job, 0)
        self.assertEqual(self.job, before)
        left, right = [original(j, 0, True) for j in (before, revised)]
        self.assertEqual(left.rules["D02"][0], ["director", "waiver"])
        self.assertEqual(right.rules["D02"][0], ["waiver"])
        self.assertEqual((left.states[8], right.states[8]), (1, 1))
        self.assertEqual((left.states[1], right.states[1]), (0, 1))
        self.assertEqual((left.states[17], right.states[17]), (2, 3))

    def test_two_real_omission_records_with_distinct_effects(self):
        parts = {}
        for stage, name in (("drop-index", "index"), ("drop-replace", "native")):
            self.write(stage)
            header, records = archive(self.directory, "sample", stage)
            parts[name] = [artifact(header, row) for row in records]
        orders = list(requests(original(self.job, 0, True)))
        for mask, result in ((8, "accepted"), (1, "dependency")):
            payload = dict(job=self.job, side=0, trace=None, request=orders[mask],
                           parts={k: table[mask] for k, table in parts.items()})
            observed = challenge(payload, REPLAY)
            self.assertEqual(observed["index"]["translation"], "different")
            self.assertEqual(observed["native"]["translation"], "translation")
            for part in observed.values():
                self.assertEqual(part["business"], result)
            checks = observed["native"]["replay"]
            self.assertEqual(checks["embedded"]["status"], "accepted")
            self.assertEqual(checks["expected"]["status"], "different_request")

    def test_added_proof_compared_with_saved_baseline(self):
        # Pass an altered index as the prior result. On mask 1 its
        # applications differ even though the assignment tag is intact.
        self.write("drop-index", "index")
        self.write("extra")
        verified = verify_batch(self.job, 0, "extra", self.directory, REPLAY)
        self.assertEqual(next(verified)["replay"]["status"], "accepted")
        with self.assertRaisesRegex(ValueError, "extra derivation"):
            next(verified)

    def test_budget_and_prerequisites(self):
        self.assertEqual(prerequisites("replace"), ["zen"])
        self.assertEqual(prerequisites("extra"), ["zen", "index"])
        result = arm(self.job, 0, "extra", self.directory, SUPPORT, REPLAY,
                     [dict(status="complete"), dict(status="timeout")])
        self.assertEqual(result["status"], "unattempted")
        self.assertEqual(result["children"], 0)
        result = arm(self.job, 0, "replace", self.directory, SUPPORT, REPLAY,
                     [dict(status="complete", elapsed_ns=12_000_000_000)])
        self.assertEqual(result["status"], "timeout")
        self.assertEqual(result["children"], 0)
        self.assertEqual(result["artifact_bytes"], 0)
        self.assertFalse(path(self.directory, "sample", "replace").exists())


if __name__ == "__main__":
    SUPPORT, REPLAY = map(Path, sys.argv[1:3])
    SUPPORT, REPLAY = SUPPORT.resolve(), REPLAY.resolve()
    del sys.argv[1:3]
    unittest.main()
