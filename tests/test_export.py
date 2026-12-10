import csv

from sourdough_log.export import export_csv, export_markdown, render_markdown
from sourdough_log.store import add_bake, add_feeding, empty_log


def _sample():
    data = empty_log()
    add_feeding(
        data,
        ratio="1:5:5",
        hydration=100,
        temp_f=68,
        rise_hours=9,
        notes="bubbly\nby morning",
        timestamp="2026-12-01T21:00",
    )
    add_bake(
        data,
        hydration=78,
        bulk_hours=4.5,
        temp_f=72,
        oven_spring=4,
        crumb=4,
        sourness=2,
        score=9,
        notes="great spring",
        timestamp="2026-12-03T17:00",
    )
    return data


def test_export_csv_writes_both_files(tmp_path):
    paths = export_csv(tmp_path / "out", _sample())
    assert [p.name for p in paths] == ["feedings.csv", "bakes.csv"]
    assert all(p.exists() for p in paths)

    with (tmp_path / "out" / "bakes.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["score"] == "9"
    assert rows[0]["bulk_hours"] == "4.5"
    assert rows[0]["notes"] == "great spring"


def test_csv_notes_have_newlines_flattened(tmp_path):
    export_csv(tmp_path, _sample())
    text = (tmp_path / "feedings.csv").read_text(encoding="utf-8")
    assert "bubbly by morning" in text
    assert "bubbly\nby morning" not in text


def test_render_markdown_contains_sections_and_tables():
    text = render_markdown(_sample())
    assert "# Sourdough Starter Log" in text
    assert "## Feedings" in text
    assert "## Bakes" in text
    assert "## Timing suggestions" in text
    assert "## What changed recently" in text
    assert "| feed-0001 |" in text
    assert "| bake-0001 |" in text
    assert "great spring" in text


def test_render_markdown_empty_log():
    text = render_markdown(empty_log())
    assert "_No feedings logged yet._" in text
    assert "_No bakes logged yet._" in text
    assert "Feedings logged: 0" in text


def test_export_markdown_writes_file(tmp_path):
    target = tmp_path / "deep" / "log.md"
    written = export_markdown(target, _sample())
    assert written == target
    assert target.read_text(encoding="utf-8").startswith("# Sourdough Starter Log")
