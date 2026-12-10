"""Verify OAuth token management without opening a browser or contacting Google."""
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from google.auth.exceptions import RefreshError

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.infrastructure.inbox.gmail_auth import authorize_gmail, create_gmail_client


def test_missing_token_points_to_setup(tmp_path: Path) -> None:
    # Given a token path that does not exist
    # When / Then
    with pytest.raises(InboxProviderError, match="gmail_auth"):
        create_gmail_client(str(tmp_path / "missing.json"))


def test_expired_token_is_refreshed_and_replaced(tmp_path: Path) -> None:
    # Given
    token = tmp_path / "token.json"
    token.write_text("old token", encoding="utf-8")
    credentials = Mock(valid=False)
    credentials.to_json.return_value = '{"token":"refreshed"}'

    # When
    with (
        patch("src.infrastructure.inbox.gmail_auth.Credentials.from_authorized_user_file",
              return_value=credentials),
        patch("src.infrastructure.inbox.gmail_auth.build") as build,
    ):
        api = create_gmail_client(str(token))

    # Then
    credentials.refresh.assert_called_once()
    assert api is build.return_value
    assert token.read_text(encoding="utf-8") == '{"token":"refreshed"}'
    assert token.stat().st_mode & 0o077 == 0


def test_invalid_scope_and_revoked_token_guide_reauthorization(tmp_path: Path) -> None:
    # Given
    token = tmp_path / "token.json"
    token.write_text("token", encoding="utf-8")

    # When / Then
    with patch("src.infrastructure.inbox.gmail_auth.Credentials.from_authorized_user_file") as load:
        load.return_value.has_scopes.return_value = False
        with pytest.raises(InboxProviderError, match="gmail.modify"):
            create_gmail_client(str(token))

        load.return_value.has_scopes.return_value = True
        load.return_value.valid = False
        load.return_value.refresh.side_effect = RefreshError("private token error")
        with pytest.raises(InboxProviderError, match="gmail_auth") as error:
            create_gmail_client(str(token))
    assert "private" not in str(error.value)


def test_setup_requests_browser_consent_and_saves_token(tmp_path: Path) -> None:
    # Given
    client = tmp_path / "client.json"
    token = tmp_path / "private" / "token.json"
    settings = {"GMAIL_CREDENTIALS_FILE": str(client), "GMAIL_TOKEN_FILE": str(token)}

    # When
    with (
        patch("src.infrastructure.inbox.gmail_auth.inbox_settings", return_value=settings),
        patch("src.infrastructure.inbox.gmail_auth.InstalledAppFlow.from_client_secrets_file") as load,
    ):
        consent = load.return_value.run_local_server
        consent.return_value.to_json.return_value = '{"token":"authorized"}'
        authorize_gmail()

    # Then
    load.assert_called_once_with(str(client), ["https://www.googleapis.com/auth/gmail.modify"])
    consent.assert_called_once_with(host="127.0.0.1", port=0, access_type="offline", prompt="consent")
    assert token.read_text(encoding="utf-8") == '{"token":"authorized"}'
