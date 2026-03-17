from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .config import TestConfig
from .models import PolicyDecision, RunResult, StageResult, ThroughputSamples, utc_now_iso
from .validation import validate_public_host, validate_resolved_public_host

USER_AGENT = "network-connection-tester/0.1.0"


def _diag(code: str, message: str) -> str:
    return f"{code}: {message}"


def _classify_url_error(exc: urllib.error.URLError) -> str:
    reason = str(getattr(exc, "reason", "")).lower()
    if "timed out" in reason:
        return _diag("TIMEOUT", "Request timed out")
    if "ssl" in reason or "certificate" in reason or "tls" in reason:
        return _diag("TLS_ERROR", "TLS validation failed")
    return _diag("NETWORK_ERROR", "Network request failed")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ARG002
        return None


_NO_REDIRECT_OPENER = urllib.request.build_opener(_NoRedirectHandler())


def _safe_open(request: urllib.request.Request, timeout: float):
    return _NO_REDIRECT_OPENER.open(request, timeout=timeout)


def _validate_runtime_host(host: str) -> None:
    validate_public_host(host)
    validate_resolved_public_host(host)


def _validate_runtime_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname is None:
        raise ValueError("URL must include a hostname")
    _validate_runtime_host(parsed.hostname)


@dataclass(frozen=True)
class _StageRuntime:
    result: StageResult
    diagnostics: list[str]


def _run_dns_stage(config: TestConfig) -> _StageRuntime:
    start = time.perf_counter()
    diagnostics: list[str] = []

    try:
        _validate_runtime_host(config.target_host)
        addresses = socket.getaddrinfo(config.target_host, 443)
        duration_ms = int((time.perf_counter() - start) * 1000)
        details = {
            "address_count": len(addresses),
            "host": config.target_host,
        }
        return _StageRuntime(StageResult("DNS", "Pass", duration_ms, details), diagnostics)
    except ValueError:
        duration_ms = int((time.perf_counter() - start) * 1000)
        diagnostics.append(_diag("TARGET_BLOCKED", "Target host is blocked by security policy"))
        return _StageRuntime(
            StageResult("DNS", "Fail", duration_ms, {"host": config.target_host}),
            diagnostics,
        )
    except socket.gaierror:
        duration_ms = int((time.perf_counter() - start) * 1000)
        diagnostics.append(_diag("DNS_ERROR", "DNS lookup failed"))
        return _StageRuntime(
            StageResult("DNS", "Fail", duration_ms, {"host": config.target_host}),
            diagnostics,
        )


