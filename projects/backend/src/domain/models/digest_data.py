"""Structured inbox snapshot used for digest generation."""
from collections import Counter
from dataclasses import dataclass

from .digest_email import DigestEmail
from .email_status import EmailStatus
from .report_coverage import ReportCoverage


@dataclass(frozen=True)
class DigestData:
    """Recorded inbox state for one morning digest."""

    emails: tuple[DigestEmail, ...]
    coverage: ReportCoverage = ReportCoverage("sample")

    @property
    def counts(self) -> dict[EmailStatus, int]:
        """Count email outcomes including statuses with no messages."""
        totals = Counter(email.status for email in self.emails)
        return {status: totals[status] for status in EmailStatus}
