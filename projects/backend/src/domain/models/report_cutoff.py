"""Local report cutoff rules."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from .report_window import ReportWindow


@dataclass(frozen=True)
class ReportCutoff:
    """Calculate the latest completed window in a local time zone."""

    zone: ZoneInfo
    at: time

    def latest_window(self, now: datetime) -> ReportWindow:
        """Find two adjacent local cutoffs and convert them to UTC."""
        day = now.astimezone(self.zone).date()
        if self._boundary(day) > now:
            day -= timedelta(days=1)
        return ReportWindow(
            self._boundary(day - timedelta(days=1)), self._boundary(day), self.zone.key,
        )

    def _boundary(self, day: date) -> datetime:
        return datetime.combine(day, self.at, tzinfo=self.zone).astimezone(timezone.utc)
