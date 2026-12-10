"""Coordinate email triage through domain ports."""
from uuid import UUID

from ..domain.models.classification_result import ClassificationResult
from ..domain.models.draft_reply import DraftReply
from ..domain.models.drafting_result import DraftingResult
from ..domain.models.drafting_status import DraftingStatus
from ..domain.models.email import Email
from ..domain.models.report_coverage import ReportCoverage
from ..domain.models.triaged_email import TriagedEmail
from ..domain.ports.inbox_repository import InboxRepository
from ..domain.ports.knowledge_retriever import KnowledgeRetriever
from ..domain.ports.llm_gateway import LLMGateway


class TriageService:
    """Classify incoming email and coordinate grounded drafting."""

    def __init__(
        self, gateway: LLMGateway, retriever: KnowledgeRetriever | None = None
    ) -> None:
        self._gateway = gateway
        self._retriever = retriever
        self._results: dict[UUID, TriagedEmail] = {}
        self._coverage: ReportCoverage | None = None

    def classify_email(self, email: Email) -> ClassificationResult:
        """Return the email's priority and sentiment."""
        return self._gateway.classify(email)

    def draft_reply(self, email: Email, classification: ClassificationResult) -> DraftingResult:
        """Produce a grounded reply when the priority calls for it."""
        if not classification.requires_draft:
            return DraftingResult(DraftingStatus.NOT_REQUIRED)

        if self._retriever is None:
            raise RuntimeError("Grounded drafting requires a knowledge retriever")

        chunks = tuple(self._retriever.retrieve(f"{email.subject}\n{email.body}"))
        if not chunks:
            return DraftingResult(DraftingStatus.NO_CONTEXT)

        reply = DraftReply(email.id, self._gateway.draft(email, chunks), chunks)
        return DraftingResult(DraftingStatus.DRAFTED, reply)

    def triage_unread(self, repository: InboxRepository) -> list[TriagedEmail]:
        """Triage unread messages and publish the results after the entire batch succeeds."""
        results = []
        for email in repository.list_unread():
            classification = self.classify_email(email)
            results.append(TriagedEmail(email, classification, self.draft_reply(email, classification)))
        for result in results:
            repository.apply_label(result.email.id, result.classification.priority.value)
        self._coverage = repository.report_coverage()
        if self._coverage and self._coverage.window:
            self._results.clear()
        self._results.update((result.email.id, result) for result in results)
        return results

    def results(self) -> dict[UUID, TriagedEmail]:
        """Return a snapshot of the last successful result for each triaged email."""
        return self._results.copy()

    def coverage(self) -> ReportCoverage | None:
        """Return coverage for the last successful triage batch."""
        return self._coverage
