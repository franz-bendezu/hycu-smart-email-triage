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

The example environment selects the mock provider.
