"""Behavior tests for time-zone-aware report boundaries."""
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from src.domain.models.report_cutoff import ReportCutoff


@pytest.mark.parametrize(("hour", "end_day"), [(12, 9), (13, 10), (15, 10)])
def test_lima_uses_latest_completed_eight_am_cutoff(hour: int, end_day: int) -> None:
    # Given a local cutoff of 08:00 in Lima
    cutoff = ReportCutoff(ZoneInfo("America/Lima"), time(8))
    now = datetime(2026, 12, 10, hour, tzinfo=timezone.utc)

    # When
    window = cutoff.latest_window(now)

    # Then
    assert window.end == datetime(2026, 12, end_day, 13, tzinfo=timezone.utc)
    assert window.start == window.end - timedelta(days=1)
    assert window.contains(window.start)
    assert not window.contains(window.end)
    assert "08:00-05:00" in window.local_range()


def test_uses_adjacent_local_cutoffs_across_daylight_saving() -> None:
    # Given adjacent mornings with different UTC offsets
    cutoff = ReportCutoff(ZoneInfo("America/New_York"), time(8))

    # When
    window = cutoff.latest_window(datetime(2026, 3, 8, 15, tzinfo=timezone.utc))

    # Then
    assert window.end - window.start == timedelta(hours=23)


@pytest.mark.parametrize(("local_hour", "utc_hour", "utc_day"), [(13, 18, 10), (22, 3, 11)])
def test_cutoff_can_be_in_the_afternoon_or_at_night(
    local_hour: int, utc_hour: int, utc_day: int
) -> None:
    # Given a configurable cutoff in Lima
    cutoff = ReportCutoff(ZoneInfo("America/Lima"), time(local_hour))
    expected_end = datetime(2026, 12, utc_day, utc_hour, tzinfo=timezone.utc)

    # When
    window = cutoff.latest_window(expected_end + timedelta(minutes=30))

    # Then
    assert window.end == expected_end
    assert window.start == expected_end - timedelta(days=1)
