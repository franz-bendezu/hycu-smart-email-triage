"""Verify the digest uses current review state and retains triage results."""
from dataclasses import replace
from datetime import datetime, timezone
from unittest.mock import create_autospec

from src.application.digest_service import DigestService
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
from src.domain.models.draft_reply import DraftReply
from src.domain.models.report_coverage import ReportCoverage
from src.domain.models.report_window import ReportWindow
from src.domain.models.drafting_status import DraftingStatus
from src.domain.models.email_status import EmailStatus
from src.domain.models.priority import Priority
from src.domain.models.sentiment import Sentiment
from src.domain.models.drafting_result import DraftingResult
from src.domain.models.triaged_email import TriagedEmail
from src.domain.models.morning_digest import MorningDigest
from src.domain.ports.inbox_repository import InboxRepository
from src.domain.ports.llm_gateway import LLMGateway
from tests.email_factory import make_email


def test_digest_combines_triage_with_current_review_state() -> None:
    # Given
    email = make_email("a@example.com", "Invoice | June", "Need help", datetime.now(timezone.utc))
    edited = email.with_review("edited", "See the revised invoice.")
    repository = create_autospec(InboxRepository, instance=True)
    repository.report_coverage.return_value = None
    repository.list_all.return_value = [edited]
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.summarize.return_value = "One billing message."
    previous = TriagedEmail(email, ClassificationResult("Action Required", "Neutral"), DraftingResult("no_context"))

    # When
    digest = DigestService(repository, gateway).generate_digest({email.id: previous})

    # Then
    data = DigestData((DigestEmail(
        "Invoice | June", EmailStatus.EDITED, Priority.ACTION_REQUIRED, Sentiment.NEUTRAL,
        DraftingStatus.NO_CONTEXT, "See the revised invoice.",
    ),))
    gateway.summarize.assert_called_once_with(DigestData((replace(data.emails[0], source_excerpt="Need help"),)))
    assert digest == MorningDigest(data, "One billing message.")


def test_empty_inbox_generates_digest_without_model() -> None:
    # Given
    repository = create_autospec(InboxRepository, instance=True)
    repository.report_coverage.return_value = None
    repository.list_all.return_value = []
    gateway = create_autospec(LLMGateway, instance=True)

    # When
    digest = DigestService(repository, gateway).generate_digest({})

    # Then
    assert digest == MorningDigest(DigestData(()), "No emails matched this report.")
    gateway.summarize.assert_not_called()


def test_gmail_report_uses_current_batch_and_redacts_raw_excerpts_from_output() -> None:
    # Given an old inbox result and a current triaged email with a human edit
    received = datetime(2026, 12, 10, 8, tzinfo=timezone.utc)
    old = make_email("a@example.com", "Older email", "Unrelated context", received)
    email = make_email("b@example.com", "Current email", "Please reply by noon. " * 40, received)
    edited = email.with_review("edited", "Human replacement")
    repository = create_autospec(InboxRepository, instance=True)
    repository.list_all.return_value = [old, edited]
    gateway = create_autospec(LLMGateway, instance=True)
    gateway.summarize.return_value = "Reply by noon."
    batch = TriagedEmail(
        email, ClassificationResult("Urgent", "Neutral"),
        DraftingResult("drafted", DraftReply(email.id, "Generated reply", ("Source",))),
    )
    coverage = ReportCoverage(
        "gmail", ReportWindow(datetime(2026, 12, 9, 13, tzinfo=timezone.utc),
                              datetime(2026, 12, 10, 13, tzinfo=timezone.utc), "America/Lima"),
        partial=True,
    )

    # When
    result = DigestService(repository, gateway).generate_digest({email.id: batch}, coverage)

    # Then
    gateway.summarize.assert_called_once()
    summary_data = gateway.summarize.call_args.args[0]
    assert len(summary_data.emails) == 1
    assert len(summary_data.emails[0].source_excerpt) <= 400
    assert summary_data.emails[0].source_excerpt.startswith("Please reply by noon.")
    assert result.data.coverage == coverage
    row, = result.data.emails
    assert row.subject == "Current email"
    assert row.draft_reply == "Generated reply"
    assert row.review_reply == "Human replacement"
    assert row.source_excerpt is None
