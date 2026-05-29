# AIModerator

Prototype for automated story moderation: ingest tenant sync payloads, audit each story with Gemini, score semantic consistency, and route to publish / monitor / review / block.

## Setup

```bash
cp .env.example .env
# Set GEMINI_API_KEY in .env

uv sync
uv run uvicorn src.main:app --reload
```

Open http://localhost:8000 for the audit dashboard.

## Ingest sample data

**PowerShell** (use `curl.exe` — plain `curl` is an alias for `Invoke-WebRequest`):

```powershell
curl.exe -X POST http://localhost:8000/api/v1/tenant `
  -H "Content-Type: application/json" `
  -d "@fixtures/sample_tenant.json"
```

Or:

```powershell
Invoke-RestMethod -Method POST -Uri http://localhost:8000/api/v1/tenant `
  -ContentType "application/json" `
  -InFile fixtures/sample_tenant.json
```

**bash / Git Bash:**

```bash
curl -X POST http://localhost:8000/api/v1/tenant \
  -H "Content-Type: application/json" \
  -d @fixtures/sample_tenant.json
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | (required) | Google AI API key |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Model for asset summary and scoring |
| `DATABASE_PATH` | `./data/moderator.db` | SQLite file |
| `PAGE_FETCH_TIMEOUT_SEC` | `2` | Linked-page fetch timeout |
| `AUTO_PUBLISH_MIN` | `80` | Score threshold for auto-publish |
| `MONITOR_MIN` | `50` | Score threshold for monitor |
| `REVIEW_MIN` | `30` | Score threshold for human review |

Change model without code changes, e.g. `GEMINI_MODEL=gemini-2.5-pro`.

## API

- `POST /api/v1/tenant` — queue stories for audit
- `GET /api/v1/audits` — list audits
- `GET /api/v1/audits/{id}` — audit detail
- `GET /` — dashboard

See [SUBMISSION.md](SUBMISSION.md) for design rationale and AI workflow.
