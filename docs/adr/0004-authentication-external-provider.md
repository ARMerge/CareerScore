# 0004. Authentication through an external identity provider

- Status: Accepted (provider choice pending)
- Date: 2026-12-07

## Context
There are no users today. The target supports up to 100 users with per-user data isolation, both in the REST API and in MCP. Writing password storage, reset and session handling in-house is security-sensitive code to maintain.

## Decision
- Use an external identity provider that issues standard JWTs (candidates: Supabase Auth, Auth0, Clerk). The final choice is recorded in a follow-up ADR.
- The API only **verifies** tokens (issuer, audience, signature via JWKS, expiry) and maps the subject to an internal `users.id`.
- Every query on user-owned data is filtered by the authenticated user id at the repository layer; routers never accept a user id from the client.
- MCP uses per-user tokens checked the same way.

## Consequences
- Requires tests that prove user A cannot read or change user B's data (expected response: 404, not 403, to avoid revealing existence).
- No passwords are stored by CareerScore.
