from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import TestConfig
from .engine import run_test, to_json_string, to_pretty_text
from .export import export_json, export_text
from .storage import append_history
from .validation import validate_config


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the network connection tester.")
    parser.add_argument("--host", default="gotoresolve.com")
    parser.add_argument("--threshold-mb-per-second", type=float, default=500.0)
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--export-json", type=str, default="")
    parser.add_argument("--export-text", type=str, default="")
    parser.add_argument("--print-json", action="store_true")
    return parser


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    config = TestConfig(
        target_host=args.host,
        threshold_mb_per_second=args.threshold_mb_per_second,
        availability_timeout_seconds=args.timeout_seconds,
        sample_count=args.samples,
    )

    try:
        validate_config(config)
    except ValueError as exc:
        print(f"Invalid configuration: {exc}", file=sys.stderr)
        return 2

    result = run_test(config)
    try:
        append_history(config, result)
    except OSError as exc:
        print(f"Warning: failed to persist history: {exc}", file=sys.stderr)

    if args.export_json:
        try:
            export_json(args.export_json, result)
            print(f"Exported JSON report to {Path(args.export_json).resolve()}")
        except (OSError, ValueError) as exc:
            print(f"Warning: failed to export JSON report: {exc}", file=sys.stderr)

    if args.export_text:
        try:
            export_text(args.export_text, result, config)
            print(f"Exported text report to {Path(args.export_text).resolve()}")
        except (OSError, ValueError) as exc:
            print(f"Warning: failed to export text report: {exc}", file=sys.stderr)

    if args.print_json:
        print(to_json_string(result))
    else:
        print(to_pretty_text(result, config))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
