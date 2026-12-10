"""Verify the digest uses current review state and retains triage results."""
from datetime import datetime, timezone
from unittest.mock import create_autospec

from src.application.digest_service import DigestService
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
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
    gateway.summarize.assert_called_once_with(data)
    assert digest == MorningDigest(data, "One billing message.")


def test_empty_inbox_generates_digest_without_model() -> None:
    # Given
    repository = create_autospec(InboxRepository, instance=True)
    repository.list_all.return_value = []
    gateway = create_autospec(LLMGateway, instance=True)

    # When
    digest = DigestService(repository, gateway).generate_digest({})

    # Then
    assert digest == MorningDigest(DigestData(()), "The inbox is empty.")
    gateway.summarize.assert_not_called()
