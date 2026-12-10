"""Test generation timestamps for archived digests."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from src.domain.models.digest_data import DigestData
from src.domain.models.digest_snapshot import DigestSnapshot
from src.domain.models.morning_digest import MorningDigest


@pytest.mark.parametrize("tz", [None, timezone(timedelta(hours=1))])
def test_snapshot_requires_utc_time(tz: timezone | None) -> None:
    # Given
    generated_at = datetime(2026, 12, 10, 8, tzinfo=tz)
    digest = MorningDigest(DigestData(()), "Empty inbox")

    # When / Then
    with pytest.raises(ValueError, match="must be in UTC"):
        DigestSnapshot(uuid4(), generated_at, digest)
