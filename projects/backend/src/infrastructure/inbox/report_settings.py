"""Read the Gmail report cutoff from local configuration."""
import re
from collections.abc import Mapping
from datetime import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ...domain.exceptions.inbox_provider_error import InboxProviderError
from ...domain.models.report_cutoff import ReportCutoff


def report_cutoff(settings: Mapping[str, str | None]) -> ReportCutoff:
    """Validate the configured IANA time zone and HH:MM cutoff."""
    zone = settings.get("DIGEST_TIME_ZONE", "America/Lima")
    cutoff = settings.get("DIGEST_CUTOFF_TIME", "08:00")
    try:
        if not zone:
            raise ValueError
        timezone = ZoneInfo(zone)
    except (ValueError, ZoneInfoNotFoundError):
        raise InboxProviderError("DIGEST_TIME_ZONE must be an IANA time zone") from None
    if not cutoff or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", cutoff):
        raise InboxProviderError("DIGEST_CUTOFF_TIME must use HH:MM (24-hour local time)")
    return ReportCutoff(timezone, time.fromisoformat(cutoff))
