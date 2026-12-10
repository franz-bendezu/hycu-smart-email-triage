"""Structured digest returned by the API."""
from pydantic import BaseModel

from ....domain.models.email_status import EmailStatus
from ....domain.models.morning_digest import MorningDigest
from ....domain.models.report_coverage import ReportCoverage
from .digest_email_response import DigestEmailResponse


class DigestResponse(BaseModel):
    """Summary, status counts, and email outcomes."""

    summary: str
    coverage: ReportCoverage
    processed_count: int
    counts: dict[EmailStatus, int]
    emails: list[DigestEmailResponse]

    @classmethod
    def from_digest(cls, digest: MorningDigest) -> "DigestResponse":
        """Convert the generated digest into the public response."""
        return cls(
            summary=digest.summary,
            coverage=digest.data.coverage,
            processed_count=len(digest.data.emails),
            counts=digest.data.counts,
            emails=[DigestEmailResponse.model_validate(email) for email in digest.data.emails],
        )
