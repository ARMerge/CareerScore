---
name: careerscore-api
description: General rules for the CareerScore back end and MCP — layering, contracts, persistence, auth, isolation, limits. Read before changing anything in apps/api or packages/contracts.
scope: apps/api/**, packages/contracts/**
---

# Back-end and MCP Rules (`apps/api`)

Stack: Python 3.11+, Django, Django REST Framework (DRF), `drf-spectacular` (OpenAPI 3), `django-cors-headers`, `requests`, PostgreSQL + pgvector (SQLite in local dev/tests). See ADR 0011.

## Layering

```text
views.py (HTTP)  ─┐
mcp/     (tools) ─┼─► use_cases.py / services/ (domain rules) ─► repositories.py (Django ORM) ─► DB
                  └─ serializers.py (OpenAPI contracts)
```

1. **Views and MCP tools are thin:** parse/validate input with a DRF serializer, read the authenticated user from `request.user`, call one use case or domain service, return a serialized response. No business rules and no direct ORM queries (`Model.objects`) in views.
2. **Domain services are framework-free:** core engines (`analyses/services.py`, `candidates/services.py`, `resumes/services.py`, `jobs/services/*`, `integrations/services.py`, `references/services.py`) operate on plain dicts/dataclasses with zero Django ORM imports so they stay fast and unit-testable.
3. **Repositories are the only database access:** `repositories.py` modules (`candidates/repositories.py`, `analyses/repositories.py`, `jobs/repositories.py`) encapsulate all ORM queries. Every repository method on user-owned data requires a non-empty `owner_id` and filters by it.

## Contracts

- DRF serializers + `drf-spectacular` OpenAPI 3 (`/api/schema/`) are the source of truth (ADR 0011). After changing schemas, regenerate `packages/contracts` in the same change.
- JSON payloads preserve Portuguese `camelCase` domain names; internal Python uses English infrastructure names and `snake_case` (ADR 0009).
- Errors use one uniform shape: `{ "erro": "<snake_case_code>", "mensagem": "<pt-BR text>" }` (with optional `detalhes` for validation errors).

## Security and Isolation

- **Auth (ADR 0004):** Verify external provider JWTs (`Authorization: Bearer <token>`) checking signature, issuer, audience, and expiry. Never accept a user id from the request body, query params, or unverified headers.
- **Anonymous mode (ADR 0005):** Stateless analysis and job endpoints stay publicly usable; anonymous results are **never** persisted on the server and public endpoints never return stored user data.
- **Cross-user isolation:** Accessing another user's resource returns **404** (never 403). Every user-owned endpoint requires a cross-user isolation test.
- **Secrets:** Read `DJANGO_SECRET_KEY`, `JSEARCH_API_KEY`, `JWT_SECRET`/`JWT_JWKS_URL`, `DATABASE_URL`, and `CORS_ALLOWED_ORIGINS` from environment variables. Never commit `.env` or log secrets or raw candidate résumé text.
- **Rate limiting:** Throttle per IP for anonymous requests and per user for authenticated requests; protect the JSearch quota with the shared `JobSearchCache` (24h TTL for non-empty real responses only).

## Persistence

- Schema changes only through Django migrations; never edit an already-applied migration.
- Enable PostgreSQL `vector` extension via migration guarded by `connection.vendor == "postgresql"` (ADR 0008).

## Domain Parity & Honesty

- Port and verify domain rules against `apps/web/src/services` with parity fixtures (ADR 0003).
- Never fabricate candidate data in the optimized résumé or career suggestions (ADR 0007).
- Never mix mock demo jobs with real JSearch jobs in the same response.

## Done When

From `apps/api`:
- `python manage.py check` passes with zero issues.
- `python manage.py makemigrations --check --dry-run` confirms no pending model changes.
- `python manage.py migrate` applies cleanly on an empty database.
- `python manage.py spectacular --validate --file /tmp/schema.yml` validates the OpenAPI 3 contract.
- `python manage.py test` passes cleanly offline (external HTTP mocked), including cross-user 404 isolation and parity tests.
