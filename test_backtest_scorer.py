import unittest
from datetime import datetime, timedelta, timezone

import numpy as np

from backtest_scorer import score
from chiller_surge_prototype import SURGE_AT, simulate


class BacktestScorerTests(unittest.TestCase):
    def test_scores_simulated_event(self):
        data = simulate()
        start = datetime(2026, 12, 13, tzinfo=timezone.utc)
        times = [start + timedelta(minutes=i) for i in range(5000)]
        quality_ok = np.ones(5000, dtype=bool)
        events = np.zeros(5000, dtype=int)
        events[SURGE_AT] = 1
        result = score(times, data, quality_ok, events, baseline_end=3000)
        self.assertEqual(result["events"], 1)
        self.assertEqual(result["missed_events_no_early_warning"], 0)
        self.assertEqual(result["lead_times"]["early_warning"]["median_lead_minutes"], 450)
        self.assertEqual(result["insufficient_data_rows"], 0)

    def test_bad_quality_is_counted_not_normal(self):
        data = simulate()
        start = datetime(2026, 12, 13, tzinfo=timezone.utc)
        times = [start + timedelta(minutes=i) for i in range(5000)]
        quality_ok = np.ones(5000, dtype=bool)
        quality_ok[100:110] = False
        events = np.zeros(5000, dtype=int)
        result = score(times, data, quality_ok, events, baseline_end=3000)
        self.assertEqual(result["insufficient_data_rows"], 10)


if __name__ == "__main__":
    unittest.main()
