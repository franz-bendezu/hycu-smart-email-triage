"""Decode provider classification output into a domain result."""
import json

from ...domain.exceptions.invalid_classification_error import InvalidClassificationError
from ...domain.models.classification_result import ClassificationResult


def parse_classification(text: str) -> ClassificationResult:
    """Parse the classification JSON expected by the prompt."""
    try:
        data = json.loads(text)
    except ValueError as error:
        raise InvalidClassificationError("Classification response must be JSON") from error
    if not isinstance(data, dict) or data.keys() != {"priority", "sentiment"}:
        raise InvalidClassificationError("Classification must contain priority and sentiment")
    return ClassificationResult(priority=data["priority"], sentiment=data["sentiment"])
