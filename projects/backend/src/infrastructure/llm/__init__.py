"""Select the configured model provider."""
import os
from pathlib import Path

from dotenv import dotenv_values

from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.ports.llm_gateway import LLMGateway
from .mock_gateway import MockGateway
from .ollama_gateway import OllamaGateway
from .openai_gateway import OpenAIGateway

_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


def get_provider(provider: str | None = None, model: str | None = None) -> LLMGateway:
    """Select a gateway using explicit overrides, environment, and defaults."""
    settings = {**dotenv_values(_ENV_FILE), **os.environ}
    selected = provider if provider is not None else settings.get("LLM_PROVIDER")
    name = selected.strip().lower() if selected is not None else "mock"

    if name == "mock":
        return MockGateway()
    if name == "ollama":
        return OllamaGateway(
            settings.get("OLLAMA_BASE_URL", "http://localhost:11434") or "",
            model if model is not None else settings.get("OLLAMA_MODEL", "llama3.2") or "",
        )
    if name == "openai":
        return OpenAIGateway(
            settings.get("OPENAI_API_KEY") or "",
            model if model is not None else settings.get("OPENAI_MODEL", "gpt-4o-mini") or "",
        )
    raise LLMGatewayError("Unknown LLM provider; expected mock, ollama, or openai")
