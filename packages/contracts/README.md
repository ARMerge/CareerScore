# @careerscore/contracts

Shared input/output schemas for the front end, back end, and MCP.

- Source of truth: DRF serializers published as OpenAPI 3 by `drf-spectacular` in `apps/api` (ADR 0011, superseding ADR 0002).
- Export the OpenAPI 3 document from `apps/api`:
  ```bash
  cd apps/api
  python manage.py spectacular --format openapi-json --file ../../packages/contracts/openapi.json
  ```
- Generated TypeScript types and Zod schemas live in this package and are never edited by hand.
- Until Phase 6 front-end integration lands, `apps/web/src/types/` remains the front-end reference.
