"""Behavior tests for drafting outcomes."""
from uuid import uuid4

import pytest

from src.domain.models.draft_reply import DraftReply
from src.domain.models.drafting_result import DraftingResult
from src.domain.models.drafting_status import DraftingStatus


def test_drafted_outcome_requires_a_reply() -> None:
    # Given a successful drafting status without a reply
    # When / Then
    with pytest.raises(ValueError, match="do not match"):
        DraftingResult("drafted")


def test_no_context_outcome_cannot_have_a_reply() -> None:
    # Given
    draft = DraftReply(uuid4(), "Reply", ("Policy",))

    # When / Then
    with pytest.raises(ValueError, match="do not match"):
        DraftingResult("no_context", draft)



def test_accepts_existing_status_text_and_stores_enum() -> None:
    # Given
    status = "no_context"

    # When
    result = DraftingResult(status)

    # Then
    assert result.status is DraftingStatus.NO_CONTEXT
    assert result.status.value == status
