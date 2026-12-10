# Plan 3 · Grounded reply drafting

## Goal & User Story (HU)

As an inbox reviewer, I want draft replies for emails that require attention so that I can review responses grounded in our local policies before approving them.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Draft from relevant knowledge
  Given an Urgent or Action Required email with relevant policy sections
  When the responder drafts a reply
  Then it uses up to the two highest-scoring relevant chunks in the #email prompt

Scenario: Skip lower-priority messages
  Given an FYI or Newsletter email
  When the responder evaluates it
  Then it returns no draft and makes no generation request

Scenario: Handle missing grounding
  Given an Action Required email with no matching knowledge chunks
  When the responder attempts to draft
  Then it flags the lack of context and returns no grounded draft
```

## Implementation Checklist

Follow the [architecture and dependency rule](../architecture.md#layers-and-dependencies).
- [x] Define `DraftReply` in `projects/backend/src/domain/models/draft_reply.py`. Define the `KnowledgeRetriever` protocol in `projects/backend/src/domain/ports/knowledge_retriever.py` and extend `projects/backend/src/domain/ports/llm_gateway.py` with `draft(email, knowledge_chunks)`.
- [x] Implement `TfidfRetriever.retrieve()` in `projects/backend/src/infrastructure/rag/tfidf_retriever.py`. Chunk `projects/backend/sample_data/knowledge_base.md` by Markdown headings, fit a local scikit-learn TF-IDF index, and rank by cosine similarity. Return up to two positive-scoring chunks with stable tie ordering.
- [x] Implement `TriageService.draft_reply()` in `projects/backend/src/application/triage_service.py`. Use `ClassificationResult.requires_draft` for priority eligibility. Return a `DraftingResult` (`drafted`, `not_required`, or `no_context`) from `projects/backend/src/domain/models/drafting_result.py` and preserve the ranked excerpts on a successful draft.
- [x] Implement the drafting method in `projects/backend/src/infrastructure/llm/mock_gateway.py`, `projects/backend/src/infrastructure/llm/ollama_gateway.py`, and `projects/backend/src/infrastructure/llm/openai_gateway.py`. Build the grounded `#email` prompt in `projects/backend/src/infrastructure/llm/prompts.py` using the delimited email and retrieved context. Use the same retrieval path with mock.
- [x] Cover top-two ranking, ties, empty and no-match retrieval, priority gating, and grounding context in Given/When/Then pytest unit tests in `projects/backend/tests/infrastructure/rag/test_tfidf_retriever.py` and `projects/backend/tests/application/test_triage_service.py`. Add domain and gateway behavior tests in their corresponding module test files.

## Prompt & Debugging Log

- **Implementation Prompt** — Implement local TF-IDF retrieval and grounded reply drafting under the layered architecture.
- **Issues / Errors Hit** — The existing unsupported-prompt test expected the classification-only mock error after reply support was added.
- **Refinement / Fix** — Update the mock to distinguish unsupported tasks from invalid input to supported tasks. Update the test to expect the expanded task list and verify drafting with the actual knowledge index.
- **Verification Command** — `cd projects/backend && pytest` (99 passed).


### Domain enums

- **Implementation Prompt** — Represent fixed classification labels and drafting outcomes as domain enums.
- **Issues / Errors Hit** — Existing provider labels and drafting status values need to remain compatible.
- **Refinement / Fix** — Added string-backed `Priority`, `Sentiment`, and `DraftingStatus` enums, each in its own module. Tested enum identity and preservation of the existing text values.
- **Verification Command** — `cd projects/backend && pytest` (101 passed).
