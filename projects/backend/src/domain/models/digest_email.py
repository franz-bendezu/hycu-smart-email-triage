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
    draft_reply: str | None = None
    source_excerpt: str | None = None

    @property
    def review_reply(self) -> str | None:
        """Show a human replacement in preference to the generated draft."""
        return self.edited_reply if self.edited_reply is not None else self.draft_reply
