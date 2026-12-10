"""Headless HTTP adapter for Ollama."""
from urllib.parse import urlsplit

from collections.abc import Sequence

from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.classification_result import ClassificationResult
from ...domain.models.digest_data import DigestData
from ...domain.models.email import Email
from .classification import parse_classification
from .http import post_json
from .prompts import build_classification_prompt, build_email_prompt, build_summary_prompt


class OllamaGateway:
    """Generate text using the configured Ollama server."""

    def __init__(self, base_url: str, model: str) -> None:
        try:
            url = urlsplit(base_url)
            valid = (
                url.scheme in ("http", "https") and bool(url.hostname)
                and url.username is None and not url.query and not url.fragment
                and (url.port is None or url.port > 0)
            )
        except ValueError:
            valid = False
        if not valid:
            raise LLMGatewayError("OLLAMA_BASE_URL must be an HTTP or HTTPS base URL")
        if not model.strip():
            raise LLMGatewayError("Ollama model must be nonblank")
        self._url = f"{base_url.rstrip('/')}/api/generate"
        self._model = model

    def generate(self, prompt: str) -> str:
        """Return the non-streaming generated text."""
        data = post_json(
            "Ollama", self._url, {"model": self._model, "prompt": prompt, "stream": False}
        )
        text = data.get("response") if isinstance(data, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise LLMGatewayError("Ollama response is missing generated text")
        return text

    def classify(self, email: Email) -> ClassificationResult:
        """Classify an email using the shared prompt."""
        return parse_classification(self.generate(build_classification_prompt(email)))

    def draft(self, email: Email, knowledge_chunks: Sequence[str]) -> str:
        """Generate a reply using the shared grounded prompt."""
        return self.generate(build_email_prompt(email, knowledge_chunks))

    def summarize(self, digest_data: DigestData) -> str:
        """Summarize the inbox through the shared digest prompt."""
        return self.generate(build_summary_prompt(digest_data))
