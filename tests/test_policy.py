from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from network_connection_tester.engine import evaluate_policy


class PolicyTests(unittest.TestCase):
    def test_policy_pass_when_all_above_threshold(self) -> None:
        decision = evaluate_policy(True, 500.01, 600.0, 500.0)
        self.assertEqual(decision.endpoint_status, "Pass")
        self.assertEqual(decision.speed_status, "Pass")
        self.assertEqual(decision.overall_status, "Pass")


    def test_policy_fails_at_or_below_threshold(self) -> None:
        decision = evaluate_policy(True, 500.0, 700.0, 500.0)
        self.assertEqual(decision.speed_status, "Fail")
        self.assertEqual(decision.overall_status, "Fail")


    def test_policy_fails_if_endpoint_unreachable(self) -> None:
        decision = evaluate_policy(False, 700.0, 700.0, 500.0)
        self.assertEqual(decision.endpoint_status, "Fail")
        self.assertEqual(decision.overall_status, "Fail")


if __name__ == "__main__":
    unittest.main()
