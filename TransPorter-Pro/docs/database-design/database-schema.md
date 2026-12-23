# Database Schema Design

## 1. Engine & Conventions

- **RDBMS**: PostgreSQL 16
- **ORM**: SQLAlchemy 2.x (declarative mapping via `app/database/base.py`)
- **Migrations**: Alembic (`backend/alembic/`) — all schema changes must flow through versioned migration scripts.
- **Primary Keys**: `UUID` (`UUIDPrimaryKeyMixin`).
- **Timestamps**: Timezone-aware UTC `created_at` and `updated_at` (`TimestampMixin`).
- **Branch Isolation**: All operational tables inherit `BranchScopedMixin`, attaching a non-null indexed `branch_id` foreign key referencing `branches.id`.

## 2. Logical Branch Isolation Strategy

All three branches (`BRANCH_NORTH`, `BRANCH_CENTRAL`, `BRANCH_SOUTH`) reside in a single PostgreSQL database:

1. `branches` serves as the tenant anchor table.
2. Operational entities (`hubs`, `vehicles`, `drivers`, `shipments`, `trips`, `invoices`, `notifications`) carry a mandatory `branch_id` column indexed for fast filtering (composite indexes `(branch_id, status)` and `(branch_id, created_at)`).
3. Inter-branch transfers reference explicit `origin_branch_id` and `destination_branch_id` columns on `shipments` while retaining owning `branch_id`.
4. Application-layer repositories always inject `WHERE branch_id = :scoped_branch_id` for non-global roles. PostgreSQL Row-Level Security (RLS) policies can be layered on later as defense-in-depth using `SET LOCAL app.current_branch_id`.

## 3. Planned Core Entity Groups

| Domain | Tables | Key Relationships & Notes |
| --- | --- | --- |
| Identity & Access | `branches`, `roles`, `users` | `users.role_id -> roles.id`; `users.branch_id -> branches.id` (nullable solely for `super_admin`). |
| Network & Hubs | `hubs` | `hubs.branch_id -> branches.id`; stores coordinates (`lat`, `lng`), hub type, and dock capacity. |
| Fleet & Drivers | `vehicles`, `vehicle_maintenance_logs`, `drivers` | Branch-scoped resources tracking capacity (`max_weight_kg`, `max_volume_cbm`), license validity, and availability states. |
| Shipments | `shipments`, `shipment_events` | Tracks origin/destination, weight/volume, lifecycle status, and append-only audit trail (`shipment_events`). |
| Trips & Routing | `trips`, `trip_stops`, `trip_shipments` | Assigns one vehicle and driver to ordered stops; joins multiple consolidated shipments per trip. |
| Live Tracking | `gps_telemetry`, `eta_snapshots` | High-write time-ordered coordinates indexed on `(trip_id, recorded_at DESC)` — candidate for monthly PostgreSQL range partitioning as volume scales. |
| Optimization | `optimization_jobs` | Records async deterministic solver inputs, parameters, status, and resulting proposed trip plans. |
| Billing | `rate_cards`, `invoices`, `invoice_line_items`, `payments` | Branch-scoped financial ledger referencing shipments and rate versions. |
| Notifications | `notifications`, `notification_preferences` | Tracks queued, sent, and failed delivery records processed by the worker. |

## 4. Migration Workflow

```bash
cd TransPorter-Pro/backend
alembic revision --autogenerate -m "describe_change"
alembic upgrade head
```

Never edit already-applied migrations in shared environments; create forward-only revisions.
