"""HTTP adapter for OpenAI Chat Completions."""
from collections.abc import Sequence

from ...domain.exceptions.llm_gateway_error import LLMGatewayError
from ...domain.models.classification_result import ClassificationResult
from ...domain.models.digest_data import DigestData
from ...domain.models.email import Email
from .classification import parse_classification
from .http import post_json
from .prompts import build_classification_prompt, build_email_prompt, build_summary_prompt


class OpenAIGateway:
    """Generate text using the configured OpenAI model."""

    def __init__(self, api_key: str, model: str) -> None:
        if not api_key.strip():
            raise LLMGatewayError("OPENAI_API_KEY is required for the OpenAI provider")
        if not model.strip():
            raise LLMGatewayError("OpenAI model must be nonblank")
        self._api_key = api_key.strip()
        self._model = model

    def generate(self, prompt: str) -> str:
        """Return text from the first completion choice."""
        return self._complete(prompt)

    def _complete(self, prompt: str, *, json_mode: bool = False) -> str:
        payload: dict[str, object] = {
            "model": self._model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        data = post_json(
            "OpenAI",
            "https://api.openai.com/v1/chat/completions",
            payload,
            {"Authorization": f"Bearer {self._api_key}"},
        )
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise LLMGatewayError("OpenAI response is missing generated text") from None
        if not isinstance(text, str) or not text.strip():
            raise LLMGatewayError("OpenAI response is missing generated text")
        return text

    def classify(self, email: Email) -> ClassificationResult:
        """Classify an email using the shared prompt."""
        return parse_classification(self._complete(build_classification_prompt(email), json_mode=True))

    def draft(self, email: Email, knowledge_chunks: Sequence[str]) -> str:
        """Generate a reply using the shared grounded prompt."""
        return self.generate(build_email_prompt(email, knowledge_chunks))

    def summarize(self, digest_data: DigestData) -> str:
        """Summarize the inbox through the shared digest prompt."""
        return self.generate(build_summary_prompt(digest_data))
