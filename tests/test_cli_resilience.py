from contextlib import redirect_stderr
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from network_connection_tester.cli import main
from network_connection_tester.models import RunResult, StageResult, ThroughputSamples


def _fake_result() -> RunResult:
    return RunResult(
        timestamp_utc="2026-03-17T00:00:00Z",
        endpoint_status="Pass",
        speed_status="Pass",
        overall_status="Pass",
        download_samples=ThroughputSamples([600.0]),
        upload_samples=ThroughputSamples([600.0]),
        stages=[StageResult("Finalize", "Pass", 0, {})],
        diagnostics=[],
    )


class CliResilienceTests(unittest.TestCase):
    def _public_resolution(self):
        return [(None, None, None, None, ("93.184.216.34", 0))]

    def test_invalid_config_returns_error_code(self) -> None:
        with patch.object(sys, "argv", ["tester", "--host", "localhost"]):
            code = main()
        self.assertEqual(code, 2)

    def test_invalid_samples_are_rejected(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            with patch.object(sys, "argv", ["tester", "--samples", "0"]):
                code = main()

        self.assertEqual(code, 2)

    def test_history_failure_is_non_fatal(self) -> None:
        stderr = io.StringIO()
        with patch.object(sys, "argv", ["tester"]):
            with patch("network_connection_tester.cli.run_test", return_value=_fake_result()):
                with patch("network_connection_tester.cli.validate_config"):
                    with patch("network_connection_tester.cli.append_history", side_effect=OSError("no write")):
                        with redirect_stderr(stderr):
                            code = main()

        self.assertEqual(code, 0)
        self.assertIn("failed to persist history", stderr.getvalue())

    def test_export_failure_is_non_fatal(self) -> None:
        stderr = io.StringIO()
        with patch.object(sys, "argv", ["tester", "--export-json", "../bad.json"]):
            with patch("network_connection_tester.cli.run_test", return_value=_fake_result()):
                with patch("network_connection_tester.cli.validate_config"):
                    with patch("network_connection_tester.cli.append_history"):
                        with patch("network_connection_tester.cli.export_json", side_effect=ValueError("bad path")):
                            with redirect_stderr(stderr):
                                code = main()

        self.assertEqual(code, 0)
        self.assertIn("failed to export JSON report", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
