# Smart Email Triage & Morning Digest

**Final Exam Project**

A human-in-the-loop assistant that prioritizes unread mail, drafts grounded replies, and delivers a morning summary.

01 TRIAGE · 02 REVIEW · 03 REPORT

Franz Bendezu / December 2026

## From unread mail to a morning report

**Objective**

Help people decide what needs their attention before opening every thread.

1. **Select the inbox** — Connect to Gmail with OAuth or run immediately with the bundled JSON sample.
2. **Classify and label** — Assign priority and sentiment. With Gmail selected, apply the priority label.
3. **Draft and review** — Draft urgent or action-required replies with local knowledge. Approve, edit, or skip.
4. **Generate the report** — Show key points, drafts, and review outcomes for the latest completed cutoff window.

Default Gmail reporting cutoff is 08:00 America/Lima. The report runs on demand.

**Priority labels in Gmail**

![Gmail rows showing the applied Newsletter and FYI priority labels](../screenshots/gmail-priority-labels.png)

## Four layers with inward dependencies

**Architecture**

Ports let the same use cases run offline or with live providers.

`Presentation → Application → Domain ← Infrastructure`

| Layer | Responsibility |
| --- | --- |
| Presentation | Interactive CLI and FastAPI. |
| Application | Triage, review, and digest use cases. |
| Domain | Email, classifications, replies, and ports. |
| Infrastructure | JSON and Gmail inboxes, LLM gateways, TF-IDF retrieval, and digest persistence. |

The entry point connects concrete adapters to the ports used by each workflow.

## Three prompts, three distinct jobs

**LLM Design**

Mock, Ollama, and OpenAI share a gateway contract.

| Prompt | Job |
| --- | --- |
| Classification | Few-shot examples guide the model to return priority and sentiment as structured JSON. |
| `#email` | Draft a reply from retrieved knowledge-base excerpts for urgent or action-required mail. |
| `#summary` | Extract key points, deadlines, decisions, and next actions from bounded email excerpts. |

Prompts place instructions first, delimit untrusted email text, and escape marker occurrences.

## How RAG handles a checkout incident

**Grounded Drafts**

**Email → Local TF-IDF search → Prompt with retrieved guidance → Draft → Human review**

- **Local retrieval.** Ranks sections in knowledge_base.md by cosine similarity. Up to two matches. With no match, drafting is skipped.
- **OpenAI request.** With OpenAI selected, the app sends drafting instructions, the email, and the selected excerpts.
- **Human review.** Approve, edit, or skip the proposed reply.

**Offline demo · Mock provider**

![Terminal showing the checkout incident draft and review options](../screenshots/03-grounded-draft.png)

The checkout guidance asks for affected stores and an example request ID.

## How we developed and refined the project

**Development & Debugging**

**Plan → Implement → Verify → Refine → Verify again**

| Step | What we did |
| --- | --- |
| Plan | Approve a user story and Given / When / Then acceptance criteria. Prompt the coding agent to implement one plan at a time. |
| Implement | Build and test the change within the layered architecture. Run the unit tests and exercise the workflow with sample data. |
| Refine | Investigate failures or design gaps, then rerun the relevant checks. Record each refinement and its verification in the same plan log. |

Example: Plan 2 enabled JSON mode for OpenAI classification after a batch failed. The 12-email rerun passed.

## Triage and human review

**Offline Demo**

The bundled inbox uses synthetic emails and the deterministic mock provider.

- **12** emails analyzed
- **6** drafts ready
- **1** draft edited

![Terminal showing email triage results for the synthetic inbox](../screenshots/02-email-triage.png)

## The morning report

**Offline Demo**

Key points and reviewed replies appear together in the CLI preview.

- The preview records one edited reply.
- The CLI exports Markdown. Structured JSON snapshots store report history.
- The same use case serves the REST API.

![Terminal showing the morning report and edited reply](../screenshots/04-morning-report.png)

[github.com/franz-bendezu/hycu-smart-email-triage](https://github.com/franz-bendezu/hycu-smart-email-triage)
