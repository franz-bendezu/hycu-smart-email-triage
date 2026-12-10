"""HTTP response for a saved digest snapshot."""
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from .digest_response import DigestResponse


class DigestSnapshotResponse(BaseModel):
    """The identity, generation time, and contents of the saved digest."""

    id: UUID
    generated_at: datetime
    digest: DigestResponse
