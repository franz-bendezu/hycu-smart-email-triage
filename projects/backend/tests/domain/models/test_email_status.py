"""Test the inbox status values used at the repository boundary."""
import pytest

from src.domain.models.email_status import EmailStatus


@pytest.mark.parametrize(
    ("stored_value", "expected"),
    [
        ("unread", EmailStatus.UNREAD),
        ("approved", EmailStatus.APPROVED),
        ("edited", EmailStatus.EDITED),
        ("skipped", EmailStatus.SKIPPED),
    ],
)
def test_status_can_be_loaded_from_its_text_value(
    stored_value: str, expected: EmailStatus
) -> None:
    # Given a text value from the inbox
    # When
    status = EmailStatus(stored_value)

    # Then
    assert status is expected


def test_status_rejects_unknown_value() -> None:
    # Given
    stored_value = "sent"

    # When / Then
    with pytest.raises(ValueError):
        EmailStatus(stored_value)
