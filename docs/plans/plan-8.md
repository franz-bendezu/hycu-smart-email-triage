# Plan 8 · Gmail inbox and priority labels

## Goal & User Story (HU)

As an inbox reviewer, I want to triage unread email from my authorized Gmail mailbox and apply priority labels. I want the JSON demo to keep working without Google setup.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Triage an authorized Gmail inbox
  Given the Gmail provider has a valid OAuth token for my mailbox
  When I run triage against unread messages
  Then the adapter maps each Gmail message into an email with an internal UUID
  And applies the matching priority label while preserving unread status and unrelated labels

Scenario: Run offline with the JSON provider
  Given INBOX_PROVIDER is unset or set to json
  When I run the API or CLI without Google credentials
  Then triage uses the local fixture and records priority labels in memory

Scenario: Report a Gmail authorization or label failure
  Given the Gmail token is missing or a Gmail label request fails
  When the API or CLI attempts the affected operation
  Then it reports a clear error and never switches to the JSON provider
  And retrying a label update does not duplicate an already applied label
```

## Implementation Checklist

- [x] Extend `projects/backend/src/domain/ports/inbox_repository.py` with `apply_label(email_id: UUID, label: str) -> None`. Use the existing internal UUID and priority enum. Make the JSON adapter replace the tracked priority label in memory. Trigger labeling in `TriageService` after classification and draft generation succeed for the batch. Publish the new triage snapshot only after all label calls succeed.
- [x] Implement `GmailInboxRepository` in `projects/backend/src/infrastructure/inbox/gmail_inbox_repository.py`. Use bounded Gmail message-list pagination for recent unread inbox mail, fetch individual messages, and map sender, subject, timestamp, and decoded body into the existing email domain model. Prefer inline plain-text MIME parts and fall back to text extracted from HTML. Ignore attachments for triage. Scope Gmail message IDs to the authenticated mailbox and reuse the local identity mapping during the session. Keep human review outcomes local.
- [x] Resolve existing user-label IDs by name, create missing priority labels, and apply labels by Gmail message ID. Keep the selected priority label and remove competing labels from the four managed priority categories only. Leave other labels and read state intact. Surface provider errors without exposing credentials or message bodies. Gmail updates are individual operations, so a later failure can leave earlier labels applied. Retrying converges on the selected labels.
- [x] Add `INBOX_PROVIDER=json`, `GMAIL_CREDENTIALS_FILE`, and `GMAIL_TOKEN_FILE` to `projects/backend/.env.example`. Add the Google API and OAuth client dependencies. Select the inbox adapter in shared composition so both presentation entry points use the same configuration. Keep Google initialization out of the JSON path.
- [x] Add a dedicated `python -m src.presentation.cli.gmail_auth` setup command using a Google Desktop OAuth client and browser consent with `gmail.modify`. Save the token at the configured path. Regular API and CLI startup use and refresh that token without opening a browser. Missing or revoked tokens produce setup instructions. Document keeping both credential files outside Git and using the mock LLM for local email processing.
- [x] Create `docs/gmail-setup.md` with the Google Cloud Gmail API and Desktop OAuth client setup, the `.env` settings, the one-time authorization command, token storage guidance, and API and CLI verification steps. Link the guide from the root README. Keep the default JSON/mock and optional OpenAI setup in the README.
- [x] Add mirrored Given/When/Then tests with Google calls mocked for pagination, MIME mapping, label creation and replacement, retry behavior, missing and invalid credentials, provider selection, and unchanged local review behavior. Run `cd projects/backend && pytest`. Update the README and record verification in the log.

## Prompt & Debugging Log

- **Implementation Prompt** — Implement opt-in Gmail ingestion and priority labels with one-time Desktop OAuth setup and offline provider tests.
- **Issues / Errors Hit** — The workspace environment lacked the Google dependencies. Used a temporary test environment with the required Google libraries. No Gmail mailbox was authorized or modified during testing.
- **Refinement / Fix** — Share session-local inbox state across providers, apply priority labels only after successful triage and drafting, and publish triage results after label updates succeed. Isolate Google authorization from the default JSON path.
- **Verification Command** — `cd projects/backend && python -m pytest -q` in the test environment (162 passed). Smoke checks verified default JSON triage and the missing-token message.


### Gmail batch limits

- **Implementation Prompt** — Bound Gmail triage volume before using OpenAI with a large unread inbox.
- **Refinement / Fix** — Default to five recent emails from the last seven days and 6,000 body characters per email. Expose positive integer overrides, validate before connecting, and keep offline tests on the JSON and mock providers unless explicitly overridden by the test.
- **Verification Command** — `cd projects/backend && python -m pytest -q` (167 passed, no live Gmail or OpenAI requests).
