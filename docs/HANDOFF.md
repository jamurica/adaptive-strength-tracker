# Project handoff

## Current state · 2026-12-13

- Release 0.1.0 is committed as `dd65503` on `main`, tracking `origin/main`. The previous handoff still pointed at `fe5a436` with uncommitted V0.1 changes and described workarounds specific to the earlier agent's sandbox. That text is obsolete and has been replaced.
- Earlier stages were implemented by another agent (Codex). Its sessions are unavailable. Its sandbox-specific workarounds (portable Node directory, pytest `--basetemp`, scoped Playwright execution) do not apply to a normal Windows PowerShell checkout and are no longer documented as requirements.
- This session implements two sequential stages, approved by the user: **Stage 1 · V0.1.1** data-model corrections (migration `0002`) and **Stage 2 · V0.2a** Personal Record Engine and strength estimation without charts. One agent works sequentially. Independent read-only reviews follow each stage.
- **Close of session, 2026-12-13:** both stages are implemented and pass every automated check. They are committed separately on the branch `feat/v0.1.1-v0.2a`: Stage 1 as `f0cbea0`, and Stage 2 in the commit after it. `main` still points at `dd65503`. The Stage 1 review was done and its findings were fixed. **The Stage 2 independent review was not performed.** The review agent hit the usage limit before reporting anything, and the user decided not to restart it in this session. See "Stage 2 · Independent review" below. Nothing was pushed or published.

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

## Stage 1 · V0.1.1 · verified, reviewed, committed as `f0cbea0`

Scope delivered: per-exercise discomfort, a 21-entry muscle vocabulary with an exercise–muscle matrix and migrated V0.1 labels, body measurements with a matching policy, RIR in 0.5 steps and AST CSV v2 with v1 import. All schema changes are in migration `0002_v011`, which has a working downgrade. Stage 1 set the versions to 0.1.1 in `pyproject.toml`, `ast_app.__version__` and `frontend/package.json`. Stage 2 later raised them to 0.2.0a1 and 0.2.0-alpha.1.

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

After the fixes: `ruff check` passed, and `pytest` gave 139 passed (Stage 1 and Stage 2 tests together). Before the Stage 1 commit, the Stage 1 tree alone passed 101 pytest, Ruff, ESLint, `tsc`, 6 Vitest, the build and 6 Playwright cases.

### Known limitations after Stage 1

- The frontend states the default 30-day body-mass window. It does not read a changed `AST_BODY_MASS_MAX_AGE_DAYS` from the API.
- Downgrading to V0.1 drops exercise discomfort, body measurements and custom muscle weights, and is refused while half-step RIR values exist. This is by design (DECISIONS 018).
- Muscle assignments are not versioned yet. A model version for weights can be added when V0.2b analytics consume them.

### Commit message for Stage 1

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

## Stage 2 · V0.2a · verified by tests, independent review not performed, committed after `f0cbea0`

Scope delivered:
- the pure calculation package `ast_app.analytics`
- read-only `GET /exercises/{id}/records` and `GET /exercises/{id}/strength`
- a Records page per exercise, opened from the library

No charts and no database migration. Versions are 0.2.0a1 in `pyproject.toml` and `ast_app.__version__`, and 0.2.0-alpha.1 in `frontend/package.json` and the lock file root. Design decisions are DECISIONS 022–028. The rules and the regression are in the METHODOLOGY V0.2a section.

| Area | Files |
| --- | --- |
| Pure package | new `backend/ast_app/analytics/`: `model.py` (versioned `ModelConfig`, `ast-strength-v1`), `observations.py` (comparison key, exclusions, body-mass matching, effective load), `estimation.py` (Epley, Brzycki, ensemble, divergence, confidence), `records.py` (metrics, windows, ties, previous results), `__init__.py` |
| API | new `backend/ast_app/strength.py`; router registered in `main.py` |
| Backend tests | new `tests/test_analytics.py` (29), `tests/test_strength_api.py` (9) |
| Frontend | new `records.tsx` and `e2e/records.spec.ts`; Stage 2 additions to `types.ts`, `messages.ts` (`records`), `navigation.ts` (`links.records`), `app.tsx` (route `#/exercises/{id}/records`), `catalog.tsx` (Records link on library cards), `styles.css` (table, badge and exclusion styles) |
| Docs | METHODOLOGY (V0.2a section replaces the proposal), DECISIONS 022–028, ARCHITECTURE (endpoints, contract, runtime boundary), README (Records step, version), CHANGELOG 0.2.0a1, ROADMAP next step |

