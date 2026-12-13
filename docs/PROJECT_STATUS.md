# Project status

Released version 0.1.0 (`dd65503`) · V0.1.1 verified and reviewed · V0.2a next · 2026-12-13

| State | Meaning |
| --- | --- |
| NOT STARTED | No implementation for the deliverable |
| IN PROGRESS | Work has started and checks are pending |
| IMPLEMENTED | Code is present and awaits verification |
| VERIFIED | The listed checks ran and passed |
| BLOCKED | A stated dependency prevents completion |

| Deliverable | State | Evidence |
| --- | --- | --- |
| Phase 0 · Foundation | VERIFIED | Python 3.13.4, Node 24.23.0, installed dependencies, OpenAPI and migration 0001_v01 verified on 2026-12-04 |
| V0.1 · Catalog, search and administration API | VERIFIED | Starter seed 30 then 0, fuzzy search, aliases, approvals and merge persistence tested |
| V0.1 · Equipment and workout API | VERIFIED | pytest passed lifecycle, data persistence, recorded load semantics and validation |
| V0.1 · Dashboard, history and frontend | VERIFIED | ESLint, TypeScript, Vite and four Vitest tests passed |
| V0.1 · CSV transfer API | VERIFIED | Round-trip, repeat import, spreadsheet text, invalid rows and atomic rollback tested |
| V0.1 · Integrated verification | VERIFIED | 23 pytest, 4 Vitest and 4 Playwright cases passed on 2026-12-04 |
| V0.1.1 · Migration 0002 (upgrade, downgrade, upgrade on V0.1 data) | VERIFIED | `tests/test_migration_0002.py`: 6 passed, including column order after downgrade and refusal of pre-existing foreign-key violations. Rehearsal on the synthetic V0.1 reference database mapped 102 labels across 31 exercises and reported 2. On a scratch database, `alembic upgrade head`, `alembic check` (no drift), `downgrade 0001_v01` and `upgrade head` passed on 2026-12-13. |
| V0.1.1 · Muscle vocabulary, matrix and review | VERIFIED | `tests/test_muscles.py` 18 passed (API, validation, in-place updates, unmapped review including repeated labels, CLI). Catalog E2E assigns and edits muscles. |
| V0.1.1 · Exercise discomfort and RIR in 0.5 steps | VERIFIED | API and database validation in `tests/test_workouts.py` (30 passed, including exact half-step validation), Vitest payload tests, workout E2E (2.5 RIR, discomfort 2, reset on copy, CSV round trip) |
| V0.1.1 · Body measurements | VERIFIED | `tests/test_body_measurements.py` 21 passed (CRUD, one per date, bounds, strict types) and body E2E |
| V0.1.1 · AST CSV v2 export, v1 and v2 import | VERIFIED | `tests/test_transfer.py` 22 passed, including the genuine V0.1 export fixture and ASCII-only numeric cells |
| V0.1.1 · Integrated verification | VERIFIED | On 2026-12-13, on this tree alone: 101 pytest passed, Ruff check and format clean, ESLint clean, `tsc --noEmit` clean, 6 Vitest passed, Vite build passed, 6 Playwright passed (body, catalog, workout × desktop, mobile; installed Chrome) |
| V0.1.1 · Independent review | VERIFIED | Read-only review on 2026-12-13: no blockers, 1 should-fix and 7 nits fixed, 1 accepted. See HANDOFF.md. |
| V0.2a · Personal Record Engine and strength estimation | NOT STARTED | Next stage. Builds on V0.1.1. |
| V0.2b · Charts, muscle map, volume and period comparison | NOT STARTED | See ROADMAP.md |
| V0.3–V1.0 | NOT STARTED | See ROADMAP.md |

CI is configured in the worktree. The checked scenarios and environment details are recorded in [HANDOFF.md](HANDOFF.md).
