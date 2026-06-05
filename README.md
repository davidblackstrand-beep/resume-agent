# Resume Agent

HR resume screening agent — MVP backend.

## Prerequisites

- Python 3.11+
- Docker & Docker Compose (optional)

## Local setup

```bash
# Start infrastructure
docker compose -f infrastructure/docker/docker-compose.yml up -d postgres redis

# Install packages
pip install -e apps/shared -e apps/api

# Run migrations
cd apps/api
set DATABASE_URL_SYNC=postgresql+psycopg2://resume_agent:resume_agent@localhost:5432/resume_agent
alembic upgrade head

# Start API
uvicorn resume_agent_api.main:app --reload --port 8000
```

Health check: [http://localhost:8000/health](http://localhost:8000/health)

## Project layout

See [docs/phase1-design.md](docs/phase1-design.md) for architecture.
