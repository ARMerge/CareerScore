# 0001. Monorepo layout and pnpm workspaces

- Status: Accepted
- Date: 2026-12-07

## Context
CareerScore started as a single Vite app at the repository root, with one Vercel Edge function in `api/`. The restructuring separates the front end, back end, shared contracts and MCP so they can evolve and be tested independently.

## Decision
- Layout: `apps/web` (Vite/React/TS), `apps/api` (Python/FastAPI, also hosts MCP), `packages/contracts` (shared schemas), `skills/` (global rules), `apps/*/skills/` (local instructions), `docs/adr/`.
- JavaScript packages use **pnpm workspaces** (`pnpm-workspace.yaml`); the root `package.json` pins `packageManager` and only delegates scripts. npm and yarn lockfiles are not allowed.
- Python uses its own tooling inside `apps/api` (see `skills/api/SKILL.md`) and is not a pnpm workspace member.
- The front end was moved with `git mv` (history preserved); no behavior changed. The Vercel Edge function moved with it to `apps/web/api/` until the FastAPI endpoint replaces it (Phase 3).

## Consequences
- The Vercel project's **Root Directory must be set to `apps/web`** for deployments to keep working.
- Root scripts: `pnpm dev`, `pnpm build`, `pnpm test`, `pnpm lint`, `pnpm typecheck`.
