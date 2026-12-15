# Project status

Released version 0.1.0 (`dd65503`) · V0.1.1 (`f0cbea0`), V0.2a (0.2.0a1, `25063b3`) and the V0.2a review fixes (`cb5de29`) are on `main`, which tracks `origin/main` (observed 2026-12-14) · V0.2b (0.2.0a2) implemented and verified, merged locally into `main` by fast-forward at the user's request on 2026-12-15, independent review pending, not pushed · 2026-12-15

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
| V0.2a · Pure analytics package `ast_app.analytics` | VERIFIED | `tests/test_analytics.py` 37 passed: formulas, the n = 1 convention at RIR 0.5, confidence limits, required regression, missing and half-step RIR, per-set notes matching group counts, zero recorded load, separation by key, bodyweight, added and assisted loads, body-mass-only marking, matching policy, windows, ties, previous results and import purity |
| V0.2a · Records and strength API | VERIFIED | `tests/test_strength_api.py` 14 passed: regression through the API, recomputation after edits of weight, date, status and convention and after deletion, drafts and later workouts ignored, 30/90/365-day windows, grouping, body-mass dependence and marking, improvement from rounded values, merged exercise 404 with history moved to the target, assisted and weighted variants |
| V0.2a · Records table | VERIFIED | `e2e/records.spec.ts`, 2 tests on desktop and mobile: 100 kg Measured, 119.13 kg Estimated from 95 × 8, 760 kg set volume, excluded sets, per-set estimates, reference date and window, no horizontal page overflow; a weighted record marked "Body mass only: 80 kg → 83 kg". Vitest `records-format.test.ts` covers the labels and missing-estimate reasons. |
| V0.2a · Body measurement CSV (AST body CSV v1) | VERIFIED | `tests/test_body_transfer.py` 12 passed: round trip, repeat import, empty export, invalid rows rejected with nothing written, date conflict 409, header and media checks. `e2e/body.spec.ts` exports, deletes and re-imports a measurement on desktop and mobile. |
| V0.2a · Integrated verification | VERIFIED | On 2026-12-13, after the review fixes: 164 pytest passed, Ruff check and format clean, `pip check` clean, Alembic upgrade, check, downgrade and upgrade on a scratch database clean, ESLint clean, `tsc --noEmit` clean, 9 Vitest passed, Vite build passed, 10 Playwright passed (body, catalog, 2 records tests and workout, each on desktop and mobile; installed Chrome) |
| V0.2a · Independent review | VERIFIED | Read-only review on 2026-12-13: no blockers, 2 should-fix methodology findings and 9 nits, all accepted. Finding 1 was fixed with option (a), body-mass-only marking (DECISIONS 030). Finding 2 was closed by the user's decision to keep `ast-strength-v1` (DECISIONS 029). All 9 nits were fixed, and the body-measurement CSV was added (DECISIONS 031). See HANDOFF.md. |
| V0.2b · Strength charts, muscle volume, period comparison and dashboard indicators | VERIFIED | Plan approved on 2026-12-14 with three user changes: [plans/V0.2b.md](plans/V0.2b.md). Final verification on 2026-12-15: 203 pytest, Ruff, `pip check`, Alembic on a scratch database, ESLint, `tsc`, 21 Vitest, build without chunk warning, 16 Playwright, screenshots and a keyboard probe, endpoint timing on 10,400 synthetic sets (all under 1 s, no cache). Independent review pending; checklist in HANDOFF.md, "Stage 3 · V0.2b". |
| V0.2b · Pure package (session bests, muscle volume, periods, overview) | VERIFIED | `tests/test_training_analytics.py` 30 passed on 2026-12-14. It covers the regression session, failed sets counted in volume but never as session bests, week boundaries, unassigned exercises, volume load per key and never summed, insufficient data, per-week normalization and the overview. The import purity test covers the new modules. |
| V0.2b · Read-only API (`training.py`, `observation_store.py`) | VERIFIED | `tests/test_training_api.py` 9 passed on 2026-12-14: four endpoints, rounding, 404 and 422, drafts ignored, recomputation after a set edit, a muscle-assignment change and a new body measurement. After the loader moved from `strength.py`, the 51 existing analytics and strength tests still pass. Full suite: 203 passed. Ruff check and format clean. |
| V0.2b · Strength chart page (Recharts, `progress.tsx`) | VERIFIED | 2026-12-15 with Node.js 24.24.0 installed normally: 16 Vitest passed (7 new in `analytics-format.test.ts`), ESLint and `tsc --noEmit` clean, `e2e/analytics.spec.ts` strength chart test passed on desktop and mobile. See HANDOFF.md, "Checkpoint 1". |
| V0.2b · Muscle volume and period comparison pages, dashboard section | VERIFIED | 2026-12-15: 21 Vitest passed, ESLint and `tsc` clean, whole Playwright suite 16 passed, including the comparison (counts, `n`, insufficient data) and muscle volume tests on desktop and mobile. See HANDOFF.md, "Checkpoint 2". |
| V0.2b · Docs and versions | VERIFIED | METHODOLOGY V0.2b section, DECISIONS 032–038, the plan file, ARCHITECTURE (endpoints, contracts, `observation_store`, frontend pages), SOURCES (Recharts licenses, WCAG 1.4.1), ROADMAP (V0.2c, deferred items), README (new pages, normally installed Node.js), CHANGELOG 0.2.0a2. Versions 0.2.0a2 and 0.2.0-alpha.2. |
| Multi-user readiness audit (owner scoping, no login) | IMPLEMENTED | Read-only audit on 2026-12-15. The rule is in AGENTS.md and DECISIONS 039, and the requirement and open decisions in PROJECT_SPEC and ROADMAP V0.6. 9 gaps are listed in HANDOFF.md, "Multi-user readiness audit". None is fixed, pending the user's decision. Only docs changed, so no checks ran. |
| V0.2c · Accessible SVG muscle map | NOT STARTED | Split out of V0.2b at the user's request. See ROADMAP.md |
| V0.3–V1.0 | NOT STARTED | See ROADMAP.md |

CI is configured in the worktree. The checked scenarios and environment details are recorded in [HANDOFF.md](HANDOFF.md).
