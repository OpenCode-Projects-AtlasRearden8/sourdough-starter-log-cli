"""Markdown and CSV exports for the sourdough log."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from .analysis import changes_summary, suggest_timing
from .store import BAKE_FIELDS, FEEDING_FIELDS, sorted_bakes, sorted_feedings


def _cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value).replace("\n", " ").strip()


def write_feedings_csv(path: Path, data: Dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FEEDING_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for record in sorted_feedings(data):
            writer.writerow({key: _cell(record.get(key)) for key in FEEDING_FIELDS})
    return path


def write_bakes_csv(path: Path, data: Dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=BAKE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for record in sorted_bakes(data):
            writer.writerow({key: _cell(record.get(key)) for key in BAKE_FIELDS})
    return path


def export_csv(directory: Path, data: Dict[str, Any]) -> List[Path]:
    """Write feedings.csv and bakes.csv into a directory, returning paths."""
    directory.mkdir(parents=True, exist_ok=True)
    return [
        write_feedings_csv(directory / "feedings.csv", data),
        write_bakes_csv(directory / "bakes.csv", data),
    ]


def _markdown_table(headers: List[str], rows: List[List[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(_cell(value) for value in row) + " |")
    return "\n".join(lines)


def render_markdown(data: Dict[str, Any]) -> str:
    generated = datetime.now().replace(microsecond=0).isoformat()
    feedings = sorted_feedings(data)
    bakes = sorted_bakes(data)

    parts: List[str] = []
    parts.append("# Sourdough Starter Log")
    parts.append(f"Generated {generated} by sourdough-starter-log.")
    parts.append("")
    parts.append(f"- Feedings logged: {len(feedings)}")
    parts.append(f"- Bakes logged: {len(bakes)}")
    parts.append("")

    parts.append("## Feedings")
    if feedings:
        parts.append(
            _markdown_table(
                ["ID", "When", "Ratio", "Hydration %", "Room F", "Rise h", "Notes"],
                [
                    [
                        rec["id"],
                        rec["timestamp"],
                        rec["ratio"],
                        f"{rec['hydration']:g}",
                        f"{rec['temp_f']:g}",
                        f"{rec['rise_hours']:g}",
                        rec.get("notes", ""),
                    ]
                    for rec in feedings
                ],
            )
        )
    else:
        parts.append("_No feedings logged yet._")
    parts.append("")

    parts.append("## Bakes")
    if bakes:
        parts.append(
            _markdown_table(
                [
                    "ID",
                    "When",
                    "Hydration %",
                    "Bulk h",
                    "Room F",
                    "Spring",
                    "Crumb",
                    "Sour",
                    "Score",
                    "Notes",
                ],
                [
                    [
                        rec["id"],
                        rec["timestamp"],
                        f"{rec['hydration']:g}",
                        f"{rec['bulk_hours']:g}",
                        f"{rec['temp_f']:g}",
                        rec["oven_spring"],
                        rec["crumb"],
                        rec["sourness"],
                        rec["score"],
                        rec.get("notes", ""),
                    ]
                    for rec in bakes
                ],
            )
        )
    else:
        parts.append("_No bakes logged yet._")
    parts.append("")

    parts.append("## Timing suggestions")
    for line in suggest_timing(data):
        parts.append(f"- {line}")
    parts.append("")

    parts.append("## What changed recently")
    parts.append(changes_summary(data))
    parts.append("")
    return "\n".join(parts)


def export_markdown(path: Path, data: Dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_markdown(data), encoding="utf-8")
    return path
