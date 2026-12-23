# System Architecture

## 1. Architectural Style

TransPorter Pro uses a **separated frontend + modular monolith backend** architecture backed by a single **PostgreSQL** database and **Redis** instance. All three operating branches (`BRANCH_NORTH`, `BRANCH_CENTRAL`, `BRANCH_SOUTH`) share a single application deployment and database schema with strict logical **branch-level data isolation**. Separate servers or databases per branch are intentionally avoided to simplify cross-branch hub transfers, consolidated reporting, and operational maintenance.

## 2. High-Level Communication Flow

```text
+-----------------------------------+
|  Browser Clients (3 Branches)     |
|  React + Vite + Tailwind SPA      |
|  Axios (/api/v1) + WebSocket      |
+-----------------+-----------------+
                  |
        HTTPS / WSS (JWT Bearer)
                  |
+-----------------v-----------------+         +---------------------------+
|  FastAPI Modular Monolith         |  PubSub |  Redis 7                  |
|  - Middleware (BranchContext/CORS)|<------->|  - WebSocket fan-out      |
|  - /api/v1 Aggregator Router      |  Queue  |  - Cache / rate limiting  |
|  - 13 Business Domain Modules     |<------->|  - Async job broker       |
+-----------------+-----------------+         +-------------+-------------+
                  |                                         |
            SQLAlchemy 2.x                                  |
                  |                                         v
+-----------------v-----------------+         +---------------------------+
|  PostgreSQL 16                    |         |  Async Worker Process     |
|  - Alembic-managed schema         |<--------|  app.workers.worker       |
|  - branch_id tenant scoping       |         |  - Route optimization     |
+-----------------------------------+         |  - Consolidation & ETA    |
                                              |  - Alerts & billing runs  |
                                              +---------------------------+
```

## 3. Layer Responsibilities

- **Presentation (`frontend/`)**: Renders views, collects user input, displays Recharts visualizations and map overlays, manages client navigation state, and communicates exclusively through `src/services/apiClient.js` and WebSocket channels. Contains zero duplicated business logic.
- **API Edge (`backend/app/api/v1/` & module `router.py`)**: Validates request payloads via Pydantic schemas, enforces authentication and RBAC dependencies, delegates execution to service classes, and serializes versioned JSON responses.
- **Domain Services (`module/service.py`)**: Encapsulates all business rules, state transitions, transaction boundaries, and cross-module coordination.
- **Persistence (`module/repository.py`)**: Executes SQLAlchemy queries strictly scoped by the effective `branch_id` resolved from the authenticated context.
- **Optimization Engine (`modules/optimization/engine.py`)**: Pure deterministic algorithmic package (capacity-constrained bin-packing, VRPTW heuristics, distance matrix adapters) isolated from database ORM models so it can run synchronously in tests or asynchronously in workers.
- **Async Workers (`backend/app/workers/`)**: Standalone Python process consuming Redis queues for CPU-bound route planning, ETA recalculation, notifications, and scheduled report generation without blocking HTTP workers.

## 4. Future-Readiness

- **GPS Ingestion & Real-Time Tracking**: Incoming device coordinates can land in `modules/tracking/`, persist time-ordered positions, publish updates to Redis Pub/Sub channels keyed by `branch_id` and `trip_id`, and fan out over authenticated WebSockets.
- **Routing & Mapping Adapters**: Distance/duration matrices and polyline routes sit behind a provider adapter configured via `ROUTING_PROVIDER` (`osrm` or `google_maps`) and `ROUTING_API_BASE_URL` / `MAPS_API_KEY`.
- **Shipment Consolidation & ETA**: Deterministic consolidation and ETA calculation jobs execute inside the dedicated worker process, keeping HTTP latency predictable as fleet size grows.
