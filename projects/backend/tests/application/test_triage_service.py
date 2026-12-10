"""Test triage orchestration through the gateway port."""
from datetime import datetime, timezone
from unittest.mock import create_autospec

import pytest

from src.application.triage_service import TriageService
from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.email import Email
from src.domain.ports.llm_gateway import LLMGateway


@pytest.fixture
def email() -> Email:
    return Email("one", "sender@example.com", "Hello", "Hi", datetime.now(timezone.utc))


def test_returns_gateway_classification(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    expected = ClassificationResult("FYI", "Neutral")
    gateway.classify.return_value = expected

    # When
    result = TriageService(gateway).classify_email(email)

    # Then
    gateway.classify.assert_called_once_with(email)
    assert result is expected


def test_propagates_gateway_error(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.classify.side_effect = LLMGatewayError("provider unavailable")

    # When / Then
    with pytest.raises(LLMGatewayError, match="provider unavailable"):
        TriageService(gateway).classify_email(email)
    gateway.classify.assert_called_once_with(email)
