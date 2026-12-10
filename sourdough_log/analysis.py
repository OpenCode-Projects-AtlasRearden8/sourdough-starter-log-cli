"""Timing suggestions derived from the user's own logged bakes and feedings."""

from __future__ import annotations

from statistics import mean
from typing import Any, Dict, List


GOOD_SCORE = 8


def _fmt_hours(value: float) -> str:
    return f"{value:.1f}h"


def _fmt_temp(value: float) -> str:
    return f"{value:.0f}F"


def suggest_timing(data: Dict[str, Any]) -> List[str]:
    """Return plain-language timing suggestions based on prior records.

    Suggestions are intentionally deterministic and only use data the user has
    already logged. When there is not enough history, a single guidance line is
    returned instead of guessing.
    """
    bakes = sorted(data.get("bakes", []), key=lambda item: item["timestamp"])
    feedings = sorted(data.get("feedings", []), key=lambda item: item["timestamp"])
    suggestions: List[str] = []

    if len(bakes) < 2:
        suggestions.append(
            "Log at least two bakes with a score to get timing suggestions."
        )
    else:
        good = [bake for bake in bakes if bake["score"] >= GOOD_SCORE]
        weak = [bake for bake in bakes if bake["score"] < GOOD_SCORE]

        if good and weak:
            good_bulk = mean(bake["bulk_hours"] for bake in good)
            weak_bulk = mean(bake["bulk_hours"] for bake in weak)
            good_temp = mean(bake["temp_f"] for bake in good)
            weak_temp = mean(bake["temp_f"] for bake in weak)

            if good_bulk - weak_bulk >= 0.5:
                suggestions.append(
                    "Your higher-scoring bakes bulk fermented longer "
                    f"({_fmt_hours(good_bulk)} vs {_fmt_hours(weak_bulk)}). "
                    "Try extending bulk fermentation by 30-60 minutes."
                )
            elif weak_bulk - good_bulk >= 0.5:
                suggestions.append(
                    "Your higher-scoring bakes bulk fermented shorter "
                    f"({_fmt_hours(good_bulk)} vs {_fmt_hours(weak_bulk)}). "
                    "Try checking for a 30-50% rise sooner instead of waiting."
                )

            if good_temp - weak_temp >= 2:
                suggestions.append(
                    "Your best bakes ran warmer "
                    f"({_fmt_temp(good_temp)} vs {_fmt_temp(weak_temp)}). "
                    "Move the dough somewhere 3-5F warmer or add 30 minutes."
                )
            elif weak_temp - good_temp >= 2:
                suggestions.append(
                    "Your best bakes ran cooler "
                    f"({_fmt_temp(good_temp)} vs {_fmt_temp(weak_temp)}). "
                    "Try a cooler spot or slow bulk fermentation down."
                )

        best = max(bakes, key=lambda item: (item["score"], item["timestamp"]))
        last = bakes[-1]
        if best["id"] != last["id"]:
            bulk_delta = last["bulk_hours"] - best["bulk_hours"]
            temp_delta = last["temp_f"] - best["temp_f"]
            parts = []
            if abs(bulk_delta) >= 0.5:
                direction = "longer" if bulk_delta > 0 else "shorter"
                parts.append(
                    f"bulk fermented {_fmt_hours(abs(bulk_delta))} {direction}"
                )
            if abs(temp_delta) >= 2:
                direction = "warmer" if temp_delta > 0 else "cooler"
                parts.append(
                    f"sat {_fmt_temp(abs(temp_delta))} {direction}"
                )
            detail = " and ".join(parts) if parts else "used different settings"
            suggestions.append(
                f"Your last bake ({last['id']}, score {last['score']}) {detail} "
                f"than your best ({best['id']}, score {best['score']}). "
                "Adjust one variable next time so the comparison stays clear."
            )

    if len(feedings) >= 2:
        warm = [f for f in feedings if f["temp_f"] >= 70]
        cool = [f for f in feedings if f["temp_f"] < 70]
        if warm and cool:
            warm_rise = mean(f["rise_hours"] for f in warm)
            cool_rise = mean(f["rise_hours"] for f in cool)
            if cool_rise - warm_rise >= 1:
                suggestions.append(
                    "Your starter peaks faster at 70F or above "
                    f"({_fmt_hours(warm_rise)} vs {_fmt_hours(cool_rise)}). "
                    "When the kitchen is cool, feed earlier or use warmer water."
                )
            elif warm_rise - cool_rise >= 1:
                suggestions.append(
                    "Your starter peaks faster below 70F "
                    f"({_fmt_hours(cool_rise)} vs {_fmt_hours(warm_rise)}). "
                    "Check whether a warm spot is actually slowing it down."
                )

    if not suggestions:
        suggestions.append(
            "No clear timing pattern yet. Keep logging hydration, temperature, "
            "and rise time so comparisons become reliable."
        )
    return suggestions


def changes_summary(data: Dict[str, Any]) -> str:
    """Describe what changed between the two most recent bakes.

    This feeds the optional LLM summary and is also useful on its own. It reads
    only the stored records and never calls the network.
    """
    bakes = sorted(data.get("bakes", []), key=lambda item: item["timestamp"])
    feedings = sorted(data.get("feedings", []), key=lambda item: item["timestamp"])
    lines: List[str] = []

    if len(bakes) >= 2:
        previous, current = bakes[-2], bakes[-1]
        lines.append(
            f"Bake {previous['id']} -> {current['id']} "
            f"(scores {previous['score']} -> {current['score']}):"
        )
        for label, key in [
            ("hydration", "hydration"),
            ("bulk hours", "bulk_hours"),
            ("room temp", "temp_f"),
            ("oven spring", "oven_spring"),
            ("crumb", "crumb"),
            ("sourness", "sourness"),
        ]:
            before = previous[key]
            after = current[key]
            if before != after:
                lines.append(f"- {label}: {before} -> {after}")
        if not lines[1:]:
            lines.append("- no values changed between these two bakes")
    elif len(bakes) == 1:
        only = bakes[-1]
        lines.append(
            f"Only one bake logged ({only['id']}, score {only['score']}, "
            f"{_fmt_hours(only['bulk_hours'])} bulk at {_fmt_temp(only['temp_f'])})."
        )
    else:
        lines.append("No bakes logged yet.")

    if feedings:
        latest = feedings[-1]
        lines.append(
            f"Latest feeding {latest['id']}: ratio {latest['ratio']}, "
            f"{latest['hydration']:.0f}% hydration, {_fmt_temp(latest['temp_f'])}, "
            f"peaked in {_fmt_hours(latest['rise_hours'])}."
        )
    return "\n".join(lines)
