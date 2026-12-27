"""Discovery witnesses and whole-batch completion are distinct observations."""

import unittest

from grade_logibra import discovery_score, telemetry


class Score(unittest.TestCase):
    def test_source_detection_survives_timeout_and_partial_native_replay(self):
        result = dict(first={"violation": 2}, decision="violation",
                      replays=[{"index": 1}, {"index": 2}])
        for replayed, both in ((0, 0), (5, 0), (6, 1)):
            score = discovery_score(result, True, "timeout", replayed)
            self.assertEqual((score["detected"], score["partial_detections"], score["missed"]),
                             (1, 1, 0))
            self.assertEqual(score["violation_replayed_in_time"], both)
            self.assertEqual(score["preserved_on_grid"], 0)
        complete = discovery_score(result, True, "complete", 6)
        self.assertEqual((complete["detected"], complete["partial_detections"]), (1, 0))

    def test_preservation_requires_completed_batch(self):
        result = dict(first={}, decision="preserved_on_grid", replays=[])
        for status, expected in (("complete", 1), ("timeout", 0)):
            score = discovery_score(result, False, status, 100)
            self.assertEqual((score["preserved_on_grid"], score["inconclusive"]),
                             (expected, 1 - expected))
            self.assertEqual(score["detected"], 0)

    def test_absent_confirmation_cannot_support_a_detection(self):
        result = dict(first={"violation": 0}, decision="violation", replays=[{"index": 1}])
        with self.assertRaisesRegex(ValueError, "unconfirmed"):
            discovery_score(result, True, "timeout", 4)

    def test_final_status_needs_timely_and_complete_replays(self):
        attempt = dict(status="complete", replay_cpu_us=[2], children=4, total_ns=12_000_000_001)
        with self.assertRaisesRegex(ValueError, "incomplete replay"):
            telemetry(attempt, dict(calls=2))
        with self.assertRaisesRegex(ValueError, "deadline"):
            telemetry(attempt, dict(calls=1))
        attempt.update(status="timeout", stopped="check", producer_ns=1)
        self.assertEqual(telemetry(attempt, dict(calls=2)), 1)
        with self.assertRaisesRegex(ValueError, "too many"):
            telemetry(attempt, dict(calls=0))


if __name__ == "__main__":
    unittest.main()
