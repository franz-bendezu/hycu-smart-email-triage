# Implementation Plans

This project is built iteratively, one plan at a time.

## Index & Status
1. [`plan-1.md`](plan-1.md) — Inbox and sample data (`[x] Implemented`)
2. [`plan-2.md`](plan-2.md) — LLM providers, prompts, and classification (`[x] Implemented`)
3. [`plan-3.md`](plan-3.md) — Grounded reply drafting (`[x] Implemented`)
4. [`plan-4.md`](plan-4.md) — Digest, API, and CLI (`[x] Implemented`)
5. [`plan-5.md`](plan-5.md) — JSON digest history (`[x] Implemented`)
6. [`plan-6.md`](plan-6.md) — Interactive terminal review menu (`[x] Implemented`)
7. [`plan-7.md`](plan-7.md) — Internal and external email identity (`[x] Implemented`)
8. [`plan-8.md`](plan-8.md) — Gmail inbox and priority labels (`[x] Implemented`)
9. [`plan-9.md`](plan-9.md) — Guided terminal inbox review (`[x] Implemented`)
10. [`plan-10.md`](plan-10.md) — Complete the morning report (`[x] Implemented`)

## Workflow per Plan
1. Review the User Story and Gherkin scenarios in the active `plan-X.md`.
2. After approval, implement the plan with one pytest unit test file per source module. Mirror the source path under `projects/backend/tests/`, prefix the filename with `test_`, and structure each test with Given, When, and Then steps.
3. Run `cd projects/backend && pytest` to verify all tests pass.
4. Update the **Prompt & Debugging Log** at the bottom of `plan-X.md` with the prompt used, any issues hit, how they were fixed, and the verification command.
