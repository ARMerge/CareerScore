---
name: careerscore-api
description: General rules for the CareerScore back end and MCP — layering, contracts, persistence, auth, isolation, limits. Read before changing anything in apps/api or packages/contracts.
scope: apps/api/**, packages/contracts/**
---

# Back-end and MCP Rules (`apps/api`)

Stack: Python, FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, PostgreSQL + pgvector, Python MCP SDK (FastMCP), WeasyPrint or ReportLab for the ATS résumé PDF.

> `apps/api` is scaffolded in Phase 3. Until then these rules define the target and apply to any code added there.

## Layering

```
routers/  (HTTP)  ─┐
mcp/      (tools) ─┼─► services/ (domain rules) ─► repositories/ (SQLAlchemy) ─► PostgreSQL
                   └─ schemas/ (Pydantic contracts)
```

1. **Routers and MCP tools are thin:** parse input, get the current user, call one service, return a schema. No business rules and no database session use in them.
2. **Services hold domain rules** and are framework-free and unit-testable.
3. **Repositories are the only database access.** Every method on user-owned data takes the authenticated user id and filters by it.

## Contracts

- Pydantic models in `schemas/` are the source of truth (ADR 0002). After changing one, regenerate `packages/contracts` in the same change.
- Errors use one shape: `{ "erro": "<code>", "mensagem": "<pt-BR text>" }`.

## Security and Isolation

- Auth: verify provider JWTs (issuer, audience, signature, expiry) — ADR 0004. Never accept a user id from the request body or query.
- Accessing another user's resource returns **404**. Each user-owned endpoint needs a cross-user test.
- Secrets come from environment variables via settings (`pydantic-settings`); never commit them. `.env` is git-ignored.
- Rate limit per user (authenticated) and per IP (anonymous). Protect the JSearch quota with a shared Postgres cache.

## Persistence

- Schema changes only through Alembic migrations; never edit an applied migration.
- SQLAlchemy 2.0 typed style (`Mapped[...]`, `select()`).

## MCP

- Transport: Streamable HTTP, mounted with the API. Tools: `avaliar_perfil_candidato`, `buscar_vagas_compativeis`, `recomendar_atividades`, `gerar_certificado_ats` (ATS-optimized résumé — ADR 0007).
- Each tool authenticates the user, calls the same service as the REST endpoint, and returns a concise result (summary fields, capped list sizes — no raw descriptions or full documents).
- Throttle per user; designed for up to 100 users.

## Domain Port

- Port rules from `apps/web/src/services` module by module with golden fixtures exported from the TypeScript implementation (ADR 0003). A port is done only when the fixtures pass.

## Tooling (from `apps/api`)

- `uv` for environments and dependencies; `ruff` for lint/format; `mypy` for types; `pytest` for tests.

## Done When

ruff, mypy and pytest pass, migrations apply on an empty database, and contracts are regenerated if schemas changed.