def _run_endpoint_stage(config: TestConfig) -> _StageRuntime:
    start = time.perf_counter()
    diagnostics: list[str] = []

    request = urllib.request.Request(
        f"https://{config.target_host}",
        method="HEAD",
        headers={"User-Agent": USER_AGENT},
    )

    try:
        _validate_runtime_host(config.target_host)
        with _safe_open(request, timeout=config.availability_timeout_seconds) as response:
            status_code = int(getattr(response, "status", 0) or 0)
        duration_ms = int((time.perf_counter() - start) * 1000)
        status = "Pass" if 200 <= status_code < 500 else "Fail"
        if status == "Fail":
            diagnostics.append(_diag("ENDPOINT_HTTP_STATUS", f"Endpoint returned status {status_code}"))
        return _StageRuntime(
            StageResult(
                "Endpoint",
                status,
                duration_ms,
                {"status_code": status_code, "host": config.target_host},
            ),
            diagnostics,
        )
    except TimeoutError:
        duration_ms = int((time.perf_counter() - start) * 1000)
        diagnostics.append(_diag("TIMEOUT", "Endpoint availability check timed out"))
        return _StageRuntime(StageResult("Endpoint", "Fail", duration_ms, {"host": config.target_host}), diagnostics)
    except ValueError:
        duration_ms = int((time.perf_counter() - start) * 1000)
        diagnostics.append(_diag("TARGET_BLOCKED", "Endpoint host is blocked by security policy"))
        return _StageRuntime(StageResult("Endpoint", "Fail", duration_ms, {"host": config.target_host}), diagnostics)
    except urllib.error.HTTPError as exc:
        duration_ms = int((time.perf_counter() - start) * 1000)
        if 300 <= exc.code < 400:
            diagnostics.append(_diag("REDIRECT_BLOCKED", "Redirects are disabled by security policy"))
        else:
            diagnostics.append(_diag("ENDPOINT_HTTP_STATUS", f"Endpoint returned status {exc.code}"))
        return _StageRuntime(StageResult("Endpoint", "Fail", duration_ms, {"host": config.target_host}), diagnostics)
    except urllib.error.URLError as exc:
        duration_ms = int((time.perf_counter() - start) * 1000)
        diagnostics.append(_classify_url_error(exc))
        return _StageRuntime(StageResult("Endpoint", "Fail", duration_ms, {"host": config.target_host}), diagnostics)
    except Exception:  # noqa: BLE001
        duration_ms = int((time.perf_counter() - start) * 1000)
        diagnostics.append(_diag("ENDPOINT_ERROR", "Endpoint check failed"))
        return _StageRuntime(StageResult("Endpoint", "Fail", duration_ms, {"host": config.target_host}), diagnostics)


def _measure_download_sample(config: TestConfig) -> float:
    _validate_runtime_url(config.download_test_url)
    request = urllib.request.Request(
        config.download_test_url,
        method="GET",
        headers={"User-Agent": USER_AGENT},
    )
    start = time.perf_counter()
    total_bytes = 0
    with _safe_open(request, timeout=config.availability_timeout_seconds * 4) as response:
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            total_bytes += len(chunk)
    elapsed = max(time.perf_counter() - start, 0.001)
    return (total_bytes / 1_000_000) / elapsed


def _measure_upload_sample(config: TestConfig) -> float:
    _validate_runtime_url(config.upload_test_url)
    payload = b"0" * config.upload_payload_bytes
    request = urllib.request.Request(
        config.upload_test_url,
        method="POST",
        data=payload,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/octet-stream",
        },
    )
    start = time.perf_counter()
    with _safe_open(request, timeout=config.availability_timeout_seconds * 4) as response:
        _ = response.read(1)
    elapsed = max(time.perf_counter() - start, 0.001)
    return (len(payload) / 1_000_000) / elapsed


def _collect_samples(
    sample_count: int,
    sample_fn,
    timeout_message: str,
    generic_error_code: str,
    generic_error_message: str,
) -> tuple[list[float], list[str]]:
    values: list[float] = []
    diagnostics: list[str] = []
    for _ in range(sample_count):
        try:
            values.append(sample_fn())
        except TimeoutError:
            diagnostics.append(_diag("TIMEOUT", timeout_message))
            break
        except urllib.error.URLError as exc:
            diagnostics.append(_classify_url_error(exc))
            break
        except Exception:  # noqa: BLE001
            diagnostics.append(_diag(generic_error_code, generic_error_message))
            break
    return values, diagnostics


