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

## Docker

Requires [Docker](https://docs.docker.com/get-docker/) and a `.env` file with `GEMINI_API_KEY` set.

```bash
cp .env.example .env
# edit .env — set GEMINI_API_KEY

docker compose up --build
```

Dashboard: http://localhost:8000

Stop: `docker compose down` (add `-v` to remove the SQLite volume).

**Without Compose:**

```bash
docker build -t aimoderator .
docker run --rm -p 8000:8000 --env-file .env \
  -e DATABASE_PATH=/app/data/moderator.db \
  -v aimoderator-data:/app/data \
  aimoderator
```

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
