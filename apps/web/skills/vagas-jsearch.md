---
name: vagas-jsearch
description: How the real job source (JSearch) is configured, cached and validated. Read when touching /api/vagas, job providers, or the job cache.
scope: apps/web/api/vagas.ts, apps/web/src/services/providers/**, apps/web/src/services/vagasCacheService.ts, apps/web/scripts/validar-jsearch.mjs
---

# Real Jobs via JSearch

CareerScore fetches real jobs from [JSearch](https://www.openwebninja.com/api/jsearch) (OpenWeb Ninja), with `MockJobProvider` always available as a fallback.

> Phase 3 replaces `apps/web/api/vagas.ts` with a FastAPI endpoint and a shared Postgres cache. Until then, this file describes the current behavior.

## Configure the Key

1. Create a free account at openwebninja.com and subscribe to the free **JSearch** plan (no credit card).
2. Copy `apps/web/.env.example` to `apps/web/.env` and set `JSEARCH_API_KEY`.
3. On the host (Vercel), set the same variable in the project settings — never in code.

Never prefix it with `VITE_`, `NEXT_PUBLIC_` or `PUBLIC_`: that would ship the key to the browser.

## Quota

- The free plan has a hard limit (about 200 requests/month — confirm in the dashboard). Disable any automatic upgrade.
- On `429` the app falls back to demo jobs and shows a notice. There is no "pay to continue" logic.

## Cache

- A search runs only when an analysis completes for the first time or the user clicks "Atualizar vagas".
- Results are cached in `localStorage` for 24h per filter combination.
- `/api/vagas` responds with `Cache-Control: s-maxage=86400` for non-empty results so the CDN serves repeats; empty results are `no-store`.

## Hosting

`apps/web/api/vagas.ts` is a Vercel Edge Function (Web standard `Request`/`Response`). The Vercel project's Root Directory must be `apps/web`.

## Validate the Real Payload

Run once, locally, with your own key, to check `src/services/providers/jsearch/types.ts` against reality:

```bash
JSEARCH_API_KEY=your_key node apps/web/scripts/validar-jsearch.mjs "fisioterapeuta"
```

It makes a single call and prints a sanitized field report — never the key or the full payload.
