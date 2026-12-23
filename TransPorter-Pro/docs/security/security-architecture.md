# Security Architecture

## 1. Authentication Model

- **Stateless JWT Access Tokens**: Short-lived signed tokens (`ACCESS_TOKEN_EXPIRE_MINUTES`, default 30m) carrying `sub` (user UUID), `role`, `branch_id`, `type: "access"`, `iat`, and `exp`.
- **Refresh Tokens**: Longer-lived tokens (`REFRESH_TOKEN_EXPIRE_DAYS`, default 7d) rotated on use and revocable via Redis/PostgreSQL deny-list.
- **Password Storage**: Passwords are never stored or logged in plaintext; hashed with `bcrypt` via `passlib` in `app/core/security.py`.

## 2. Role-Based Access Control (RBAC)

Planned baseline roles enforced server-side via `require_roles(...)` in `app/core/dependencies.py`:

| Role | Scope | Primary Permissions |
| --- | --- | --- |
| `super_admin` | Global (all 3 branches) | Manage branches, global roles, cross-branch reports, billing oversight, optional `X-Branch-ID` filter. |
| `branch_manager` | Assigned branch only | Full operational control inside own branch (hubs, fleet, drivers, shipments, trips, reports). |
| `dispatcher` | Assigned branch only | Manage shipments, run optimization requests, assemble trips, assign vehicles/drivers, live tracking. |
| `driver` | Assigned branch & own trips | View assigned trips/stops, update delivery status, submit proof of delivery and GPS updates. |
| `finance_officer` | Assigned branch (or global read) | Manage rate cards, invoices, payments, and financial exports. |
| `auditor` | Read-only | View logs, shipments, trips, and compliance reports without mutation rights. |

## 3. Branch-Level Data Isolation Rules

1. **Zero Client Trust**: `BranchContextMiddleware` validates the UUID format of `X-Branch-ID`, but never authorizes access from client headers alone.
2. **Server-Derived Scope**: `get_branch_scope` reads `branch_id` strictly from the verified JWT claim for every non-`super_admin` role.
3. **Mandatory Repository Filtering**: Every branch-scoped repository query must require an explicit `branch_id` argument and filter records accordingly. Requests targeting another branch's record ID must return `404` or `403` without leaking record existence.
4. **WebSocket Authorization**: Future tracking WebSockets must authenticate during handshake and subscribe solely to Redis channels matching the authorized `branch_id`.

## 4. Secrets & Configuration Hygiene

- No credentials, database URLs, JWT secrets, or Maps API keys may be hardcoded in source code or committed to Git.
- `.env` files are excluded via `.gitignore`; only `.env.example` templates are committed.
- FastAPI CORS origins are explicitly allow-listed via `CORS_ORIGINS` (no wildcard `*` with credentials).

## 5. Planned Hardening Controls

- Rate limiting via Redis on `/api/v1/auth/*` and public tracking endpoints.
- Structured immutable audit log for login events, role changes, trip overrides, and billing mutations.
- Input validation strictly via Pydantic v2 schemas and parameterized SQLAlchemy queries (no raw string SQL interpolation).
- HTTPS/TLS termination at the reverse proxy/load balancer in production.