### Findings while implementing Stage 2

- On mobile, the wide per-set table inside `<details>` widened the section's grid column: the page was 502 px wide on a 412 px viewport. The E2E overflow check caught it. Fixed with `grid-template-columns: minmax(0, 1fr)`. Table cells no longer wrap; the table scrolls inside its own region, which is keyboard-focusable and labelled.
- Two copy errors were found by screenshot review and fixed:
  - "1 reps" now reads "1 rep".
  - For sets with a recorded load, a missing body mass blocks only relative strength, so those groups now say "no relative strength" instead of mentioning a bodyweight load.
- Exclusion reasons and per-set notes are enums in OpenAPI rather than free strings.

### Verification · 2026-12-13, final state (commands from the repository root)

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 139 passed, 1 HTTPX deprecation warning (analytics 29, strength API 9, workouts 30, transfer 22, body measurements 21, muscles 18, migration 6, catalog 4) |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 33 files already formatted |
| `npm.cmd --prefix frontend run lint` | Passed |
| `npx tsc --noEmit` in `frontend/` | Passed |
| `npm.cmd --prefix frontend run test` | 2 files, 6 tests passed |
| `npm.cmd --prefix frontend run build` | Built (run after the last code change) |
| `npm.cmd --prefix frontend run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 8 passed: body, catalog, records and workout, each on desktop and mobile. This run followed the last code change. Only documentation changed afterwards, so it was not repeated at close. |
| `pip check`; `alembic upgrade head`, `alembic check`, `downgrade 0001_v01`, `upgrade head` on a scratch database | No broken requirements; no drift, ends at `0002_v011 (head)` |
| Screenshots of the Records page (desktop and mobile, temporary spec deleted afterwards) | Measured and Estimated badges are distinct. Values no longer wrap on mobile. |

`alembic check` against a missing default database creates an empty `.ast-local/ast.sqlite3` and reports "not up to date". That happened once in this session, and the empty file was deleted. README now says to run the check after `alembic upgrade head`.

### Stage 2 · Independent review · NOT PERFORMED

The read-only review agent was started after verification and stopped on the usage limit before it reported any finding. The user decided not to restart it in this session. **No independent check of the Stage 2 mathematics has been done.** Only the author's tests cover it. The next session should run a read-only review of `backend/ast_app/analytics/`, `backend/ast_app/strength.py`, both Stage 2 test files, METHODOLOGY V0.2a, DECISIONS 022–028, the ARCHITECTURE records contract and `frontend/src/records.tsx`. It should check:

1. **Formulas:**
   - Epley and Brzycki, and the n = 1 convention.
   - Fractional n from half-step RIR, and the 37 − n domain.
   - Confidence boundaries at n = 10, 10.5, 15 and 15.5.
   - Missing RIR gives no adjusted estimate and never counts as 0.
2. **Arithmetic:**
   - float → `Decimal(str(value))` conversion.
   - Ties decided on unrounded values.
   - ROUND_HALF_UP to 0.01 kg and 0.001 ratio only at the API edge.
3. **Effective load:**
   - Body mass, mass + added and mass − assistance.
   - Assistance ≥ body mass gives no result.
   - Matching boundaries: exactly 30 days, the same day, a measurement after the training date, circumference-only rows.
   - A missing body mass never becomes 0 anywhere, including set and workout volume.
4. **Records:**
   - The window starts at `as_of` − (N−1) days, and later observations are ignored.
   - The record date is the first date that reached the maximum.
   - Ties list every holder.
   - "Previous" is the best value strictly before the record date within the window, and the improvement has the right sign.
   - Rep PR is keyed by recorded weight.
   - Bodyweight-convention omissions.
   - Workout volume is omitted when any set lacks a load.
   - e1RM records come only from normal-confidence estimates.
   - No value leaks between comparison keys.
   - Exclusion counts are never double-counted.
5. **API serialization:**
   - The kind and unit mapping, `newest_first` ordering and the `as_of` default.
   - Window validation (422).
   - 404 for unknown or merged exercises.
   - Only completed workouts of the local user are read.
6. **Tests and docs:**
   - The import-purity test really constrains imports, and no assertion is vacuous.
   - The METHODOLOGY, DECISIONS and ARCHITECTURE text matches the code.

### Known limitations after Stage 2

- The independent Stage 2 review is missing (see above).
- Records are computed on every request over the exercise's full history, with no pagination of per-set estimates. Performance on large histories is unmeasured. Add a cache only after measurement (DECISIONS 013).
- Equipment mechanical ratio is not applied. Per-hand and per-side loads, including relative strength, stay in the logged convention.
- The Records page opens only from the library, not from a workout or history entry. Its formatting is covered by E2E, not Vitest.
- The Records page shows the body-mass window from the API's model. The Body measurements page still states the default 30 days.
- The browser sends its local date as `as_of`. Without `as_of`, the API uses the server's local date.

### Commit message for Stage 2

```
feat: V0.2a personal records and strength estimation

