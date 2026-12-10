"""Supported grounded drafting outcomes."""
from enum import Enum


class DraftingStatus(str, Enum):
    """Whether a reply was drafted or why drafting was skipped."""

    DRAFTED = "drafted"
    NOT_REQUIRED = "not_required"
    NO_CONTEXT = "no_context"
