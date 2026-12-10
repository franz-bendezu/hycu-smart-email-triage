"""Persistence interface for digest history."""
from typing import Protocol
from uuid import UUID

from ..models.digest_snapshot import DigestSnapshot


class DigestRepository(Protocol):
    """Save and retrieve completed digest snapshots."""

    def save(self, snapshot: DigestSnapshot) -> str:
        """Save a new snapshot and return its storage location."""
        ...

    def load(self, digest_id: UUID) -> DigestSnapshot:
        """Load the snapshot with the given ID."""
        ...
