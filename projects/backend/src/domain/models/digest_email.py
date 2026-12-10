"""Recorded email outcome included in a morning digest."""
from dataclasses import dataclass

from .drafting_status import DraftingStatus
from .email_status import EmailStatus
from .priority import Priority
from .sentiment import Sentiment


@dataclass(frozen=True)
class DigestEmail:
    """The review and available triage details for an email."""

    subject: str
    status: EmailStatus
    priority: Priority | None = None
    sentiment: Sentiment | None = None
    drafting_status: DraftingStatus | None = None
    edited_reply: str | None = None
