# 0003. Port domain logic to Python with parity fixtures

- Status: Accepted
- Date: 2026-12-07

## Context
All business rules (profile score, 15-dimension job compatibility, job ranking and deduplication, ATS analysis, optimized résumé, career suggestions, benchmark, market pattern) currently run in the browser in TypeScript and are covered by 214 tests. The target architecture puts them in the Python back end. A rewrite risks silently changing scores.

## Decision
- Port one module at a time, in dependency order: normalizers and filters → compatibility dimensions → job recommendation → profile score → ATS analyzer → résumé generator → suggestions, benchmark, market pattern.
- Before porting a module, export **golden fixtures** (input → output JSON) from the existing TypeScript implementation. The Python implementation must reproduce them exactly (or within a documented tolerance for floating point).
- The TypeScript implementation stays in production until the Python one has parity; the front end then switches feature by feature (Phase 6), and the TS code is deleted afterwards.
- Weights and thresholds (e.g. `pesosCompatibilidade`) move as data, not re-typed constants scattered in code.

## Consequences
- Temporary duplication of logic during the migration window, guarded by fixtures.
- Any intentional rule change during the port needs its own ADR or PR note, never a silent fixture update.
