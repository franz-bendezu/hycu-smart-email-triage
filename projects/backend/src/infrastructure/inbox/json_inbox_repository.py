"""Read a JSON inbox fixture and keep review state in memory."""
import json
from datetime import datetime
from pathlib import Path
from threading import Lock
from uuid import UUID

from ...domain.exceptions.email_not_found_error import EmailNotFoundError
from ...domain.models.email import Email
from ...domain.models.email_status import EmailStatus
from ...domain.models.external_email_identity import ExternalEmailIdentity
from ...domain.ports.inbox_repository import InboxRepository

_DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "sample_data" / "emails.json"


class JsonInboxRepository(InboxRepository):
    """Load a read-only fixture and key imported emails by source identity."""

    def __init__(self, fixture_path: Path = _DEFAULT_FIXTURE) -> None:
        records = json.loads(fixture_path.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            raise ValueError("Inbox fixture must contain a list of email records")

        self._lock = Lock()
        self._emails: dict[UUID, Email] = {}
        self._source_ids: dict[ExternalEmailIdentity, UUID] = {}
        for index, record in enumerate(records, start=1):
            try:
                email = _parse_email(record)
            except ValueError as error:
                raise ValueError(f"Invalid inbox record {index}: {error}") from error
            self._insert(email)

    def list_unread(self) -> list[Email]:
        """Return unread messages in insertion order."""
        return [email for email in self.list_all() if email.status is EmailStatus.UNREAD]

    def list_all(self) -> list[Email]:
        """Return a consistent inbox snapshot."""
        with self._lock:
            return list(self._emails.values())

    def get(self, email_id: UUID) -> Email:
        """Return a message by its internal ID."""
        with self._lock:
            return self._get(email_id)

    def save(self, email: Email) -> None:
        """Update an existing message while preserving its identity."""
        with self._lock:
            original = self._get(email.id)
            if original.external_identity != email.external_identity:
                raise ValueError("An email's external identity cannot change")
            self._emails[email.id] = email

    def get_or_add(self, email: Email) -> Email:
        """Return the existing email for its source or insert a new one."""
        with self._lock:
            existing_id = self._source_ids.get(email.external_identity)
            if existing_id is not None:
                return self._emails[existing_id]
            self._insert(email)
            return email

    def _insert(self, email: Email) -> None:
        if email.id in self._emails:
            raise ValueError(f"Duplicate email ID: {email.id}")
        if email.external_identity in self._source_ids:
            raise ValueError("Duplicate external email identity")
        self._emails[email.id] = email
        self._source_ids[email.external_identity] = email.id

    def _get(self, email_id: UUID) -> Email:
        try:
            return self._emails[email_id]
        except KeyError as error:
            raise EmailNotFoundError(email_id) from error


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
