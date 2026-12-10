# Gmail setup

The default JSON inbox works without Google credentials. Select Gmail only for a
mailbox you want to triage. The adapter reads unread messages in that mailbox's
Inbox within the configured limits and applies one of four labels: Urgent, Action Required, FYI, or Newsletter.
It preserves unread state and unrelated labels. Human review decisions stay in
the current app session.

## Create a Desktop OAuth client

1. Choose your project in the [Google Cloud Console](https://console.cloud.google.com/),
   then [enable the Gmail API](https://console.cloud.google.com/apis/library/gmail.googleapis.com).
2. Set up OAuth consent under [Branding](https://console.developers.google.com/auth/branding).
   If your app is in testing with an external audience, add the Gmail account
   you intend to use as a test user under [Audience](https://console.developers.google.com/auth/audience).
3. Open [OAuth Clients](https://console.developers.google.com/auth/clients).
   If the selected project already has a **Desktop app** client, open it and
   download its JSON. To create a separate client, choose **Create client**
   and select **Desktop app**. From the **Credentials** screen, choose
   **Create credentials → OAuth client ID → Desktop app**.
4. Store the downloaded JSON outside this repository. Use that file's path for
   `GMAIL_CREDENTIALS_FILE`. Choose a separate path for `GMAIL_TOKEN_FILE`;
   the authorization command creates the token there after sign-in.

See [Google's Gmail Python quickstart](https://developers.google.com/workspace/gmail/api/quickstart/python)
for the Google Cloud screens. The setup command requests the
[`gmail.modify` scope](https://developers.google.com/workspace/gmail/api/auth/scopes)
so triage can both read messages and update labels.

## Authorize once

From `projects/backend/`, install the project's requirements in your activated
virtual environment. Add these settings to the backend's existing `.env`:

```dotenv
INBOX_PROVIDER=gmail
GMAIL_CREDENTIALS_FILE=/absolute/private/path/gmail-client.json
GMAIL_TOKEN_FILE=/absolute/private/path/gmail-token.json
LLM_PROVIDER=mock
```

Choose a token path outside this repository. The token contains credentials
that can access the authorized mailbox. Keep both Google JSON files private.

Run the setup command on a machine where the browser can reach the command's
loopback callback:

```bash
python -m src.presentation.cli.gmail_auth
```

Sign in with the Gmail account you want to connect and approve access. The
command saves the token to `GMAIL_TOKEN_FILE`. For a remote workspace, run the
consent step on your local machine, then transfer the token privately and set
its path in the remote workspace. The API and normal CLI runs load and refresh
the saved token without opening a browser. If consent is revoked or refresh
fails, run the setup command again.

## Limit Gmail triage

The default report cutoff is **08:00 America/Lima**, and Gmail triage searches
the latest completed window between two local cutoffs. For example, when run
at 10:00 a.m., the window starts at 8:00 a.m. yesterday and ends just before
8:00 a.m. today. A message received at exactly the end of the window belongs
to the next report. The report is generated on demand.

Override these settings in the backend `.env`:

```dotenv
DIGEST_TIME_ZONE=America/Lima
DIGEST_CUTOFF_TIME=08:00
GMAIL_MAX_MESSAGES=5
GMAIL_MAX_BODY_CHARS=6000
```

Use an IANA time zone, a local time in `HH:MM` format, and positive integers
for the two Gmail limits. Set `GMAIL_MAX_MESSAGES=1` for a smaller first run.
If additional eligible mail remains after the cap, the report shows partial
coverage and the number of messages processed.

With OpenAI, each selected email can trigger one classification and, if
eligible, one drafting request. Generating the digest makes one additional
summary request using bounded excerpts. OpenAI's project and key limits
control usage and spend.

## Verify the inbox

Use the mock LLM to keep message content within the local workflow. Selecting
the OpenAI LLM sends prompt content, which can include email text, to OpenAI.
Triage applies labels to the authorized Gmail mailbox, so use a test mailbox or
messages you are ready to label.

From `projects/backend/`, open the CLI and choose **1. Analyze unread emails**:

```bash
python -m src.presentation.cli --provider mock
```

Or start the API from the same directory:

```bash
python -m uvicorn src.presentation.api:create_app --factory
```

```bash
curl -sS -X POST http://localhost:8000/triage
```

In Gmail, check that each triaged message has the corresponding priority label.
A failed batch can leave earlier labels applied. Running triage again reuses
existing labels and leaves unrelated labels alone. Switch back to
`INBOX_PROVIDER=json` to resume fixture-based testing.
