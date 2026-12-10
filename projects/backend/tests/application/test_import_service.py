"""Behavior tests for importing provider messages through the inbox port."""
from datetime import datetime, timezone
from unittest.mock import create_autospec
from uuid import UUID

from src.application.import_service import ImportService
from src.domain.models.email_status import EmailStatus
from src.domain.models.external_email_identity import ExternalEmailIdentity
from src.domain.ports.inbox_repository import InboxRepository
from tests.email_factory import make_email


def test_import_submits_unread_email_with_uuid() -> None:
    # Given
    repository = create_autospec(InboxRepository, instance=True)
    repository.get_or_add.side_effect = lambda candidate: candidate
    identity = ExternalEmailIdentity("source", "staff", "message")
    received_at = datetime(2026, 12, 10, 8, tzinfo=timezone.utc)

    # When
    email = ImportService(repository).import_email(
        identity, sender="a@example.com", subject="Hello", body="Message", received_at=received_at,
    )

    # Then
    repository.get_or_add.assert_called_once_with(email)
    assert isinstance(email.id, UUID)
    assert email.external_identity == identity
    assert email.received_at == received_at
    assert email.status is EmailStatus.UNREAD


def test_import_returns_existing_review_from_repository() -> None:
    # Given
    received_at = datetime(2026, 12, 10, 8, tzinfo=timezone.utc)
    reviewed = make_email("a@example.com", "Hello", "Message", received_at).with_review("edited", "Reply")
    repository = create_autospec(InboxRepository, instance=True)
    repository.get_or_add.return_value = reviewed

    # When
    result = ImportService(repository).import_email(
        reviewed.external_identity, sender=reviewed.sender, subject=reviewed.subject,
        body=reviewed.body, received_at=received_at,
    )

    # Then
    assert result is reviewed
    assert result.edited_reply == "Reply"
