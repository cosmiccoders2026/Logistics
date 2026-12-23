# TransPorter Pro

TransPorter Pro is a multi-branch logistics and fleet management platform designed for operations spanning three branches (`BRANCH_NORTH`, `BRANCH_CENTRAL`, `BRANCH_SOUTH`). This repository establishes the modular, scalable project foundation prior to implementing business features.

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, Vite, JavaScript, Tailwind CSS, React Router, Axios, Recharts |
| Backend | Python 3.12+, FastAPI, SQLAlchemy 2.x, Pydantic v2, Alembic, PyJWT |
| Database | PostgreSQL 16 |
| Async & Real-Time | Redis 7, WebSockets, dedicated Python worker process |
| Routing / Maps | Google Maps API or OpenStreetMap-compatible routing service (OSRM) |
| Testing & DevOps | Pytest, Docker Compose, Git |

## Repository Layout

- `frontend/` — Standalone React + Vite SPA organized by reusable UI components, domain pages, services, hooks, context, and routes.
- `backend/` — FastAPI modular monolith with shared core utilities, PostgreSQL database layer, Alembic migrations, 13 isolated domain modules, WebSocket-ready tracking, and a separate async worker entrypoint.
- `database/` — Reference SQL schemas, seed data templates, and database documentation.
- `docs/` — Architecture, module boundaries, database design, security model, API conventions, and functional requirements.
- `infrastructure/` — Container Dockerfiles and deployment manifests.
- `scripts/` — Operational and developer automation scripts.

## Prerequisites

- Node.js 20+ and npm
- Python 3.12+ and `venv`
- PostgreSQL 16 (local or Docker)
- Redis 7 (local or Docker)

## Independent Setup & Run Commands

### 1. Start Supporting Infrastructure (Optional via Docker)

```bash
cd TransPorter-Pro
export POSTGRES_PASSWORD="choose-a-strong-local-password"
docker compose up -d postgres redis
```

### 2. Backend (FastAPI + Alembic + Worker)

```bash
cd TransPorter-Pro/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local DATABASE_URL, REDIS_URL, and JWT_SECRET_KEY

# Run database migrations once models/revisions are added
alembic upgrade head

# Start API server (versioned under /api/v1)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Run the background worker in a separate terminal:

```bash
cd TransPorter-Pro/backend
source .venv/bin/activate
python -m app.workers.worker
```

Run backend tests:

```bash
cd TransPorter-Pro/backend
source .venv/bin/activate
pytest
```

### 3. Frontend (React + Vite)

```bash
cd TransPorter-Pro/frontend
npm install
cp .env.example .env
npm run dev
```

Frontend serves on `http://localhost:5173` and proxies `/api/v1` requests to `http://localhost:8000`.

## Core Architectural Rules

1. One unified backend server serves all three branches using logical branch-level data isolation (`branch_id` foreign keys and server-enforced query scoping).
2. Route handlers never execute SQLAlchemy queries directly; all persistence lives in module repositories.
3. All business rules and calculations live in backend service layers; the frontend does not duplicate business logic.
4. Optimization algorithms (`backend/app/modules/optimization/engine.py`) remain pure, deterministic, and decoupled from shipment/fleet ORM models. No AI/ML is used in the initial release.
5. Secrets, passwords, API keys, and database URLs are injected strictly via environment variables.

## Documentation Index

- [System Architecture](docs/architecture/system-architecture.md)
- [Module Architecture](docs/architecture/module-architecture.md)
- [Database Schema Design](docs/database-design/database-schema.md)
- [Security Architecture](docs/security/security-architecture.md)
- [API Conventions](docs/api-documentation/api-conventions.md)
- [Functional Requirements](docs/requirements/functional-requirements.md)
