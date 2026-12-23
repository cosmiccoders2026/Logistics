export interface TreeNode {
  name: string;
  path: string;
  type: 'dir' | 'file';
  purpose?: string;
  children?: TreeNode[];
}

export interface BackendModuleSpec {
  name: string;
  prefix: string;
  scope: 'Global' | 'Branch-scoped' | 'Optional' | 'Stateless';
  files: string[];
  responsibility: string;
}

export interface RoleSpec {
  role: string;
  scope: string;
  permissions: string;
}

export interface CommandBlock {
  id: string;
  title: string;
  subtitle: string;
  command: string;
}

export interface DocSpec {
  path: string;
  title: string;
  summary: string;
  highlights: string[];
}

export const PROJECT_TREE: TreeNode[] = [
  {
    name: 'frontend',
    path: 'TransPorter-Pro/frontend',
    type: 'dir',
    purpose: 'Standalone React + Vite + JavaScript + Tailwind SPA consuming /api/v1 via Axios and WebSockets.',
    children: [
      { name: 'public', path: 'TransPorter-Pro/frontend/public', type: 'dir', purpose: 'Static unbundled assets.' },
      {
        name: 'src',
        path: 'TransPorter-Pro/frontend/src',
        type: 'dir',
        children: [
          { name: 'assets', path: 'TransPorter-Pro/frontend/src/assets', type: 'dir', purpose: 'Images, icons, and brand media.' },
          {
            name: 'components',
            path: 'TransPorter-Pro/frontend/src/components',
            type: 'dir',
            purpose: 'Reusable UI primitives organized by category.',
            children: [
              { name: 'common', path: 'TransPorter-Pro/frontend/src/components/common', type: 'dir' },
              { name: 'forms', path: 'TransPorter-Pro/frontend/src/components/forms', type: 'dir' },
              { name: 'tables', path: 'TransPorter-Pro/frontend/src/components/tables', type: 'dir' },
              { name: 'charts', path: 'TransPorter-Pro/frontend/src/components/charts', type: 'dir' },
              { name: 'maps', path: 'TransPorter-Pro/frontend/src/components/maps', type: 'dir' },
            ],
          },
          { name: 'layouts', path: 'TransPorter-Pro/frontend/src/layouts', type: 'dir', purpose: 'Shell layouts for auth, branch console, and admin views.' },
          {
            name: 'pages',
            path: 'TransPorter-Pro/frontend/src/pages',
            type: 'dir',
            purpose: 'Domain pages aligned 1:1 with backend modules.',
            children: [
              { name: 'auth', path: 'TransPorter-Pro/frontend/src/pages/auth', type: 'dir' },
              { name: 'admin', path: 'TransPorter-Pro/frontend/src/pages/admin', type: 'dir' },
              { name: 'branches', path: 'TransPorter-Pro/frontend/src/pages/branches', type: 'dir' },
              { name: 'fleet', path: 'TransPorter-Pro/frontend/src/pages/fleet', type: 'dir' },
              { name: 'drivers', path: 'TransPorter-Pro/frontend/src/pages/drivers', type: 'dir' },
              { name: 'shipments', path: 'TransPorter-Pro/frontend/src/pages/shipments', type: 'dir' },
              { name: 'trips', path: 'TransPorter-Pro/frontend/src/pages/trips', type: 'dir' },
              { name: 'tracking', path: 'TransPorter-Pro/frontend/src/pages/tracking', type: 'dir' },
              { name: 'hubs', path: 'TransPorter-Pro/frontend/src/pages/hubs', type: 'dir' },
              { name: 'billing', path: 'TransPorter-Pro/frontend/src/pages/billing', type: 'dir' },
              { name: 'reports', path: 'TransPorter-Pro/frontend/src/pages/reports', type: 'dir' },
            ],
          },
          { name: 'services/apiClient.js', path: 'TransPorter-Pro/frontend/src/services/apiClient.js', type: 'file', purpose: 'Shared Axios client configured via VITE_API_BASE_URL.' },
          { name: 'hooks', path: 'TransPorter-Pro/frontend/src/hooks', type: 'dir', purpose: 'Reusable React hooks.' },
          { name: 'context', path: 'TransPorter-Pro/frontend/src/context', type: 'dir', purpose: 'Auth and branch selection providers.' },
          { name: 'routes/AppRoutes.jsx', path: 'TransPorter-Pro/frontend/src/routes/AppRoutes.jsx', type: 'file', purpose: 'Top-level React Router registry.' },
          { name: 'utils', path: 'TransPorter-Pro/frontend/src/utils', type: 'dir', purpose: 'Pure UI formatting helpers.' },
          { name: 'styles/index.css', path: 'TransPorter-Pro/frontend/src/styles/index.css', type: 'file', purpose: 'Tailwind v4 global stylesheet.' },
        ],
      },
      { name: 'package.json', path: 'TransPorter-Pro/frontend/package.json', type: 'file' },
      { name: 'vite.config.js', path: 'TransPorter-Pro/frontend/vite.config.js', type: 'file' },
      { name: '.env.example', path: 'TransPorter-Pro/frontend/.env.example', type: 'file' },
    ],
  },
  {
    name: 'backend',
    path: 'TransPorter-Pro/backend',
    type: 'dir',
    purpose: 'FastAPI modular monolith serving all 3 branches with SQLAlchemy, Alembic, Redis, and JWT.',
    children: [
      {
        name: 'app',
        path: 'TransPorter-Pro/backend/app',
        type: 'dir',
        children: [
          {
            name: 'core',
            path: 'TransPorter-Pro/backend/app/core',
            type: 'dir',
            purpose: 'Typed env settings, bcrypt/JWT utilities, RBAC and branch-scope dependencies.',
            children: [
              { name: 'config.py', path: 'TransPorter-Pro/backend/app/core/config.py', type: 'file' },
              { name: 'security.py', path: 'TransPorter-Pro/backend/app/core/security.py', type: 'file' },
              { name: 'dependencies.py', path: 'TransPorter-Pro/backend/app/core/dependencies.py', type: 'file' },
            ],
          },
          {
            name: 'database',
            path: 'TransPorter-Pro/backend/app/database',
            type: 'dir',
            purpose: 'PostgreSQL engine, session factory, declarative Base, and BranchScopedMixin.',
            children: [
              { name: 'connection.py', path: 'TransPorter-Pro/backend/app/database/connection.py', type: 'file' },
              { name: 'base.py', path: 'TransPorter-Pro/backend/app/database/base.py', type: 'file' },
            ],
          },
          { name: 'models', path: 'TransPorter-Pro/backend/app/models', type: 'dir', purpose: 'Shared ORM models discovered by Alembic.' },
          { name: 'schemas', path: 'TransPorter-Pro/backend/app/schemas', type: 'dir', purpose: 'Cross-module Pydantic schemas.' },
          { name: 'api/v1/router.py', path: 'TransPorter-Pro/backend/app/api/v1/router.py', type: 'file', purpose: 'Aggregates all 13 module routers under /api/v1 plus /health.' },
          { name: 'modules', path: 'TransPorter-Pro/backend/app/modules', type: 'dir', purpose: '13 isolated vertical business modules (router, schemas, service, repository).' },
          { name: 'services', path: 'TransPorter-Pro/backend/app/services', type: 'dir', purpose: 'Shared external adapters (routing providers, storage, email).' },
          { name: 'workers/worker.py', path: 'TransPorter-Pro/backend/app/workers/worker.py', type: 'file', purpose: 'Standalone async worker process entrypoint for Redis queues.' },
          { name: 'middleware/branch_context.py', path: 'TransPorter-Pro/backend/app/middleware/branch_context.py', type: 'file', purpose: 'Validates optional X-Branch-ID UUID format header.' },
          { name: 'main.py', path: 'TransPorter-Pro/backend/app/main.py', type: 'file', purpose: 'FastAPI application factory with CORS and versioned routes.' },
        ],
      },
      {
        name: 'alembic',
        path: 'TransPorter-Pro/backend/alembic',
        type: 'dir',
        purpose: 'Database migration environment bound to Settings.DATABASE_URL.',
        children: [
          { name: 'env.py', path: 'TransPorter-Pro/backend/alembic/env.py', type: 'file' },
          { name: 'script.py.mako', path: 'TransPorter-Pro/backend/alembic/script.py.mako', type: 'file' },
          { name: 'versions', path: 'TransPorter-Pro/backend/alembic/versions', type: 'dir' },
        ],
      },
      { name: 'tests/conftest.py', path: 'TransPorter-Pro/backend/tests/conftest.py', type: 'file' },
      { name: 'alembic.ini', path: 'TransPorter-Pro/backend/alembic.ini', type: 'file' },
      { name: 'requirements.txt', path: 'TransPorter-Pro/backend/requirements.txt', type: 'file' },
      { name: '.env.example', path: 'TransPorter-Pro/backend/.env.example', type: 'file' },
    ],
  },
  {
    name: 'database',
    path: 'TransPorter-Pro/database',
    type: 'dir',
    purpose: 'Reference SQL schemas, seed data templates, and database artifacts.',
    children: [
      { name: 'schemas', path: 'TransPorter-Pro/database/schemas', type: 'dir' },
      { name: 'seed_data', path: 'TransPorter-Pro/database/seed_data', type: 'dir' },
      { name: 'documentation', path: 'TransPorter-Pro/database/documentation', type: 'dir' },
    ],
  },
  {
    name: 'docs',
    path: 'TransPorter-Pro/docs',
    type: 'dir',
    purpose: 'System architecture, module matrix, schema design, security, API conventions, and requirements.',
    children: [
      { name: 'architecture/system-architecture.md', path: 'TransPorter-Pro/docs/architecture/system-architecture.md', type: 'file' },
      { name: 'architecture/module-architecture.md', path: 'TransPorter-Pro/docs/architecture/module-architecture.md', type: 'file' },
      { name: 'database-design/database-schema.md', path: 'TransPorter-Pro/docs/database-design/database-schema.md', type: 'file' },
      { name: 'security/security-architecture.md', path: 'TransPorter-Pro/docs/security/security-architecture.md', type: 'file' },
      { name: 'api-documentation/api-conventions.md', path: 'TransPorter-Pro/docs/api-documentation/api-conventions.md', type: 'file' },
      { name: 'requirements/functional-requirements.md', path: 'TransPorter-Pro/docs/requirements/functional-requirements.md', type: 'file' },
    ],
  },
  {
    name: 'infrastructure',
    path: 'TransPorter-Pro/infrastructure',
    type: 'dir',
    purpose: 'Container Dockerfiles and deployment manifests.',
    children: [
      { name: 'docker/Dockerfile.backend', path: 'TransPorter-Pro/infrastructure/docker/Dockerfile.backend', type: 'file' },
      { name: 'docker/Dockerfile.frontend', path: 'TransPorter-Pro/infrastructure/docker/Dockerfile.frontend', type: 'file' },
      { name: 'deployment', path: 'TransPorter-Pro/infrastructure/deployment', type: 'dir' },
    ],
  },
  { name: 'scripts', path: 'TransPorter-Pro/scripts', type: 'dir', purpose: 'Operational and developer automation scripts.' },
  { name: 'docker-compose.yml', path: 'TransPorter-Pro/docker-compose.yml', type: 'file', purpose: 'Runs PostgreSQL 16, Redis 7, backend API, worker, and frontend.' },
  { name: '.gitignore', path: 'TransPorter-Pro/.gitignore', type: 'file' },
  { name: 'README.md', path: 'TransPorter-Pro/README.md', type: 'file', purpose: 'Project overview and independent setup guide.' },
];

