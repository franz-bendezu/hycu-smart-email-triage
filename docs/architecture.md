# Architecture

Smart Email Triage & Morning Digest is a local-first, human-in-the-loop assistant. It classifies unread email, drafts replies grounded in a local knowledge base, and writes a Markdown digest. The default mock provider supports offline development.

## Layers and dependencies

All backend layers live under `projects/backend/src/`.

| Layer | Responsibility |
| --- | --- |
| `domain/` | Defines `Email` in `models/email.py`, `EmailStatus` in `models/email_status.py`, `ClassificationResult` in `models/classification_result.py`, `DraftReply` in `models/draft_reply.py`, and domain exceptions in their own files under `exceptions/`. Each port is a `Protocol` interface in its own module: `ports/inbox_repository.py`, `ports/llm_gateway.py`, `ports/knowledge_retriever.py`, or `ports/digest_writer.py`. |
| `application/` | Runs triage, review, and digest use cases through domain ports. Its only project-layer dependency is the domain. |
| `infrastructure/` | Implements the ports with JSON and Gmail inbox adapters, mock/Ollama/OpenAI gateways, local TF-IDF retrieval, and Markdown output. |
| `presentation/` | Exposes use cases through HTTP routers and Pydantic DTOs in `api/`, and through argument parsing, prompts, and report export in `cli/`. Shared composition injects concrete adapters. |

`presentation → application → domain ← infrastructure`

The domain is independent of other project layers, external libraries, and file I/O.

## Email flow

1. **Triage.** The selected inbox repository reads unread messages from the local JSON fixture or an authorized Gmail mailbox. Each email has an internal UUID used by the API and a separate provider, mailbox, and message ID used to deduplicate imports within the session. The triage service uses the gateway to classify priority and sentiment. After classification and drafting complete for the batch, the repository applies the corresponding priority labels locally or in Gmail.
2. **Draft.** For Urgent and Action Required messages, the triage service requests up to two relevant chunks from the local TF-IDF index of `projects/backend/sample_data/knowledge_base.md`. When relevant context is available, the gateway builds a grounded `#email` draft.
3. **Review.** The API or CLI passes Approve, Edit, or Skip to the review service. The service loads the email and delegates validation and the state change to `Email.with_review()`. The inbox repository tracks the outcome and any edited reply for the session.
4. **Digest.** The digest service builds a typed inbox snapshot and uses the gateway's `#summary` task. The API maps the result to JSON. Explicit API saves and CLI exports use a shared application operation to archive snapshots through the digest repository in `projects/backend/data/digests/`. The CLI also sends the result to the Markdown writer to export `projects/backend/outputs/morning_report.md`.

## Prompt and provider boundaries

Infrastructure owns prompt construction in `projects/backend/src/infrastructure/llm/prompts.py`. Trusted instructions precede the delimited email body. Embedded occurrences of `---EMAIL_START---` and `---EMAIL_END---` are escaped before the body is inserted.

The mock gateway is deterministic and uses the same real TF-IDF retrieval path as the other gateways. Ollama uses headless HTTP to `OLLAMA_BASE_URL`. OpenAI uses a cloud API and requires `OPENAI_API_KEY`. Selecting OpenAI sends prompt content, which can include email text and retrieved context, to the cloud provider.

See [AGENTS.md](../AGENTS.md) for repository rules and [implementation plans](plans/README.md) for acceptance criteria and implementation checklists.
