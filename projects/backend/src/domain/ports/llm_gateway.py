"""Interface for language model tasks."""
from typing import Protocol

from ..models.classification_result import ClassificationResult
from ..models.email import Email


class LLMGateway(Protocol):
    """Generate model text or classify an email."""

    def generate(self, prompt: str) -> str:
        """Return generated text for a prompt."""
        ...

    def classify(self, email: Email) -> ClassificationResult:
        """Return a validated classification for an email."""
        ...
