import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

from ingestion_and_response import REQUIRED_POINTS, TrendPoint, cusum_positive, response_checklist, validate_frame

NOW = datetime(2026, 12, 13, tzinfo=timezone.utc)


def good_frame():
    return [TrendPoint(pid, NOW, 1.0, unit, "GOOD") for pid, unit in REQUIRED_POINTS.items()]


class IngestionResponseTests(unittest.TestCase):
    def test_good_frame_is_data_ok_but_never_action_allowed(self):
        result = validate_frame(good_frame(), NOW)
        self.assertEqual(result["state"], "DATA_OK")
        self.assertFalse(result["action_allowed"])

    def test_missing_point_fails_closed(self):
        result = validate_frame(good_frame()[:-1], NOW)
        self.assertEqual(result["state"], "INSUFFICIENT_DATA")

    def test_stale_point_fails_closed(self):
        frame = good_frame()
        frame[0] = TrendPoint(frame[0].point_id, NOW - timedelta(minutes=10), 1.0, frame[0].unit, "GOOD")
        self.assertEqual(validate_frame(frame, NOW)["state"], "INSUFFICIENT_DATA")

    def test_wrong_unit_fails_closed(self):
        frame = good_frame()
        frame[0] = TrendPoint(frame[0].point_id, NOW, 1.0, "°C", "GOOD")
        self.assertEqual(validate_frame(frame, NOW)["state"], "INSUFFICIENT_DATA")

    def test_cusum_accumulates_sustained_drift(self):
        self.assertGreater(cusum_positive(np.ones(20))[-1], 5)
        self.assertEqual(cusum_positive(np.zeros(20))[-1], 0)

    def test_response_stages_no_setpoint_writes(self):
        result = response_checklist(3, ["Condenser pressure"])
        self.assertEqual(result["setpoint_writes"], [])
        self.assertTrue(result["human_approval_required"])


if __name__ == "__main__":
    unittest.main()
