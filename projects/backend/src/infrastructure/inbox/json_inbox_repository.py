"""Read a JSON inbox fixture and keep review state in memory."""
import json
from datetime import datetime
from pathlib import Path

from ...domain.models.email import Email
from ...domain.models.email_status import EmailStatus
from ...domain.exceptions.email_not_found_error import EmailNotFoundError
from ...domain.ports.inbox_repository import InboxRepository

_DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "sample_data" / "emails.json"


class JsonInboxRepository(InboxRepository):
    """Load a fixture once and retain updates for this repository instance."""

    def __init__(self, fixture_path: Path = _DEFAULT_FIXTURE) -> None:
        records = json.loads(fixture_path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError("Inbox fixture must contain a list of email records")

        self._emails: dict[str, Email] = {}
        for index, record in enumerate(records, start=1):
            try:
                email = _parse_email(record)
            except ValueError as error:
                raise ValueError(f"Invalid inbox record {index}: {error}") from error
            if email.id in self._emails:
                raise ValueError(f"Duplicate email ID: {email.id}")
            self._emails[email.id] = email

    def list_unread(self) -> list[Email]:
        """Return unread messages in fixture order."""
        return [email for email in self._emails.values() if email.status is EmailStatus.UNREAD]

    def list_all(self) -> list[Email]:
        """Return all messages in fixture order."""
        return list(self._emails.values())

    def get(self, email_id: str) -> Email:
        """Return a message by ID."""
        try:
            return self._emails[email_id]
        except KeyError as error:
            raise EmailNotFoundError(email_id) from error

    def save(self, email: Email) -> None:
        """Update an existing message in memory."""
        self.get(email.id)
        self._emails[email.id] = email


def _parse_email(record: object) -> Email:
    """Validate one fixture record and preserve the original body text."""
    if not isinstance(record, dict):
        raise ValueError("Email record must be an object")

    fields = ("id", "sender", "subject", "body", "received_at", "status")
    for field in fields:
        value = record.get(field)
        if not isinstance(value, str) or (field != "body" and not value.strip()):
            raise ValueError(f"Expected email text field {field!r}")

    received_at = datetime.fromisoformat(record["received_at"].replace("Z", "+00:00"))
    if received_at.utcoffset() is None:
        raise ValueError("Email timestamp must include a timezone")

    return Email(
        id=record["id"],
        sender=record["sender"],
        subject=record["subject"],
        body=record["body"],
        received_at=received_at,
        status=EmailStatus(record["status"]),
    )
