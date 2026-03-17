from pathlib import Path
import sys
import unittest
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from network_connection_tester.engine import _classify_url_error


class EngineDiagnosticsTests(unittest.TestCase):
    def test_timeout_errors_map_to_timeout_code(self) -> None:
        err = urllib.error.URLError("timed out")
        self.assertTrue(_classify_url_error(err).startswith("TIMEOUT:"))

    def test_tls_errors_map_to_tls_code(self) -> None:
        err = urllib.error.URLError("certificate verify failed")
        self.assertTrue(_classify_url_error(err).startswith("TLS_ERROR:"))

    def test_other_errors_map_to_network_code(self) -> None:
        err = urllib.error.URLError("connection reset")
        self.assertTrue(_classify_url_error(err).startswith("NETWORK_ERROR:"))


if __name__ == "__main__":
    unittest.main()
