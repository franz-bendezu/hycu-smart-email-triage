"""Behavior tests for the on-disk digest archive."""
import json
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
from src.domain.models.digest_snapshot import DigestSnapshot
from src.domain.models.drafting_status import DraftingStatus
from src.domain.models.email_status import EmailStatus
from src.domain.models.morning_digest import MorningDigest
from src.domain.models.priority import Priority
from src.domain.models.sentiment import Sentiment
from src.infrastructure.reporting.json_digest_repository import JsonDigestRepository


@pytest.fixture
def snapshot() -> DigestSnapshot:
    return DigestSnapshot(
        uuid4(),
        datetime(2026, 12, 10, 8, tzinfo=timezone.utc),
        MorningDigest(DigestData((
            DigestEmail("New message", EmailStatus.UNREAD),
            DigestEmail(
                "Review", EmailStatus.EDITED, Priority.URGENT, Sentiment.NEUTRAL,
                DraftingStatus.DRAFTED, "Confirmación recibida.",
            ),
        )), "Morning overview"),
    )


def test_snapshot_round_trips_in_a_new_repository(tmp_path: Path, snapshot: DigestSnapshot) -> None:
    # Given
    directory = tmp_path / "digests"
    repository = JsonDigestRepository(directory)

    # When
    path = Path(repository.save(snapshot))
    payload = json.loads(path.read_text(encoding="utf-8"))
    loaded = JsonDigestRepository(directory).load(snapshot.id)

    # Then
    assert path.name == f"{snapshot.id}.json"
    assert payload["generated_at"] == "2026-12-10T08:00:00+00:00"
    assert payload["counts"] == {"approved": 0, "edited": 1, "skipped": 0, "unread": 1}
    assert payload["emails"][1]["edited_reply"] == "Confirmación recibida."
    assert loaded == snapshot
    assert loaded.digest.data.emails[1].priority is Priority.URGENT
    assert list(directory.iterdir()) == [path]


def test_distinct_snapshots_and_duplicate_protection(tmp_path: Path, snapshot: DigestSnapshot) -> None:
    # Given
    repository = JsonDigestRepository(tmp_path)
    first_path = Path(repository.save(snapshot))
    original = first_path.read_bytes()
    second = replace(snapshot, id=uuid4())
    duplicate = replace(snapshot, digest=MorningDigest(snapshot.digest.data, "Overwrite attempt"))

    # When
    second_path = Path(repository.save(second))
    with pytest.raises(FileExistsError):
        repository.save(duplicate)

    # Then
    assert first_path != second_path
    assert first_path.read_bytes() == original
    assert repository.load(second.id) == second
    assert set(tmp_path.iterdir()) == {first_path, second_path}


def test_failed_publication_leaves_no_partial_snapshot(tmp_path: Path, snapshot: DigestSnapshot) -> None:
    # Given
    repository = JsonDigestRepository(tmp_path)

    # When / Then
    with pytest.MonkeyPatch.context() as monkeypatch:
        def fail_link(path: Path, target: Path) -> None:
            raise OSError("publish failed")

        monkeypatch.setattr(Path, "hardlink_to", fail_link)
        with pytest.raises(OSError, match="publish failed"):
            repository.save(snapshot)
    assert list(tmp_path.iterdir()) == []
