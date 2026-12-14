---
name: careerscore-web
description: Rules for the CareerScore Front-End layer (React + TypeScript + Vite) and its future migration to consume the Django API.
scope: src/**, api/**, index.html, vite.config.ts, apps/web/**
---

# Front-End Layer Rules

Stack: **React 19**, **TypeScript**, **Vite**, **Tailwind CSS**, **Vitest**, **Oxlint**.

## Current State & Migration Boundary

- The existing coupled application at the repository root (`src/`, `api/vagas.ts`, `package.json`) is the **reference implementation** while `apps/api/` is being built and reviewed.
- Do not break or delete root front-end files until the Django API contract is approved and front-end integration is explicitly requested.
- Future front-end extraction will move UI code to `apps/web/` and replace `src/services/*` calls with typed HTTP clients consuming `apps/api` (`/api/v1/`).

## Rules

1. **Components render; business logic belongs in the API:** Avoid adding new scoring, matching, or job-aggregation rules inside React components.
2. **Browser-side document parsing:** PDF (`pdfjs-dist`) and DOCX (`mammoth`) text extraction remain in the browser for privacy; send only extracted plain text to `/api/v1/analises/` and `/api/v1/curriculo/ats/`.
3. **Secrets:** Never expose third-party API keys via `VITE_*` variables.
4. **Copy & Accessibility:** Keep user-facing text in pt-BR, ensure form inputs have explicit labels, and preserve keyboard navigation.
