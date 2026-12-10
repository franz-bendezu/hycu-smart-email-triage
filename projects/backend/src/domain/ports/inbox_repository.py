"""Interfaces for inbox access."""
from typing import Protocol

from ..models.email import Email


class InboxRepository(Protocol):
    """Load messages and store their current review state."""

    def list_unread(self) -> list[Email]:
        """Return the messages currently marked unread."""
        ...

    def list_all(self) -> list[Email]:
        """Return all messages, including reviewed messages."""
        ...

    def get(self, email_id: str) -> Email:
        """Return a message or raise EmailNotFoundError."""
        ...

    def save(self, email: Email) -> None:
        """Replace an existing message or raise EmailNotFoundError."""
        ...
