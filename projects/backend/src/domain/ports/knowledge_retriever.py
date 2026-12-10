"""Interface for retrieving local grounding excerpts."""
from typing import Protocol


class KnowledgeRetriever(Protocol):
    """Retrieve relevant knowledge in descending relevance order."""

    def retrieve(self, query: str) -> list[str]:
        """Return up to two relevant excerpts for the query."""
        ...
