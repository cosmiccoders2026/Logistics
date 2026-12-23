# Module Architecture

Every business capability in `backend/app/modules/` is structured as an independent vertical slice with clear internal layers:

- `router.py` — FastAPI `APIRouter` mounted under `/api/v1/<module>`. No direct SQLAlchemy queries.
- `schemas.py` — Pydantic v2 request/response DTOs.
- `service.py` — Business logic, authorization assertions, and orchestration.
- `repository.py` — SQLAlchemy data access with mandatory `branch_id` scoping for tenant-owned tables (replaced by `engine.py` in `optimization`).

## Module Responsibility Matrix

| Module | Route Prefix | Branch-Scoped | Primary Responsibility |
| --- | --- | --- | --- |
| `auth` | `/api/v1/auth` | No | Credential verification, JWT access/refresh issuance, logout, token rotation. |
| `users` | `/api/v1/users` | Optional | User accounts, role assignments, active status, and branch memberships. |
| `branches` | `/api/v1/branches` | Global | Registry and operating parameters for North, Central, and South branches. |
| `hubs` | `/api/v1/hubs` | Yes | Sorting hubs, depots, warehouses, dock capacity, and transfer nodes. |
| `fleet` | `/api/v1/fleet` | Yes | Vehicle registry, weight/volume capacities, fuel/maintenance logs, status. |
| `drivers` | `/api/v1/drivers` | Yes | Driver profiles, license expiries, shift schedules, and availability state. |
| `shipments` | `/api/v1/shipments` | Yes | Shipment intake, parcel specs, lifecycle state machine, and proof of delivery. |
| `trips` | `/api/v1/trips` | Yes | Trip assembly, stop sequences, vehicle/driver dispatch, manifest locking. |
| `tracking` | `/api/v1/tracking` | Yes | GPS telemetry ingestion, live WebSocket streams, breadcrumb history, ETA state. |
| `optimization` | `/api/v1/optimization` | Stateless | Pure deterministic consolidation and routing algorithms (`engine.py`). No AI/ML. |
| `billing` | `/api/v1/billing` | Yes | Rate cards, shipment charges, branch invoices, and payment reconciliation. |
| `notifications` | `/api/v1/notifications` | Yes | Event-driven alerts (email/SMS/in-app/webhook) queued via async worker. |
| `reports` | `/api/v1/reports` | Yes | Read-optimized branch KPIs, fleet utilization summaries, and CSV/PDF exports. |

## Dependency Rules

1. **No Cross-Module Direct Repository Access**: Module A must call Module B's `service.py` (or a shared contract), never import Module B's `repository.py`.
2. **Strict Optimization Isolation**: `optimization/engine.py` accepts plain Python dataclasses/DTOs and returns route/load plans. It must never import SQLAlchemy sessions or ORM models from `shipments`, `fleet`, or `drivers`.
3. **Database Layer Ownership**: Shared SQLAlchemy `Base` and mixins live in `app/database/base.py`. Concrete ORM model files will reside in `app/models/` (registered in `app/models/__init__.py` for Alembic discovery).
4. **Frontend Alignment**: Each operational module maps 1:1 to a folder inside `frontend/src/pages/` so frontend and backend features can evolve in parallel slices.
