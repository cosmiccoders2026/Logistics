# API Conventions

## 1. Versioning & Base URL

- All REST endpoints are prefixed with `/api/v1/`.
- Breaking changes must be introduced under a new major prefix (e.g. `/api/v2/`) rather than mutating existing v1 contracts.
- Interactive OpenAPI documentation is automatically served at `/api/v1/docs` and `/api/v1/redoc`.
- System liveness endpoint: `GET /api/v1/health`.

## 2. Resource Naming & HTTP Methods

- Use plural, lowercase kebab-case nouns for resource paths (e.g., `/api/v1/shipments`, `/api/v1/rate-cards`).
- HTTP method semantics:
  - `GET` — Safe, idempotent reads (lists and single records).
  - `POST` — Resource creation or explicit domain commands (e.g., `/api/v1/trips/{id}/dispatch`).
  - `PATCH` — Partial updates.
  - `PUT` — Full replacements where idempotent.
  - `DELETE` — Soft-deletion or cancellation for transactional records.

## 3. Headers & Context

- `Authorization: Bearer <access_token>` — Required for all protected endpoints.
- `X-Branch-ID: <uuid>` — Optional filter honored exclusively for `super_admin` users. Ignored/rejected for branch-scoped roles.
- `Content-Type: application/json`

## 4. Pagination, Filtering & Sorting

List endpoints should standardize on query parameters:

```text
GET /api/v1/shipments?page=1&page_size=25&status=in_transit&sort_by=created_at&sort_order=desc
```

Standard paginated response envelope:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 25
}
```

## 5. Error Response Format

Use standard HTTP status codes (`400`, `401`, `403`, `404`, `409`, `422`, `429`, `500`) with a predictable JSON structure:

```json
{
  "detail": "Human-readable description of the error.",
  "code": "BRANCH_ACCESS_DENIED",
  "field_errors": null
}
```

Never leak stack traces, SQL queries, or internal host details in API error responses.

## 6. Real-Time WebSocket Conventions

Future live tracking channels will live under:

```text
ws://<host>/api/v1/tracking/ws/branches/{branch_id}/trips/{trip_id}
```

Messages use typed JSON envelopes with `event`, `timestamp` (ISO-8601 UTC), and `payload`.
