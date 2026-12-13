import unittest

from chiller_surge_prototype import DEGRADATION_START, SURGE_AT, analyze, simulate


class ChillerSurgePrototypeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = analyze(simulate())
        cls.metrics = cls.result["metrics"]

    def test_no_false_alerts_before_degradation(self):
        self.assertEqual(self.metrics["false_alert_minutes_before_degradation"], 0)

    def test_alerts_escalate_before_surge(self):
        self.assertLess(self.metrics["first_watch_min"], self.metrics["first_early_warning_min"])
        self.assertLess(self.metrics["first_early_warning_min"], self.metrics["first_critical_min"])
        self.assertLess(self.metrics["first_critical_min"], SURGE_AT)

    def test_lead_time_is_honest(self):
        self.assertEqual(self.metrics["early_warning_lead_minutes"], SURGE_AT - self.metrics["first_early_warning_min"])
        self.assertLess(self.metrics["early_warning_lead_minutes"], SURGE_AT - DEGRADATION_START)

    def test_simulated_status_and_human_gate(self):
        self.assertEqual(self.metrics["status"], "SIMULATED_PROTOTYPE_NOT_VALIDATED")
        self.assertIn("approval required", self.metrics["human_gate"])


if __name__ == "__main__":
    unittest.main()