- Add pure analytics package ast_app.analytics (stdlib + domain only):
  comparison key, effective load from body measurements, Epley/Brzycki
  raw and RIR-adjusted e1RM with mean and model divergence, confidence
  limits and versioned ModelConfig (ast-strength-v1)
- Add records with all-time and 30/90/365-day windows, ties, previous
  result and improvement; measured vs estimated in types and API
- Add read-only GET /exercises/{id}/records and /strength
- Add Records page per exercise with Measured/Estimated badges
- Bump versions to 0.2.0a1 / 0.2.0-alpha.1
```

### Commits · 2026-12-13

The user asked for one commit per stage. Both commits are on the branch `feat/v0.1.1-v0.2a`, created from `dd65503`. `main` is unchanged, and nothing was pushed or published.

| Commit | Content | Verified tree |
| --- | --- | --- |
| `f0cbea0` · V0.1.1 | Stage 1 only, versions 0.1.1 | The exact committed tree, tested on its own in a separate copy: 101 pytest, Ruff, ESLint, `tsc`, 6 Vitest, build and 6 Playwright passed |
| Next commit · V0.2a | Stage 2 on top of `f0cbea0`, versions 0.2.0a1 / 0.2.0-alpha.1 | The full working tree from the verification table above |

How the split was made: several files held changes from both stages, because the Stage 1 review fixes landed after Stage 2 work began. So the Stage 1 tree was built as a copy outside the repository:
- the Stage 2-only files were left out;
- the Stage 2 additions in the shared files were removed with exact, checked edits;
- the versions were set to 0.1.1, and the Stage 1 versions of the docs were written.

That copy was tested, staged with `git --work-tree=<copy> add -A` and committed. `git diff HEAD` against the copy was then empty. The working tree in the repository was never modified during the split.

### Next executable step

Run the read-only Stage 2 review with the checklist above and record its findings here. Fix any valid ones and repeat the verification table. Then the user decides whether to merge `feat/v0.1.1-v0.2a` into `main` (a fast-forward). After that, write the V0.2b design note (ROADMAP).

## Environment notes

- Use the commands in README.md from a normal Windows PowerShell at the repository root.
- This machine has no system-wide Node.js. The checks in this session ran with a local Node 24.23.0 that the earlier agent left in the ignored `.tools/` directory. That directory is not a project requirement.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may also warn that it cannot write `.pytest_cache` on this checkout because of directory permissions left by the earlier sandbox. Neither warning affects results.
