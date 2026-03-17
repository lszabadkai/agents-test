from __future__ import annotations

import os
from pathlib import Path

from .engine import to_json_string, to_pretty_text
from .models import RunResult
from .config import TestConfig


def _resolve_export_path(path: str) -> Path:
    out = Path(path).expanduser()
    if not out.is_absolute():
        out = (Path.cwd() / out).resolve()
    else:
        out = out.resolve()

    cwd = Path.cwd().resolve()
    if cwd not in out.parents and out != cwd:
        raise ValueError("export path must be inside the current working directory")

    if out.exists() and out.is_symlink():
        raise ValueError("export path cannot be a symlink")
    return out


def _safe_write_text(path: Path, content: str) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW

    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())


def export_json(path: str, result: RunResult) -> Path:
    out = _resolve_export_path(path)
    _safe_write_text(out, to_json_string(result))
    return out


def export_text(path: str, result: RunResult, config: TestConfig) -> Path:
    out = _resolve_export_path(path)
    _safe_write_text(out, to_pretty_text(result, config))
    return out
