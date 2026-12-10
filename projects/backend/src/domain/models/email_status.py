"""Inbox review statuses."""
from enum import Enum


class EmailStatus(str, Enum):
    """The current review outcome for an email."""

    UNREAD = "unread"
    APPROVED = "approved"
    EDITED = "edited"
    SKIPPED = "skipped"
