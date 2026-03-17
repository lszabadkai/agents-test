from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from network_connection_tester.config import TestConfig
from network_connection_tester.engine import _StageRuntime, run_test
from network_connection_tester.models import StageResult, ThroughputSamples


class EnginePipelineTests(unittest.TestCase):
    def test_run_test_builds_expected_stage_sequence(self) -> None:
        config = TestConfig()

        with patch(
            "network_connection_tester.engine._run_dns_stage",
            return_value=_StageRuntime(StageResult("DNS", "Pass", 10, {}), []),
        ):
            with patch(
                "network_connection_tester.engine._run_endpoint_stage",
                return_value=_StageRuntime(StageResult("Endpoint", "Pass", 20, {}), []),
            ):
                with patch(
                    "network_connection_tester.engine._run_speed_stages",
                    return_value=(
                        _StageRuntime(StageResult("Download", "Pass", 30, {}), []),
                        _StageRuntime(StageResult("Upload", "Pass", 40, {}), []),
                        ThroughputSamples([700.0, 710.0, 705.0]),
                        ThroughputSamples([800.0, 790.0, 795.0]),
                    ),
                ):
                    result = run_test(config)

        self.assertEqual(result.endpoint_status, "Pass")
        self.assertEqual(result.speed_status, "Pass")
        self.assertEqual(result.overall_status, "Pass")
        self.assertEqual([stage.name for stage in result.stages], ["DNS", "Endpoint", "Download", "Upload", "Finalize"])


if __name__ == "__main__":
    unittest.main()
