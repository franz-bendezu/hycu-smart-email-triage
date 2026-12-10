"""The classification and drafting outcome for one email."""
from dataclasses import dataclass

from .classification_result import ClassificationResult
from .drafting_result import DraftingResult
from .email import Email


@dataclass(frozen=True)
class TriagedEmail:
    """Snapshot produced by triage before human review."""

    email: Email
    classification: ClassificationResult
    drafting: DraftingResult
