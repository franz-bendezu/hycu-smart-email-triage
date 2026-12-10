"""Fetch Gmail messages and apply their priority labels."""
from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID

from google.auth.exceptions import GoogleAuthError
from googleapiclient.discovery import Resource
from googleapiclient.errors import HttpError
from googleapiclient.http import HttpRequest
from httplib2 import HttpLib2Error

from ...domain.exceptions.inbox_provider_error import InboxProviderError
from ...domain.models.email import Email
from ...domain.models.email_status import EmailStatus
from ...domain.models.priority import Priority
from ...domain.models.report_cutoff import ReportCutoff
from ...domain.models.report_coverage import ReportCoverage
from .gmail_limits import GmailLimits
from .gmail_message import parse_gmail_message
from .memory_inbox_repository import MemoryInboxRepository
from .report_settings import report_cutoff

_MANAGED_PRIORITIES = {priority.value for priority in Priority}


class GmailInboxRepository(MemoryInboxRepository):
    """Use Gmail for mailbox operations and keep review state local."""

    def __init__(
        self, client: Resource, limits: GmailLimits = GmailLimits(), cutoff: ReportCutoff | None = None,
    ) -> None:
        super().__init__()
        self._client = client
        self._limits = limits
        self._cutoff = cutoff or report_cutoff({})
        self._coverage = ReportCoverage("gmail")
        self._mailbox: str | None = None
        self._priority_labels: dict[str, str] | None = None

    def list_unread(self) -> list[Email]:
        """Fetch a limited batch of recent unread mail, excluding local reviews."""
        if self._mailbox is None:
            self._mailbox = _execute(
                self._client.users().getProfile(userId="me"), "identify the mailbox"
            ).get("emailAddress")
        if not self._mailbox:
            raise InboxProviderError("Gmail did not return the authorized mailbox address")

        window = self._cutoff.latest_window(datetime.now(timezone.utc))
        query = f"after:{int(window.start.timestamp()) - 1} before:{int(window.end.timestamp())}"
        unread = []
        seen = {
            email.external_identity.external_id
            for email in self.list_all()
            if email.status is not EmailStatus.UNREAD
        }
        page_token = None
        messages = self._client.users().messages()
        while True:
            page = _execute(messages.list(
                userId="me", labelIds=["INBOX", "UNREAD"],
                q=query,
                maxResults=min(self._limits.max_messages, 500), pageToken=page_token,
            ), "list unread inbox messages")
            for item in page.get("messages", []):
                message_id = item["id"]
                if message_id in seen:
                    continue
                seen.add(message_id)
                at_cap = len(unread) >= self._limits.max_messages
                request = (
                    messages.get(userId="me", id=message_id, format="full", fields="internalDate")
                    if at_cap else messages.get(userId="me", id=message_id, format="full")
                )
                message = _execute(request, "read an unread message")
                try:
                    received_at = datetime.fromtimestamp(int(message["internalDate"]) / 1000, timezone.utc)
                    if not window.contains(received_at):
                        continue
                    if at_cap:
                        self._coverage = ReportCoverage("gmail", window, partial=True)
                        return unread
                    email = parse_gmail_message(message, self._mailbox)
                    if len(email.body) > self._limits.max_body_chars:
                        email = replace(email, body=email.body[:self._limits.max_body_chars])
                    email = self.get_or_add(email)
                except (KeyError, TypeError, ValueError, OverflowError, OSError):
                    raise InboxProviderError("Gmail returned an unread message that could not be decoded") from None
                if email.status is EmailStatus.UNREAD:
                    unread.append(email)
            page_token = page.get("nextPageToken")
            if not page_token:
                self._coverage = ReportCoverage("gmail", window)
                return unread

    def report_coverage(self) -> ReportCoverage:
        """Return the Gmail window and cap outcome of the most recent selection."""
        return self._coverage

    def apply_label(self, email_id: UUID, label: str) -> None:
        """Replace managed priority labels using the Gmail message ID."""
        priority = Priority(label)
        message_id = self.get(email_id).external_identity.external_id
        try:
            labels = self._get_priority_labels()
            if label not in labels:
                created = _execute(
                    self._client.users().labels().create(userId="me", body={"name": label}),
                    "create a priority label",
                )
                if not created.get("id"):
                    raise InboxProviderError("Gmail did not return the new priority label ID")
                labels[label] = created["id"]

            messages = self._client.users().messages()
            current = _execute(
                messages.get(userId="me", id=message_id, format="minimal", fields="labelIds"),
                "read the message's labels",
            )
            selected_id = labels[label]
            current_ids = set(current.get("labelIds", []))
            remove = sorted((current_ids & set(labels.values())) - {selected_id})
            add = [] if selected_id in current_ids else [selected_id]
            if add or remove:
                _execute(messages.modify(
                    userId="me", id=message_id, body={"addLabelIds": add, "removeLabelIds": remove},
                ), "apply the priority label")
        except InboxProviderError:
            self._priority_labels = None
            raise
        super().apply_label(email_id, priority.value)

    def _get_priority_labels(self) -> dict[str, str]:
        if self._priority_labels is None:
            response = _execute(self._client.users().labels().list(userId="me"), "list priority labels")
            self._priority_labels = {
                label["name"]: label["id"]
                for label in response.get("labels", [])
                if label.get("type") == "user" and label.get("name") in _MANAGED_PRIORITIES
            }
        return self._priority_labels


def _execute(request: HttpRequest, operation: str) -> dict:
    """Translate Google client errors without disclosing request contents."""
    try:
        return request.execute()
    except HttpError as error:
        status = error.resp.status
        if status in (401, 403):
            message = (
                f"Gmail could not {operation} (HTTP {status}). Check Gmail API access "
                "and reauthorize with `python -m src.presentation.cli.gmail_auth`."
            )
        else:
            message = f"Gmail could not {operation} (HTTP {status})"
        raise InboxProviderError(message) from None
    except GoogleAuthError:
        raise InboxProviderError(
            "Gmail authorization failed. Run `python -m src.presentation.cli.gmail_auth` again."
        ) from None
    except (OSError, HttpLib2Error):
        raise InboxProviderError(f"Gmail could not {operation} because the request failed") from None
