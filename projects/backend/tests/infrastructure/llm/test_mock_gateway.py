"""Test offline classifications against the sample inbox."""
import pytest

from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.infrastructure.inbox.json_inbox_repository import JsonInboxRepository
from src.infrastructure.llm.mock_gateway import MockGateway


def test_mock_classifies_fixture_deterministically() -> None:
    # Given
    emails = JsonInboxRepository().list_unread()
    gateway = MockGateway()

    # When
    first = [gateway.classify(email) for email in emails]
    second = [gateway.classify(email) for email in emails]

    # Then
    assert first == second
    assert {result.priority for result in first} == {"Urgent", "Action Required", "FYI", "Newsletter"}
    assert {result.sentiment for result in first} == {"Positive", "Neutral", "Negative"}


def test_mock_reports_unsupported_prompt() -> None:
    # Given
    gateway = MockGateway()

    # When / Then
    with pytest.raises(LLMGatewayError, match="classification prompts"):
        gateway.generate("#summary\nSummarize the inbox")
