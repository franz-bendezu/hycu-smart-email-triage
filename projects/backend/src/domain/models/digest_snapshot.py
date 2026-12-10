"""A completed digest with an identity and generation time."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from .morning_digest import MorningDigest


@dataclass(frozen=True)
class DigestSnapshot:
    """A digest retained for later inspection."""

    id: UUID
    generated_at: datetime
    digest: MorningDigest

    def __post_init__(self) -> None:
        """Require a timezone-aware UTC generation time."""
        if self.generated_at.utcoffset() != timedelta(0):
            raise ValueError("Digest generation time must be in UTC")
