"""A completed digest independent of its output format."""
from dataclasses import dataclass

from .digest_data import DigestData


@dataclass(frozen=True)
class MorningDigest:
    """Recorded inbox outcomes and the generated summary."""

    data: DigestData
    summary: str
