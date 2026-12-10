"""Provider and limit details shown at the start of a CLI session."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SessionInfo:
    """Public runtime settings for the interactive inbox."""

    inbox_provider: str
    llm_provider: str
    gmail_max_messages: int | None = None
    report_time_zone: str | None = None
    report_cutoff_time: str | None = None
