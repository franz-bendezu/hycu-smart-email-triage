"""Behavior tests for recorded inbox totals."""
from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
from src.domain.models.email_status import EmailStatus


def test_counts_include_statuses_without_messages() -> None:
    # Given
    data = DigestData((DigestEmail("One", EmailStatus.EDITED),))

    # When
    counts = data.counts

    # Then
    assert counts == {
        EmailStatus.UNREAD: 0,
        EmailStatus.APPROVED: 0,
        EmailStatus.EDITED: 1,
        EmailStatus.SKIPPED: 0,
    }
