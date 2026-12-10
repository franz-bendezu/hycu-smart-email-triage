"""Coordinate email triage through domain ports."""
from ..domain.models.classification_result import ClassificationResult
from ..domain.models.email import Email
from ..domain.ports.llm_gateway import LLMGateway


class TriageService:
    """Classify incoming email through an injected gateway."""

    def __init__(self, gateway: LLMGateway) -> None:
        self._gateway = gateway

    def classify_email(self, email: Email) -> ClassificationResult:
        """Return the email's priority and sentiment."""
        return self._gateway.classify(email)
