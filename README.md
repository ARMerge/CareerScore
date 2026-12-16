# CareerScore

Career analysis for candidates: profile score, compatible jobs, ATS analysis, an ATS-optimized résumé and an action plan.

## Repository Layout

```text
apps/
  web/                 Vite + React + TypeScript front end (reference implementation until Phase 6)
    api/               Temporary Vercel Edge function: /api/vagas (JSearch proxy)
    skills/            Front-end feature instructions
  api/                 Python + Django + DRF back end (ADR 0011)
    skills/            Back-end feature instructions
packages/
  contracts/           Shared OpenAPI 3 & generated TypeScript/Zod schemas
skills/                Global rules for AI systems and developers — start here
docs/adr/              Architecture Decision Records
```

The project is migrating to this modular architecture in phases; see the status table in [`skills/README.md`](skills/README.md) and the decisions in [`docs/adr/`](docs/adr/README.md).

## Getting Started

### Front-end (`apps/web`)

Requires Node.js and [pnpm](https://pnpm.io) (npm and yarn are not used).

```bash
pnpm install
pnpm dev
```

| Command | What it does |
|---|---|
| `pnpm dev` | Start the front-end dev server |
| `pnpm test` | Run the test suites |
| `pnpm typecheck` | Type-check all packages |
| `pnpm lint` | Lint all packages |
| `pnpm build` | Production build of the front end |

Real job search needs a JSearch key; see [`apps/web/skills/vagas-jsearch.md`](apps/web/skills/vagas-jsearch.md).

### Back-end (`apps/api`)

Requires Python 3.11+ (see [`apps/api/README.md`](apps/api/README.md) for full setup and REST contract).

```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver 8000
```

## Deployment

The front end and `/api/vagas` deploy on Vercel with the project **Root Directory set to `apps/web`**.

## Contributing (humans and AI)

Read [`skills/README.md`](skills/README.md) first, then the skill for the layer you are changing. `CLAUDE.md`, `GEMINI.md` and `AGENTS.md` all point to the same rules.
