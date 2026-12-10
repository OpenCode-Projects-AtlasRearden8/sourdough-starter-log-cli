from sourdough_log.analysis import changes_summary, suggest_timing
from sourdough_log.store import add_bake, add_feeding, empty_log


def _bake(data, *, hours, temp, score, at):
    add_bake(
        data,
        hydration=75,
        bulk_hours=hours,
        temp_f=temp,
        oven_spring=3,
        crumb=3,
        sourness=3,
        score=score,
        timestamp=at,
    )


def test_suggest_requires_two_bakes():
    data = empty_log()
    _bake(data, hours=4, temp=70, score=8, at="2026-12-01T10:00")
    result = suggest_timing(data)
    assert result == ["Log at least two bakes with a score to get timing suggestions."]


def test_suggest_longer_bulk_for_better_bakes():
    data = empty_log()
    _bake(data, hours=5.5, temp=74, score=9, at="2026-12-01T10:00")
    _bake(data, hours=3.0, temp=66, score=5, at="2026-12-05T10:00")
    text = " ".join(suggest_timing(data))
    assert "bulk fermented longer" in text
    assert "30-60 minutes" in text


def test_suggest_warmer_for_better_bakes():
    data = empty_log()
    _bake(data, hours=4, temp=76, score=9, at="2026-12-01T10:00")
    _bake(data, hours=4, temp=64, score=4, at="2026-12-05T10:00")
    text = " ".join(suggest_timing(data))
    assert "ran warmer" in text
    assert "3-5F warmer" in text


def test_suggest_compares_last_to_best():
    data = empty_log()
    _bake(data, hours=5, temp=74, score=9, at="2026-12-01T10:00")
    _bake(data, hours=3, temp=66, score=5, at="2026-12-05T10:00")
    text = " ".join(suggest_timing(data))
    assert "Your last bake (bake-0002, score 5)" in text
    assert "shorter" in text
    assert "cooler" in text


def test_suggest_feeding_temperature_insight():
    data = empty_log()
    _bake(data, hours=5.5, temp=74, score=9, at="2026-12-01T10:00")
    _bake(data, hours=3.0, temp=66, score=5, at="2026-12-05T10:00")
    add_feeding(
        data, ratio="1:5:5", hydration=100, temp_f=74, rise_hours=5,
        timestamp="2026-12-01T21:00",
    )
    add_feeding(
        data, ratio="1:5:5", hydration=100, temp_f=64, rise_hours=11,
        timestamp="2026-12-02T21:00",
    )
    text = " ".join(suggest_timing(data))
    assert "peaks faster at 70F or above" in text


def test_suggest_falls_back_when_no_pattern():
    data = empty_log()
    _bake(data, hours=4, temp=70, score=8, at="2026-12-01T10:00")
    _bake(data, hours=4, temp=70, score=8, at="2026-12-05T10:00")
    text = " ".join(suggest_timing(data))
    assert "No clear timing pattern yet" in text


def test_changes_summary_between_bakes():
    data = empty_log()
    add_bake(
        data, hydration=70, bulk_hours=4, temp_f=70, oven_spring=3,
        crumb=3, sourness=3, score=7, timestamp="2026-12-01T10:00",
    )
    add_bake(
        data, hydration=78, bulk_hours=5, temp_f=72, oven_spring=4,
        crumb=4, sourness=2, score=9, timestamp="2026-12-05T10:00",
    )
    text = changes_summary(data)
    assert "bake-0001 -> bake-0002" in text
    assert "scores 7 -> 9" in text
    assert "hydration: 70.0 -> 78.0" in text
    assert "crumb: 3 -> 4" in text


def test_changes_summary_handles_empty():
    assert changes_summary(empty_log()) == "No bakes logged yet."


def test_changes_summary_notes_feedings():
    data = empty_log()
    add_feeding(
        data, ratio="1:5:5", hydration=100, temp_f=70, rise_hours=8,
        timestamp="2026-12-01T21:00",
    )
    text = changes_summary(data)
    assert "Latest feeding feed-0001" in text
    assert "ratio 1:5:5" in text
