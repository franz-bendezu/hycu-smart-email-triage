"""Exercise interactive terminal choices with an isolated inbox and outputs."""
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import pytest

from src.infrastructure.reporting.json_digest_repository import JsonDigestRepository
from src.infrastructure.reporting.markdown_digest_writer import MarkdownDigestWriter
from src.presentation.cli.menu import run_menu
from src.presentation.cli.session_info import SessionInfo
from src.presentation.composition import create_services

_SESSION = SessionInfo("json", "mock")


def test_review_invalidates_preview_without_writing_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Given
    inbox, triage, review, digest = create_services("mock")
    first = inbox.list_unread()[0]
    history = tmp_path / "digests"
    report = tmp_path / "morning_report.md"

    # When
    with (
        patch.object(inbox, "list_unread", return_value=[first]),
        patch.object(digest, "generate_digest", wraps=digest.generate_digest) as generate,
        patch("builtins.input", side_effect=["1", "3", "2", "e", "Incident opened.", "3", "0"]),
    ):
        run_menu(
            inbox, triage, review, digest, JsonDigestRepository(history),
            MarkdownDigestWriter(report), session=_SESSION,
        )

    # Then
    assert generate.call_count == 2
    assert inbox.get(first.id).edited_reply == "Incident opened."
    transcript = capsys.readouterr().out
    assert "Draft 1 of 1" in transcript
    assert "Edited locally." in transcript
    assert "Edited reply: Incident opened." in transcript
    assert not history.exists()
    assert not report.exists()


@pytest.mark.parametrize("choice", ["4", "5"])
def test_save_or_export_writes_only_selected_output_and_reuses_preview(
    tmp_path: Path, choice: str, capsys: pytest.CaptureFixture[str]
) -> None:
    # Given
    services = create_services("mock")
    history = tmp_path / "digests"
    report = tmp_path / "morning_report.md"
    repository = JsonDigestRepository(history)

    # When
    with (
        patch.object(services[3], "generate_digest", wraps=services[3].generate_digest) as generate,
        patch("builtins.input", side_effect=["3", choice, "0"]),
    ):
        run_menu(*services, repository, MarkdownDigestWriter(report), session=_SESSION)

    # Then
    generate.assert_called_once()
    output = capsys.readouterr().out
    if choice == "4":
        snapshot_path, = history.glob("*.json")
        snapshot = repository.load(UUID(snapshot_path.stem))
        assert snapshot.digest.summary.startswith("The inbox contains 12 messages.")
        assert "The inbox contains 12 messages." in output
        assert f"Digest snapshot written to {snapshot_path}" in output
        assert not report.exists()
    else:
        assert "**12 unread**" in report.read_text(encoding="utf-8")
        assert not history.exists()


def test_triage_invalidates_preview_before_saving(tmp_path: Path) -> None:
    # Given
    services = create_services("mock")
    repository = JsonDigestRepository(tmp_path / "digests")

    # When
    with patch("builtins.input", side_effect=["3", "1", "4", "0"]):
        run_menu(*services, repository, MarkdownDigestWriter(tmp_path / "morning_report.md"), session=_SESSION)

    # Then
    snapshot_path, = (tmp_path / "digests").glob("*.json")
    snapshot = repository.load(UUID(snapshot_path.stem))
    assert snapshot.digest.data.emails[0].priority is not None


def test_invalid_choice_no_drafts_and_end_of_input(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Given
    services = create_services("mock")

    # When
    with patch("builtins.input", side_effect=["unknown", "2", EOFError()]):
        run_menu(
            *services, JsonDigestRepository(tmp_path / "digests"),
            MarkdownDigestWriter(tmp_path / "morning_report.md"), session=_SESSION,
        )

    # Then
    output = capsys.readouterr().out
    assert "Choose a displayed action, or press ? to see all actions." in output
    assert "No drafts awaiting review." in output
    assert list(tmp_path.iterdir()) == []



def test_shows_gmail_and_openai_scope_before_triage(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Given an interactive menu with its presentation settings supplied
    services = create_services("mock")
    session = SessionInfo("gmail", "openai", 20, "America/Lima", "08:00")

    # When the operator views help and exits without triaging
    with patch("builtins.input", side_effect=["?", "0"]):
        run_menu(
            *services, JsonDigestRepository(tmp_path / "digests"),
            MarkdownDigestWriter(tmp_path / "morning_report.md"), session=session,
        )

    # Then
    output = capsys.readouterr().out
    assert "Inbox: Gmail" in output
    assert "Model provider: OpenAI" in output
    assert "20 unread emails per morning window" in output
    assert "Cutoff: 08:00 (America/Lima)" in output
    assert "Analyzing emails applies priority labels in Gmail." in output
    assert "sends selected email text to OpenAI" in output
    assert "1  Analyze unread emails" in output
    assert "4  Save to report history (JSON)" in output
    assert "5  Export readable report (Markdown)" in output
    assert "\x1b" not in output


def test_gmail_report_actions_require_successful_analysis(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    # Given the Gmail menu has no successful triage batch
    services = create_services("mock")
    history = tmp_path / "digests"
    report = tmp_path / "morning_report.md"
    session = SessionInfo("gmail", "mock", 20, "America/Lima", "08:00")

    # When the user tries to view, save, and export before analyzing
    with (
        patch.object(services[3], "generate_digest") as generate,
        patch("builtins.input", side_effect=["3", "4", "5", "0"]),
    ):
        run_menu(
            *services, JsonDigestRepository(history), MarkdownDigestWriter(report), session=session,
        )

    # Then
    generate.assert_not_called()
    assert capsys.readouterr().out.count("Choose 1 to analyze unread emails before") == 3
    assert not history.exists()
    assert not report.exists()



def test_main_menu_keeps_history_in_all_actions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    # Given an interactive session
    services = create_services("mock")
    repository = JsonDigestRepository(tmp_path / "digests")
    writer = MarkdownDigestWriter(tmp_path / "morning_report.md")

    # When the operator opens the CLI and exits from the main menu
    with patch("builtins.input", return_value="0"):
        run_menu(*services, repository, writer, session=_SESSION)

    # Then the main menu guides the user to view or export
    output = capsys.readouterr().out
    assert "3  View morning report" in output
    assert "5  Export readable report (Markdown)" in output
    assert "?  Show all actions" in output
    assert "Save to report history" not in output
