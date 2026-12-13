# Project handoff

## Current state · 2026-12-13

- Release 0.1.0 is committed as `dd65503` on `main`, tracking `origin/main`. The previous handoff still pointed at `fe5a436` with uncommitted V0.1 changes and described workarounds specific to the earlier agent's sandbox. That text is obsolete and has been replaced.
- Earlier stages were implemented by another agent (Codex). Its sessions are unavailable. Its sandbox-specific workarounds (portable Node directory, pytest `--basetemp`, scoped Playwright execution) do not apply to a normal Windows PowerShell checkout and are no longer documented as requirements.
- This session implements two sequential stages, approved by the user: **Stage 1 · V0.1.1** data-model corrections (migration `0002`) and **Stage 2 · V0.2a** Personal Record Engine and strength estimation without charts. One agent works sequentially. Independent read-only reviews follow each stage.
- **State of this commit:** Stage 1 (V0.1.1) is implemented, verified on this tree alone and independently reviewed. Stage 2 (V0.2a) is next. Nothing was pushed or published.

## Inherited uncommitted V0.2 draft

On 2026-12-13 the worktree contained an interrupted, uncommitted V0.2 draft from 2026-12-04:

| Item | Observed state |
| --- | --- |
| `backend/ast_app/analytics/` | Observation projection, records, Epley/Brzycki estimates, trend baselines and Pydantic response models. It imported `ast_app.schemas`, so it was not independent of the API layer. |
| `tests/test_analytics.py` | 21 cases passed |
| `tests/test_analytics_api.py` | 10 cases failed with 404, because the `/analytics/*` router they target was never implemented. The file also failed `ruff format --check`. |
| `frontend/src/analytics/` | Types, copy and formatters for a broader Analytics view (periods, muscle map, trends). Nothing imported them. |
| Doc edits | ARCHITECTURE, METHODOLOGY, STATUS and ROADMAP described the unimplemented `/analytics/*` API as in progress. |

All 18 draft files were archived before any change to the local, Git-ignored file `.ast-local/preserve-20261213-v02-draft.zip`. This archive exists only on the original checkout. Stage 2 reuses the draft's calculation logic. Period comparison, trend baselines and the muscle map prototype are V0.2b candidates, and that archive is their reference.

## Baseline before changes · 2026-12-13

| Check | Observed result |
| --- | --- |
| Ruff lint | Passed |
| Ruff format check | Failed only for the untracked `tests/test_analytics_api.py` |
| pytest | 44 passed, 10 failed (all in `tests/test_analytics_api.py`, 404 from the missing router) |
| ESLint, `tsc --noEmit`, Vitest | Passed, 4 Vitest cases |
| Alembic | Upgrade to `0001_v01` and `alembic check` reported no drift |

A synthetic V0.1 database and a genuine AST CSV v1 export were generated with the unmodified V0.1 code for migration and import rehearsal (`.ast-local/v01-reference-20261213.*`, ignored by Git).

## Stage 1 · V0.1.1 · verified and reviewed

Scope delivered: per-exercise discomfort, a 21-entry muscle vocabulary with an exercise–muscle matrix and migrated V0.1 labels, body measurements with a matching policy, RIR in 0.5 steps and AST CSV v2 with v1 import. All schema changes are in migration `0002_v011`, which has a working downgrade. Versions are 0.1.1 in `pyproject.toml`, `ast_app.__version__` and `frontend/package.json`.

