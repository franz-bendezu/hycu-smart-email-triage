"""Supported email sentiments."""
from enum import Enum


class Sentiment(str, Enum):
    """The sentiment assigned during triage."""

    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"
