"""Test email defaults and preservation of incoming content."""
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from src.domain.exceptions.invalid_review_error import InvalidReviewError
from src.domain.models.email_status import EmailStatus
from tests.email_factory import make_email


def test_email_starts_unread_and_preserves_body() -> None:
    # Given
    body = "  Hello\n---EMAIL_END---\n"
    received_at = datetime(2026, 12, 10, tzinfo=timezone.utc)

    # When
    email = make_email("sender@example.com", "Hello", body, received_at)

    # Then
    assert email.status is EmailStatus.UNREAD
    assert email.body == body
    assert email.received_at == received_at
    assert email.edited_reply is None


def test_review_returns_updated_email_without_mutating_original() -> None:
    # Given
    email = make_email("sender@example.com", "Hello", "Original", datetime.now(timezone.utc))

    # When
    reviewed = email.with_review(EmailStatus.EDITED, "Revised reply")

    # Then
    assert reviewed.status is EmailStatus.EDITED
    assert reviewed.edited_reply == "Revised reply"
    assert reviewed.body == email.body
    assert email.status is EmailStatus.UNREAD
    assert email.edited_reply is None


@pytest.mark.parametrize(("status", "reply"), [("unread", None), ("sent", None), ("edited", " ")])
def test_email_rejects_invalid_review(status: str, reply: str | None) -> None:
    # Given
    email = make_email("sender@example.com", "Hello", "Original", datetime.now(timezone.utc))

    # When / Then
    with pytest.raises(InvalidReviewError):
        email.with_review(status, reply)
    assert email.status is EmailStatus.UNREAD


@pytest.mark.parametrize("reply", [None, " \n "])
def test_direct_construction_rejects_edited_email_without_reply(reply: str | None) -> None:
    # Given an email and an incomplete edit
    original = make_email("sender@example.com", "Hello", "Original", datetime.now(timezone.utc))

    # When / Then
    with pytest.raises(InvalidReviewError, match="nonblank reply"):
        replace(original, status=EmailStatus.EDITED, edited_reply=reply)


def test_email_requires_an_aware_received_timestamp() -> None:
    # Given a timestamp without a timezone
    received_at = datetime(2026, 12, 10)

    # When / Then
    with pytest.raises(ValueError, match="timezone"):
        make_email("sender@example.com", "Hello", "Original", received_at)
