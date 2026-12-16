# CareerScore — AI & Developer Skills Guide

Before making any code changes, read:

1. This file (`skills/README.md`).
2. The general skill for the corresponding area:
   - `skills/web/SKILL.md` — front end (`apps/web`)
   - `skills/api/SKILL.md` — back end and MCP (`apps/api`)
3. The specific skill in `apps/web/skills/` or `apps/api/skills/`, if the task involves a command or feature documented there.

Architectural decisions live in `docs/adr/` (index: `docs/adr/README.md`). Read the ADRs relevant to your change; do not contradict an accepted ADR — propose a new one instead.

## General Rules

- Respect the boundaries between the Front-end (Vite), Back-end (Python + Django + DRF — ADR 0011), contracts (`packages/contracts/`), and MCP (up to 100 users).
- If there is any conflict between a local rule (`apps/*/skills/`) and a general rule (`skills/*/SKILL.md`), the general rule takes precedence.
- Keep changes focused on the requested scope.
- Update relevant tests and validations.
- Do not duplicate general rules in feature-specific skills.
- Do not mix business logic with UI components or direct database access in views/routers.
- Never expose one user's data to another user.
- Never store secrets directly in the code.

## Repository Conventions

- JavaScript/TypeScript uses **pnpm** only (`pnpm install`, `pnpm <script>`, `pnpm dlx`). Never add `package-lock.json` or `yarn.lock`.
- Root commands: `pnpm dev`, `pnpm build`, `pnpm test`, `pnpm lint`, `pnpm typecheck`.
- Domain names are Portuguese; infrastructure code is English (ADR 0009). User-facing text is pt-BR.
- Shared contracts come from DRF serializers via `drf-spectacular` OpenAPI 3 and are generated for TypeScript; generated files are never edited by hand (ADR 0011).

## Migration Status

The project is moving from a browser-only app to the modular architecture in phases (see `docs/adr/0003-domain-logic-port-with-parity.md`):

| Phase | Scope | Status |
|---|---|---|
| 0 | Decisions (ADRs) | Done |
| 1 | Folder structure, skills, pnpm workspaces | Done |
| 2 | Contracts (`packages/contracts`) | In progress (OpenAPI 3 via `drf-spectacular`) |
| 3 | Back-end foundation (`apps/api`) | Done (Django + DRF, JWT auth, repositories, throttling) |
| 4 | Port domain logic to Python with parity fixtures | In progress (engines ported + parity tests) |
| 5 | MCP tools | Not started |
| 6 | Front end consumes the API | Not started |
| 7 | Governance and CI | Not started |

Until Phase 6 completes, the business rules still run in `apps/web/src/services`. They remain the reference implementation: do not change their behavior without updating tests and noting it for the Python port.

## Skill File Format

Every skill file starts with frontmatter stating its scope:

```markdown
---
name: short-kebab-name
description: one line — what it covers and when to read it
scope: paths it applies to
---
```

Instructions must be concise, verifiable, and free of contradictions with the rules above.
