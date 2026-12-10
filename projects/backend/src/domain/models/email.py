"""The email domain model."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime

from ..exceptions.invalid_review_error import InvalidReviewError
from .email_status import EmailStatus


@dataclass(frozen=True)
class Email:
    """An incoming message and its current review state."""

    id: str
    sender: str
    subject: str
    body: str
    received_at: datetime
    status: EmailStatus = EmailStatus.UNREAD
    edited_reply: str | None = None

    def with_review(
        self, status: EmailStatus | str, edited_reply: str | None = None
    ) -> Email:
        """Apply a review and return the updated immutable email."""
        try:
            outcome = EmailStatus(status)
        except ValueError as error:
            raise InvalidReviewError(f"Unsupported review status: {status!r}") from error

        if outcome is EmailStatus.UNREAD:
            raise InvalidReviewError("Unread is not a review outcome")
        if outcome is EmailStatus.EDITED and not (edited_reply and edited_reply.strip()):
            raise InvalidReviewError("An edit requires nonblank reply text")

        return replace(
            self,
            status=outcome,
            edited_reply=edited_reply if outcome is EmailStatus.EDITED else None,
        )
