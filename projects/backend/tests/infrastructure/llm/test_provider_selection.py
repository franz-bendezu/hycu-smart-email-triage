"""Test provider and model selection precedence."""
from unittest.mock import patch

import pytest

from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.infrastructure.llm import get_provider
from src.infrastructure.llm.mock_gateway import MockGateway


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LLM_PROVIDER", "OLLAMA_BASE_URL", "OLLAMA_MODEL", "OPENAI_API_KEY", "OPENAI_MODEL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("src.infrastructure.llm.dotenv_values", lambda path: {})


def test_defaults_to_mock() -> None:
    # Given no configuration
    # When
    provider = get_provider()

    # Then
    assert isinstance(provider, MockGateway)


def test_explicit_provider_and_model_override_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    # Given
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OLLAMA_MODEL", "environment-model")

    # When
    with patch("src.infrastructure.llm.OllamaGateway", autospec=True) as factory:
        gateway = get_provider("ollama", "explicit-model")

    # Then
    factory.assert_called_once_with("http://localhost:11434", "explicit-model")
    assert gateway is factory.return_value


def test_environment_overrides_dotenv(monkeypatch: pytest.MonkeyPatch) -> None:
    # Given
    monkeypatch.setattr(
        "src.infrastructure.llm.dotenv_values",
        lambda path: {"LLM_PROVIDER": "openai", "OLLAMA_BASE_URL": "http://ollama:11434"},
    )
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "environment-model")

    # When
    with patch("src.infrastructure.llm.OllamaGateway", autospec=True) as factory:
        get_provider()

    # Then
    factory.assert_called_once_with("http://ollama:11434", "environment-model")


@pytest.mark.parametrize(("provider", "message"), [("unknown", "Unknown"), ("openai", "OPENAI_API_KEY")])
def test_bad_configuration_does_not_fall_back(provider: str, message: str) -> None:
    # Given an explicitly selected provider that cannot be created
    # When / Then
    with pytest.raises(LLMGatewayError, match=message):
        get_provider(provider)
