# Functional Requirements

## 1. Purpose & Scope

TransPorter Pro manages end-to-end logistics and fleet operations across three branches (`BRANCH_NORTH`, `BRANCH_CENTRAL`, `BRANCH_SOUTH`) using one unified platform with strict branch-level data isolation.

## 2. Core Functional Areas

| Module | Initial Scope (Phase 1 Foundation & Core CRUD) | Future Extensions |
| --- | --- | --- |
| Authentication & Users | JWT login/refresh/logout, bcrypt password hashing, user CRUD, RBAC role assignments. | SSO / MFA, session revocation dashboard. |
| Branches & Hubs | Branch registry (3 branches), hub/depot management, capacity metadata. | Cross-branch hub transfer workflows and SLA windows. |
| Fleet Management | Vehicle onboarding, capacity (weight/volume), availability status, maintenance records. | Preventive maintenance reminders and telematics diagnostics. |
| Driver Management | Driver profiles, license verification/expiry tracking, shift status. | Hours-of-service compliance alerts and mobile driver app sync. |
| Shipments | Shipment intake, parcel specs, status transitions, manifest references, POD capture. | Barcode/QR scanning, automated label generation. |
| Trips & Dispatch | Trip creation, stop ordering, vehicle and driver assignment, dispatch confirmation. | Dynamic mid-route reassignment and multi-leg trip chaining. |
| Live Tracking | Telemetry endpoint contract, trip position lookup. | High-frequency GPS ingestion, WebSocket live map updates, dynamic ETA recalculation. |
| Route Optimization | Decoupled deterministic solver interface (no AI/ML). | Capacity-constrained shipment consolidation, VRPTW heuristics (nearest-neighbor + 2-opt), OSRM/Google Maps distance matrices. |
| Billing & Finance | Rate cards, shipment charge calculation, invoice generation, payment recording. | Tax rules engine, automated ERP/accounting export. |
| Notifications | Outbound notification records and async dispatch queue integration. | Email, SMS, webhook templates, and escalation rules. |
| Reports & Analytics | Branch KPIs (on-time delivery, vehicle utilization, shipment volume) rendered via Recharts. | Scheduled PDF/CSV exports and executive cross-branch benchmarking. |

## 3. Non-Functional Requirements

- **Branch Isolation**: Branch-scoped users must never view or modify another branch's operational data.
- **Maintainability**: Clear separation of concerns between `frontend/`, `backend/` modular monolith, `database/`, and `workers/`.
- **Performance**: Asynchronous worker execution for optimization, ETA recalculation, notifications, and large exports.
- **Auditability**: Timestamped creation/update audit columns and append-only shipment event history.
- **Deterministic Optimization**: Initial routing and consolidation releases use transparent, repeatable heuristic algorithms — no AI/ML dependencies.
