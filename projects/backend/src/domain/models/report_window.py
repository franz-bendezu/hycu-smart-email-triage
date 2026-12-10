"""A completed morning reporting window."""
from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class ReportWindow:
    """A half-open window with UTC boundaries and a reporting time zone."""

    start: datetime
    end: datetime
    time_zone: str

    def __post_init__(self) -> None:
        """Require an ordered window and normalize both bounds to UTC."""
        if self.start.utcoffset() is None or self.end.utcoffset() is None:
            raise ValueError("Report boundaries must include timezones")
        start = self.start.astimezone(timezone.utc)
        end = self.end.astimezone(timezone.utc)
        if start >= end:
            raise ValueError("Report start must be before its end")
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)

    def contains(self, received_at: datetime) -> bool:
        """Include the starting instant and exclude the next cutoff."""
        return self.start <= received_at < self.end

    def local_range(self) -> str:
        """Describe both boundaries with local dates and UTC offsets."""
        zone = ZoneInfo(self.time_zone)
        start = self.start.astimezone(zone).isoformat(sep=" ", timespec="minutes")
        end = self.end.astimezone(zone).isoformat(sep=" ", timespec="minutes")
        return f"{start} to {end} ({self.time_zone})"
