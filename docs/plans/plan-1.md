# Plan 1 · Inbox and sample data

## Goal & User Story (HU)

As an inbox reviewer, I want a representative local inbox and review status tracking so that I can develop and test triage without connecting a mailbox.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Load the local fixture
  Given the sample inbox contains 12 realistic unread messages with unique IDs
  When the inbox repository lists unread messages
  Then it returns all 12, including the message with embedded prompt-injection instructions

Scenario: Record a review
  Given three unread messages
  When the reviewer approves one, edits another, and skips the third
  Then the review service records the statuses and retains the edited reply
  And subsequent unread listings exclude the reviewed messages

Scenario: Reject an invalid review
  Given a local inbox with a known unread message
  When a review targets an unknown ID, requests an unsupported status, or edits without reply text
  Then the review service reports a domain error and preserves the inbox state
```

## Implementation Checklist

Follow the [architecture and dependency rule](../architecture.md#layers-and-dependencies).
- [x] Create `projects/backend/sample_data/emails.json` with unique IDs, senders, subjects, bodies, timestamps, and initial unread statuses for 12 realistic messages. Include exactly one prompt-injection example.
- [x] Create `projects/backend/sample_data/knowledge_base.md` with headed policy and FAQ sections relevant to the sample emails.
- [x] Define `Email` in `projects/backend/src/domain/models/email.py` and `EmailStatus` in `projects/backend/src/domain/models/email_status.py`. Support `unread`, `approved`, `edited`, and `skipped`. Define `EmailNotFoundError` in `projects/backend/src/domain/exceptions/email_not_found_error.py` and `InvalidReviewError` in `projects/backend/src/domain/exceptions/invalid_review_error.py`.
- [x] Define the `InboxRepository` protocol in `projects/backend/src/domain/ports/inbox_repository.py`. Expose `list_unread()`, `get(email_id)`, and `save(email)` using domain models so the review service can load and save reviewed email state.
- [x] Implement `JsonInboxRepository` in `projects/backend/src/infrastructure/inbox/json_inbox_repository.py`. Validate fixture records and unique IDs, preserve raw email bodies so Plan 2 can delimit them at prompt construction, and keep review state in memory for the repository lifetime. Treat the JSON fixture as read-only.
- [x] Implement `ReviewService.review()` in `projects/backend/src/application/review_service.py` using the injected repository port. Delegate status and reply validation to `Email.with_review()` and save the returned email. The domain model requires nonblank reply text for an edit and keeps the original email immutable.
- [x] Write Given/When/Then pytest unit tests in `projects/backend/tests/domain/models/test_email.py` and `projects/backend/tests/domain/models/test_email_status.py` for email and status behavior, `projects/backend/tests/application/test_review_service.py` for all review outcomes and invalid reviews using a repository double, and `projects/backend/tests/infrastructure/inbox/test_json_inbox_repository.py` for the 12-record fixture, raw bodies, malformed records, duplicate IDs, unread filtering, and session-local state. Verify edited reply retention and that invalid reviews preserve state.

## Prompt & Debugging Log

### Initial implementation

- **Implementation Prompt** — Implement Plan 1 inside `projects/backend/` following the layered architecture and DDD rules in `AGENTS.md`.
- **Issues / Errors Hit** — The initial suite failed collection because plain `pytest` could not resolve `src` from nested test directories.
- **Refinement / Fix** — Added package markers to the mirrored test directories so `pytest` resolves the backend package from the existing `tests` package.
- **Verification Command** — `cd projects/backend && pytest` (23 passed).

### Domain package reorganization

- **Implementation Prompt** — Organize the domain into subfolders and keep each class and interface in its own file.
- **Issues / Errors Hit** — The suite passed on the first run after the move.
- **Refinement / Fix** — Grouped domain modules into `models/`, `exceptions/`, and `ports/`, kept `InboxRepository` as a `Protocol`, and updated imports and test paths.
- **Verification Command** — `cd projects/backend && pytest` (23 passed).

### Email review behavior

- **Implementation Prompt** — Make the email model own review behavior under the project's DDD approach.
- **Issues / Errors Hit** — The suite passed on the first run after moving the review rules.
- **Refinement / Fix** — Moved review validation and state changes to `Email.with_review()`. Kept repository loading and saving in `ReviewService` and added direct model tests.
- **Verification Command** — `cd projects/backend && pytest` (27 passed).
