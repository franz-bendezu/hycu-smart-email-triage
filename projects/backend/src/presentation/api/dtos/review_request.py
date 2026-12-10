"""HTTP review request payload."""
from typing import Literal

from pydantic import BaseModel


class ReviewRequest(BaseModel):
    """A requested human review outcome and optional replacement reply."""

    status: Literal["approved", "edited", "skipped"]
    edited_reply: str | None = None
