"""Verify the local HTTP workflow with an isolated report path."""
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.domain.exceptions.llm_gateway_error import LLMGatewayError
from src.infrastructure.inbox.json_inbox_repository import JsonInboxRepository
from src.infrastructure.llm.mock_gateway import MockGateway
from src.infrastructure.reporting.json_digest_repository import JsonDigestRepository
from src.presentation.api import create_app


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("CORS_ORIGINS", "https://review.example")
    with (
        patch("src.presentation.composition.get_provider", return_value=MockGateway()),
        patch("src.presentation.composition.MarkdownDigestWriter",
              side_effect=AssertionError("API must not construct a report writer")),
        patch("src.presentation.composition.JsonDigestRepository",
              side_effect=AssertionError("API must not construct a digest repository")),
        TestClient(create_app()) as http_client,
    ):
        yield http_client


def test_triage_review_and_digest_show_same_recorded_edit(client: TestClient, tmp_path: Path) -> None:
    # Given
    assert client.get("/health").json() == {"status": "ok"}
    triage = client.post("/triage")
    assert triage.status_code == 200
    path = tmp_path / "morning_report.md"
    path.write_text("Existing report", encoding="utf-8")
    first = triage.json()[0]
    assert UUID(first["email_id"]) == UUID(first["draft"]["email_id"])
    assert first["priority"] == "Urgent"
    assert first["draft"]["knowledge_chunks"]

    # When
    reviewed = client.post(
        f"/emails/{first['email_id']}/review",
        json={"status": "edited", "edited_reply": "We have opened an incident."},
    )
    report = client.post("/digest")

    # Then
    assert reviewed.json() == {
        "email_id": first["email_id"], "status": "edited", "edited_reply": "We have opened an incident.",
    }
    assert report.status_code == 200
    assert report.headers["content-type"].startswith("application/json")
    digest = report.json()
    assert "12 messages" in digest["summary"]
    assert digest["counts"] == {"unread": 11, "approved": 0, "edited": 1, "skipped": 0}
    assert digest["emails"][0] == {
        "subject": first["subject"], "priority": "Urgent", "sentiment": "Negative",
        "drafting_status": "drafted", "status": "edited",
        "edited_reply": "We have opened an incident.", "draft_reply": first["draft"]["text"],
    }
    assert digest["coverage"]["source"] == "sample"
    assert digest["processed_count"] == 12
    assert "Key points" in digest["summary"]
    assert path.read_text(encoding="utf-8") == "Existing report"
    assert all(item["email_id"] != first["email_id"] for item in client.post("/triage").json())


def test_invalid_reviews_preserve_inbox_state(client: TestClient) -> None:
    # Given
    first = client.post("/triage").json()[0]
    path = f"/emails/{first['email_id']}/review"

    # When
    unknown = client.post(f"/emails/{uuid4()}/review", json={"status": "approved"})
    missing_text = client.post(path, json={"status": "edited"})
    unsupported = client.post(path, json={"status": "unread"})

    # Then
    malformed = client.post("/emails/email-01/review", json={"status": "approved"})
    assert [unknown.status_code, missing_text.status_code, unsupported.status_code, malformed.status_code] == [
        404, 422, 422, 422,
    ]
    assert client.post("/triage").json()[0]["status"] == "unread"


@pytest.mark.parametrize("origin", ["http://localhost:8080", "https://review.example"])
def test_cors_preflight_allows_configured_origin(client: TestClient, origin: str) -> None:
    # Given a frontend origin supported by the app
    # When
    response = client.options(
        "/triage",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                 "Access-Control-Request-Headers": "content-type"},
    )

    # Then
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


def test_provider_failure_returns_bad_gateway(client: TestClient) -> None:
    # Given
    error = LLMGatewayError("provider unavailable")

    # When
    with patch.object(MockGateway, "classify", side_effect=error):
        response = client.post("/triage")

    # Then
    assert response.status_code == 502
    assert response.json() == {"detail": "provider unavailable"}


def test_explicit_save_archives_current_review_without_exporting_markdown(
    client: TestClient, tmp_path: Path
) -> None:
    # Given
    history = JsonDigestRepository(tmp_path / "digests")
    first = client.post("/triage").json()[0]
    reviewed = client.post(
        f"/emails/{first['email_id']}/review",
        json={"status": "edited", "edited_reply": "We have opened an incident."},
    )
    assert reviewed.status_code == 200

    # When
    with patch("src.presentation.composition.JsonDigestRepository", return_value=history):
        response = client.post("/digest/snapshots")

    # Then
    assert response.status_code == 201
    archived = response.json()
    snapshot = history.load(UUID(archived["id"]))
    assert snapshot.digest.summary == archived["digest"]["summary"]
    assert archived["digest"]["counts"]["edited"] == 1
    assert archived["digest"]["emails"][0]["edited_reply"] == "We have opened an incident."
    assert snapshot.digest.data.emails[0].edited_reply == "We have opened an incident."
    assert sorted(path.name for path in tmp_path.iterdir()) == ["digests"]


def test_snapshot_write_failure_reports_http_error(client: TestClient) -> None:
    # Given
    with patch("src.presentation.composition.JsonDigestRepository") as factory:
        factory.return_value.save.side_effect = OSError("private filesystem path")

        # When
        response = client.post("/digest/snapshots")

    # Then
    assert response.status_code == 500
    assert response.json() == {"detail": "Could not save the digest snapshot"}


def test_mailbox_failure_surfaces_as_bad_gateway(client: TestClient) -> None:
    # Given
    error = InboxProviderError("Gmail could not apply the priority label")

    # When
    with patch.object(JsonInboxRepository, "apply_label", side_effect=error):
        response = client.post("/triage")

    # Then
    assert response.status_code == 502
    assert response.json() == {"detail": "Gmail could not apply the priority label"}
