"""Verify the shared operation for archiving a generated digest."""
from datetime import timedelta
from unittest.mock import create_autospec
from uuid import UUID

from src.application.digest_snapshot import save_digest_snapshot
from src.domain.models.digest_data import DigestData
from src.domain.models.morning_digest import MorningDigest
from src.domain.ports.digest_repository import DigestRepository


def test_saves_snapshot_with_id_and_utc_timestamp() -> None:
    # Given
    repository = create_autospec(DigestRepository, instance=True)
    repository.save.return_value = "history/snapshot.json"
    digest = MorningDigest(DigestData(()), "Empty inbox")

    # When
    snapshot, location = save_digest_snapshot(digest, repository)

    # Then
    assert isinstance(snapshot.id, UUID)
    assert snapshot.generated_at.utcoffset() == timedelta(0)
    assert snapshot.digest is digest
    assert location == "history/snapshot.json"
    repository.save.assert_called_once_with(snapshot)
