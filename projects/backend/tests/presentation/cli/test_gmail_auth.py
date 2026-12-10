"""Verify the separate terminal authorization entry point."""
from unittest.mock import patch

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.presentation.cli.gmail_auth import main


def test_auth_command_reports_missing_configuration() -> None:
    # Given
    error = InboxProviderError("GMAIL_TOKEN_FILE is missing")

    # When
    with patch("src.presentation.cli.gmail_auth.configure_gmail", side_effect=error) as configure:
        result = main()

    # Then
    configure.assert_called_once_with()
    assert result == 1
