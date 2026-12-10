"""Test publication of the local morning report."""
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
from src.domain.models.email_status import EmailStatus
from src.domain.models.morning_digest import MorningDigest
from src.domain.models.report_coverage import ReportCoverage
from src.domain.models.report_window import ReportWindow
from src.infrastructure.reporting.markdown_digest_writer import MarkdownDigestWriter


def test_replaces_report_without_leaving_temporary_file(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    path.write_text("Previous report", encoding="utf-8")

    # When
    data = DigestData((DigestEmail("Invoice | June", EmailStatus.EDITED, edited_reply="Résumé"),))
    MarkdownDigestWriter(path).write(MorningDigest(data, "Morning overview"))

    # Then
    markdown = path.read_text(encoding="utf-8")
    assert "| Invoice &#124; June | Untriaged | — | — | edited | Résumé |" in markdown
    assert "Morning overview" in markdown
    assert list(tmp_path.iterdir()) == [path]


def test_failed_publish_preserves_previous_report(tmp_path: Path) -> None:
    # Given
    path = tmp_path / "morning_report.md"
    path.write_text("Previous report", encoding="utf-8")

    # When / Then
    with patch.object(Path, "replace", side_effect=OSError("publish failed")):
        with pytest.raises(OSError, match="publish failed"):
            MarkdownDigestWriter(path).write(MorningDigest(DigestData(()), "New report"))
    assert path.read_text(encoding="utf-8") == "Previous report"
    assert list(tmp_path.iterdir()) == [path]


def test_report_discloses_partial_coverage_and_uses_current_reply(tmp_path: Path) -> None:
    # Given a capped Gmail morning report with a generated and an edited reply
    coverage = ReportCoverage("gmail", ReportWindow(
        datetime(2026, 12, 9, 13, tzinfo=timezone.utc),
        datetime(2026, 12, 10, 13, tzinfo=timezone.utc), "America/Lima",
    ), partial=True)
    data = DigestData((
        DigestEmail("Unreviewed", EmailStatus.UNREAD, draft_reply="First draft\n\nSecond paragraph"),
        DigestEmail("Reviewed", EmailStatus.EDITED, edited_reply="Human reply", draft_reply="Obsolete draft"),
    ), coverage)
    path = tmp_path / "report.md"

    # When
    MarkdownDigestWriter(path).write(MorningDigest(data, "### Key points\n\n- Respond by noon."))

    # Then
    report = path.read_text(encoding="utf-8")
    assert "2026-12-09 08:00-05:00 to 2026-12-10 08:00-05:00 (America/Lima)" in report
    assert "**Processed:** 2 emails" in report
    assert "**Coverage:** Partial" in report
    assert "### Key points" in report
    assert "> First draft\n>\n> Second paragraph" in report
    assert "> Human reply" in report
    assert "Obsolete draft" not in report
