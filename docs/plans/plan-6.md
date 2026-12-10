# Plan 6 · Interactive terminal review menu

## Goal & User Story (HU)

As an inbox reviewer, I want to choose triage, review, preview, save, and export actions in one terminal session so that I can work at my own pace.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Triage, review, and preview
  Given the CLI has opened an interactive inbox session
  When the reviewer runs triage, edits a draft, and previews the digest
  Then the preview reflects the recorded edit and no report files are written

Scenario: Save or export explicitly
  Given the reviewer has previewed the current digest
  When the reviewer chooses Save JSON or Export Markdown
  Then the CLI writes only the selected artifact using that digest

Scenario: Preserve batch operation
  Given the CLI is invoked with --no-interactive
  When the mock workflow completes
  Then it prompts for no input and writes both the JSON snapshot and Markdown report
```

## Implementation Checklist

- [x] Add a terminal menu under `projects/backend/src/presentation/cli/` with Run triage, Review drafts, Preview digest, Save JSON snapshot, Export Markdown report, and Exit. Keep one inbox and triage session per invocation, reuse the existing review prompt, and show a message when no drafts are available. Handle invalid choices and end-of-input gracefully.
- [x] Use the existing application services directly. Cache the latest successful preview during the session, invalidate it after successful triage or a recorded review, and generate a digest on demand if there is no current preview. Format the summary, counts, and review outcomes for the terminal.
- [x] Connect Save JSON to digest history and Export Markdown to the Markdown writer. Keep those actions independent in interactive mode. Preserve the current `--no-interactive`, `--provider`, and `--model` behavior.
- [x] Add mirrored Given/When/Then tests for interactive session state, explicit writes, invalid input, and no-input batch mode. Update the README with the menu and example commands.

## Prompt & Debugging Log

- **Implementation Prompt** — Implement an interactive terminal menu alongside the existing batch CLI.
- **Issues / Errors Hit** — The existing test-client transport deprecation warning remains.
- **Refinement / Fix** — Reuse one inbox and triage session across actions. Invalidate the cached digest after successful triage or a recorded review, and make JSON and Markdown independent interactive actions.
- **Verification Command** — `cd projects/backend && pytest` (134 passed). Ran the interactive mock command through triage and preview and verified that it left saved output files untouched.
