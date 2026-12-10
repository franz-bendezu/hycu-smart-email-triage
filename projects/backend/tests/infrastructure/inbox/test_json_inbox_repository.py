"""Test JSON hydration and session-local inbox updates."""
import json
from dataclasses import replace
from pathlib import Path

import pytest

from src.domain.models.email_status import EmailStatus
from src.domain.exceptions.email_not_found_error import EmailNotFoundError
from src.infrastructure.inbox.json_inbox_repository import JsonInboxRepository

_SAMPLE = Path(__file__).resolve().parents[3] / "sample_data" / "emails.json"


def test_sample_inbox_loads_all_messages_and_preserves_raw_body() -> None:
    # Given
    records = json.loads(_SAMPLE.read_text(encoding="utf-8"))

    # When
    unread = JsonInboxRepository().list_unread()

    # Then
    assert len({email.id for email in unread}) == len(unread) == 12
    assert [email.body for email in unread] == [record["body"] for record in records]
    assert sum("---EMAIL_END---" in email.body for email in unread) == 1


def test_save_keeps_reviews_in_the_current_repository(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "emails.json"
    original = _SAMPLE.read_bytes()
    path.write_bytes(original)
    repository = JsonInboxRepository(path)
    email = repository.list_unread()[0]
    reviewed = replace(email, status=EmailStatus.EDITED, edited_reply="A reply")

    # When
    repository.save(reviewed)

    # Then
    assert repository.get(email.id) == reviewed
    assert email.id not in {message.id for message in repository.list_unread()}
    assert JsonInboxRepository(path).get(email.id) == email
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    ("updates", "error"),
    [
        ({"body": None}, "body"),
        ({"id": " "}, "id"),
        ({"received_at": "2026-12-10T08:00:00"}, "timezone"),
        ({"received_at": "yesterday"}, "isoformat"),
        ({"status": "sent"}, "EmailStatus"),
    ],
)
def test_rejects_malformed_records(
    tmp_path: Path, updates: dict[str, object], error: str
) -> None:
    # Given
    record = json.loads(_SAMPLE.read_text(encoding="utf-8"))[0]
    path = tmp_path / "emails.json"
    path.write_text(json.dumps([record | updates]), encoding="utf-8")

    # When / Then
    with pytest.raises(ValueError, match=error):
        JsonInboxRepository(path)


def test_rejects_duplicate_ids(tmp_path: Path) -> None:
    # Given
    records = json.loads(_SAMPLE.read_text(encoding="utf-8"))
    path = tmp_path / "emails.json"
    path.write_text(json.dumps([records[0], records[0]]), encoding="utf-8")

    # When / Then
    with pytest.raises(ValueError, match="Duplicate email ID"):
        JsonInboxRepository(path)


def test_lookup_rejects_unknown_id() -> None:
    # Given
    repository = JsonInboxRepository()

    # When / Then
    with pytest.raises(EmailNotFoundError):
        repository.get("missing")
