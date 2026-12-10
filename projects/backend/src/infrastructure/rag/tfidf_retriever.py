"""Retrieve Markdown knowledge sections using local TF-IDF."""
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_KNOWLEDGE_BASE = Path(__file__).resolve().parents[3] / "sample_data" / "knowledge_base.md"
_HEADING = r"^[ \t]{0,3}#{1,6}[ \t]+\S"


class TfidfRetriever:
    """Index the knowledge base once and retrieve the best matching excerpts."""

    def __init__(self, path: Path = _KNOWLEDGE_BASE) -> None:
        markdown = path.read_text(encoding="utf-8")
        sections = re.split(rf"(?={_HEADING})", markdown, flags=re.MULTILINE)
        self._chunks = [
            section.strip() for section in sections
            if section.strip() and not (
                re.match(_HEADING, section) and not section.partition("\n")[2].strip()
            )
        ]
        self._vectorizer = TfidfVectorizer(stop_words="english")
        analyze = self._vectorizer.build_analyzer()
        self._matrix = (
            self._vectorizer.fit_transform(self._chunks)
            if any(analyze(chunk) for chunk in self._chunks)
            else None
        )

    def retrieve(self, query: str) -> list[str]:
        """Return up to two positive matches, breaking ties by document order."""
        if self._matrix is None or not query.strip():
            return []

        query_vector = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self._matrix)[0]
        matches = sorted(
            (index for index, score in enumerate(scores) if score > 0),
            key=lambda index: -scores[index],
        )
        return [self._chunks[index] for index in matches[:2]]
