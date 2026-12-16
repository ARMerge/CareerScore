# 0002. Contracts are defined in Pydantic and generated for TypeScript

- Status: Superseded by [0011](0011-django-drf-backend.md)
- Date: 2026-12-07

## Context
The front end (TypeScript), back end (Python) and MCP tools must agree on the same input and output shapes. Today the shapes live only in `apps/web/src/types/*.ts`. Two hand-written copies (TS and Python) would drift.

## Decision
- **Pydantic models in the API are the single source of truth.**
- FastAPI publishes them as OpenAPI; `packages/contracts` holds the OpenAPI document plus **generated** TypeScript types and Zod schemas.
- Generated files are never edited by hand. CI regenerates them and fails if the committed output differs.
- MCP tool inputs/outputs reuse the same Pydantic models.

## Consequences
- Any contract change starts in `apps/api`, then is regenerated for the web app in the same PR.
- Until Phase 2 lands, `apps/web/src/types` remains the reference and is the input for writing the first Pydantic models.
