"""Behavior tests for grounded draft content."""
from uuid import uuid4

import pytest

from src.domain.models.draft_reply import DraftReply


@pytest.mark.parametrize(("text", "chunks"), [(" ", ("Policy",)), ("Reply", ()), ("Reply", (" ",))])
def test_requires_reply_and_grounding(text: str, chunks: tuple[str, ...]) -> None:
    # Given a draft without usable reply text or context
    # When / Then
    with pytest.raises(ValueError, match="nonblank"):
        DraftReply(uuid4(), text, chunks)
