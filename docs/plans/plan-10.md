# Plan 10 · Complete the morning report

## Goal & User Story (HU)

As an inbox reviewer, I want an on-demand morning report with a clear time window, key points, and draft replies so I can see what needs attention and what the assistant prepared.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Use the completed local morning window
  Given the cutoff is 08:00 in America/Lima
  When Gmail triage runs at 10:00 local time
  Then it includes unread Inbox messages from yesterday at 08:00 up to but excluding today at 08:00

Scenario: Disclose incomplete coverage
  Given more eligible messages exist than the Gmail cap
  When the assistant generates a report
  Then the report shows the local window, the processed count, and partial coverage
  And messages beyond the cap never go to the LLM

Scenario: Show key points and replies
  Given triage produced draft replies and a reviewer edited one
  When the digest is previewed, exported, or saved
  Then it includes key points from selected emails and makes each draft or edited reply available
```

## Implementation Checklist

- [x] Configure the morning cutoff with `DIGEST_TIME_ZONE` and `DIGEST_CUTOFF_TIME` in `projects/backend/.env.example`. Compute a half-open window from adjacent local cutoffs and filter by Gmail's received timestamp before triage.
- [x] Keep the Gmail message and body caps. Check for eligible overflow without fetching its body. Use the most recent successful Gmail batch for the digest and label fixture reports as Sample inbox.
- [x] Feed bounded excerpts to one digest summarization request. Keep excerpts out of stored email rows and include draft text and current review outcomes in CLI, API, Markdown, and JSON.
- [x] Verify cutoff boundaries, excluded messages, partial reports, old snapshots, and reply formatting with offline tests. Document the workflow and generate a sample-only report.

## Prompt & Debugging Log

- **Implementation Prompt** — Complete the on-demand morning report with a local cutoff, key points, and draft replies.
- **Issues / Errors Hit** — Existing Gmail tests assumed a rolling lookback and an early stop at the cap. Updated them to verify exact cutoffs and the timestamp-only overflow check.
- **Refinement / Fix** — Capture coverage with successful triage, summarize bounded excerpts in one request, keep the human replacement when rendering a reviewed draft, and retain support for older history files.
- **Verification Command** — `cd projects/backend && .venv/bin/python -m pytest -q` (185 passed). Generated the README-linked report from the sample inbox using the mock provider.


### Runtime history and CLI exports

- **Implementation Prompt** — Reserve the outputs directory for CLI exports.
- **Refinement / Fix** — Moved API and CLI JSON history from `outputs/digests/` to `data/digests/`. The CLI exports Markdown to `outputs/morning_report.md`. Migrated and reloaded all seven existing local snapshots by their original IDs.
- **Verification Command** — `cd projects/backend && .venv/bin/python -m pytest -q` (186 passed).

### Configurable cutoff naming

- **Implementation Prompt** — Name the cutoff independently of the report's default morning time.
- **Refinement / Fix** — Renamed the model to `ReportCutoff` and verified afternoon and evening cutoffs. The configuration still selects one cutoff per day.
- **Verification Command** — `cd projects/backend && .venv/bin/python -m pytest -q` (188 passed).

### Live provider verification

- **Implementation Prompt** — Verify the morning-report workflow with Gmail and OpenAI before committing.
- **Issues / Errors Hit** — The selected Gmail message was a newsletter, so triage correctly skipped drafting.
- **Refinement / Fix** — Verified Gmail selection and partial coverage with a one-message cap, then checked live classification and summarization. Used an urgent fixture email for a separate grounded-draft check and verified temporary JSON and Markdown exports.
- **Verification Command** — Ran a read-only Gmail smoke check with `INBOX_PROVIDER=gmail GMAIL_MAX_MESSAGES=1` and the OpenAI adapter, followed by a fixture-based OpenAI draft and export check. No Gmail labels were changed.
- **CLI verification** — Ran `INBOX_PROVIDER=gmail GMAIL_MAX_MESSAGES=1 NO_COLOR=1 python -m src.presentation.cli --provider openai` and selected triage, preview, and exit. Verified one live email completed Gmail labeling and OpenAI triage, the digest indicated partial coverage, and existing saved files stayed intact.

### CLI report guidance

- **Implementation Prompt** — Make the terminal actions and the next step clear to first-time users.
- **Refinement / Fix** — Named actions around the user's task and kept Markdown export in the main flow. Moved the separate JSON history action under Help, and gated Gmail report actions until the current session has a successful analysis. Kept existing numeric shortcuts and batch behavior.
- **Verification Command** — `cd projects/backend && .venv/bin/python -m pytest -q`. Verified the menu with the offline sample inbox.

### Domain invariants

- **Implementation Prompt** — Close the review and report-window validation gaps in the domain models.
- **Refinement / Fix** — Validate receipt time and edited reply text at the email boundary so both construction and review use the same rules. Require aware, ordered report boundaries and normalize them to UTC. Added direct domain tests and a fixture test for existing valid edits.
- **Verification Command** — `cd projects/backend && .venv/bin/python -m pytest -q`.
