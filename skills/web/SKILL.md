---
name: careerscore-web
description: General rules for the CareerScore front end — UI, state, API consumption, privacy. Read before changing anything in apps/web.
scope: apps/web/**
---

# Front-end Rules (`apps/web`)

Stack: Vite, React, TypeScript, Tailwind CSS, vitest, oxlint. Target additions: TanStack Query and Zod (Phase 6).

## Structure

- `src/pages/` — screens; `src/components/{form,report,ui}/` — UI pieces; `src/hooks/` — React state.
- `src/services/` — pure business logic (no React). `src/types/` — current contracts. `src/data/` — reference data.
- `api/` — temporary Vercel Edge function (`/api/vagas`), replaced by `apps/api` (`GET /api/v1/vagas/`) in Phase 6 integration.

## Rules

1. **Components render; they do not decide.** Scoring, matching, filtering and text generation belong in services (today) or the API (target). A component may format values for display only.
2. **Business rules in `src/services` are the reference implementation** for the Python port (ADR 0003). Any behavior change must update its tests in the same change and be called out in the PR description.
3. **API consumption (from Phase 6):** use TanStack Query hooks wrapping typed clients from `packages/contracts`; validate every response with the generated Zod schema before use. No raw `fetch` in components.
4. **Secrets:** never use `VITE_`, `PUBLIC_` or `NEXT_PUBLIC_` prefixes for keys; the browser never calls a third-party API that needs a key.
5. **Privacy:** résumé and certificate files are parsed in the browser; only extracted text may be sent to the API (ADR 0006). Keep `PrivacyNotice` accurate when this changes.
6. **Storage:** `localStorage` is for anonymous mode and caches only (ADR 0005). Wrap access in a service with try/catch — storage may be unavailable.
7. **Text and accessibility:** UI copy in pt-BR; every input has a label; interactive elements are keyboard reachable.
8. **Tests:** colocate `*.test.ts(x)` next to the code. Services need unit tests; fixtures live in `src/test/fixtures.ts`.

## Commands (from repository root)

- `pnpm dev` — dev server
- `pnpm test` — vitest
- `pnpm typecheck` — `tsc -b`
- `pnpm lint` — oxlint
- `pnpm build` — type-check and production build

## Done When

`pnpm test`, `pnpm typecheck`, `pnpm lint` and `pnpm build` all pass.
