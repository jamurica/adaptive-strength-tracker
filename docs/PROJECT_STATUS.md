# Project status

Released version 0.1.0 (`dd65503`) · V0.1.1 committed as `f0cbea0` and V0.2a (0.2.0a1) committed after it, both on branch `feat/v0.1.1-v0.2a`, not pushed · Stage 2 independent review not performed · 2026-12-13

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
| V0.1.1 · Independent review | VERIFIED | Read-only review on 2026-12-13: no blockers, 1 should-fix and 7 nits fixed, 1 accepted. See HANDOFF.md. |
| V0.2a · Pure analytics package `ast_app.analytics` | VERIFIED | `tests/test_analytics.py` 29 passed: formulas, confidence limits, required regression, missing and half-step RIR, separation by key, bodyweight, added and assisted loads, matching policy, windows, ties, previous results and import purity |
| V0.2a · Records and strength API | VERIFIED | `tests/test_strength_api.py` 9 passed: regression through the API, edit and delete recomputation, drafts and later workouts ignored, windows, grouping, body-mass dependence, assisted and weighted variants, 404 |
| V0.2a · Records table | VERIFIED | `e2e/records.spec.ts` on desktop and mobile: 100 kg Measured, 119.13 kg Estimated from 95 × 8, 760 kg set volume, excluded sets, per-set estimates, reference date and window, no horizontal page overflow |
| V0.2a · Integrated verification | VERIFIED | On 2026-12-13, after the last code change: 139 pytest passed, Ruff check and format clean, ESLint clean, `tsc --noEmit` clean, 6 Vitest passed, Vite build passed, 8 Playwright passed (body, catalog, records, workout × desktop, mobile; installed Chrome) |
| V0.2a · Independent review | NOT STARTED | The read-only review agent hit the usage limit before producing any findings. Required checks are listed in HANDOFF.md. |
| V0.2b · Charts, muscle map, volume and period comparison | NOT STARTED | See ROADMAP.md |
| V0.3–V1.0 | NOT STARTED | See ROADMAP.md |

CI is configured in the worktree. The checked scenarios and environment details are recorded in [HANDOFF.md](HANDOFF.md).
