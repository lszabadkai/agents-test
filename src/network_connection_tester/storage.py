from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .config import TestConfig
from .models import RunResult


def _history_path(config: TestConfig) -> Path:
    return Path.home() / config.history_file_name


def load_history(config: TestConfig) -> list[dict]:
    path = _history_path(config)
    if path.is_symlink():
        raise OSError("history path cannot be a symlink")
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if isinstance(data, list):
        return data
    return []


def append_history(config: TestConfig, result: RunResult) -> None:
    history = load_history(config)
    history.insert(0, result.to_json_dict())
    history = history[: config.history_limit]
    path = _history_path(config)
    fd, temp_name = tempfile.mkstemp(prefix=f"{path.name}.", suffix=".tmp", dir=path.parent, text=True)
    temp_path = Path(temp_name)

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(history, indent=2))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
