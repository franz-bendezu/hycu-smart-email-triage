"""Behavior tests for local knowledge retrieval."""
from pathlib import Path

import pytest

from src.infrastructure.rag.tfidf_retriever import TfidfRetriever


def test_returns_two_highest_scores_and_preserves_headings(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "policy.md"
    path.write_text(
        "# Handbook\n\n## A\nApple parking tram.\n\n## B\nApple orchard.\n\n"
        "## C\nApple apple orchard.\n\n## D\nOrange grove.\n",
        encoding="utf-8",
    )
    retriever = TfidfRetriever(path)

    # When
    matches = retriever.retrieve("apple orchard")

    # Then
    assert matches == ["## B\nApple orchard.", "## C\nApple apple orchard."]


def test_ties_preserve_document_order(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "policy.md"
    path.write_text("## A\napple\n## B\napple\n## C\napple\n", encoding="utf-8")

    # When
    matches = TfidfRetriever(path).retrieve("apple")

    # Then
    assert matches == ["## A\napple", "## B\napple"]


@pytest.mark.parametrize(
    ("markdown", "query"),
    [("", "apple"), ("# Title\n\n## Empty\n", "title"), ("# A\nthe and of\n", "apple"),
     ("## Trees\nApple orchard", " "), ("## Trees\nApple orchard", "galaxy")],
)
def test_no_usable_matches(tmp_path: Path, markdown: str, query: str) -> None:
    # Given
    path = tmp_path / "policy.md"
    path.write_text(markdown, encoding="utf-8")

    # When
    matches = TfidfRetriever(path).retrieve(query)

    # Then
    assert matches == []


def test_missing_knowledge_file_surfaces_read_error(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "missing.md"

    # When / Then
    with pytest.raises(FileNotFoundError):
        TfidfRetriever(path)


def test_sample_knowledge_ranks_relevant_policy_first() -> None:
    # Given
    retriever = TfidfRetriever()

    # When
    matches = retriever.retrieve("sandbox invitations expire")

    # Then
    assert matches[0].startswith("## Sandbox invitations\n")
