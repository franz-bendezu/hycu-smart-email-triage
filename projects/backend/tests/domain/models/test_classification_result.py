"""Behavior tests for validated classification labels."""
import json
from dataclasses import asdict

import pytest

from src.domain.exceptions.invalid_classification_error import InvalidClassificationError
from src.domain.models.classification_result import ClassificationResult
from src.domain.models.priority import Priority
from src.domain.models.sentiment import Sentiment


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


@pytest.mark.parametrize(
    ("priority", "eligible"),
    [("Urgent", True), ("Action Required", True), ("FYI", False), ("Newsletter", False)],
)
def test_draft_eligibility(priority: str, eligible: bool) -> None:
    # Given
    result = ClassificationResult(priority, "Neutral")

    # When
    requires_draft = result.requires_draft

    # Then
    assert requires_draft is eligible



def test_stores_typed_labels_and_preserves_serialized_values() -> None:
    # Given
    result = ClassificationResult("Action Required", "Neutral")

    # When
    payload = json.loads(json.dumps(asdict(result)))

    # Then
    assert result.priority is Priority.ACTION_REQUIRED
    assert result.sentiment is Sentiment.NEUTRAL
    assert payload == {"priority": "Action Required", "sentiment": "Neutral"}
