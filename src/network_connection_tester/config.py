from dataclasses import dataclass


@dataclass(frozen=True)
class TestConfig:
    target_host: str = "gotoresolve.com"
    availability_timeout_seconds: float = 5.0
    threshold_mb_per_second: float = 500.0
    sample_count: int = 3
    # Open policy decision: MB/s vs Mbps. Current implementation follows PRD default MB/s.
    speed_unit: str = "MB/s"

    download_test_url: str = "https://speed.hetzner.de/10MB.bin"
    upload_test_url: str = "https://httpbin.org/post"
    upload_payload_bytes: int = 2_000_000

    history_file_name: str = ".network-connection-tester-history.json"
    history_limit: int = 20
