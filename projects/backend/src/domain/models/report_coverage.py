"""Coverage recorded for a generated report."""
from dataclasses import dataclass
from typing import Literal

from .report_window import ReportWindow


@dataclass(frozen=True)
class ReportCoverage:
    """Identify the report source and any known truncation."""

    source: Literal["sample", "gmail", "unspecified"]
    window: ReportWindow | None = None
    partial: bool = False
