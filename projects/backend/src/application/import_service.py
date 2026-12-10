"""Import source messages through the inbox repository port."""
from datetime import datetime
from uuid import uuid4

from ..domain.models.email import Email
from ..domain.models.external_email_identity import ExternalEmailIdentity
from ..domain.ports.inbox_repository import InboxRepository


class ImportService:
    """Retain a single internal email for each external identity."""

    def __init__(self, repository: InboxRepository) -> None:
        self._repository = repository

    def import_email(
        self, identity: ExternalEmailIdentity, *, sender: str, subject: str,
        body: str, received_at: datetime,
    ) -> Email:
        """Return the existing email or insert a new unread email."""
        email = Email(uuid4(), sender, subject, body, received_at, identity)
        return self._repository.get_or_add(email)
