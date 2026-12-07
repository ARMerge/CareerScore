# 0010. Hosting for API, database and MCP

- Status: Proposed
- Date: 2026-12-07

## Context
The web app and its single Edge function are deployed on Vercel. The target adds FastAPI, PostgreSQL with pgvector, and an MCP server over Streamable HTTP (long-lived connections), for up to 100 users.

## Options
1. Vercel for `apps/web`; a container host (Render, Fly.io or Railway) for `apps/api` + MCP; managed Postgres with pgvector (Neon or Supabase).
2. Everything on one container host plus managed Postgres.
3. Vercel Python functions for the API — weak fit for MCP's long-lived connections.

## Recommendation
Option 1. One API instance is enough for 100 users; the real limit is the JSearch quota, handled by a shared Postgres cache.

## Decision
Pending — to be decided before Phase 3 deploys anything.
