# Plan 7 · Internal and external email identity

## Goal & User Story (HU)

As an inbox reviewer, I want imported emails to have stable internal IDs and retain their provider message IDs so that repeated imports recognize the same email and keep its review history.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Recognize a previously imported message
  Given an imported message has been reviewed
  When the same provider, mailbox, and external message ID are imported again
  Then the importer reuses its internal ID and preserves its review status and edited reply

Scenario: Keep mailboxes independent
  Given two source mailboxes return the same external message ID
  When both messages are imported
  Then the inbox stores them under distinct internal IDs

Scenario: Review a sample email by UUID
  Given the sample inbox contains stable UUIDs and complete source identities
  When a reviewer submits a decision using the UUID returned by triage
  Then the API records the outcome for that email
```

## Implementation Checklist

- [x] Add a domain value object in `projects/backend/src/domain/models/external_email_identity.py` for the provider, source mailbox, and `external_id`. Require it on `Email` in `projects/backend/src/domain/models/email.py` and use `uuid.UUID` for the internal ID. Keep provider-assigned or synthetic external IDs as strings.
- [x] Define atomic get-or-add semantics at the repository boundary in `projects/backend/src/domain/ports/inbox_repository.py`. Keep external identity unique within its provider and mailbox. Implement a use case in `projects/backend/src/application/import_service.py` that reuses an existing email on repeat import and assigns a UUID on first import. Preserve review state on repeats.
- [x] Migrate all records in `projects/backend/sample_data/emails.json` to fixed UUIDs and give each a synthetic provider, mailbox, and external message ID. Require the new format in `projects/backend/src/infrastructure/inbox/json_inbox_repository.py` and reject missing source identity and invalid UUIDs. Real mailbox access and durable storage are follow-up work. When durable storage is added, persist the internal ID and external identity mapping together so deduplication survives restarts.
- [x] Use UUIDs for review URLs and draft references. Serialize UUIDs as strings at the API boundary and update the README curl examples and test fixtures. Add Given/When/Then tests for repeat imports, cross-mailbox collisions, review state preservation, and rejection of non-UUID route IDs and incomplete fixture identities.

## Prompt & Debugging Log

- **Implementation Prompt** — Implement email UUIDs and mailbox-scoped external identity with complete fixture migration.
- **Issues / Errors Hit** — The first scripted edit stopped while handling a model with only standard-library imports. Completed the remaining edits and ran the full suite.
- **Refinement / Fix** — Assign fixed UUIDs to sample emails and fresh UUIDs to new imports. Atomically deduplicate by source identity and keep the existing reviewed email on repeat imports. Validate UUID route IDs at the HTTP boundary.
- **Verification Command** — `cd projects/backend && pytest` (145 passed), including parallel imports, fixture validation, and review requests with valid, unknown, and malformed IDs.
