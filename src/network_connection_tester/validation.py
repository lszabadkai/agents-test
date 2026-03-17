from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from .config import TestConfig

MAX_TIMEOUT_SECONDS = 30.0
MIN_TIMEOUT_SECONDS = 0.5
MAX_SAMPLE_COUNT = 10
MIN_SAMPLE_COUNT = 1
MAX_UPLOAD_PAYLOAD_BYTES = 20_000_000
MIN_UPLOAD_PAYLOAD_BYTES = 1_024


def _is_disallowed_ip(ip: ipaddress._BaseAddress) -> bool:
    return (
        ip.is_loopback
        or ip.is_private
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_unspecified
        or ip.is_reserved
    )


def validate_public_host(host: str) -> None:
    stripped = host.strip().lower()
    if not stripped:
        raise ValueError("Host is required")
    if stripped == "localhost":
        raise ValueError("Host 'localhost' is not allowed")

    try:
        parsed_ip = ipaddress.ip_address(stripped)
    except ValueError:
        parsed_ip = None

    if parsed_ip and _is_disallowed_ip(parsed_ip):
        raise ValueError("Private, loopback, and special-use IP targets are not allowed")


def _extract_ip_candidates(getaddrinfo_result: list[tuple]) -> list[ipaddress._BaseAddress]:
    candidates: list[ipaddress._BaseAddress] = []
    for entry in getaddrinfo_result:
        sockaddr = entry[4]
        if not sockaddr:
            continue
        ip_text = sockaddr[0]
        try:
            candidates.append(ipaddress.ip_address(ip_text))
        except ValueError:
            continue
    return candidates


def validate_resolved_public_host(host: str) -> None:
    try:
        resolved = socket.getaddrinfo(host, None)
    except socket.gaierror as exc:
        raise ValueError(f"unable to resolve host '{host}'") from exc

    ips = _extract_ip_candidates(resolved)
    if not ips:
        raise ValueError(f"unable to resolve host '{host}'")

    if any(_is_disallowed_ip(ip) for ip in ips):
        raise ValueError("Resolved host points to a blocked private or special-use address")


def validate_https_url(value: str, field_name: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"{field_name} must be a valid HTTPS URL")
    if parsed.hostname is None:
        raise ValueError(f"{field_name} must include a hostname")

    validate_public_host(parsed.hostname)
    validate_resolved_public_host(parsed.hostname)


def validate_config(config: TestConfig) -> None:
    validate_public_host(config.target_host)
    validate_resolved_public_host(config.target_host)
    validate_https_url(config.download_test_url, "download_test_url")
    validate_https_url(config.upload_test_url, "upload_test_url")

    if not MIN_TIMEOUT_SECONDS <= config.availability_timeout_seconds <= MAX_TIMEOUT_SECONDS:
        raise ValueError(
            f"timeout must be between {MIN_TIMEOUT_SECONDS} and {MAX_TIMEOUT_SECONDS} seconds"
        )

    if not isinstance(config.sample_count, int) or isinstance(config.sample_count, bool):
        raise ValueError("samples must be an integer")

    if not MIN_SAMPLE_COUNT <= config.sample_count <= MAX_SAMPLE_COUNT:
        raise ValueError(f"samples must be between {MIN_SAMPLE_COUNT} and {MAX_SAMPLE_COUNT}")

    if config.threshold_mb_per_second <= 0:
        raise ValueError("threshold must be greater than 0")

    if not MIN_UPLOAD_PAYLOAD_BYTES <= config.upload_payload_bytes <= MAX_UPLOAD_PAYLOAD_BYTES:
        raise ValueError(
            f"upload payload must be between {MIN_UPLOAD_PAYLOAD_BYTES} and {MAX_UPLOAD_PAYLOAD_BYTES} bytes"
        )
