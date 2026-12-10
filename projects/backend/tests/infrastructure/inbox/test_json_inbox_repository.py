"""Test JSON hydration and session-local inbox updates."""
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from src.application.import_service import ImportService
from src.domain.models.email_status import EmailStatus
from src.domain.models.external_email_identity import ExternalEmailIdentity
from src.domain.models.priority import Priority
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
        ({"id": "email-01"}, "UUID"),
        ({"external_identity": None}, "external_identity"),
        ({"external_identity": {"provider": "fixture"}}, "external_identity"),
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
        repository.get(uuid4())


def test_rejects_duplicate_source_identity(tmp_path: Path) -> None:
    # Given
    record = json.loads(_SAMPLE.read_text(encoding="utf-8"))[0]
    path = tmp_path / "emails.json"
    path.write_text(json.dumps([record, record | {"id": str(uuid4())}]), encoding="utf-8")

    # When / Then
    with pytest.raises(ValueError, match="Duplicate external email identity"):
        JsonInboxRepository(path)


def test_concurrent_imports_reuse_id_and_preserve_later_review(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "emails.json"
    path.write_text("[]", encoding="utf-8")
    repository = JsonInboxRepository(path)
    importer = ImportService(repository)
    source = ExternalEmailIdentity("source", "staff", "message")
    context = {
        "sender": "a@example.com", "subject": "Hello", "body": "Message",
        "received_at": datetime(2026, 12, 10, 8, tzinfo=timezone.utc),
    }
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(importer.import_email, source, **context) for _ in range(8)]
        imported = [future.result() for future in futures]
    reviewed = imported[0].with_review("edited", "Confirmed")
    repository.save(reviewed)

    # When
    reimported = importer.import_email(source, **context)
    others = [
        importer.import_email(ExternalEmailIdentity("source", "billing", "message"), **context),
        importer.import_email(ExternalEmailIdentity("another", "staff", "message"), **context),
    ]

    # Then
    assert {email.id for email in imported} == {reviewed.id}
    assert reimported == reviewed
    assert len({email.id for email in others} | {reviewed.id}) == 3
    assert len(repository.list_all()) == 3


def test_replaces_priority_label_without_writing_fixture(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "emails.json"
    fixture = _SAMPLE.read_bytes()
    path.write_bytes(fixture)
    repository = JsonInboxRepository(path)
    email = repository.list_unread()[0]

    # When
    repository.apply_label(email.id, "Urgent")
    repository.apply_label(email.id, "FYI")

    # Then
    assert repository.get(email.id).priority_label is Priority.FYI
    assert repository.get(email.id).status is EmailStatus.UNREAD
    assert path.read_bytes() == fixture


def test_fixture_preserves_a_valid_existing_edit(tmp_path: Path) -> None:
    # Given an edited fixture record
    record = json.loads(_SAMPLE.read_text(encoding="utf-8"))[0]
    path = tmp_path / "emails.json"
    path.write_text(
        json.dumps([record | {"status": "edited", "edited_reply": "Revised reply"}]),
        encoding="utf-8",
    )

    # When
    email, = JsonInboxRepository(path).list_all()

    # Then
    assert email.status is EmailStatus.EDITED
    assert email.edited_reply == "Revised reply"
