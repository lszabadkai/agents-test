from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from network_connection_tester.config import TestConfig
from network_connection_tester.models import RunResult, StageResult, ThroughputSamples
from network_connection_tester.storage import append_history, load_history


class StorageTests(unittest.TestCase):
    def _result(self, index: int) -> RunResult:
        return RunResult(
            timestamp_utc=f"2026-03-17T00:00:{index:02d}Z",
            endpoint_status="Pass",
            speed_status="Pass",
            overall_status="Pass",
            download_samples=ThroughputSamples([600.0]),
            upload_samples=ThroughputSamples([600.0]),
            stages=[StageResult("Finalize", "Pass", 0, {})],
            diagnostics=[],
        )

    def test_history_retains_last_20_and_secure_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = TestConfig(history_file_name="history.json")
            with patch("network_connection_tester.storage.Path.home", return_value=Path(tmp)):
                for i in range(25):
                    append_history(cfg, self._result(i))

                history = load_history(cfg)
                self.assertEqual(len(history), 20)
                self.assertEqual(history[0]["timestamp_utc"], "2026-03-17T00:00:24Z")

                mode = stat.S_IMODE((Path(tmp) / "history.json").stat().st_mode)
                self.assertEqual(mode, 0o600)

    def test_symlink_history_path_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = TestConfig(history_file_name="history.json")
            home = Path(tmp)
            (home / "target.json").write_text("[]", encoding="utf-8")
            (home / "history.json").symlink_to(home / "target.json")

            with patch("network_connection_tester.storage.Path.home", return_value=home):
                with self.assertRaises(OSError):
                    append_history(cfg, self._result(0))


if __name__ == "__main__":
    unittest.main()
