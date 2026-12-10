"""Attach save metadata and archive a completed digest."""
from datetime import datetime, timezone
from uuid import uuid4

from ..domain.models.digest_snapshot import DigestSnapshot
from ..domain.models.morning_digest import MorningDigest
from ..domain.ports.digest_repository import DigestRepository


def save_digest_snapshot(
    digest: MorningDigest, repository: DigestRepository
) -> tuple[DigestSnapshot, str]:
    """Save a new snapshot and return its metadata and location."""
    snapshot = DigestSnapshot(uuid4(), datetime.now(timezone.utc), digest)
    return snapshot, repository.save(snapshot)
