"""Test publication of the local morning report."""
from pathlib import Path
from unittest.mock import patch

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.models.digest_email import DigestEmail
from src.domain.models.email_status import EmailStatus
from src.domain.models.morning_digest import MorningDigest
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
