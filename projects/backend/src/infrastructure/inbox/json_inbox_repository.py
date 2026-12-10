"""Read a JSON inbox fixture and keep review state in memory."""
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID

from ...domain.models.email import Email
from ...domain.models.email_status import EmailStatus
from ...domain.models.external_email_identity import ExternalEmailIdentity
from .memory_inbox_repository import MemoryInboxRepository

_DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "sample_data" / "emails.json"


class JsonInboxRepository(MemoryInboxRepository):
    """Load a read-only inbox fixture."""

    def __init__(self, fixture_path: Path = _DEFAULT_FIXTURE) -> None:
        records = json.loads(fixture_path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError("Inbox fixture must contain a list of email records")

        emails = []
        for index, record in enumerate(records, start=1):
            try:
                emails.append(_parse_email(record))
            except ValueError as error:
                raise ValueError(f"Invalid inbox record {index}: {error}") from error
        super().__init__(emails)


def _parse_email(record: object) -> Email:
    """Validate the fixture schema and preserve the original body text."""
    if not isinstance(record, dict):
        raise ValueError("Email record must be an object")

    fields = ("id", "sender", "subject", "body", "received_at", "status")
    for field in fields:
        value = record.get(field)
        if not isinstance(value, str) or (field != "body" and not value.strip()):
            raise ValueError(f"Expected email text field {field!r}")

    source = record.get("external_identity")
    if not isinstance(source, dict):
        raise ValueError("Expected external_identity object")
    try:
        identity = ExternalEmailIdentity(
            source["provider"], source["mailbox"], source["external_id"]
        )
    except (KeyError, ValueError) as error:
        raise ValueError("Invalid external_identity") from error

    received_at = datetime.fromisoformat(record["received_at"].replace("Z", "+00:00"))
    if received_at.utcoffset() is None:
        raise ValueError("Email timestamp must include a timezone")

    return Email(
        id=UUID(record["id"]),
        sender=record["sender"],
        subject=record["subject"],
        body=record["body"],
        received_at=received_at,
        external_identity=identity,
        status=EmailStatus(record["status"]),
    )
