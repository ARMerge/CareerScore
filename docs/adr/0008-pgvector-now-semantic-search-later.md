# 0008. pgvector enabled now, semantic search later

- Status: Accepted
- Date: 2026-12-07

## Context
The architecture lists pgvector for semantic search. Current matching is keyword and rule based. Semantic search needs an embedding provider, which adds cost and sends text to a third party.

## Decision
- Enable the `vector` extension in the first Alembic migration so the database is ready.
- Do not add embedding columns or an embedding provider until the domain port (ADR 0003) reaches parity.
- Semantic search will be introduced by its own ADR covering provider, cost, privacy, and how it combines with the existing compatibility score.

## Consequences
- No external AI dependency during the migration.
