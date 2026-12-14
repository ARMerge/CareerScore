# CareerScore — Agent Instructions

Before making any code changes, read the skills in this order:

1. `skills/README.md` — general project rules and 3-layer boundaries (**API**, **Front-End**, **Data**).
2. The general skill for the layer you are touching:
   - `skills/api/SKILL.md` — Python + Django + DRF backend (`apps/api/`)
   - `skills/web/SKILL.md` — React + TypeScript + Vite front-end (root `src/` today, future `apps/web/`)
   - `skills/data/SKILL.md` — Reference datasets, ingestion pipelines, and analytics (future `apps/data/`)
3. Any local feature skill inside the layer directory (for example, `apps/api/skills/vagas-jsearch.md`).

General rules in `skills/` always take precedence over local feature skills.