| Area | Files |
| --- | --- |
| Migration and engine | `backend/migrations/versions/0002_v011_data_model_corrections.py`, `backend/migrations/env.py`, `backend/ast_app/database.py` |
| Backend | `models.py`, `schemas.py`, `domain.py`, new `muscles.py` and `body.py`, `catalog.py`, `workouts.py`, `transfer.py`, `seed.py`, `config.py`, `main.py`, `data/exercises/starter.json` (labels → slugs) |
| Backend tests | new `test_migration_0002.py`, `test_muscles.py`, `test_body_measurements.py`; extended `test_transfer.py` (with the genuine V0.1 export as a string fixture), `test_workouts.py`, `test_catalog.py` |
| Frontend | `types.ts`, `messages.ts`, `workout.tsx`, `workout-draft.ts`, `history.tsx`, `catalog.tsx`, new `muscle-draft.ts` and `body.tsx`, `app.tsx`, `navigation.ts`, `styles.css`; Vitest and E2E specs incl. new `e2e/body.spec.ts` |
| Docs | DATA_DICTIONARY, ARCHITECTURE, METHODOLOGY (draft text reverted, V0.1.1 notes), SOURCES (free-exercise-db review), DECISIONS 014–021, ROADMAP (V0.1.1, V0.2a, V0.2b), README, CHANGELOG 0.1.1 |

### Findings while implementing

- **Foreign-key cascade during SQLite batch migrations.** A rehearsal rebuilt `workout_exercises` with `PRAGMA foreign_keys=ON`, and all 10 child sets were deleted. Migrations now run with enforcement off and end with `PRAGMA foreign_key_check` (DECISIONS 017). Migration 0002 refuses to run if enforcement is on. `test_migration_refuses_to_rebuild_tables_with_foreign_keys_enforced` covers this.
- **Downgrade changed label case.** The first downgrade restored `quadriceps` as `Quadriceps`. `exercise_muscles.source_label` now keeps the V0.1 spelling, and the downgrade test compares every V0.1 table and its named constraints and indexes exactly.
- The cached Playwright Chromium (build 1228) does not match the installed Playwright, which expects 1255. E2E ran with the installed Chrome (`$env:AST_E2E_BROWSER_CHANNEL='chrome'`), as README describes. `npx playwright install chromium` is the alternative.

### Verification · 2026-12-13 (commands from the repository root)

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pip check` | No broken requirements |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | Passed / 25 files formatted |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 90 passed, 1 HTTPX deprecation warning |
| `alembic upgrade head`, `alembic check`, `alembic downgrade 0001_v01`, `alembic upgrade head` on a scratch database | No drift, ends at `0002_v011 (head)` |
| `alembic upgrade head` and `python -m ast_app.muscles` on a copy of the V0.1 reference database | 102 labels mapped across 31 exercises. 2 labels reported (`Serratus anterior` unrecognized, `Shoulders` ambiguous) and listed by the review command. |
| `npm.cmd --prefix frontend run lint` / `run test` / `run build` | Passed / 6 passed / built |
| `npm.cmd --prefix frontend run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 6 passed (body, catalog, workout × desktop, mobile) |

### Independent review · 2026-12-13

A read-only review agent (no edits) checked migration integrity, validation, transactionality and doc consistency against copies of the V0.1 reference database. It found no blockers.
- **Confirmed:**
  - After upgrade and downgrade, all 11 tables have identical values and identical `typeof` storage types.
  - The upgraded schema matches `create_all`, and `alembic check` is clean.
  - Injected failures in the upgrade, the downgrade and `foreign_key_check` left schema, data and revision unchanged.
  - The RIR CHECK rejects 1e-300 and 4.999999999999999.
  - Muscle, discomfort and body-measurement validation returns 422 with nothing written.
  - A failed multi-workout CSV import rolls back fully.
- **Not covered:** the agent could not run the frontend type check, because Node is not on PATH. The build in this session runs `tsc --noEmit`.

