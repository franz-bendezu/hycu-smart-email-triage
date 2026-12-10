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
- [ ] Create `projects/backend/sample_data/emails.json` with unique IDs, senders, subjects, bodies, timestamps, and initial unread statuses for 12 realistic messages. Include exactly one prompt-injection example.
- [ ] Create `projects/backend/sample_data/knowledge_base.md` with headed policy and FAQ sections relevant to the sample emails.
- [ ] Define `Email` in `projects/backend/src/domain/email.py` and `EmailStatus` in `projects/backend/src/domain/email_status.py`. Support `unread`, `approved`, `edited`, and `skipped`. Define domain errors for missing email IDs and invalid reviews in `projects/backend/src/domain/exceptions.py`.
- [ ] Define `InboxRepository` in `projects/backend/src/domain/ports.py`. Expose `list_unread()`, `get(email_id)`, and `save(email)` using domain models so the review service can load and save reviewed email state.
- [ ] Implement `JsonInboxRepository` in `projects/backend/src/infrastructure/inbox/json_inbox_repository.py`. Validate fixture records and unique IDs, preserve raw email bodies so Plan 2 can delimit them at prompt construction, and keep review state in memory for the repository lifetime. Treat the JSON fixture as read-only.
- [ ] Implement `ReviewService.review()` in `projects/backend/src/application/review_service.py` using the injected repository port. Validate the requested status and require nonblank reply text for an edit before saving the outcome.
- [ ] Write Given/When/Then pytest unit tests in `projects/backend/tests/domain/test_email.py` and `projects/backend/tests/domain/test_email_status.py` for email and status behavior, `projects/backend/tests/application/test_review_service.py` for all review outcomes and invalid reviews using a repository double, and `projects/backend/tests/infrastructure/inbox/test_json_inbox_repository.py` for the 12-record fixture, raw bodies, malformed records, duplicate IDs, unread filtering, and session-local state. Verify edited reply retention and that invalid reviews preserve state.


## Prompt & Debugging Log

- **Codex Prompt Used**
- **Issues / Errors Hit**
- **Refinement / Fix**
- **Verification Command**
