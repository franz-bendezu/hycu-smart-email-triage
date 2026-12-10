"""Test CLI workflows with the mock gateway and a temporary report."""
from pathlib import Path
from unittest.mock import patch

from src.infrastructure.reporting.markdown_digest_writer import MarkdownDigestWriter
from src.presentation.cli.main import main
from src.presentation.composition import create_services


def test_non_interactive_cli_writes_report_without_prompting(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    services = create_services("mock")

    # When
    with (
        patch("src.presentation.cli.main.create_services", return_value=services) as wiring,
        patch("src.presentation.cli.main.create_digest_writer", return_value=MarkdownDigestWriter(path)),
        patch("builtins.input", side_effect=AssertionError("unexpected prompt")),
    ):
        code = main(["--provider", "mock", "--model", "demo", "--no-interactive"])

    # Then
    assert code == 0
    wiring.assert_called_once_with("mock", "demo")
    assert "**12 unread**" in path.read_text(encoding="utf-8")
    assert len(services[0].list_unread()) == 12


def test_interactive_cli_records_explicit_review(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    services = create_services("mock")

    # When
    with (
        patch("src.presentation.cli.main.create_services", return_value=services),
        patch("src.presentation.cli.main.create_digest_writer", return_value=MarkdownDigestWriter(path)),
        patch("builtins.input", side_effect=["a", EOFError()]),
    ):
        code = main(["--provider", "mock"])

    # Then
    assert code == 0
    assert services[0].get("email-01").status.value == "approved"
    assert "1 approved" in path.read_text(encoding="utf-8")
