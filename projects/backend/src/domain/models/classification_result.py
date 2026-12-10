"""Validated email classification."""
from dataclasses import dataclass

from ..exceptions.invalid_classification_error import InvalidClassificationError


@dataclass(frozen=True)
class ClassificationResult:
    """The priority and sentiment assigned to an email."""

    priority: str
    sentiment: str

    def __post_init__(self) -> None:
        """Require the exact labels supported by triage."""
        if self.priority not in ("Urgent", "Action Required", "FYI", "Newsletter"):
            raise InvalidClassificationError("Unsupported priority label")
        if self.sentiment not in ("Positive", "Neutral", "Negative"):
            raise InvalidClassificationError("Unsupported sentiment label")