def _run_speed_stages(config: TestConfig) -> tuple[_StageRuntime, _StageRuntime, ThroughputSamples, ThroughputSamples]:
    download_start = time.perf_counter()
    download_values, download_diagnostics = _collect_samples(
        sample_count=config.sample_count,
        sample_fn=lambda: _measure_download_sample(config),
        timeout_message="Download sample timed out",
        generic_error_code="DOWNLOAD_ERROR",
        generic_error_message="Download sample failed",
    )
    download_ms = int((time.perf_counter() - download_start) * 1000)
    download_status = "Pass" if len(download_values) >= config.sample_count else "Fail"
    download_stage = _StageRuntime(
        StageResult(
            "Download",
            download_status,
            download_ms,
            {
                "sample_count": len(download_values),
                "required_samples": config.sample_count,
            },
        ),
        download_diagnostics,
    )

    upload_start = time.perf_counter()
    upload_values, upload_diagnostics = _collect_samples(
        sample_count=config.sample_count,
        sample_fn=lambda: _measure_upload_sample(config),
        timeout_message="Upload sample timed out",
        generic_error_code="UPLOAD_ERROR",
        generic_error_message="Upload sample failed",
    )
    upload_ms = int((time.perf_counter() - upload_start) * 1000)
    upload_status = "Pass" if len(upload_values) >= config.sample_count else "Fail"
    upload_stage = _StageRuntime(
        StageResult(
            "Upload",
            upload_status,
            upload_ms,
            {
                "sample_count": len(upload_values),
                "required_samples": config.sample_count,
            },
        ),
        upload_diagnostics,
    )

    return download_stage, upload_stage, ThroughputSamples(download_values), ThroughputSamples(upload_values)


def evaluate_policy(endpoint_ok: bool, download_median: float, upload_median: float, threshold: float) -> PolicyDecision:
    endpoint_status = "Pass" if endpoint_ok else "Fail"
    speed_status = "Pass" if (download_median > threshold and upload_median > threshold) else "Fail"
    overall_status = "Pass" if endpoint_status == "Pass" and speed_status == "Pass" else "Fail"
    return PolicyDecision(endpoint_status, speed_status, overall_status)


def run_test(config: TestConfig) -> RunResult:
    stages: list[StageResult] = []
    diagnostics: list[str] = []

    dns_runtime = _run_dns_stage(config)
    stages.append(dns_runtime.result)
    diagnostics.extend(dns_runtime.diagnostics)

    endpoint_runtime = _run_endpoint_stage(config)
    stages.append(endpoint_runtime.result)
    diagnostics.extend(endpoint_runtime.diagnostics)

    download_runtime, upload_runtime, download_samples, upload_samples = _run_speed_stages(config)
    stages.append(download_runtime.result)
    stages.append(upload_runtime.result)
    diagnostics.extend(download_runtime.diagnostics)
    diagnostics.extend(upload_runtime.diagnostics)

    decision = evaluate_policy(
        endpoint_ok=endpoint_runtime.result.status == "Pass",
        download_median=download_samples.median_mb_per_second,
        upload_median=upload_samples.median_mb_per_second,
        threshold=config.threshold_mb_per_second,
    )

    finalize_stage = StageResult(
        "Finalize",
        decision.overall_status,
        0,
        {
            "speed_threshold": config.threshold_mb_per_second,
            "speed_unit": config.speed_unit,
        },
    )
    stages.append(finalize_stage)

    return RunResult(
        timestamp_utc=utc_now_iso(),
        endpoint_status=decision.endpoint_status,
        speed_status=decision.speed_status,
        overall_status=decision.overall_status,
        download_samples=download_samples,
        upload_samples=upload_samples,
        stages=stages,
        diagnostics=sorted(set(diagnostics)),
    )


def to_pretty_text(result: RunResult, config: TestConfig) -> str:
    lines = [
        f"Timestamp: {result.timestamp_utc}",
        f"Endpoint: {result.endpoint_status}",
        (
            "Download Median: "
            f"{result.download_samples.median_mb_per_second:.2f} {config.speed_unit}"
        ),
        (
            "Upload Median: "
            f"{result.upload_samples.median_mb_per_second:.2f} {config.speed_unit}"
        ),
        f"Speed: {result.speed_status}",
        f"Overall: {result.overall_status}",
    ]
    if result.diagnostics:
        lines.append("Diagnostics:")
        lines.extend([f"- {item}" for item in result.diagnostics])
    return "\n".join(lines)


def to_json_string(result: RunResult) -> str:
    return json.dumps(result.to_json_dict(), indent=2)
