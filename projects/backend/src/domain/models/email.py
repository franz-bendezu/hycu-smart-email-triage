"""The email domain model."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from uuid import UUID

from ..exceptions.invalid_review_error import InvalidReviewError
from .email_status import EmailStatus
from .external_email_identity import ExternalEmailIdentity
from .priority import Priority


@dataclass(frozen=True)
class Email:
    """An incoming message and its current review state."""

    id: UUID
    sender: str
    subject: str
    body: str
    received_at: datetime
    external_identity: ExternalEmailIdentity
    status: EmailStatus = EmailStatus.UNREAD
    edited_reply: str | None = None
    priority_label: Priority | None = None

    def __post_init__(self) -> None:
        """Validate identity, receipt time, and the stored review state."""
        if not isinstance(self.id, UUID):
            raise ValueError("Internal email ID must be a UUID")
        if not isinstance(self.external_identity, ExternalEmailIdentity):
            raise ValueError("Email requires an external identity")
        if self.received_at.utcoffset() is None:
            raise ValueError("Email timestamp must include a timezone")
        if not isinstance(self.status, EmailStatus):
            raise InvalidReviewError("Email status must be a valid EmailStatus")
        if self.status is EmailStatus.EDITED and (
            not isinstance(self.edited_reply, str) or not self.edited_reply.strip()
        ):
            raise InvalidReviewError("An edit requires nonblank reply text")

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

        return replace(
            self,
            status=outcome,
            edited_reply=edited_reply if outcome is EmailStatus.EDITED else None,
        )
