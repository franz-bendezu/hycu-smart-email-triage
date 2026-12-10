"""Verify invariants and UTC normalization for report windows."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from src.domain.models.report_window import ReportWindow

_START = datetime(2026, 12, 9, 13, tzinfo=timezone.utc)
_END = datetime(2026, 12, 10, 13, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    ("start", "end", "message"),
    [
        (_START.replace(tzinfo=None), _END, "timezones"),
        (_START, _END.replace(tzinfo=None), "timezones"),
        (_END, _START, "before"),
        (_START, _START, "before"),
    ],
)
def test_window_rejects_invalid_boundaries(start: datetime, end: datetime, message: str) -> None:
    # Given an invalid pair of boundaries
    # When / Then
    with pytest.raises(ValueError, match=message):
        ReportWindow(start, end, "America/Lima")


def test_local_boundaries_are_normalized_without_changing_the_window() -> None:
    # Given boundaries expressed in Lima time
    lima = ZoneInfo("America/Lima")
    start, end = _START.astimezone(lima), _END.astimezone(lima)

    # When
    window = ReportWindow(start, end, lima.key)

    # Then
    assert window.start == _START and window.start.tzinfo is timezone.utc
    assert window.end == _END and window.end.tzinfo is timezone.utc
    assert window.contains(start)
    assert window.contains(end - timedelta(microseconds=1))
    assert not window.contains(end)
