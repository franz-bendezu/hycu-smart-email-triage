"""Interfaces for inbox access."""
from typing import Protocol
from uuid import UUID

from ..models.email import Email
from ..models.report_coverage import ReportCoverage


class InboxRepository(Protocol):
    """Load messages and store their current review state."""

    def list_unread(self) -> list[Email]:
        """Return the messages currently marked unread."""
        ...

    def list_all(self) -> list[Email]:
        """Return all messages, including reviewed messages."""
        ...

    def get(self, email_id: UUID) -> Email:
        """Return a message or raise EmailNotFoundError."""
        ...

    def save(self, email: Email) -> None:
        """Replace an existing message or raise EmailNotFoundError."""
        ...

    def get_or_add(self, email: Email) -> Email:
        """Atomically return the matching external email or insert this candidate."""
        ...

    def apply_label(self, email_id: UUID, label: str) -> None:
        """Apply one supported priority label to an existing email."""
        ...

    def report_coverage(self) -> ReportCoverage | None:
        """Return reporting coverage for the most recent inbox selection, if applicable."""
        ...
