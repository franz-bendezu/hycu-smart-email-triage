"""The outcome of evaluating an email for grounded drafting."""
from dataclasses import dataclass

from .draft_reply import DraftReply
from .drafting_status import DraftingStatus


@dataclass(frozen=True, init=False)
class DraftingResult:
    """A grounded reply or the reason drafting was skipped."""

    status: DraftingStatus
    draft: DraftReply | None

    def __init__(self, status: str, draft: DraftReply | None = None) -> None:
        """Require a draft exactly when drafting succeeded."""
        outcome = DraftingStatus(status)
        if (outcome is DraftingStatus.DRAFTED) != (draft is not None):
            raise ValueError("Drafting status and reply do not match")
        object.__setattr__(self, "status", outcome)
        object.__setattr__(self, "draft", draft)
