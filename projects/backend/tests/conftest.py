"""Keep the backend suite isolated from live mailbox and model configuration."""
import pytest


@pytest.fixture(autouse=True)
def offline_provider_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INBOX_PROVIDER", "json")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
