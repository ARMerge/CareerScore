---
name: api-vagas-jsearch
description: Rules for the Django JSearch job search proxy, 24h DB cache repository, quota protection, and mock fallback. Read before touching apps/api/jobs/.
scope: apps/api/jobs/**
---

# Real Jobs via JSearch (`apps/api/jobs`)

Replaces the legacy Vercel Edge function (`apps/web/api/vagas.ts`) with a Django endpoint and shared DB cache.

## Configuration

Set `JSEARCH_API_KEY` in `apps/api/.env` (or host environment). Never log or return the key.

## Endpoint Behavior (`GET /api/v1/vagas/`)

- Upstream URL: `https://api.openwebninja.com/jsearch/search-v2` with header `X-API-Key: <JSEARCH_API_KEY>` and an 8-second timeout.
- Query parameters: `termo`, `area`, `cargo`, `cidade`, `estado`, `pais` (default `Brasil`), `modalidade`, `pagina` (1..5).
- **Do not embed `cidade` or `estado` in the JSearch text query** — pass `country=br` and apply `avaliar_localizacao_vaga` after normalization so remote jobs and medium-sized Brazilian cities are preserved.
- Cap normalized results at 10 items per call.
- Set `Cache-Control: public, s-maxage=86400, stale-while-revalidate=3600` when `len(vagas) > 0`, and `Cache-Control: no-store` when empty.

## Quota Protection & Cache Repository

- All `JobSearchCache` DB operations go through `jobs/repositories.py` (`JobSearchCacheRepository`), injected into `JobAggregatorService` so domain services remain ORM-free.
- Run at most **one** JSearch call per career analysis.
- Cache non-empty real JSearch responses for 24h keyed by normalized filter signature.
- **Never cache** failed requests (`429`, timeout, `502`, `503`) or empty real responses.
- On `429` (`cota_excedida`) or missing key (`chave_ausente`), fall back cleanly to `MockJobProvider` and mark `usouFallback=true` + `statusFonteReal='falhou'`.
