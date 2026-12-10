"""JSON-backed storage for feedings and bakes.

The log is a single JSON document written atomically. The location can be
overridden with the SOURDOUGH_LOG_DATA environment variable or a --data flag.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


FEEDING_FIELDS = [
    "id",
    "timestamp",
    "ratio",
    "hydration",
    "temp_f",
    "rise_hours",
    "notes",
]

BAKE_FIELDS = [
    "id",
    "timestamp",
    "hydration",
    "bulk_hours",
    "temp_f",
    "oven_spring",
    "crumb",
    "sourness",
    "score",
    "notes",
]


def default_data_path() -> Path:
    """Return the default log path, honoring XDG and the env override."""
    override = os.environ.get("SOURDOUGH_LOG_DATA")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
    return base / "sourdough-log" / "log.json"


def empty_log() -> Dict[str, Any]:
    return {"version": 1, "feedings": [], "bakes": []}


def load(path: Path) -> Dict[str, Any]:
    """Load the log, returning an empty log when the file does not exist."""
    if not path.exists():
        return empty_log()
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    data.setdefault("version", 1)
    data.setdefault("feedings", [])
    data.setdefault("bakes", [])
    return data


def save(path: Path, data: Dict[str, Any]) -> None:
    """Atomically write the log to disk, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=".sourdough-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def now_iso() -> str:
    """Return the current local time without microseconds, ISO formatted."""
    return datetime.now().replace(microsecond=0).isoformat()


def normalize_timestamp(value: str | None) -> str:
    """Validate and normalize an ISO timestamp. None means 'now'."""
    if value is None:
        return now_iso()
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"Invalid --at timestamp {value!r}; use ISO format like 2026-12-10T09:30"
        ) from exc
    return parsed.replace(microsecond=0).isoformat()


def next_id(items: List[Dict[str, Any]], prefix: str) -> str:
    highest = 0
    for item in items:
        ident = str(item.get("id", ""))
        if ident.startswith(prefix + "-"):
            try:
                highest = max(highest, int(ident.split("-", 1)[1]))
            except ValueError:
                continue
    return f"{prefix}-{highest + 1:04d}"


def add_feeding(
    data: Dict[str, Any],
    *,
    ratio: str,
    hydration: float,
    temp_f: float,
    rise_hours: float,
    notes: str = "",
    timestamp: str | None = None,
) -> Dict[str, Any]:
    if not ratio or ":" not in ratio:
        raise ValueError("--ratio must look like 1:5:5")
    if hydration < 0:
        raise ValueError("--hydration must be zero or greater")
    if rise_hours < 0:
        raise ValueError("--rise-hours must be zero or greater")
    record = {
        "id": next_id(data["feedings"], "feed"),
        "timestamp": normalize_timestamp(timestamp),
        "ratio": ratio,
        "hydration": float(hydration),
        "temp_f": float(temp_f),
        "rise_hours": float(rise_hours),
        "notes": notes,
    }
    data["feedings"].append(record)
    return record


def add_bake(
    data: Dict[str, Any],
    *,
    hydration: float,
    bulk_hours: float,
    temp_f: float,
    oven_spring: int,
    crumb: int,
    sourness: int,
    score: int,
    notes: str = "",
    timestamp: str | None = None,
) -> Dict[str, Any]:
    for label, value, low, high in [
        ("--oven-spring", oven_spring, 1, 5),
        ("--crumb", crumb, 1, 5),
        ("--sourness", sourness, 1, 5),
        ("--score", score, 1, 10),
    ]:
        if not low <= value <= high:
            raise ValueError(f"{label} must be between {low} and {high}")
    if hydration < 0:
        raise ValueError("--hydration must be zero or greater")
    if bulk_hours < 0:
        raise ValueError("--bulk-hours must be zero or greater")
    record = {
        "id": next_id(data["bakes"], "bake"),
        "timestamp": normalize_timestamp(timestamp),
        "hydration": float(hydration),
        "bulk_hours": float(bulk_hours),
        "temp_f": float(temp_f),
        "oven_spring": int(oven_spring),
        "crumb": int(crumb),
        "sourness": int(sourness),
        "score": int(score),
        "notes": notes,
    }
    data["bakes"].append(record)
    return record


def sorted_feedings(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    return sorted(data.get("feedings", []), key=lambda item: item["timestamp"])


def sorted_bakes(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    return sorted(data.get("bakes", []), key=lambda item: item["timestamp"])
