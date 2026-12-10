"""Check selection of the inbox adapter and the offline default."""
from unittest.mock import patch

import pytest

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.infrastructure.inbox.gmail_inbox_repository import GmailInboxRepository
from src.infrastructure.inbox.json_inbox_repository import JsonInboxRepository
from src.infrastructure.inbox.provider import create_inbox_repository


def test_defaults_to_json_without_google_credentials() -> None:
    # Given no configured inbox provider
    # When
    with (
        patch("src.infrastructure.inbox.provider.inbox_settings", return_value={}),
        patch("src.infrastructure.inbox.gmail_auth.create_gmail_client") as create_client,
    ):
        repository = create_inbox_repository()

    # Then
    assert isinstance(repository, JsonInboxRepository)
    assert len(repository.list_unread()) == 12
    create_client.assert_not_called()


def test_gmail_uses_token_path_and_does_not_fall_back() -> None:
    # Given
    settings = {"INBOX_PROVIDER": "gmail", "GMAIL_TOKEN_FILE": "authorized-token.json"}

    # When
    with (
        patch("src.infrastructure.inbox.provider.inbox_settings", return_value=settings),
        patch("src.infrastructure.inbox.gmail_auth.create_gmail_client") as create_client,
    ):
        repository = create_inbox_repository()
        create_client.side_effect = InboxProviderError("Token unavailable")
        with pytest.raises(InboxProviderError, match="Token unavailable"):
            create_inbox_repository()

    # Then
    assert isinstance(repository, GmailInboxRepository)
    assert create_client.call_args.args == ("authorized-token.json",)
