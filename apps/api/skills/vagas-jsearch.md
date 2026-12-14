---
name: api-vagas-jsearch
description: Rules for the Django JSearch job search proxy, 24h DB caching, quota protection, and mock fallback. Read before touching apps/api/jobs/.
scope: apps/api/jobs/**
---

# Real Jobs via JSearch (`apps/api/jobs`)

This skill documents the Django replacement for the legacy Vercel Edge function (`api/vagas.ts`).

## Environment Variable

Set `JSEARCH_API_KEY` in `apps/api/.env` (or the host environment). Never commit the real key and never return it in responses, diagnostics, or logs.

## Endpoint Behavior (`GET /api/v1/vagas/`)

- Upstream URL: `https://api.openwebninja.com/jsearch/search-v2` with header `X-API-Key: <JSEARCH_API_KEY>` and an 8-second timeout.
- Query parameters: `termo`, `area`, `cargo`, `cidade`, `estado`, `pais` (default `Brasil`), `modalidade`, `pagina` (1..5).
- **Do not embed `cidade` or `estado` in the JSearch text query** — doing so drops remote jobs and over-constrains medium-sized Brazilian cities. Instead, pass `country=br` and apply `avaliar_localizacao_vaga` after normalization.
- Limit normalized results to at most 10 items per call.
- Return `Cache-Control: public, s-maxage=86400, stale-while-revalidate=3600` when `len(vagas) > 0`, and `Cache-Control: no-store` when empty.

## Quota Protection & Caching

- Free tier JSearch has a strict monthly request cap (~200 req/month).
- Run at most **one** JSearch call per career analysis.
- Cache non-empty real JSearch responses in `JobSearchCache` for 24 hours keyed by normalized filter signature.
- **Never cache** failed requests (`429`, timeout, `502`, `503`) or empty real responses.
- On `429` (`cota_excedida`) or missing key (`chave_ausente`), the job aggregator falls back cleanly to `MockJobProvider` and marks `usouFallback=true` + `statusFonteReal='falhou'`.
