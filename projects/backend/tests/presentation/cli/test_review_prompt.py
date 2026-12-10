"""Verify what the reviewer sees and how their input is recorded."""
from io import StringIO
from unittest.mock import patch

from rich.console import Console

from src.domain.models.email_status import EmailStatus
from src.presentation.cli.review_prompt import review_drafts
from src.presentation.composition import create_services


def test_shows_draft_progress_sources_and_review_confirmation() -> None:
    # Given
    inbox, triage, review, _ = create_services("mock")
    email = inbox.list_unread()[0]
    buffer = StringIO()
    console = Console(file=buffer, force_terminal=False, width=80)

    # When
    with (
        patch.object(inbox, "list_unread", return_value=[email]),
        patch("builtins.input", side_effect=["a"]),
    ):
        changed = review_drafts(triage.triage_unread(inbox), review, console)

    # Then
    output = buffer.getvalue()
    assert changed and inbox.get(email.id).status is EmailStatus.APPROVED
    assert "Draft 1 of 1" in output
    assert "Priority: Urgent" in output
    assert "Checkout incidents" in output
    assert "Approved locally." in output


def test_back_returns_to_menu_without_recording_a_decision() -> None:
    # Given
    inbox, triage, review, _ = create_services("mock")
    email = inbox.list_unread()[0]
    console = Console(file=StringIO(), force_terminal=False, width=80)

    # When
    with (
        patch.object(inbox, "list_unread", return_value=[email]),
        patch("builtins.input", side_effect=["b"]),
    ):
        changed = review_drafts(triage.triage_unread(inbox), review, console)

    # Then
    assert not changed
    assert inbox.get(email.id).status is EmailStatus.UNREAD
