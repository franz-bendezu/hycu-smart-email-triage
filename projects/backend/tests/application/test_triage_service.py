"""Test triage orchestration through the gateway port."""
from datetime import datetime, timezone
from unittest.mock import create_autospec

import pytest

from src.application.triage_service import TriageService
from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.email import Email
from src.domain.models.report_coverage import ReportCoverage
from src.domain.models.report_window import ReportWindow
from src.domain.ports.inbox_repository import InboxRepository
from src.domain.ports.knowledge_retriever import KnowledgeRetriever
from src.domain.ports.llm_gateway import LLMGateway
from tests.email_factory import make_email


@pytest.fixture
def email() -> Email:
    return make_email("sender@example.com", "Hello", "Hi", datetime.now(timezone.utc))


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


@pytest.mark.parametrize("priority", ["FYI", "Newsletter"])
def test_ineligible_email_skips_retrieval_and_generation(email: Email, priority: str) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    retriever = create_autospec(KnowledgeRetriever, instance=True)
    service = TriageService(gateway, retriever)

    # When
    result = service.draft_reply(email, ClassificationResult(priority, "Neutral"))

    # Then
    assert result.status == "not_required"
    assert result.draft is None
    retriever.retrieve.assert_not_called()
    gateway.draft.assert_not_called()


def test_missing_context_skips_generation(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    retriever = create_autospec(KnowledgeRetriever, instance=True)
    retriever.retrieve.return_value = []
    service = TriageService(gateway, retriever)

    # When
    result = service.draft_reply(email, ClassificationResult("Action Required", "Neutral"))

    # Then
    assert result.status == "no_context"
    assert result.draft is None
    retriever.retrieve.assert_called_once_with("Hello\nHi")
    gateway.draft.assert_not_called()


def test_passes_ranked_context_to_gateway(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.draft.return_value = "Grounded reply"
    retriever = create_autospec(KnowledgeRetriever, instance=True)
    retriever.retrieve.return_value = ["First excerpt", "Second excerpt"]

    # When
    result = TriageService(gateway, retriever).draft_reply(
        email, ClassificationResult("Urgent", "Neutral")
    )

    # Then
    gateway.draft.assert_called_once_with(email, ("First excerpt", "Second excerpt"))
    assert result.status == "drafted"
    assert result.draft is not None
    assert result.draft.email_id == email.id
    assert result.draft.text == "Grounded reply"
    assert result.draft.knowledge_chunks == ("First excerpt", "Second excerpt")


def test_drafting_propagates_provider_failure(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.draft.side_effect = LLMGatewayError("provider unavailable")
    retriever = create_autospec(KnowledgeRetriever, instance=True)
    retriever.retrieve.return_value = ["Policy"]

    # When / Then
    with pytest.raises(LLMGatewayError, match="provider unavailable"):
        TriageService(gateway, retriever).draft_reply(email, ClassificationResult("Urgent", "Neutral"))


def test_failed_batch_preserves_previous_triage_snapshot(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.classify.return_value = ClassificationResult("FYI", "Neutral")
    repository = create_autospec(InboxRepository, instance=True)
    repository.report_coverage.return_value = None
    repository.list_unread.return_value = [email]
    service = TriageService(gateway)
    previous = service.triage_unread(repository)
    repository.list_unread.return_value = [email, email]
    gateway.classify.side_effect = [ClassificationResult("Newsletter", "Neutral"), LLMGatewayError("offline")]

    # When / Then
    with pytest.raises(LLMGatewayError, match="offline"):
        service.triage_unread(repository)
    assert service.results() == {email.id: previous[0]}


def test_successful_batch_retains_reviewed_email_in_snapshot(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.classify.return_value = ClassificationResult("FYI", "Neutral")
    repository = create_autospec(InboxRepository, instance=True)
    repository.report_coverage.return_value = None
    repository.list_unread.return_value = [email]
    service = TriageService(gateway)
    first = service.triage_unread(repository)
    repository.list_unread.return_value = []

    # When
    latest = service.triage_unread(repository)
    snapshot = service.results()

    # Then
    assert latest == []
    assert snapshot == {email.id: first[0]}


def test_failed_priority_update_keeps_last_successful_snapshot(email: Email) -> None:
    # Given
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.classify.return_value = ClassificationResult("FYI", "Neutral")
    repository = create_autospec(InboxRepository, instance=True)
    repository.report_coverage.return_value = None
    repository.list_unread.return_value = [email]
    service = TriageService(gateway)
    previous = service.triage_unread(repository)
    repository.apply_label.assert_called_once_with(email.id, "FYI")
    repository.apply_label.reset_mock()
    repository.apply_label.side_effect = InboxProviderError("label unavailable")
    gateway.classify.return_value = ClassificationResult("Newsletter", "Neutral")

    # When / Then
    with pytest.raises(InboxProviderError, match="label unavailable"):
        service.triage_unread(repository)
    repository.apply_label.assert_called_once_with(email.id, "Newsletter")
    assert service.results() == {email.id: previous[0]}


def test_gmail_triage_replaces_stale_session_results(email: Email) -> None:
    # Given an earlier Gmail batch with a classified email
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.classify.return_value = ClassificationResult("FYI", "Neutral")
    repository = create_autospec(InboxRepository, instance=True)
    coverage = ReportCoverage(
        "gmail", ReportWindow(datetime(2026, 12, 9, 13, tzinfo=timezone.utc),
                              datetime(2026, 12, 10, 13, tzinfo=timezone.utc), "America/Lima"),
    )
    repository.report_coverage.return_value = coverage
    repository.list_unread.return_value = [email]
    service = TriageService(gateway)
    service.triage_unread(repository)
    repository.list_unread.return_value = []

    # When
    service.triage_unread(repository)

    # Then
    assert service.results() == {}
    assert service.coverage() == coverage
