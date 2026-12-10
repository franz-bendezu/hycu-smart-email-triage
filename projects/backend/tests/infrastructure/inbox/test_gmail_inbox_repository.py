"""Exercise Gmail inbox and label calls against a mocked Google client."""
from datetime import datetime, timezone
from unittest.mock import Mock, call, patch

import pytest
from googleapiclient.errors import HttpError
from httplib2 import Response

from src.domain.exceptions.inbox_provider_error import InboxProviderError
from src.application.triage_service import TriageService
from src.infrastructure.llm.mock_gateway import MockGateway
from src.domain.models.email_status import EmailStatus
from src.domain.models.priority import Priority
from src.infrastructure.inbox.gmail_inbox_repository import GmailInboxRepository
from src.infrastructure.inbox.gmail_limits import GmailLimits


_NOW = datetime(2026, 12, 10, 15, tzinfo=timezone.utc)
_START = datetime(2026, 12, 9, 13, tzinfo=timezone.utc)
_END = datetime(2026, 12, 10, 13, tzinfo=timezone.utc)
_QUERY = f"after:{int(_START.timestamp()) - 1} before:{int(_END.timestamp())}"


@pytest.fixture(autouse=True)
def report_clock():
    with patch("src.infrastructure.inbox.gmail_inbox_repository.datetime", wraps=datetime) as clock:
        clock.now.return_value = _NOW
        yield


def _message(message_id: str, received_at: datetime = _START) -> dict:
    return {
        "id": message_id, "internalDate": str(int(received_at.timestamp() * 1000)),
        "payload": {"mimeType": "text/plain", "body": {"data": "SGVsbG8"}},
    }


@pytest.fixture
def client() -> Mock:
    client = Mock()
    users = client.users.return_value
    users.getProfile.return_value.execute.return_value = {"emailAddress": "me@example.com"}
    users.messages.return_value.list.return_value.execute.return_value = {
        "messages": [{"id": "first"}],
    }
    users.messages.return_value.get.return_value.execute.return_value = _message("first")
    return client


def test_fetches_pages_and_preserves_local_review(client: Mock) -> None:
    # Given
    messages = client.users.return_value.messages.return_value
    messages.list.return_value.execute.side_effect = [
        {"messages": [{"id": "first"}], "nextPageToken": "next"},
        {"messages": [{"id": "second"}]},
        {"messages": [{"id": "first"}, {"id": "second"}]},
    ]
    messages.get.return_value.execute.side_effect = [
        _message("first"), _message("second"), _message("second"),
    ]
    repository = GmailInboxRepository(client)

    # When
    first, second = repository.list_unread()
    repository.save(first.with_review("edited", "My reply"))
    unread = repository.list_unread()

    # Then
    assert [email.id for email in unread] == [second.id]
    assert repository.get(first.id).status is EmailStatus.EDITED
    assert repository.get(first.id).edited_reply == "My reply"
    assert len(repository.list_all()) == 2
    assert messages.list.call_args_list == [
        call(userId="me", labelIds=["INBOX", "UNREAD"], q=_QUERY, maxResults=5, pageToken=None),
        call(userId="me", labelIds=["INBOX", "UNREAD"], q=_QUERY, maxResults=5, pageToken="next"),
        call(userId="me", labelIds=["INBOX", "UNREAD"], q=_QUERY, maxResults=5, pageToken=None),
    ]
    messages.modify.assert_not_called()


