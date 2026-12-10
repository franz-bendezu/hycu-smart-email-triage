"""Output port for the morning digest."""
from typing import Protocol

from ..models.morning_digest import MorningDigest


class DigestWriter(Protocol):
    """Publish a completed digest."""

    def write(self, digest: MorningDigest) -> None:
        """Render and persist the digest."""
        ...
