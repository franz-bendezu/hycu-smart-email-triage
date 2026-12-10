# Smart Email Triage & Morning Digest

A local-first email assistant that triages unread messages, drafts replies grounded in a local knowledge base for human review, and generates a morning digest.

## Monorepo layout

- See [Architecture](docs/architecture.md) for the backend layers and email flow.
- `projects/backend/` contains the Python source, tests, sample data, and generated reports.
- `projects/frontend/` is reserved for the optional testing UI.

## Implementation plans

See the [implementation plans index](docs/plans/README.md) for milestones, status, and the review workflow.

## Setup

Use Python 3.10 or newer. From the repository root, run:

```bash
cd projects/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

The example environment selects the JSON inbox and mock LLM. For live inbox access, see the [Gmail setup guide](docs/gmail-setup.md).

## Run the CLI

From `projects/backend/`, run the offline workflow and generate the digest:

```bash
python -m src.presentation.cli --provider mock --no-interactive
```

In batch mode, the CLI updates `projects/backend/outputs/morning_report.md`
and saves a JSON snapshot in `projects/backend/data/digests/<uuid>.json`.
Each snapshot includes the UTC generation time, summary, review counts, and
email outcomes.

Omit `--no-interactive` to open the terminal menu:

```bash
python -m src.presentation.cli --provider mock
```

The session panel shows the active inbox and model provider, plus the cap and
lookback for Gmail. Choose **1** to run triage and view the results table, then
**2** to review drafts with the source headings and review progress shown.
Press **b** during review to return to the menu.
Choose **3** to preview the digest, **4** to save a JSON snapshot, or **5** to
export Markdown. Press **?** to show the actions again or **0** to exit.
The preview uses the current terminal session. Files are written when you
choose a save or export action. Set `NO_COLOR=1` to disable terminal colors.

Use `--provider ollama --model llama3.2` for a running local Ollama server,
or `--provider openai` with `OPENAI_API_KEY` set in the backend environment.

## Run the API

From `projects/backend/`:

```bash
python -m uvicorn src.presentation.api:create_app --factory
```

Open the interactive API documentation at <http://localhost:8000/docs>.

```bash
curl -fsS http://localhost:8000/health
curl -fsS -X POST http://localhost:8000/triage
curl -fsS -X POST http://localhost:8000/emails/b437c22c-0017-58f6-99e4-9fa517776e51/review \
  -H 'Content-Type: application/json' \
  -d '{"status":"edited","edited_reply":"We have opened an incident."}'
curl -fsS -X POST http://localhost:8000/digest
```

Use the `email_id` UUID returned by triage in the review URL. The example uses
the first sample email's UUID. The review endpoint accepts `approved`, `edited`, or `skipped`. Edits require
`edited_reply`. Reviews are recorded locally. The API keeps review and triage
state in memory for the life of the app instance. The digest endpoint returns
JSON with `summary`, `counts`, and `emails`. To save a JSON snapshot of the
current API session, including its reviews, use:

```bash
curl -fsS -X POST http://localhost:8000/digest/snapshots
```

The response includes the saved snapshot's ID, UTC timestamp, and digest.
API saves leave `morning_report.md` untouched. The CLI exports Markdown from
its own session. CORS allows the local frontend on port 8080.
Set `CORS_ORIGINS` in the server environment to add comma-separated origins.
