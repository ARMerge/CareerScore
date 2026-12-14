---
name: careerscore-api
description: Rules and architecture guidelines for the CareerScore Python + Django + DRF backend. Read before modifying anything in apps/api/.
scope: apps/api/**
---

# API Layer Rules (`apps/api`)

Stack: **Python 3.11+**, **Django**, **Django REST Framework (DRF)**, **drf-spectacular** (OpenAPI 3), **django-cors-headers**, **requests**.

## Architecture & Layering

```text
urls.py -> views.py (DRF APIView / ViewSet) -> serializers.py -> services/ (pure domain logic) -> models.py (Django ORM)
```

1. **Thin views / viewsets:** Views parse/validate requests via DRF serializers, invoke domain services or ORM persistence, and serialize responses. Never embed scoring formulas, matching heuristics, or external HTTP calls directly inside views.
2. **Framework-free domain services:** Core engines (employability score v2, ATS analyzer, optimized resume generator/comparator, 15-dimension job compatibility, career suggestions, market patterns) live in `services.py` / `services/` modules and operate on plain dicts/dataclasses so they remain fast and unit-testable without HTTP overhead.
3. **App boundaries inside `apps/api/`:**
   - `config/` — Django settings, root URL routing, WSGI/ASGI.
   - `core/` — Shared enums, text/date normalization helpers, uniform DRF exception handler, health check.
   - `references/` — Read-only domain catalogs (areas, skills, job platforms, study resources, compatibility tiers & weights). Future extraction target for the Data layer.
   - `candidates/` — Candidate profiles/drafts persistence and form validation.
   - `analyses/` — Career analysis pipeline, employability score v2, benchmark, simulator, career exploration suggestions, action-plan progress, and score history.
   - `resumes/` — Heuristic ATS analyzer, optimized ATS resume generator, manual edit persistence, comparator, and validator.
   - `jobs/` — JSearch proxy, 24h DB cache, mock fallback provider, deduplication, 15-dimension compatibility engine, and market pattern aggregation.
   - `integrations/` — Public GitHub profile analyzer and certificate text competency detector.

## API Contract & Conventions

- **URL prefix:** All REST endpoints live under `/api/v1/` with OpenAPI schema at `/api/schema/` and interactive docs at `/api/docs/`.
- **JSON payload parity:** External JSON keys preserve the existing product's Portuguese `camelCase` contract (`scoreEmpregabilidade`, `pontuacaoDetalhes`, `vagaRecomendada`, etc.) so the Front-End can adopt the API without rewriting UI components. Internal Python code uses English `snake_case`.
- **Uniform error envelope:** Every error response uses:
  ```json
  { "erro": "<snake_case_code>", "mensagem": "<pt-BR message>" }
  ```
- **Client scoping:** Until formal authentication is added, endpoints work anonymously and optionally scope persisted resources (`candidates`, `analyses`, `history`) using the `X-Client-Id` header. Never leak records belonging to another `client_id`.

## Domain Parity & Honesty Rules

- **Never fabricate candidate data:** The optimized resume generator and career suggestions must only reformat or highlight data explicitly declared by the candidate, verified via public GitHub repositories with description/language/activity, or detected in certificate text.
- **No silent demo mixing:** Job aggregation never mixes mock demo jobs with real JSearch jobs in the same response. Demo jobs are strictly a fallback when the real source fails or returns empty.
- **Quota safety:** Never cache empty or failed real-job responses for 24h; cache only successful non-empty real results. Never trigger multiple external JSearch calls per analysis.
- **Graceful external failures:** Timeouts, HTTP 429 quota limits, or GitHub rate limits must return structured errors or degrade safely — never crash an analysis with a 500 error.

## Security & Configuration

- Read `DJANGO_SECRET_KEY`, `JSEARCH_API_KEY`, `DATABASE_URL`, and `CORS_ALLOWED_ORIGINS` from environment variables (never hardcoded).
- Keep `DEBUG=False` safe for production; use SQLite by default in local development and support PostgreSQL via `DATABASE_URL`.
- Never log `JSEARCH_API_KEY` or raw private candidate resume text.

## Verification Checklist

Before committing changes in `apps/api/`:
- `python manage.py check` passes with zero issues.
- `python manage.py makemigrations --check --dry-run` confirms no missing migrations.
- `python manage.py test` passes cleanly without requiring live internet access (mock external HTTP calls in tests).
