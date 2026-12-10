"""Verify backend inbox configuration precedence."""
from pathlib import Path

import pytest

from src.infrastructure.inbox.settings import inbox_settings


def test_environment_overrides_backend_dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Given
    env_file = tmp_path / ".env"
    env_file.write_text("INBOX_PROVIDER=json\nGMAIL_TOKEN_FILE=/private/token.json\n", encoding="utf-8")
    monkeypatch.setattr("src.infrastructure.inbox.settings._ENV_PATH", env_file)
    monkeypatch.setenv("INBOX_PROVIDER", "gmail")
    monkeypatch.delenv("GMAIL_TOKEN_FILE", raising=False)

    # When
    settings = inbox_settings()

    # Then
    assert settings["INBOX_PROVIDER"] == "gmail"
    assert settings["GMAIL_TOKEN_FILE"] == "/private/token.json"
