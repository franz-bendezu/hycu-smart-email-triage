# Plan 5 · JSON digest history

## Goal & User Story (HU)

As an inbox reviewer, I want the CLI and an explicit API save action to archive structured digests so that I can inspect a past report after the app restarts.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Save a completed digest
  Given the CLI has generated a digest from the current inbox
  When it exports the report
  Then it saves a structured JSON snapshot and updates outputs/morning_report.md from the same digest

Scenario: Keep previous reports
  Given a JSON snapshot already exists
  When the CLI generates another digest
  Then it saves a separate snapshot and the previous snapshot can still be loaded

Scenario: Generate a digest from the API
  Given the API has current inbox and review state
  When a client calls POST /digest
  Then it returns the current digest as JSON and leaves the saved report and history unchanged
  And an explicit POST /digest/snapshots saves the current API session digest to JSON history
```

## Implementation Checklist

- [x] Define a `DigestRepository` protocol in `projects/backend/src/domain/ports/digest_repository.py` for saving and loading completed `MorningDigest` snapshots by digest ID.
- [x] Implement a JSON adapter under `projects/backend/src/infrastructure/reporting/`. Store snapshots under `projects/backend/data/digests/` using a UUID per snapshot. Refuse to overwrite an existing ID. Record a UTC generation timestamp, summary, structured email outcomes, and review counts. Load the typed digest from the stored data. Publish each file atomically.
- [x] Have the CLI generate once and pass the result to `projects/backend/src/presentation/cli/digest_export.py`, which coordinates saving the JSON snapshot and publishing the Markdown file through the infrastructure adapters. Print both output paths. If JSON saving fails, leave Markdown untouched. If Markdown fails after JSON saving, report the saved snapshot location and preserve the snapshot. Keep the API response contract from [Plan 4](plan-4.md).
- [x] Add per-module Given/When/Then tests for JSON round trips, separate snapshots across runs, and API requests leaving exports untouched. Update the README with the output locations.

- [x] Add `POST /digest/snapshots` to save the current API session's digest in the same JSON repository used by the CLI. Return the snapshot ID, generation time, and digest with HTTP 201. Leave the Markdown report untouched and keep preview requests free of file writes.

## Prompt & Debugging Log

- **Implementation Prompt** — Persist CLI-generated digests as JSON history snapshots and export Markdown from the same result.
- **Issues / Errors Hit** — The existing test-client transport deprecation warning remains.
- **Refinement / Fix** — Added a typed snapshot and repository. Publish each JSON file atomically without replacing an existing ID, then write the Markdown report. Keep both operations out of the API workflow.
- **Verification Command** — `cd projects/backend && pytest` (126 passed). Ran the non-interactive mock CLI and reloaded the generated JSON snapshot from disk.


### CLI export ownership

- **Implementation Prompt** — Keep the file export workflow at the CLI boundary.
- **Issues / Errors Hit** — The existing test-client transport deprecation warning remains.
- **Refinement / Fix** — Replace the application export service with a CLI function. Keep digest generation in the application and file I/O in infrastructure. Move export sequencing tests with the function.
- **Verification Command** — `cd projects/backend && pytest` (126 passed).


### Explicit API snapshot save

- **Implementation Prompt** — Let users save a digest containing reviews recorded in the current API session.
- **Issues / Errors Hit** — CLI exports use a separate session and cannot capture reviews made through the API.
- **Refinement / Fix** — Add a separate API action that generates and saves a JSON snapshot from the active session. Share snapshot creation with the CLI and keep Markdown export in the CLI workflow.
- **Verification Command** — `cd projects/backend && pytest` (128 passed).


### Presentation boundaries

- **Implementation Prompt** — Organize API and CLI modules around their presentation responsibilities.
- **Issues / Errors Hit** — The existing test-client transport deprecation warning remains.
- **Refinement / Fix** — Split HTTP routing by resource and extract the CLI review prompt. Move shared snapshot creation and saving into the application layer behind the repository port. Keep Markdown export at the CLI boundary and file I/O in infrastructure.
- **Verification Command** — `cd projects/backend && pytest` (129 passed).
