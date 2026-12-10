"""Limits for Gmail triage batches and source text."""
from collections.abc import Mapping
from dataclasses import dataclass

from ...domain.exceptions.inbox_provider_error import InboxProviderError


@dataclass(frozen=True)
class GmailLimits:
    """Bound the number, age, and body size of source messages."""

    max_messages: int = 5
    lookback_days: int = 7
    max_body_chars: int = 6000

    @classmethod
    def from_settings(cls, settings: Mapping[str, str | None]) -> "GmailLimits":
        """Load positive integer limits, using defaults when unset."""
        return cls(
            max_messages=_positive_int(settings, "GMAIL_MAX_MESSAGES", cls.max_messages),
            lookback_days=_positive_int(settings, "GMAIL_LOOKBACK_DAYS", cls.lookback_days),
            max_body_chars=_positive_int(settings, "GMAIL_MAX_BODY_CHARS", cls.max_body_chars),
        )


def _positive_int(settings: Mapping[str, str | None], name: str, default: int) -> int:
    value = settings.get(name)
    if value is None:
        return default
    try:
        number = int(value)
        if number > 0:
            return number
    except ValueError:
        pass
    raise InboxProviderError(f"{name} must be a positive integer")
