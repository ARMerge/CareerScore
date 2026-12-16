# 0005. Anonymous analysis stays available

- Status: Accepted
- Date: 2026-12-07

## Context
Today anyone can go from the landing page to a full report without an account. Requiring login first would change the product experience.

## Decision
- Analysis remains possible without an account; results for anonymous users are not stored on the server and continue to use `localStorage`.
- Logging in enables saving profiles, history and edits on the server. On first login, the app may offer to import the existing `localStorage` history.
- Anonymous requests are rate limited per IP; authenticated requests per user.

## Consequences
- Public endpoints must never return stored user data.
- The JSearch quota must be protected from anonymous abuse (shared server cache + rate limits).
