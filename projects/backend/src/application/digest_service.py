"""Generate the morning digest from inbox and triage state."""
from collections.abc import Mapping
from uuid import UUID

from ..domain.models.digest_data import DigestData
from ..domain.models.digest_email import DigestEmail
from ..domain.models.morning_digest import MorningDigest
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

    def generate_digest(self, triage: Mapping[UUID, TriagedEmail]) -> MorningDigest:
        """Generate the morning digest for the current inbox."""
        rows = []
        for email in self._repository.list_all():
            result = triage.get(email.id)
            rows.append(DigestEmail(
                subject=email.subject,
                status=email.status,
                priority=result.classification.priority if result else None,
                sentiment=result.classification.sentiment if result else None,
                drafting_status=result.drafting.status if result else None,
                edited_reply=email.edited_reply,
            ))

        data = DigestData(tuple(rows))
        summary = self._gateway.summarize(data).strip() if rows else "The inbox is empty."
        return MorningDigest(data, summary)
