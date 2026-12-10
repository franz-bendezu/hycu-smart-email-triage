"""Supported email priorities."""
from enum import Enum


class Priority(str, Enum):
    """The priority assigned during triage."""

    URGENT = "Urgent"
    ACTION_REQUIRED = "Action Required"
    FYI = "FYI"
    NEWSLETTER = "Newsletter"
