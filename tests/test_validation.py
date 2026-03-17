from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from network_connection_tester.config import TestConfig
from network_connection_tester.validation import validate_config


class ValidationTests(unittest.TestCase):
    def _public_resolution(self):
        return [
            (
                None,
                None,
                None,
                None,
                ("93.184.216.34", 0),
            )
        ]

    def test_default_config_is_valid(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            validate_config(TestConfig())

    def test_localhost_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_config(TestConfig(target_host="localhost"))

    def test_private_ip_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_config(TestConfig(target_host="192.168.1.10"))

    def test_non_https_url_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            validate_config(TestConfig(download_test_url="http://example.com/file"))

    def test_timeout_bounds_are_enforced(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            with self.assertRaises(ValueError):
                validate_config(TestConfig(availability_timeout_seconds=0.1))
            with self.assertRaises(ValueError):
                validate_config(TestConfig(availability_timeout_seconds=40.0))

    def test_sample_bounds_are_enforced(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            with self.assertRaises(ValueError):
                validate_config(TestConfig(sample_count=0))
            with self.assertRaises(ValueError):
                validate_config(TestConfig(sample_count=11))

    def test_non_integer_sample_count_is_rejected(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            with self.assertRaises(ValueError):
                validate_config(TestConfig(sample_count=1.5))

    def test_bool_sample_count_is_rejected(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            with self.assertRaises(ValueError):
                validate_config(TestConfig(sample_count=True))

    def test_threshold_and_upload_payload_bounds(self) -> None:
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=self._public_resolution()):
            with self.assertRaises(ValueError):
                validate_config(TestConfig(threshold_mb_per_second=0))
            with self.assertRaises(ValueError):
                validate_config(TestConfig(upload_payload_bytes=500))
            with self.assertRaises(ValueError):
                validate_config(TestConfig(upload_payload_bytes=30_000_000))

    def test_resolved_private_address_is_rejected(self) -> None:
        private_resolution = [(None, None, None, None, ("127.0.0.1", 0))]
        with patch("network_connection_tester.validation.socket.getaddrinfo", return_value=private_resolution):
            with self.assertRaises(ValueError):
                validate_config(TestConfig(target_host="example.org"))


if __name__ == "__main__":
    unittest.main()
