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


def test_interactive_cli_opens_menu_without_writing_files(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    history = tmp_path / "digests"
    services = create_services("mock")

    # When
    with (
        patch("src.presentation.cli.main.create_services", return_value=services),
        patch("src.presentation.cli.main.create_digest_outputs",
              return_value=(JsonDigestRepository(history), MarkdownDigestWriter(path))),
        patch("builtins.input", side_effect=["0"]) as terminal_input,
    ):
        code = main(["--provider", "mock"])

    # Then
    assert code == 0
    terminal_input.assert_called_once_with("Choose an action: ")
    assert not path.exists()
    assert not history.exists()
