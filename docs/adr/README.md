# Architecture Decision Records

Each ADR records one decision: its context, the choice, and its consequences.
ADRs are never edited to change a decision — write a new ADR that supersedes the old one and update the status of both.

| # | Title | Status |
|---|---|---|
| [0001](0001-monorepo-layout-and-pnpm.md) | Monorepo layout and pnpm workspaces | Accepted |
| [0002](0002-contracts-pydantic-first.md) | Contracts are defined in Pydantic and generated for TypeScript | Superseded by 0011 |
| [0003](0003-domain-logic-port-with-parity.md) | Port domain logic to Python with parity fixtures | Accepted |
| [0004](0004-authentication-external-provider.md) | Authentication through an external identity provider | Accepted (provider pending) |
| [0005](0005-anonymous-use.md) | Anonymous analysis stays available | Accepted |
| [0006](0006-document-parsing-in-browser.md) | Résumés and certificates are parsed in the browser | Accepted |
| [0007](0007-ats-document-is-the-resume.md) | "ATS certificate" means the optimized résumé | Accepted |
| [0008](0008-pgvector-now-semantic-search-later.md) | pgvector enabled now, semantic search later | Accepted |
| [0009](0009-naming-conventions.md) | Portuguese domain names, English infrastructure | Accepted |
| [0010](0010-hosting.md) | Hosting for API, database and MCP | Proposed |
| [0011](0011-django-drf-backend.md) | Django and DRF for the back-end API and OpenAPI contracts | Accepted |

## Template

```markdown
# NNNN. Title

- Status: Proposed | Accepted | Superseded by NNNN
- Date: YYYY-MM-DD

## Context
## Decision
## Consequences
```