| # | Finding | Severity | Resolution |
| --- | --- | --- | --- |
| 1 | Pydantic `multiple_of=0.5` tolerates rounding error, so RIR 2.0000000001 or 1e-10 passed the API and failed the database CHECK with 409. In a CSV import it gave 409 with no line number. | Should fix | Fixed. `schemas.Rir` uses an exact validator: twice the value must be a whole number. New API cases (2.0000000001, 1e-10, 7.4999999999) and CSV cases return 422. |
| 2 | The downgrade put `primary_muscles` and `secondary_muscles` last in `exercises`. | Nit | Fixed with `partial_reordering` over the full V0.1 column order. The round-trip test now compares the column order of every V0.1 table; it failed before the fix and passes after. |
| 3 | After a muscle edit, the downgrade can reorder labels and does not restore dismissed labels. | Nit | Documented in ARCHITECTURE, Migrations. An edited list has no defined V0.1 order. |
| 4 | A foreign-key violation that existed before migrating was reported as caused by the migration. | Nit | Fixed. `env.py` checks before migrating and refuses with its own message. New test with an orphaned alias: the revision and data are unchanged. |
| 5 | A label stored twice could not be dismissed one copy at a time, and the UI keys collided. | Nit | Fixed. References to keep are counted, and list keys include the position. New test. |
| 6 | CSV v1 RIR accepted Unicode digits. | Nit | Fixed more broadly. Every numeric CSV cell must use ASCII notation, because `int()`/`float()` also accept padding, `1_0` and `nan`. Six new import cases. |
| 7 | The discomfort note in history used the canonical name, which changes after a merge. | Nit | Fixed. It now uses the recorded `original_name`. |
| 8 | A model comment omitted the `reason` key. | Nit | Fixed. |
| 9 | `body_mass_max_age_days` has no consumer until Stage 2. | Nit | Accepted. The policy is a Stage 1 requirement, and Stage 2 consumes it. |

After the fixes, on this tree alone: `pytest` 101 passed, Ruff check and format clean, ESLint and `tsc --noEmit` clean, 6 Vitest passed, the Vite build passed and 6 Playwright cases passed (body, catalog, workout × desktop, mobile; installed Chrome).

### Known limitations after Stage 1

- The frontend states the default 30-day body-mass window. It does not read a changed `AST_BODY_MASS_MAX_AGE_DAYS` from the API.
- Downgrading to V0.1 drops exercise discomfort, body measurements and custom muscle weights, and is refused while half-step RIR values exist. This is by design (DECISIONS 018).
- Muscle assignments are not versioned yet. A model version for weights can be added when V0.2b analytics consume them.

### Suggested commit message for Stage 1

```
feat: V0.1.1 data-model corrections (migration 0002)

- Add muscle vocabulary and exercise-muscle matrix; migrate V0.1 labels,
  keep and report unmappable ones (python -m ast_app.muscles)
- Add per-exercise discomfort (0-5, nullable) and RIR in 0.5 steps
- Add body measurements with CRUD API, UI and matching policy
- Export AST CSV v2; import v1 and v2
- Run SQLite migrations with FK enforcement off plus foreign_key_check
  before and after; keep the V0.1 column order on downgrade
- Validate RIR half steps exactly and CSV numbers as ASCII
- Remove the archived, unfinished V0.2 analytics draft
```

## Stage 2 · V0.2a · next

Plan:
- a pure package `backend/ast_app/analytics/` with a versioned `ModelConfig`, covering observations, body-mass matching, effective load, Epley/Brzycki estimation, and records with windows, ties and previous results
- read-only `GET /exercises/{id}/records` and `GET /exercises/{id}/strength` in `backend/ast_app/strength.py`
- a Records table per exercise in the frontend

Next executable step: implement the pure package with its unit tests, including the required 80×9 / 95×8 / 100×1 regression, then the API, then the table. Then run an independent read-only review focused on mathematical correctness.

## Environment notes

- Use the commands in README.md from a normal Windows PowerShell at the repository root.
- This machine has no system-wide Node.js. The checks in this session ran with a local Node 24.23.0 that the earlier agent left in the ignored `.tools/` directory. That directory is not a project requirement.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may also warn that it cannot write `.pytest_cache` on this checkout because of directory permissions left by the earlier sandbox. Neither warning affects results.
