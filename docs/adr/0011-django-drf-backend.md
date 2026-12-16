# 0011. Django and DRF for the back-end API and OpenAPI contracts

- Status: Accepted
- Date: 2026-12-16
- Supersedes: [0002](0002-contracts-pydantic-first.md)

## Context

ADRs 0001–0010 established CareerScore's modular monorepo, contract-driven boundaries, domain parity port, external JWT authentication, anonymous usage mode, browser-only document parsing, ATS résumé semantics, pgvector readiness, and naming conventions, assuming FastAPI + Pydantic + SQLAlchemy + Alembic in `apps/api`.

In parallel, the back-end domain engines (employability score v2, 15-dimension job compatibility, JSearch proxy with 24h DB cache, ATS analyzer, optimized résumé generator/comparator, career suggestions, benchmark, simulator, and external integrations) were implemented in **Django + Django REST Framework (DRF) + `drf-spectacular`**.

Rewriting the entire HTTP/persistence layer to FastAPI/SQLAlchemy solely to match the initial framework assumption would introduce unnecessary churn when Django + DRF satisfies every architectural requirement (OpenAPI 3 contract generation, strict layering, PostgreSQL + pgvector migrations, JWT verification, per-user isolation, and rate limiting).

## Decision

- `apps/api` uses **Python 3.11+, Django, Django REST Framework (DRF), `drf-spectacular`, and Django ORM / Django Migrations**.
- **DRF serializers + `drf-spectacular` OpenAPI 3 schema (`/api/schema/`, exported to `packages/contracts/`) are the single source of truth** for shared API contracts, superseding Pydantic-first contract generation from ADR 0002. Generated TypeScript types and Zod schemas in `packages/contracts` remain read-only build outputs never edited by hand.
- All architectural practices from `main` are preserved and enforced in Django:
  - **Layering:** `views.py` (thin HTTP handlers) + `serializers.py` (contracts) → `use_cases.py` / `services/` (framework-free domain logic) → `repositories.py` (the only layer accessing Django ORM models).
  - **Authentication & isolation (ADR 0004):** External provider JWT verification (`Authorization: Bearer <token>`), never trusting a user ID from request bodies or query parameters; repository methods require `owner_id` and cross-user access returns `404`.
  - **Anonymous mode (ADR 0005):** Stateless analysis and job endpoints stay publicly usable with zero server-side persistence of anonymous user data; anonymous requests are throttled per IP and authenticated requests per user.
  - **Database readiness (ADR 0008):** PostgreSQL `vector` extension enabled via a Django migration (`CREATE EXTENSION IF NOT EXISTS vector` guarded by `connection.vendor == "postgresql"`), keeping SQLite usable for local dev/tests.
  - **Domain parity & naming (ADRs 0003, 0009):** Pure-Python domain services verified against parity fixtures; Portuguese domain names (`camelCase` in JSON contracts, `snake_case` in Python) and English infrastructure code.

## Consequences

- `apps/api` keeps its Django + DRF implementation without losing any security, isolation, layering, or contract-generation guarantees established in ADRs 0001–0010.
- `packages/contracts` generates TypeScript types and Zod schemas from the `drf-spectacular` OpenAPI 3 document (`python manage.py spectacular --format openapi-json --file ../../packages/contracts/openapi.json`).
- If MCP server tools are added in Phase 5, they will invoke the exact same `use_cases.py` / `services/` layer and enforce the same JWT user authentication.
