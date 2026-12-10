"""Persist typed digest snapshots as local JSON files."""
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID

from ...domain.models.digest_data import DigestData
from ...domain.models.digest_email import DigestEmail
from ...domain.models.digest_snapshot import DigestSnapshot
from ...domain.models.drafting_status import DraftingStatus
from ...domain.models.email_status import EmailStatus
from ...domain.models.morning_digest import MorningDigest
from ...domain.models.priority import Priority
from ...domain.models.report_coverage import ReportCoverage
from ...domain.models.report_window import ReportWindow
from ...domain.models.sentiment import Sentiment

_HISTORY_PATH = Path(__file__).resolve().parents[3] / "data" / "digests"


class JsonDigestRepository:
    """Store one immutable JSON file per digest ID."""

    def __init__(self, directory: Path = _HISTORY_PATH) -> None:
        self._directory = directory

    def save(self, snapshot: DigestSnapshot) -> str:
        """Publish the completed snapshot without overwriting an existing ID."""
        data = snapshot.digest.data
        payload = {
            "id": str(snapshot.id),
            "generated_at": snapshot.generated_at.isoformat(),
            "summary": snapshot.digest.summary,
            "counts": data.counts,
            "emails": [
                {key: value for key, value in asdict(email).items() if key != "source_excerpt"}
                for email in data.emails
            ],
            "coverage": _encode_coverage(data.coverage),
            "processed_count": len(data.emails),
        }
        self._directory.mkdir(parents=True, exist_ok=True)
        path = self._directory / f"{snapshot.id}.json"
        file = NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=self._directory, delete=False
        )
        temporary_path = Path(file.name)
        try:
            with file:
                json.dump(payload, file, ensure_ascii=False, indent=2)
                file.write("\n")
            path.hardlink_to(temporary_path)
        finally:
            temporary_path.unlink(missing_ok=True)
        return str(path)

    def load(self, digest_id: UUID) -> DigestSnapshot:
        """Reconstruct the typed snapshot stored for this ID."""
        path = self._directory / f"{digest_id}.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        stored_id = UUID(payload["id"])
        if stored_id != digest_id:
            raise ValueError("Digest snapshot ID does not match its filename")

        data = DigestData(tuple(
            DigestEmail(
                subject=row["subject"],
                status=EmailStatus(row["status"]),
                priority=Priority(row["priority"]) if row["priority"] is not None else None,
                sentiment=Sentiment(row["sentiment"]) if row["sentiment"] is not None else None,
                drafting_status=(
                    DraftingStatus(row["drafting_status"])
                    if row["drafting_status"] is not None else None
                ),
                edited_reply=row["edited_reply"],
                draft_reply=row.get("draft_reply"),
            )
            for row in payload["emails"]
        ), _decode_coverage(payload.get("coverage")))
        if data.counts != payload["counts"]:
            raise ValueError("Digest snapshot counts do not match its email outcomes")
        return DigestSnapshot(
            stored_id, datetime.fromisoformat(payload["generated_at"]),
            MorningDigest(data, payload["summary"]),
        )


def _encode_coverage(coverage: ReportCoverage) -> dict:
    window = coverage.window
    return {
        "source": coverage.source,
        "partial": coverage.partial,
        "window": {
            "start": window.start.isoformat(),
            "end": window.end.isoformat(),
            "time_zone": window.time_zone,
        } if window else None,
    }


def _decode_coverage(payload: dict | None) -> ReportCoverage:
    if payload is None:
        return ReportCoverage("unspecified")
    window = payload["window"]
    return ReportCoverage(
        payload["source"],
        ReportWindow(
            datetime.fromisoformat(window["start"]),
            datetime.fromisoformat(window["end"]),
            window["time_zone"],
        ) if window else None,
        payload["partial"],
    )