export const BACKEND_MODULES: BackendModuleSpec[] = [
  { name: 'auth', prefix: '/api/v1/auth', scope: 'Global', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Credential verification, JWT access/refresh issuance, logout, and token rotation.' },
  { name: 'users', prefix: '/api/v1/users', scope: 'Optional', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'User accounts, RBAC role assignments, and branch memberships.' },
  { name: 'branches', prefix: '/api/v1/branches', scope: 'Global', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Registry and configuration for North, Central, and South branches.' },
  { name: 'hubs', prefix: '/api/v1/hubs', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Sorting hubs, depots, warehouses, and inter-branch transfer points.' },
  { name: 'fleet', prefix: '/api/v1/fleet', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Vehicle registry, weight/volume capacities, maintenance logs, and status.' },
  { name: 'drivers', prefix: '/api/v1/drivers', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Driver profiles, license validity, shifts, and availability.' },
  { name: 'shipments', prefix: '/api/v1/shipments', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Shipment intake, parcel specs, lifecycle transitions, and proof of delivery.' },
  { name: 'trips', prefix: '/api/v1/trips', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Trip assembly, stop sequences, vehicle/driver dispatch, and manifests.' },
  { name: 'tracking', prefix: '/api/v1/tracking', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'GPS telemetry ingestion, live WebSocket streams, and ETA updates.' },
  { name: 'optimization', prefix: '/api/v1/optimization', scope: 'Stateless', files: ['router.py', 'schemas.py', 'service.py', 'engine.py'], responsibility: 'Pure deterministic consolidation and routing heuristics. Zero ORM coupling or AI/ML.' },
  { name: 'billing', prefix: '/api/v1/billing', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Rate cards, invoices, branch cost centers, and payment reconciliation.' },
  { name: 'notifications', prefix: '/api/v1/notifications', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Alert templates, preferences, and async dispatch logs.' },
  { name: 'reports', prefix: '/api/v1/reports', scope: 'Branch-scoped', files: ['router.py', 'schemas.py', 'service.py', 'repository.py'], responsibility: 'Branch KPIs, utilization metrics, and export jobs.' },
];

export const RBAC_ROLES: RoleSpec[] = [
  { role: 'super_admin', scope: 'All 3 branches', permissions: 'Global administration, cross-branch analytics, optional X-Branch-ID filtering.' },
  { role: 'branch_manager', scope: 'Assigned branch', permissions: 'Full operational management inside own branch hubs, fleet, drivers, shipments, trips, and reports.' },
  { role: 'dispatcher', scope: 'Assigned branch', permissions: 'Shipment lifecycle, optimization job submission, trip assembly, dispatch, and live tracking.' },
  { role: 'driver', scope: 'Assigned trips', permissions: 'Read assigned manifests, update delivery milestones, upload POD and GPS coordinates.' },
  { role: 'finance_officer', scope: 'Assigned branch', permissions: 'Rate cards, invoices, payment reconciliation, and financial reporting.' },
  { role: 'auditor', scope: 'Read-only', permissions: 'Audit trail, shipment event logs, compliance exports with zero mutation access.' },
];

export const GENERATED_DOCS: DocSpec[] = [
  {
    path: 'README.md',
    title: 'Project Overview & Setup',
    summary: 'Complete stack summary, directory layout, prerequisites, and independent run commands for Docker, backend, worker, and frontend.',
    highlights: ['Single server covering North, Central, and South branches', 'Environment-only secret configuration', 'Exact venv, Alembic, pytest, and Vite commands'],
  },
  {
    path: 'docs/architecture/system-architecture.md',
    title: 'System Architecture',
    summary: 'Details communication between React SPA, FastAPI modular monolith, PostgreSQL 16, Redis 7, WebSockets, and the standalone async worker.',
    highlights: ['Modular monolith layer responsibilities', 'Redis Pub/Sub fan-out and job queue separation', 'Future-ready GPS, consolidation, and ETA hooks'],
  },
  {
    path: 'docs/architecture/module-architecture.md',
    title: 'Module Architecture',
    summary: 'Defines the vertical slice pattern across all 13 backend domain modules and strict cross-module dependency boundaries.',
    highlights: ['No direct SQLAlchemy queries in routers', 'No cross-module repository imports', 'Pure optimization/engine.py isolated from ORM models'],
  },
  {
    path: 'docs/database-design/database-schema.md',
    title: 'Database Schema Design',
    summary: 'Covers UUID primary keys, UTC audit mixins, branch_id tenant scoping, planned entity groups, and forward-only Alembic migrations.',
    highlights: ['Composite (branch_id, status) indexing strategy', 'Optional PostgreSQL RLS defense-in-depth path', 'Time-ordered gps_telemetry partitioning readiness'],
  },
  {
    path: 'docs/security/security-architecture.md',
    title: 'Security Architecture',
    summary: 'Specifies JWT access/refresh tokens, bcrypt password hashing, 6 baseline RBAC roles, and server-derived branch isolation.',
    highlights: ['Client X-Branch-ID never grants access', 'WebSocket handshake branch scoping', 'Strict CORS allow-list and secret hygiene'],
  },
  {
    path: 'docs/api-documentation/api-conventions.md',
    title: 'API Conventions',
    summary: 'Documents /api/v1/ versioning, resource naming, pagination envelopes, error payloads, and future WebSocket channel paths.',
    highlights: ['Standardized { items, total, page, page_size } responses', 'Predictable HTTP status codes without stack leaks', 'Typed WebSocket event envelopes'],
  },
  {
    path: 'docs/requirements/functional-requirements.md',
    title: 'Functional Requirements',
    summary: 'Separates Phase 1 foundation scope from future GPS, consolidation, ETA, and ERP extensions across every operational domain.',
    highlights: ['Deterministic routing heuristics (no AI/ML)', 'Auditability via append-only shipment_events', 'Clear branch isolation acceptance rules'],
  },
];

export const SETUP_COMMANDS: CommandBlock[] = [
  {
    id: 'infra',
    title: '1. PostgreSQL & Redis (Docker Compose)',
    subtitle: 'Starts isolated database and cache/broker services before launching backend or frontend.',
    command: `cd TransPorter-Pro
export POSTGRES_PASSWORD="choose-a-strong-local-password"
docker compose up -d postgres redis`,
  },
  {
    id: 'backend',
    title: '2. Backend API (FastAPI + Alembic)',
    subtitle: 'Install Python dependencies, configure .env, run migrations, and serve /api/v1 on port 8000.',
    command: `cd TransPorter-Pro/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with DATABASE_URL, REDIS_URL, and JWT_SECRET_KEY
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`,
  },
  {
    id: 'worker',
    title: '3. Async Worker Process',
    subtitle: 'Run in a dedicated terminal for future optimization, ETA recalculation, and notification queues.',
    command: `cd TransPorter-Pro/backend
source .venv/bin/activate
python -m app.workers.worker`,
  },
  {
    id: 'frontend',
    title: '4. Frontend SPA (React + Vite)',
    subtitle: 'Install dependencies, configure API endpoint env vars, and start dev server on port 5173.',
    command: `cd TransPorter-Pro/frontend
npm install
cp .env.example .env
npm run dev`,
  },
];
