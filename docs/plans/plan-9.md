# Plan 9 · Guided terminal inbox review

## Goal & User Story (HU)

As an inbox reviewer, I want the terminal to show what inbox and model I am using, what happened in the current session, and which action to take next.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Understand a triage run before starting
  Given the CLI opens with Gmail and OpenAI selected
  When the user sees the starting menu
  Then it shows the provider names, message cap, and lookback
  And Run triage tells the user that it applies Gmail labels and sends selected email text to OpenAI

Scenario: Review a draft and see what comes next
  Given triage found drafts that await review
  When the user opens draft review and records a decision
  Then the CLI displays the draft, review choices, and progress clearly
  And confirms the decision and points to digest preview

Scenario: Keep scripts and plain terminals usable
  Given color is disabled or the command runs without an interactive terminal
  When the user runs the corresponding CLI command
  Then the output stays readable and batch mode preserves its existing arguments and exports
```

## Implementation Checklist

- [x] Add [Rich](https://rich.readthedocs.io/en/stable/introduction.html) for interactive rendering under `projects/backend/src/presentation/cli/`. Use panels for the session and draft, a compact table for triage results, and status feedback during provider calls. Keep keyboard input simple and number-based.
- [x] Show the resolved inbox and LLM providers plus the effective Gmail cap and lookback without exposing credentials. Group existing actions by Inbox and Report. Show counts and a next step after triage and review, handle empty states, and keep preview, JSON save, and Markdown export distinct.
- [x] Display each draft with its subject, priority, source headings, and position in the review queue. Keep Approve, Edit, Skip, leave-unread, and back-to-menu controls and confirm the recorded outcome. Render email and model text literally and remove terminal control sequences from untrusted content.
- [x] Preserve the CLI entry point, existing action shortcuts, batch behavior, and reports. Keep formatting in presentation and leave business operations in the existing services. Add Given/When/Then tests for the guided workflow, provider information, unsafe terminal text, and plain output. Update the README with the interactive flow.

## Prompt & Debugging Log

- **Implementation Prompt** — Make the terminal inbox workflow easier to follow using Rich.
- **Issues / Errors Hit** — Two existing assertions assumed the former unwrapped output and prompt text. Adjusted them to check the displayed behavior, and kept saved paths readable on one output line.
- **Refinement / Fix** — Grouped actions, showed the active providers and Gmail limits, added result and digest tables, and presented each draft with its sources and position in the queue. Kept terminal markup and control sequences out of external text rendering and preserved batch mode.
- **Verification Command** — `cd projects/backend && .venv/bin/python -m pytest -q` (172 passed). Ran the interactive JSON/mock CLI through triage and digest preview with `NO_COLOR=1`.
