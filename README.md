# Smart Email Triage & Morning Digest

A local-first email assistant that triages unread messages, drafts replies grounded in a local knowledge base for human review, and generates a morning digest.

## Monorepo layout

- See [Architecture](docs/architecture.md) for the backend layers and email flow.
- `projects/backend/` contains the Python source, tests, and sample inputs. Runtime digest history lives in `data/digests/` and CLI exports in `outputs/`.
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
email outcomes. API saves use the same history directory. Both runtime
locations are ignored by Git. To migrate older local history, move
`outputs/digests/` to `data/digests/` from the backend directory. When both
folders exist, move the JSON files by ID and preserve any existing snapshots.

The report includes key points drawn from message excerpts and
the generated drafts or reviewed replacements. See the [sample morning report](docs/examples/morning-report.md).

Gmail triage uses the latest completed morning window. The default is **08:00
America/Lima**. Set `DIGEST_TIME_ZONE` and `DIGEST_CUTOFF_TIME` in `.env` to
use another local cutoff. Reports show the window, processed count, and whether
the cap left eligible messages out. The sample inbox works on any date.

Omit `--no-interactive` to open the terminal menu:

```bash
python -m src.presentation.cli --provider mock
```

The session panel shows the active inbox and model provider, plus the cap and
local cutoff for Gmail. Choose **1. Analyze unread emails**, then
**2. Review reply drafts** when drafts are available. Press **b** during review
to return to the menu. Choose **3. View morning report** to preview the result.
Choose **5. Export readable report (Markdown)** to save a file you can read or
share. For structured history, press **?** to reveal **4. Save to report history
(JSON)**. For Gmail, finish analysis before opening or saving the report.
Choose **0** to exit.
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
JSON with `summary`, `coverage`, `processed_count`, `counts`, and `emails`. To save a JSON snapshot of the
current API session, including its reviews, use:

```bash
curl -fsS -X POST http://localhost:8000/digest/snapshots
```

The response includes the saved snapshot's ID, UTC timestamp, and digest.
API saves leave `morning_report.md` untouched. The CLI exports Markdown from
its own session. CORS allows the local frontend on port 8080.
Set `CORS_ORIGINS` in the server environment to add comma-separated origins.
