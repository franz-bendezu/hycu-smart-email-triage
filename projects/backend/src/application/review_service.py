"""Apply human review decisions to inbox messages."""
from uuid import UUID

from ..domain.models.email import Email
from ..domain.models.email_status import EmailStatus
from ..domain.ports.inbox_repository import InboxRepository


class ReviewService:
    """Record review outcomes through an injected inbox repository."""

    def __init__(self, repository: InboxRepository) -> None:
        self._repository = repository

    def review(
        self, email_id: UUID, status: EmailStatus | str, edited_reply: str | None = None
    ) -> Email:
        """Validate and save a review, returning the updated message."""
        email = self._repository.get(email_id)
        reviewed = email.with_review(status, edited_reply)
        self._repository.save(reviewed)
        return reviewed
