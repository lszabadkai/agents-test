from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from statistics import median
from typing import Literal

Status = Literal["Pass", "Fail", "Warning"]


@dataclass(frozen=True)
class StageResult:
    name: str
    status: Status
    duration_ms: int
    details: dict[str, str | int | float | bool] = field(default_factory=dict)


@dataclass(frozen=True)
class ThroughputSamples:
    values_mb_per_second: list[float]

    @property
    def median_mb_per_second(self) -> float:
        if not self.values_mb_per_second:
            return 0.0
        return float(median(self.values_mb_per_second))


@dataclass(frozen=True)
class RunResult:
    timestamp_utc: str
    endpoint_status: Status
    speed_status: Status
    overall_status: Status
    download_samples: ThroughputSamples
    upload_samples: ThroughputSamples
    stages: list[StageResult]
    diagnostics: list[str]

    def to_json_dict(self) -> dict:
        return {
            "timestamp_utc": self.timestamp_utc,
            "endpoint_status": self.endpoint_status,
            "speed_status": self.speed_status,
            "overall_status": self.overall_status,
            "download_samples": {
                "values_mb_per_second": self.download_samples.values_mb_per_second,
                "median_mb_per_second": self.download_samples.median_mb_per_second,
            },
            "upload_samples": {
                "values_mb_per_second": self.upload_samples.values_mb_per_second,
                "median_mb_per_second": self.upload_samples.median_mb_per_second,
            },
            "stages": [asdict(stage) for stage in self.stages],
            "diagnostics": self.diagnostics,
        }


@dataclass(frozen=True)
class PolicyDecision:
    endpoint_status: Status
    speed_status: Status
    overall_status: Status


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
