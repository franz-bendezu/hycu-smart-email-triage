# Plan 2 · LLM providers, prompts, and classification

## Goal & User Story (HU)

As an inbox reviewer, I want each message labeled by priority and sentiment with a configurable model provider so that I can decide what needs attention first.

## Gherkin Acceptance Criteria

```gherkin
Scenario: Classify with the default mock provider
  Given no provider override and a sample email
  When the classifier runs twice
  Then both results use the same supported priority and sentiment labels

Scenario: Preserve prompt boundaries
  Given an email body with fake delimiter lines and instructions to override the classifier
  When a classification prompt is built
  Then trusted instructions precede a single delimited email block and embedded markers are escaped

Scenario: Surface provider and response errors
  Given an explicitly selected provider returns an error or invalid classification labels
  When classification runs
  Then it reports a clear error and avoids silently switching providers
```

## Implementation Checklist

Follow the [architecture and dependency rule](../architecture.md#layers-and-dependencies).
- [x] Define `ClassificationResult` in `projects/backend/src/domain/models/classification_result.py`, gateway and classification errors in individual modules under `projects/backend/src/domain/exceptions/`, and the `LLMGateway` protocol in `projects/backend/src/domain/ports/llm_gateway.py`. Include `generate(prompt: str) -> str` and a classification task method.
- [x] Implement `MockGateway` in `projects/backend/src/infrastructure/llm/mock_gateway.py`, `OllamaGateway` in `projects/backend/src/infrastructure/llm/ollama_gateway.py`, and `OpenAIGateway` in `projects/backend/src/infrastructure/llm/openai_gateway.py`.
- [x] Centralize gateway selection with `get_provider()` in `projects/backend/src/infrastructure/llm/__init__.py`. Resolve explicit overrides ahead of environment settings, default to mock when no provider is configured, and report invalid configuration, missing credentials, or HTTP failures.
- [x] Add `delimit_email()`, `build_classification_prompt()`, `build_email_prompt()`, and `build_summary_prompt()` to `projects/backend/src/infrastructure/llm/prompts.py`. Escape embedded delimiter markers and put trusted instructions before the delimited email block. Include few-shot examples and centralize the `#email` and `#summary` templates.
- [x] Implement `TriageService.classify_email()` in `projects/backend/src/application/triage_service.py` using the injected gateway. Have adapters use the centralized prompt and return a domain classification result. Validate priority against `Urgent`, `Action Required`, `FYI`, and `Newsletter`, and sentiment against `Positive`, `Neutral`, and `Negative`.
- [x] Cover mock determinism, provider selection and fallback errors, mocked HTTP failures, unsupported labels, and prompt delimiters in separate Given/When/Then pytest unit test files that mirror the classification model, triage service, prompts, provider selector, and each gateway module.

## Prompt & Debugging Log

- **Implementation Prompt** — Implement Plan 2 using the layered architecture and per-module Given/When/Then tests.
- **Issues / Errors Hit** — The backend suite passed with provider HTTP requests mocked.
- **Refinement / Fix** — Centralized prompt boundaries and response parsing, validated labels in the domain model, and exposed provider failures without falling back to mock.
- **Verification Command** — `cd projects/backend && pytest` (73 passed).

### Live OpenAI classification format

- **Implementation Prompt** — Fix the live batch failure when classification returns text that cannot be parsed as JSON.
- **Issues / Errors Hit** — The OpenAI request asked for JSON in the prompt but did not enable JSON mode, and the CLI stopped when a classification response was not valid JSON.
- **Refinement / Fix** — Enable JSON mode for OpenAI classifications only. Keep domain label validation and request plain text for drafting and summarization.
- **Verification Command** — `cd projects/backend && pytest -q` (145 passed). The live OpenAI batch command also completed for all 12 sample emails and produced matching Markdown and JSON reports.
