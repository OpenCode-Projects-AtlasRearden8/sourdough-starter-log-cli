"""Command-line interface for sourdough-starter-log."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__
from .analysis import changes_summary, suggest_timing
from .export import export_csv, export_markdown
from .llm import summarize
from .store import (
    add_bake,
    add_feeding,
    default_data_path,
    load,
    save,
    sorted_bakes,
    sorted_feedings,
)


def _print_table(headers: List[str], rows: List[List[Any]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(str(cell)))
    line = "  ".join(header.ljust(widths[i]) for i, header in enumerate(headers))
    print(line)
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))


def _data_path(args: argparse.Namespace) -> Path:
    if args.data:
        return Path(args.data).expanduser()
    return default_data_path()


def cmd_feed(args: argparse.Namespace) -> int:
    path = _data_path(args)
    data = load(path)
    record = add_feeding(
        data,
        ratio=args.ratio,
        hydration=args.hydration,
        temp_f=args.temp,
        rise_hours=args.rise_hours,
        notes=args.notes,
        timestamp=args.at,
    )
    save(path, data)
    print(f"Logged feeding {record['id']} at {record['timestamp']}.")
    print(f"Data file: {path}")
    return 0


def cmd_bake(args: argparse.Namespace) -> int:
    path = _data_path(args)
    data = load(path)
    record = add_bake(
        data,
        hydration=args.hydration,
        bulk_hours=args.bulk_hours,
        temp_f=args.temp,
        oven_spring=args.oven_spring,
        crumb=args.crumb,
        sourness=args.sourness,
        score=args.score,
        notes=args.notes,
        timestamp=args.at,
    )
    save(path, data)
    print(f"Logged bake {record['id']} at {record['timestamp']} (score {record['score']}).")
    print(f"Data file: {path}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    path = _data_path(args)
    data = load(path)
    feedings = sorted_feedings(data)
    bakes = sorted_bakes(data)

    if args.kind in ("feedings", "all"):
        print("Feedings")
        if feedings:
            _print_table(
                ["ID", "When", "Ratio", "Hyd %", "Room F", "Rise h", "Notes"],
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
        else:
            print("  none yet")
        print()

    if args.kind in ("bakes", "all"):
        print("Bakes")
        if bakes:
            _print_table(
                [
                    "ID",
                    "When",
                    "Hyd %",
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
        else:
            print("  none yet")
    return 0


def cmd_suggest(args: argparse.Namespace) -> int:
    path = _data_path(args)
    data = load(path)
    print("Timing suggestions from your log")
    print("--------------------------------")
    for line in suggest_timing(data):
        print(f"- {line}")
    return 0


def cmd_summarize(args: argparse.Namespace) -> int:
    path = _data_path(args)
    data = load(path)
    try:
        text = summarize(
            data,
            base_url=args.base_url,
            model=args.model,
            api_key=args.api_key,
            timeout=args.timeout,
        )
    except RuntimeError as exc:
        print(f"Summary unavailable: {exc}", file=sys.stderr)
        return 1
    print(text)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    path = _data_path(args)
    data = load(path)
    out = Path(args.out).expanduser()
    if args.format == "markdown":
        written = export_markdown(out, data)
        print(f"Wrote Markdown export to {written}")
    else:
        written = export_csv(out, data)
        for item in written:
            print(f"Wrote CSV export to {item}")
    return 0


def _add_data_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--data",
        default=argparse.SUPPRESS,
        help="Path to the JSON log (accepted before or after the command).",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sourdough-log",
        description=(
            "Track sourdough feedings and bakes, then get timing suggestions "
            "from your own results. Data stays on this machine."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--data",
        help="Path to the JSON log (default: SOURDOUGH_LOG_DATA or XDG data dir).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    feed = subparsers.add_parser("feed", help="Log a starter feeding.")
    feed.add_argument("--ratio", default="1:5:5", help="Feeding ratio, e.g. 1:5:5.")
    feed.add_argument("--hydration", type=float, default=100.0, help="Starter hydration percent.")
    feed.add_argument("--temp", type=float, default=70.0, help="Room temperature in F.")
    feed.add_argument("--rise-hours", type=float, default=8.0, help="Hours to peak rise.")
    feed.add_argument("--notes", default="", help="Free-form note.")
    feed.add_argument("--at", default=None, help="ISO timestamp; defaults to now.")
    _add_data_option(feed)
    feed.set_defaults(func=cmd_feed)

    bake = subparsers.add_parser("bake", help="Log a bake result.")
    bake.add_argument("--hydration", type=float, default=75.0, help="Dough hydration percent.")
    bake.add_argument("--bulk-hours", type=float, default=4.0, help="Bulk fermentation hours.")
    bake.add_argument("--temp", type=float, default=70.0, help="Room temperature in F.")
    bake.add_argument("--oven-spring", type=int, default=3, help="Oven spring 1-5.")
    bake.add_argument("--crumb", type=int, default=3, help="Crumb openness 1-5.")
    bake.add_argument("--sourness", type=int, default=3, help="Sourness 1-5.")
    bake.add_argument("--score", type=int, default=7, help="Overall score 1-10.")
    bake.add_argument("--notes", default="", help="Free-form note.")
    bake.add_argument("--at", default=None, help="ISO timestamp; defaults to now.")
    _add_data_option(bake)
    bake.set_defaults(func=cmd_bake)

    listing = subparsers.add_parser("list", help="Show logged records.")
    listing.add_argument(
        "--kind",
        choices=["feedings", "bakes", "all"],
        default="all",
        help="Which records to show.",
    )
    _add_data_option(listing)
    listing.set_defaults(func=cmd_list)

    suggest = subparsers.add_parser("suggest", help="Show timing suggestions.")
    _add_data_option(suggest)
    suggest.set_defaults(func=cmd_suggest)

    summary = subparsers.add_parser(
        "summarize",
        help="Summarize what changed with an OpenAI-compatible endpoint.",
    )
    summary.add_argument(
        "--base-url",
        default=None,
        help="OpenAI-compatible base URL (default http://localhost:11434/v1).",
    )
    summary.add_argument(
        "--model", default=None, help="Model name (default llama3.2)."
    )
    summary.add_argument(
        "--api-key",
        default=None,
        help="Optional API key; prefer SOURDOUGH_LLM_API_KEY for remote hosts.",
    )
    summary.add_argument(
        "--timeout", type=float, default=30.0, help="Request timeout in seconds."
    )
    _add_data_option(summary)
    summary.set_defaults(func=cmd_summarize)

    export = subparsers.add_parser("export", help="Export records to Markdown or CSV.")
    export.add_argument(
        "--format",
        choices=["markdown", "csv"],
        default="markdown",
        help="Output format.",
    )
    export.add_argument(
        "--out",
        required=True,
        help="Markdown file path, or a directory for CSV exports.",
    )
    _add_data_option(export)
    export.set_defaults(func=cmd_export)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"File error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
