"""Generate the morning digest from inbox and triage state."""
from collections.abc import Mapping
from dataclasses import replace
from uuid import UUID

from ..domain.models.digest_data import DigestData
from ..domain.models.digest_email import DigestEmail
from ..domain.models.morning_digest import MorningDigest
from ..domain.models.report_coverage import ReportCoverage
from ..domain.models.triaged_email import TriagedEmail
from ..domain.ports.inbox_repository import InboxRepository
from ..domain.ports.llm_gateway import LLMGateway


class DigestService:
    """Combine recorded inbox outcomes with a model-generated summary."""

    def __init__(
        self, repository: InboxRepository, gateway: LLMGateway
    ) -> None:
        self._repository = repository
        self._gateway = gateway

    def generate_digest(
        self, triage: Mapping[UUID, TriagedEmail], coverage: ReportCoverage | None = None,
    ) -> MorningDigest:
        """Generate the morning digest for the current inbox."""
        if coverage is None:
            source = "gmail" if self._repository.report_coverage() is not None else "sample"
            coverage = ReportCoverage(source)
        if coverage.source == "gmail" and coverage.window is None:
            return MorningDigest(DigestData((), coverage), "Run triage to prepare the Gmail morning report.")
        rows = []
        for email in self._repository.list_all():
            result = triage.get(email.id)
            if coverage.source == "gmail" and result is None:
                continue
            draft = result.drafting.draft if result else None
            rows.append(DigestEmail(
                subject=email.subject,
                status=email.status,
                priority=result.classification.priority if result else None,
                sentiment=result.classification.sentiment if result else None,
                drafting_status=result.drafting.status if result else None,
                edited_reply=email.edited_reply,
                draft_reply=draft.text if draft else None,
                source_excerpt=email.body[:400].strip() or None,
            ))

        summary = (
            self._gateway.summarize(DigestData(tuple(rows), coverage)).strip()
            if rows else "No emails matched this report."
        )
        report = DigestData(tuple(replace(row, source_excerpt=None) for row in rows), coverage)
        return MorningDigest(report, summary)
