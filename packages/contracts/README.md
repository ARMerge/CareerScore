# @careerscore/contracts

Shared input/output schemas for the front end, back end and MCP.

- Source of truth: Pydantic models in `apps/api` (ADR 0002).
- This package will hold the generated OpenAPI document, TypeScript types and Zod schemas. Generated files are never edited by hand.
- Created in Phase 2. Until then, the current shapes live in `apps/web/src/types/`.
