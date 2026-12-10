"""Verify Gmail batch settings and safe defaults."""
import pytest

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.infrastructure.inbox.gmail_limits import GmailLimits


def test_applies_safe_defaults_when_unset() -> None:
    # Given no limit overrides
    # When
    limits = GmailLimits.from_settings({})

    # Then
    assert (limits.max_messages, limits.lookback_days, limits.max_body_chars) == (5, 7, 6000)


@pytest.mark.parametrize("value", ["0", "-1", "all"])
def test_rejects_invalid_limits(value: str) -> None:
    # Given an invalid message cap
    # When / Then
    with pytest.raises(InboxProviderError, match="GMAIL_MAX_MESSAGES must be a positive integer"):
        GmailLimits.from_settings({"GMAIL_MAX_MESSAGES": value})
