"""Test shared inbox review state and priority labels."""
from datetime import datetime, timezone

from src.domain.models.priority import Priority
from src.infrastructure.inbox.memory_inbox_repository import MemoryInboxRepository
from tests.email_factory import make_email


def test_label_update_preserves_review_and_source_identity() -> None:
    # Given
    email = make_email("a@example.com", "Hello", "Message", datetime.now(timezone.utc))
    reviewed = email.with_review("edited", "Human reply")
    repository = MemoryInboxRepository([reviewed])

    # When
    repository.apply_label(email.id, "Urgent")
    stored = repository.get(email.id)

    # Then
    assert stored.priority_label is Priority.URGENT
    assert stored.status is reviewed.status
    assert stored.edited_reply == "Human reply"
    assert stored.external_identity == email.external_identity
