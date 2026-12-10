"""Exercise the CLI export workflow using port doubles."""
from unittest.mock import Mock, create_autospec

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.models.morning_digest import MorningDigest
from src.domain.ports.digest_repository import DigestRepository
from src.domain.ports.digest_writer import DigestWriter
from src.presentation.cli.digest_export import export_digest


def test_archives_before_exporting_same_digest() -> None:
    # Given
    repository = create_autospec(DigestRepository, instance=True)
    repository.save.return_value = "history/snapshot.json"
    writer = create_autospec(DigestWriter, instance=True)
    calls = Mock()
    calls.attach_mock(repository.save, "save")
    calls.attach_mock(writer.write, "write")
    digest = MorningDigest(DigestData(()), "Empty inbox")

    # When
    location = export_digest(digest, repository, writer)

    # Then
    snapshot = repository.save.call_args.args[0]
    assert snapshot.digest is digest
    assert [call[0] for call in calls.mock_calls] == ["save", "write"]
    writer.write.assert_called_once_with(digest)
    assert location == "history/snapshot.json"


def test_snapshot_failure_prevents_markdown_write() -> None:
    # Given
    repository = create_autospec(DigestRepository, instance=True)
    repository.save.side_effect = OSError("history unavailable")
    writer = create_autospec(DigestWriter, instance=True)

    # When / Then
    with pytest.raises(OSError, match="history unavailable"):
        export_digest(MorningDigest(DigestData(()), "Empty inbox"), repository, writer)
    writer.write.assert_not_called()


def test_markdown_failure_reports_saved_snapshot() -> None:
    # Given
    repository = create_autospec(DigestRepository, instance=True)
    repository.save.return_value = "history/snapshot.json"
    writer = create_autospec(DigestWriter, instance=True)
    writer.write.side_effect = OSError("report unavailable")

    # When / Then
    with pytest.raises(OSError, match=r"snapshot saved to history/snapshot\.json.*report unavailable"):
        export_digest(MorningDigest(DigestData(()), "Empty inbox"), repository, writer)
    repository.save.assert_called_once()
