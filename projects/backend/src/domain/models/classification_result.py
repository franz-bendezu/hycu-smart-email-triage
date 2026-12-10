"""Validated email classification."""
from dataclasses import dataclass

from ..exceptions.invalid_classification_error import InvalidClassificationError
from .priority import Priority
from .sentiment import Sentiment


@dataclass(frozen=True, init=False)
class ClassificationResult:
    """The priority and sentiment assigned to an email."""

    priority: Priority
    sentiment: Sentiment

    def __init__(self, priority: str, sentiment: str) -> None:
        """Validate provider labels and store their domain values."""
        try:
            validated_priority = Priority(priority)
        except ValueError as error:
            raise InvalidClassificationError("Unsupported priority label") from error
        try:
            validated_sentiment = Sentiment(sentiment)
        except ValueError as error:
            raise InvalidClassificationError("Unsupported sentiment label") from error
        object.__setattr__(self, "priority", validated_priority)
        object.__setattr__(self, "sentiment", validated_sentiment)

    @property
    def requires_draft(self) -> bool:
        """Return whether the assigned priority calls for a draft."""
        return self.priority in (Priority.URGENT, Priority.ACTION_REQUIRED)
