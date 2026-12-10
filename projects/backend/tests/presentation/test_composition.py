"""Verify that the CLI displays effective configuration without secrets."""
from unittest.mock import patch

from src.presentation.cli.session_info import SessionInfo
from src.presentation.composition import describe_cli_session


def test_cli_session_info_resolves_provider_override_and_gmail_limits() -> None:
    # Given
    settings = {
        "INBOX_PROVIDER": " Gmail ", "LLM_PROVIDER": "mock",
        "GMAIL_MAX_MESSAGES": "20", "GMAIL_LOOKBACK_DAYS": "14",
        "OPENAI_API_KEY": "not rendered",
    }

    # When
    with patch("src.presentation.composition.inbox_settings", return_value=settings):
        session = describe_cli_session("openai")

    # Then
    assert session == SessionInfo("gmail", "openai", 20, 14)
