"""Test offline classifications against the sample inbox."""
import pytest

from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
from src.domain.models.email_status import EmailStatus
from src.application.triage_service import TriageService
from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.infrastructure.inbox.json_inbox_repository import JsonInboxRepository
from src.infrastructure.llm.mock_gateway import MockGateway
from src.infrastructure.rag.tfidf_retriever import TfidfRetriever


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
    with pytest.raises(LLMGatewayError, match="classification, reply, and summary prompts"):
        gateway.generate("#unknown\nUnsupported task")



def test_mock_drafts_deterministically_from_indexed_policy() -> None:
    # Given
    email = JsonInboxRepository().list_unread()[0]
    service = TriageService(MockGateway(), TfidfRetriever())
    classification = service.classify_email(email)

    # When
    first = service.draft_reply(email, classification)
    second = service.draft_reply(email, classification)

    # Then
    assert first == second
    assert first.status == "drafted"
    assert first.draft is not None
    assert "## Checkout incidents" in first.draft.knowledge_chunks[0]
    assert "on-call operations team" in first.draft.text



def test_mock_summarizes_recorded_counts() -> None:
    # Given
    data = DigestData((
        DigestEmail("First unread", EmailStatus.UNREAD),
        DigestEmail("Second unread", EmailStatus.UNREAD),
        DigestEmail("Reviewed", EmailStatus.APPROVED),
        DigestEmail("Edited", EmailStatus.EDITED),
    ))

    # When
    summary = MockGateway().summarize(data)

    # Then
    assert "4 messages" in summary
    assert "2 unread" in summary and "1 approved, 1 edited, and 0 skipped" in summary
