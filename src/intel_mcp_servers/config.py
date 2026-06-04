from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc


def load_json_config(value_or_path: str | None) -> dict[str, Any]:
    if not value_or_path:
        return {}

    candidate = Path(value_or_path).expanduser()
    if candidate.exists():
        return json.loads(candidate.read_text(encoding="utf-8"))

    return json.loads(value_or_path)
