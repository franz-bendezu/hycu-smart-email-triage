"""Exercise inbox reviews through a repository double."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from src.application.review_service import ReviewService
from src.domain.models.email import Email
from src.domain.models.email_status import EmailStatus
from src.domain.exceptions.email_not_found_error import EmailNotFoundError
from src.domain.exceptions.invalid_review_error import InvalidReviewError
from tests.email_factory import make_email


class FakeInbox:
    """Track message updates made by the review service."""

    def __init__(self, email: Email) -> None:
        self.email = email

    def list_unread(self) -> list[Email]:
        return [self.email] if self.email.status is EmailStatus.UNREAD else []

    def list_all(self) -> list[Email]:
        return [self.email]

    def get(self, email_id: UUID) -> Email:
        if email_id != self.email.id:
            raise EmailNotFoundError(email_id)
        return self.email

    def save(self, email: Email) -> None:
        self.email = email


@pytest.fixture
def inbox() -> FakeInbox:
    return FakeInbox(
        make_email("sender@example.com", "Hello", "Original", datetime.now(timezone.utc))
    )


@pytest.mark.parametrize(
    ("status", "reply"),
    [
        (EmailStatus.APPROVED, None),
        (EmailStatus.EDITED, "  Reviewed reply\n"),
        (EmailStatus.SKIPPED, None),
    ],
)
def test_review_saves_valid_outcome(
    inbox: FakeInbox, status: EmailStatus, reply: str | None
) -> None:
    # Given
    service = ReviewService(inbox)

    # When
    reviewed = service.review(inbox.email.id, status, reply)

    # Then
    assert inbox.email == reviewed
    assert reviewed.status is status
    assert reviewed.edited_reply == reply
    assert reviewed.body == "Original"
    assert inbox.list_unread() == []


@pytest.mark.parametrize(
    ("email_id", "status", "reply", "error"),
    [
        ("missing", "approved", None, EmailNotFoundError),
        ("one", "sent", None, InvalidReviewError),
        ("one", "unread", None, InvalidReviewError),
        ("one", "edited", None, InvalidReviewError),
        ("one", "edited", " \n", InvalidReviewError),
    ],
)
def test_invalid_review_preserves_inbox(
    inbox: FakeInbox, email_id: str, status: str, reply: str | None, error: type[Exception]
) -> None:
    # Given
    original = inbox.email
    service = ReviewService(inbox)

    # When / Then
    with pytest.raises(error):
        service.review(uuid4() if email_id == "missing" else inbox.email.id, status, reply)
    assert inbox.email is original
