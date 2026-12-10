"""Test the model response parser."""
import pytest

from src.domain.exceptions.invalid_classification_error import InvalidClassificationError
from src.domain.models.classification_result import ClassificationResult
from src.infrastructure.llm.classification import parse_classification


def test_decodes_supported_labels() -> None:
    # Given
    response = '{"priority":"Urgent","sentiment":"Negative"}'

    # When
    result = parse_classification(response)

    # Then
    assert result == ClassificationResult("Urgent", "Negative")


@pytest.mark.parametrize(
    "response",
    ["invalid", "[]", '{"priority":"Urgent"}', '{"priority":[],"sentiment":"Negative"}',
     '{"priority":"Urgent","sentiment":"Negative","extra":true}'],
)
def test_rejects_malformed_response(response: str) -> None:
    # Given malformed classification output
    # When / Then
    with pytest.raises(InvalidClassificationError):
        parse_classification(response)
