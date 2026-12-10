"""Test morning window configuration."""
from datetime import time

import pytest

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.infrastructure.inbox.report_settings import report_cutoff


def test_defaults_are_lima_at_eight() -> None:
    # Given unset report configuration
    # When
    cutoff = report_cutoff({})

    # Then
    assert cutoff.zone.key == "America/Lima"
    assert cutoff.at == time(8)


@pytest.mark.parametrize(
    "settings", [{"DIGEST_TIME_ZONE": "not-a-zone"}, {"DIGEST_CUTOFF_TIME": "24:00"}],
)
def test_invalid_cutoffs_have_actionable_errors(settings: dict[str, str]) -> None:
    # Given invalid scheduling settings
    # When / Then
    with pytest.raises(InboxProviderError, match=next(iter(settings))):
        report_cutoff(settings)
