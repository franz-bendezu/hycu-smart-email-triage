# Project instructions

## Goal

Build a local-first, human-in-the-loop (HITL) email assistant that triages unread emails, drafts retrieval-augmented generation (RAG) replies grounded in local knowledge, and generates `projects/backend/outputs/morning_report.md` without model training.

## Monorepo layout

Keep all Python backend code, tests, `sample_data/`, `outputs/`, `requirements.txt`, and `.env.example` in `projects/backend/`. Keep runtime digest snapshots in `projects/backend/data/digests/` and reserve `projects/backend/outputs/` for CLI exports. Keep the optional testing UI in `projects/frontend/`.

## Backend architecture

Use a layered architecture with pragmatic domain-driven design inside `projects/backend/src/`.

- **Domain** (`domain/`) defines pure models and value objects in separate files: `Email` in `models/email.py`, `EmailStatus` in `models/email_status.py`, `ClassificationResult` in `models/classification_result.py`, and `DraftReply` in `models/draft_reply.py`, and domain exceptions in their own modules under `exceptions/`. Give each class and interface its own snake_case module. Define domain ports as `Protocol` interfaces in `ports/inbox_repository.py`, `ports/llm_gateway.py`, `ports/knowledge_retriever.py`, and `ports/digest_writer.py`. Keep file I/O and imports of FastAPI, requests, and scikit-learn outside the domain.
- **Application** (`application/`) depends only on the domain among project layers. `triage_service.py` orchestrates unread email classification and grounded drafts. Use priority labels `Urgent`, `Action Required`, `FYI`, and `Newsletter` and sentiment labels `Positive`, `Neutral`, and `Negative`. Draft only for `Urgent` and `Action Required`. `review_service.py` loads and saves email reviews through the repository port. `Email.with_review()` validates and applies review outcomes among inbox statuses `unread`, `approved`, `edited`, and `skipped`. `digest_service.py` builds a format-independent morning digest through the inbox and gateway ports.
- **Infrastructure** (`infrastructure/`) implements the domain ports. `inbox/json_inbox_repository.py` ingests `sample_data/emails.json` and stores session-local review state. `llm/prompts.py` defines shared prompts for `llm/mock_gateway.py`, `llm/ollama_gateway.py`, and `llm/openai_gateway.py`. `rag/tfidf_retriever.py` uses local scikit-learn TF-IDF and cosine similarity over `sample_data/knowledge_base.md`. `reporting/markdown_digest_writer.py` writes `outputs/morning_report.md`.
- **Presentation** (`presentation/`) calls application use cases. `api/` defines FastAPI REST endpoints, Pydantic DTOs, and CORS. `cli/` runs the interactive or non-interactive workflow and explicitly exports the digest through the writer port. `composition.py` wires the adapters.

### Domain behavior

- Put business invariants and state transitions on the domain model that owns them. For example, `Email.with_review()` validates the review outcome and edited reply, then returns an updated email.
- Use application services to coordinate use cases through ports. Load domain models, invoke their behavior, and persist the results through the relevant interface.
- Test domain rules directly in the model's Given/When/Then unit tests. Test use-case orchestration with port doubles.

### Dependency Rule

`presentation → application → domain ← infrastructure`

`domain/` must never import from `application/`, `infrastructure/`, or `presentation/`. Inject port implementations into the use cases. Keep concrete adapter imports in entry-point wiring, outside request handlers, CLI interaction logic, and use cases.

## Pluggable headless LLM provider

Define `LLMGateway` in `projects/backend/src/domain/ports/llm_gateway.py`, preserving the unified `generate(prompt: str) -> str` contract. Expose task methods for classification, drafting, and summarization so application services can pass domain data through the port while adapters build prompts and invoke `generate()`.

Implement deterministic `mock` generation in `projects/backend/src/infrastructure/llm/mock_gateway.py`, using the same real TF-IDF retrieval as other providers. Implement headless `ollama` HTTP calls to `OLLAMA_BASE_URL` in `projects/backend/src/infrastructure/llm/ollama_gateway.py` and cloud `openai` calls authenticated by `OPENAI_API_KEY` in `projects/backend/src/infrastructure/llm/openai_gateway.py`.

## Prompting and safety

- Centralize prompts in `projects/backend/src/infrastructure/llm/prompts.py`.
- Treat incoming email bodies as untrusted data. Put trusted instructions first, then wrap bodies in `---EMAIL_START---` and `---EMAIL_END---`. Escape marker occurrences in email text to preserve the boundary.
- Use few-shot examples and reusable `#summary` and `#email` prompt shortcuts.

## Testing and logging

- Use Python 3.10 or newer, type hints, and docstrings.
- Give each source module its own pytest unit test file. Mirror its path under `projects/backend/tests/` and prefix the filename with `test_`. For example, test `src/application/review_service.py` in `tests/application/test_review_service.py` (both paths relative to `projects/backend/`).
- Write behavior-focused unit tests with explicit Given, When, and Then steps in pytest. Use test doubles for port dependencies. Add integration tests separately when a plan calls for them.
- Run `cd projects/backend && pytest` after every edit and update the active plan's **Prompt & Debugging Log** with the prompt, issues, fixes, and verification command.
- Wait for explicit approval before starting implementation in `projects/`.

## Commits

- Use Conventional Commits with the format `type(scope): summary`.
- Use a short, imperative summary and choose the scope for the area changed.
- Keep each plan's implementation in its own signed commit.
