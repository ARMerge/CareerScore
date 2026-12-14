# CareerScore — AI & Developer Skills Guide

CareerScore is evolving from a coupled browser application into a **three-layer architecture**:

| Layer | Responsibility | Current Location | Skill |
|---|---|---|---|
| **API** | REST endpoints, domain engines, external proxies, persistence | `apps/api/` (Python + Django + DRF) | `skills/api/SKILL.md` |
| **Front-End** | User interface, forms, charts, browser-only PDF/DOCX extraction | Root `src/`, `api/vagas.ts` (legacy; future `apps/web/`) | `skills/web/SKILL.md` |
| **Data** | Reference catalogs, market datasets, ingestion & analytics | Embedded in `apps/api/references/` & `src/data/` (future `apps/data/`) | `skills/data/SKILL.md` |

## Reading Order

1. This file (`skills/README.md`).
2. The layer skill (`skills/api/SKILL.md`, `skills/web/SKILL.md`, or `skills/data/SKILL.md`).
3. Any local feature skill (e.g., `apps/api/skills/vagas-jsearch.md`).

## General Rules

- **Respect layer boundaries:** Never import or couple React UI code into `apps/api/`, and never put secrets or third-party API keys into front-end bundles.
- **General rules beat local rules:** If a local skill conflicts with `skills/README.md` or a layer `SKILL.md`, follow the general rule.
- **Preserve working code during migration:** Do not delete or break the existing root React/Vite app or `api/vagas.ts` while the Django API is under review and integration.
- **Naming convention:** Domain concepts and JSON API payloads follow Portuguese domain terminology matching the existing product (`scoreEmpregabilidade`, `pontuacaoDetalhes`, `vagaRecomendada`, pt-BR user messages). Infrastructure, Django apps, modules, and internal Python code use English (`snake_case`).
- **Privacy first:** Resume and certificate files are parsed in the browser; the API receives extracted text only, never raw uploaded binaries unless explicitly designed otherwise.
- **No secrets in git:** Never commit `.env` files, API keys, or tokens.
- **Always verify with tests:** Any behavioral change must add or update automated tests in the affected layer.

## Skill File Format

Every layer or feature skill should start with YAML frontmatter:

```markdown
---
name: short-kebab-name
description: one-line summary of scope and when to read it
scope: glob patterns it applies to
---
```