def test_creates_priority_label_and_retry_preserves_unrelated_labels(client: Mock) -> None:
    # Given
    users = client.users.return_value
    messages = users.messages.return_value
    messages.get.return_value.execute.side_effect = [
        _message("first"),
        {"labelIds": ["INBOX", "UNREAD", "personal", "old-priority"]},
        {"labelIds": ["INBOX", "UNREAD", "personal", "new-priority"]},
    ]
    labels = users.labels.return_value
    labels.list.return_value.execute.return_value = {"labels": [
        {"name": "FYI", "type": "user", "id": "old-priority"},
        {"name": "Personal", "type": "user", "id": "personal"},
    ]}
    labels.create.return_value.execute.return_value = {"id": "new-priority"}
    repository = GmailInboxRepository(client)
    email, = repository.list_unread()

    # When
    repository.apply_label(email.id, "Urgent")
    repository.apply_label(email.id, "Urgent")

    # Then
    labels.create.assert_called_once_with(userId="me", body={"name": "Urgent"})
    messages.modify.assert_called_once_with(
        userId="me", id="first",
        body={"addLabelIds": ["new-priority"], "removeLabelIds": ["old-priority"]},
    )
    assert repository.get(email.id).priority_label is Priority.URGENT
    assert repository.get(email.id).status is EmailStatus.UNREAD


def test_failed_modify_is_clear_and_can_be_retried(client: Mock) -> None:
    # Given
    users = client.users.return_value
    messages = users.messages.return_value
    messages.get.return_value.execute.side_effect = [
        _message("first"), {"labelIds": ["UNREAD"]}, {"labelIds": ["UNREAD"]},
    ]
    messages.modify.return_value.execute.side_effect = [
        HttpError(Response({"status": "429"}), b'{"error":{"message":"private provider details"}}'),
        {},
    ]
    labels = users.labels.return_value
    labels.list.return_value.execute.return_value = {
        "labels": [{"name": "Urgent", "type": "user", "id": "new-priority"}],
    }
    repository = GmailInboxRepository(client)
    email, = repository.list_unread()

    # When / Then
    with pytest.raises(InboxProviderError, match=r"apply the priority label \(HTTP 429\)") as error:
        repository.apply_label(email.id, "Urgent")
    assert "private" not in str(error.value)
    assert repository.get(email.id).priority_label is None

    repository.apply_label(email.id, "Urgent")
    assert repository.get(email.id).priority_label is Priority.URGENT
    labels.create.assert_not_called()


def test_filters_cutoff_and_checks_overflow_without_sending_excluded_emails_to_llm(client: Mock) -> None:
    # Given unread messages at the closing cutoff, the opening cutoff, and beyond the cap
    messages = client.users.return_value.messages.return_value
    messages.list.return_value.execute.side_effect = [
        {"messages": [{"id": "after-cutoff"}, {"id": "first"}], "nextPageToken": "more"},
        {"messages": [{"id": "second"}], "nextPageToken": "ignored"},
    ]
    messages.get.return_value.execute.side_effect = [
        _message("after-cutoff", _END), _message("first"), {"internalDate": _message("second")["internalDate"]},
        {"labelIds": []},
    ]
    client.users.return_value.labels.return_value.list.return_value.execute.return_value = {
        "labels": [{"name": "FYI", "type": "user", "id": "label"}],
    }
    repository = GmailInboxRepository(client, GmailLimits(max_messages=1, max_body_chars=3))
    gateway = MockGateway()
    triage = TriageService(gateway)

    # When
    with patch.object(gateway, "classify", wraps=gateway.classify) as classify:
        result, = triage.triage_unread(repository)

    # Then
    assert result.email.external_identity.external_id == "first"
    assert result.email.body == "Hel"
    classify.assert_called_once_with(result.email)
    assert messages.list.call_count == 2
    assert call(userId="me", id="second", format="full", fields="internalDate") in messages.get.call_args_list
    assert call(userId="me", id="second", format="full") not in messages.get.call_args_list
    assert triage.coverage().partial


def test_exactly_at_cap_with_no_eligible_overflow_is_complete(client: Mock) -> None:
    # Given another result outside the time window
    messages = client.users.return_value.messages.return_value
    messages.list.return_value.execute.return_value = {
        "messages": [{"id": "first"}, {"id": "later"}],
    }
    messages.get.return_value.execute.side_effect = [_message("first"), _message("later", _END)]
    repository = GmailInboxRepository(client, GmailLimits(max_messages=1))

    # When
    unread = repository.list_unread()

    # Then
    assert len(unread) == 1
    assert not repository.report_coverage().partial
