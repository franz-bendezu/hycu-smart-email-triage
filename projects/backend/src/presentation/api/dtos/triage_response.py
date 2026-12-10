"""HTTP response for an individual triage result."""
from uuid import UUID

from pydantic import BaseModel

from ....domain.models.draft_reply import DraftReply
from ....domain.models.drafting_status import DraftingStatus
from ....domain.models.email_status import EmailStatus
from ....domain.models.priority import Priority
from ....domain.models.sentiment import Sentiment


class TriageResponse(BaseModel):
    """Email identity, classification, and optional draft for review."""

    email_id: UUID
    sender: str
    subject: str
    status: EmailStatus
    priority: Priority
    sentiment: Sentiment
    drafting_status: DraftingStatus
    draft: DraftReply | None
