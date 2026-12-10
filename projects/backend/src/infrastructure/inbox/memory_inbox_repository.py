"""Shared session-local inbox state for concrete inbox adapters."""
from collections.abc import Iterable
from dataclasses import replace
from threading import Lock
from uuid import UUID

from ...domain.exceptions.email_not_found_error import EmailNotFoundError
from ...domain.models.email import Email
from ...domain.models.email_status import EmailStatus
from ...domain.models.external_email_identity import ExternalEmailIdentity
from ...domain.models.priority import Priority
from ...domain.models.report_coverage import ReportCoverage
from ...domain.ports.inbox_repository import InboxRepository


class MemoryInboxRepository(InboxRepository):
    """Track messages, external identities, and review outcomes in memory."""

    def __init__(self, emails: Iterable[Email] = ()) -> None:
        self._lock = Lock()
        self._emails: dict[UUID, Email] = {}
        self._source_ids: dict[ExternalEmailIdentity, UUID] = {}
        for email in emails:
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

    def apply_label(self, email_id: UUID, label: str) -> None:
        """Replace the session-local priority label."""
        priority = Priority(label)
        with self._lock:
            self._emails[email_id] = replace(self._get(email_id), priority_label=priority)

    def report_coverage(self) -> ReportCoverage | None:
        """The sample inbox does not restrict its selection to a time window."""
        return None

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
