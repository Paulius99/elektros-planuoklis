from app.intervals import interval_starts, intervals_needed
from tests.helpers import at


def test_duration_is_rounded_up_to_whole_intervals():
    assert intervals_needed(100) == 7


def test_spring_clock_change_day_has_92_intervals():
    day = interval_starts(at("00:00", "2026-03-29"), at("00:00", "2026-03-30"))

    assert len(day) == 92


def test_autumn_clock_change_day_has_100_intervals():
    day = interval_starts(at("00:00", "2025-10-26"), at("00:00", "2025-10-27"))

    assert len(day) == 100
