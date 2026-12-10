"""Behavior tests for mailbox-scoped provider identities."""
import pytest

from src.domain.models.external_email_identity import ExternalEmailIdentity


@pytest.mark.parametrize(
    ("provider", "mailbox", "external_id"),
    [(" ", "staff", "message"), ("test", "", "message"), ("test", "staff", "\n")],
)
def test_requires_complete_source_identity(provider: str, mailbox: str, external_id: str) -> None:
    # Given an identity with one blank component
    # When / Then
    with pytest.raises(ValueError, match="must be nonblank"):
        ExternalEmailIdentity(provider, mailbox, external_id)


def test_identity_is_scoped_to_provider_and_mailbox() -> None:
    # Given
    first = ExternalEmailIdentity("source-a", "staff", "message")

    # When
    identities = {
        first,
        ExternalEmailIdentity("source-a", "admin", "message"),
        ExternalEmailIdentity("source-b", "staff", "message"),
    }

    # Then
    assert len(identities) == 3
