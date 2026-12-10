"""Authorize or load Google Desktop OAuth credentials for Gmail."""
from pathlib import Path
from tempfile import NamedTemporaryFile

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import Resource, build
from googleapiclient.errors import Error
from oauthlib.oauth2 import OAuth2Error

from ...domain.exceptions.inbox_provider_error import InboxProviderError
from .settings import inbox_settings

_SCOPE = "https://www.googleapis.com/auth/gmail.modify"
_SETUP_COMMAND = "python -m src.presentation.cli.gmail_auth"


def _write_token(path: Path, credentials: Credentials) -> None:
    """Replace a token file atomically with private file permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    file = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    temporary = Path(file.name)
    try:
        with file:
            file.write(credentials.to_json())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def authorize_gmail() -> None:
    """Run the one-time browser consent flow and save the authorized token."""
    settings = inbox_settings()
    client = settings.get("GMAIL_CREDENTIALS_FILE")
    token = settings.get("GMAIL_TOKEN_FILE")
    if not client or not token:
        raise InboxProviderError("Set GMAIL_CREDENTIALS_FILE and GMAIL_TOKEN_FILE before authorization")
    if Path(client).resolve() == Path(token).resolve():
        raise InboxProviderError("Use different paths for the Gmail OAuth client and token files")
    try:
        flow = InstalledAppFlow.from_client_secrets_file(client, [_SCOPE])
        credentials = flow.run_local_server(
            host="127.0.0.1", port=0, access_type="offline", prompt="consent"
        )
        if not credentials.has_scopes([_SCOPE]):
            raise InboxProviderError("Gmail authorization did not grant gmail.modify access")
        if not credentials.refresh_token:
            raise InboxProviderError("Gmail authorization did not return a refresh token")
        _write_token(Path(token), credentials)
    except (OSError, ValueError, GoogleAuthError, OAuth2Error):
        raise InboxProviderError(
            "Gmail authorization failed. Check the Desktop OAuth client file and retry consent."
        ) from None


def create_gmail_client(token_file: str | None) -> Resource:
    """Build a Gmail client using an existing token without browser interaction."""
    if not token_file or not Path(token_file).is_file():
        raise InboxProviderError(
            f"Gmail token is missing. Set GMAIL_TOKEN_FILE and run `{_SETUP_COMMAND}`."
        )
    path = Path(token_file)
    try:
        credentials = Credentials.from_authorized_user_file(str(path))
        if not credentials.has_scopes([_SCOPE]):
            raise InboxProviderError(
                f"Gmail token needs gmail.modify access. Run `{_SETUP_COMMAND}` again."
            )
        if not credentials.valid:
            credentials.refresh(Request())
            _write_token(path, credentials)
        return build("gmail", "v1", credentials=credentials, cache_discovery=False)
    except (OSError, ValueError, GoogleAuthError, Error):
        raise InboxProviderError(
            f"Could not load or refresh the Gmail token. Check the file or run `{_SETUP_COMMAND}` again."
        ) from None
