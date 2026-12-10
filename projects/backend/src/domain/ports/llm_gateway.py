"""Interface for language model tasks."""
from collections.abc import Sequence
from typing import Protocol

from ..models.classification_result import ClassificationResult
from ..models.digest_data import DigestData
from ..models.email import Email


class LLMGateway(Protocol):
    """Generate model text, classify an email, or draft a reply."""

    def generate(self, prompt: str) -> str:
        """Return generated text for a prompt."""
        ...

    def classify(self, email: Email) -> ClassificationResult:
        """Return a validated classification for an email."""
        ...

    def draft(self, email: Email, knowledge_chunks: Sequence[str]) -> str:
        """Generate a reply grounded in the supplied excerpts."""
        ...

    def summarize(self, digest_data: DigestData) -> str:
        """Generate a morning digest summary from the supplied data."""
        ...
