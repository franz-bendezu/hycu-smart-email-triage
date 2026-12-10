"""One email outcome in the digest API response."""
from pydantic import BaseModel, ConfigDict

from ....domain.models.drafting_status import DraftingStatus
from ....domain.models.email_status import EmailStatus
from ....domain.models.priority import Priority
from ....domain.models.sentiment import Sentiment


class DigestEmailResponse(BaseModel):
    """Classification, drafting, and review details shown to the reviewer."""

    model_config = ConfigDict(from_attributes=True)

    subject: str
    status: EmailStatus
    priority: Priority | None
    sentiment: Sentiment | None
    drafting_status: DraftingStatus | None
    edited_reply: str | None
    draft_reply: str | None = None
