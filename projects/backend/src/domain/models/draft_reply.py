"""A grounded reply awaiting human review."""
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class DraftReply:
    """Reply text and the knowledge excerpts used to generate it."""

    email_id: UUID
    text: str
    knowledge_chunks: tuple[str, ...]

    def __post_init__(self) -> None:
        """Require a nonblank reply and grounding excerpts."""
        if not self.text.strip():
            raise ValueError("Draft reply text must be nonblank")
        if not self.knowledge_chunks or any(not chunk.strip() for chunk in self.knowledge_chunks):
            raise ValueError("Draft reply requires nonblank knowledge excerpts")
