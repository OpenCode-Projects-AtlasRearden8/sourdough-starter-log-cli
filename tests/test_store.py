import json
from pathlib import Path

import pytest

from sourdough_log import store


def test_default_data_path_env_override(monkeypatch, tmp_path):
    target = tmp_path / "custom.json"
    monkeypatch.setenv("SOURDOUGH_LOG_DATA", str(target))
    assert store.default_data_path() == target


def test_default_data_path_uses_xdg(monkeypatch, tmp_path):
    monkeypatch.delenv("SOURDOUGH_LOG_DATA", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    expected = tmp_path / "sourdough-log" / "log.json"
    assert store.default_data_path() == expected


def test_load_missing_returns_empty(tmp_path):
    data = store.load(tmp_path / "missing.json")
    assert data == store.empty_log()


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "nested" / "log.json"
    data = store.empty_log()
    store.add_feeding(data, ratio="1:5:5", hydration=100, temp_f=68, rise_hours=9)
    store.save(path, data)
    loaded = store.load(path)
    assert loaded["feedings"][0]["ratio"] == "1:5:5"
    assert path.exists()
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["version"] == 1


def test_add_feeding_increments_ids_and_normalizes_timestamp():
    data = store.empty_log()
    first = store.add_feeding(
        data,
        ratio="1:5:5",
        hydration=100,
        temp_f=68,
        rise_hours=9,
        timestamp="2026-12-01T21:00:00.123456",
    )
    second = store.add_feeding(
        data,
        ratio="1:5:5",
        hydration=100,
        temp_f=68,
        rise_hours=9,
        timestamp="2026-12-02T09:00",
    )
    assert first["id"] == "feed-0001"
    assert second["id"] == "feed-0002"
    assert first["timestamp"] == "2026-12-01T21:00:00"


def test_add_feeding_rejects_bad_ratio():
    data = store.empty_log()
    with pytest.raises(ValueError, match="ratio"):
        store.add_feeding(data, ratio="abc", hydration=100, temp_f=70, rise_hours=8)


def test_add_bake_rejects_out_of_range_score():
    data = store.empty_log()
    with pytest.raises(ValueError, match="--score"):
        store.add_bake(
            data,
            hydration=75,
            bulk_hours=4,
            temp_f=70,
            oven_spring=3,
            crumb=3,
            sourness=3,
            score=11,
        )


def test_add_bake_records_fields():
    data = store.empty_log()
    record = store.add_bake(
        data,
        hydration=78,
        bulk_hours=4.5,
        temp_f=72,
        oven_spring=4,
        crumb=4,
        sourness=2,
        score=9,
        notes="open crumb",
        timestamp="2026-12-03T17:00",
    )
    assert record["score"] == 9
    assert record["notes"] == "open crumb"
    assert data["bakes"][0]["bulk_hours"] == 4.5


def test_sorted_helpers_order_by_timestamp():
    data = store.empty_log()
    store.add_feeding(
        data, ratio="1:5:5", hydration=100, temp_f=70, rise_hours=8,
        timestamp="2026-12-05T09:00",
    )
    store.add_feeding(
        data, ratio="1:5:5", hydration=100, temp_f=70, rise_hours=8,
        timestamp="2026-12-01T09:00",
    )
    ordered = store.sorted_feedings(data)
    assert ordered[0]["timestamp"].startswith("2026-12-01")
