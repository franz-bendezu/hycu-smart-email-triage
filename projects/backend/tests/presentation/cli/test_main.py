"""Test CLI workflows with the mock gateway and a temporary report."""
from pathlib import Path
from uuid import UUID
from unittest.mock import patch

from src.infrastructure.reporting.json_digest_repository import JsonDigestRepository
from src.infrastructure.reporting.markdown_digest_writer import MarkdownDigestWriter
from src.presentation.cli.main import main
from src.presentation.composition import create_services


def test_non_interactive_cli_writes_report_without_prompting(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    history = tmp_path / "digests"
    repository = JsonDigestRepository(history)
    services = create_services("mock")

    # When
    with (
        patch("src.presentation.cli.main.create_services", return_value=services) as wiring,
        patch("src.presentation.cli.main.create_digest_outputs",
              return_value=(repository, MarkdownDigestWriter(path))),
        patch("builtins.input", side_effect=AssertionError("unexpected prompt")),
    ):
        code = main(["--provider", "mock", "--model", "demo", "--no-interactive"])

    # Then
    assert code == 0
    wiring.assert_called_once_with("mock", "demo")
    snapshot_path, = history.glob("*.json")
    snapshot = repository.load(UUID(snapshot_path.stem))
    markdown = path.read_text(encoding="utf-8")
    assert "**12 unread**" in markdown
    assert snapshot.digest.summary in markdown
    assert len(services[0].list_unread()) == 12


def test_interactive_cli_records_explicit_review(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    history = tmp_path / "digests"
    repository = JsonDigestRepository(history)
    services = create_services("mock")

    # When
    with (
        patch("src.presentation.cli.main.create_services", return_value=services),
        patch("src.presentation.cli.main.create_digest_outputs",
              return_value=(repository, MarkdownDigestWriter(path))),
        patch("builtins.input", side_effect=["a", EOFError()]),
    ):
        code = main(["--provider", "mock"])

    # Then
    assert code == 0
    assert services[0].get("email-01").status.value == "approved"
    snapshot_path, = history.glob("*.json")
    snapshot = repository.load(UUID(snapshot_path.stem))
    assert snapshot.digest.summary in path.read_text(encoding="utf-8")
    assert snapshot.digest.data.emails[0].status.value == "approved"
