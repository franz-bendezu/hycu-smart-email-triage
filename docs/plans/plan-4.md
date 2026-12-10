# Plan 4 · Digest, API, and CLI

## Goal & User Story (HU)

As an inbox reviewer, I want to triage and review emails through an API or CLI so that I can generate a morning report reflecting the current state of my inbox.

The API serves structured digest data for clients. The CLI exports the same digest as a Markdown report.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Triage, review, and generate a digest
  Given the API is healthy and triage returns classifications and eligible drafts
  When a reviewer edits a draft and requests the digest
  Then the JSON response includes the edited review and updated counts
  And the API leaves outputs/morning_report.md untouched

Scenario: Reject invalid API review input
  Given triage has returned a set of known email IDs
  When a client reviews an unknown ID or submits an Edit without reply text
  Then the API returns a 404 or 422 respectively and preserves valid review state

Scenario: Run without an interactive terminal
  Given the sample inbox and mock provider
  When the CLI runs with --provider mock --no-interactive
  Then it writes outputs/morning_report.md without prompting and preserves unreviewed statuses
```

## Implementation Checklist

Follow the [architecture and dependency rule](../architecture.md#layers-and-dependencies).
- [x] Define the `DigestWriter` protocol in `projects/backend/src/domain/ports/digest_writer.py` and extend `projects/backend/src/domain/ports/llm_gateway.py` with a summarization method.
- [x] Add batch triage with a session snapshot and extend `InboxRepository` with `list_all()` so the digest can combine completed triage with current reviews.
- [x] Have `DigestService.generate_digest()` assemble a typed `DigestData` snapshot from inbox state and available triage results, obtain a summary through `LLMGateway`, and return an immutable `MorningDigest`. Handle an empty inbox and include recorded review outcomes.
- [x] Implement the summarization method in `projects/backend/src/infrastructure/llm/mock_gateway.py`, `projects/backend/src/infrastructure/llm/ollama_gateway.py`, and `projects/backend/src/infrastructure/llm/openai_gateway.py` using the `#summary` prompt in `projects/backend/src/infrastructure/llm/prompts.py`.
- [x] Have the CLI pass the completed `MorningDigest` to the writer port. Render the snapshot as Markdown in `projects/backend/src/infrastructure/reporting/markdown_digest_writer.py` and atomically replace `projects/backend/outputs/morning_report.md`.
- [x] Move `create_app()` and route handlers into `projects/backend/src/presentation/api/app.py`, with HTTP DTO modules under `projects/backend/src/presentation/api/dtos/`. Re-export `create_app` from the API package to preserve `uvicorn src.presentation.api:create_app --factory`. Keep the existing endpoints for `GET /health`, `POST /triage`, `POST /emails/{email_id}/review`, and `POST /digest`. Use Pydantic DTOs to validate review payloads, map domain errors to HTTP responses, serialize workflow updates within each app session, and configure CORS for the local UI with configurable origins for future clients.
- [x] Map `MorningDigest` to a Pydantic response for `POST /digest` with `summary`, `counts`, and `emails`. Include each email’s subject, classification, draft status, review status, and any edited reply. Return JSON and leave the saved report unchanged.
- [x] Move `main()` into `projects/backend/src/presentation/cli/main.py` and delegate from the package’s `__main__.py` to preserve `python -m src.presentation.cli`. Keep the CLI thin with `--provider`, `--model`, and `--no-interactive`. Reuse the application services and keep draft review explicit. Keep shared adapter wiring in `projects/backend/src/presentation/composition.py`.
- [x] Move the existing presentation tests to mirror the API and CLI packages. Keep Given/When/Then pytest coverage for digest generation, Markdown output, API behavior, and non-interactive CLI operation in `projects/backend/tests/application/test_digest_service.py`, `projects/backend/tests/infrastructure/reporting/test_markdown_digest_writer.py`, `projects/backend/tests/presentation/api/test_app.py`, and `projects/backend/tests/presentation/cli/test_main.py`. Cover CORS preflight and review validation in the API tests, and extend each gateway module’s tests to cover summarization.
- [x] Update root `README.md` with API startup, `/docs`, a curl example, and CLI instructions using `python -m src.presentation.cli --provider mock --no-interactive` from `projects/backend/`.
- [x] Verify that an edited review appears in the JSON response and that the API leaves an existing report file unchanged. Verify that the non-interactive CLI still writes the Markdown report. Update the README to distinguish the JSON response from the CLI export.

## Prompt & Debugging Log

- **Implementation Prompt** — Implement the morning digest, FastAPI routes, and CLI using the existing domain interfaces and triage and review services.
- **Issues / Errors Hit** — FastAPI's test client emitted a deprecation warning for the installed HTTPX transport. The tests still passed.
- **Refinement / Fix** — Retained successful triage snapshots while reading current review state for each digest. Serialized API workflow operations and wrote each completed report via an atomic file replacement.
- **Verification Command** — `cd projects/backend && pytest` (117 passed). Ran `python -m src.presentation.cli --provider mock --no-interactive` from the backend, verified the generated report, and checked `/health` and `/docs` with Uvicorn.


### Digest boundaries

- **Implementation Prompt** — Give digest data an explicit type and clarify where serialization and rendering belong.
- **Issues / Errors Hit** — The initial refactor changed the gateway and writer signatures, so tests using the old payload and writer contract needed updating.
- **Refinement / Fix** — Keep snapshot assembly in the application service, serialize model input in the prompt adapter, and render and persist Markdown in the reporting adapter. Keep edited reply text in the local report.
- **Verification Command** — `cd projects/backend && pytest` (118 passed). Re-ran the non-interactive mock CLI and verified the report.


### JSON API and CLI report export

- **Implementation Prompt** — Return a structured digest from the API, export Markdown from the CLI, and organize the presentation layer by entry point.
- **Issues / Errors Hit** — The existing test-client transport deprecation warning remains.
- **Refinement / Fix** — Return `MorningDigest` from the application service. Map it to a JSON DTO in `presentation/api/` and invoke the atomic Markdown writer only from `presentation/cli/`. Verify recorded edits appear in the API response and that the API does not construct a report writer.
- **Verification Command** — `cd projects/backend && pytest` (118 passed). The non-interactive mock CLI generated the report. A Uvicorn smoke test verified `/docs`, a JSON `POST /digest` response, and unchanged report contents.
