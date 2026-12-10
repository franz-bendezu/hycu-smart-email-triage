"""Behavior tests for validated classification labels."""
import pytest

from src.domain.exceptions.invalid_classification_error import InvalidClassificationError
from src.domain.models.classification_result import ClassificationResult


@pytest.mark.parametrize("priority", ["Urgent", "Action Required", "FYI", "Newsletter"])
@pytest.mark.parametrize("sentiment", ["Positive", "Neutral", "Negative"])
def test_supported_labels(priority: str, sentiment: str) -> None:
    # Given supported priority and sentiment labels
    # When
    result = ClassificationResult(priority, sentiment)

    # Then
    assert (result.priority, result.sentiment) == (priority, sentiment)


@pytest.mark.parametrize(("priority", "sentiment"), [("urgent", "Neutral"), ("FYI", "Mixed")])
def test_unsupported_labels(priority: str, sentiment: str) -> None:
    # Given a classification with an unsupported label
    # When / Then
    with pytest.raises(InvalidClassificationError):
        ClassificationResult(priority, sentiment)
