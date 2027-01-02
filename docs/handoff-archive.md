# Handoff archive

Finished stages, moved from [HANDOFF.md](HANDOFF.md) on 2026-12-24 word for word. Each section describes the state on its own date, so "current", "next step" and "pending" below are historical. The current state, open issues and the next step are only in [HANDOFF.md](HANDOFF.md). When a stage is finished, move its section to the end of this file unchanged.

## Current state · 2026-12-13

- Release 0.1.0 is committed as `dd65503` on `main`, tracking `origin/main`. The previous handoff still pointed at `fe5a436` with uncommitted V0.1 changes and described workarounds specific to the earlier agent's sandbox. That text is obsolete and has been replaced.
- Earlier stages were implemented by another agent (Codex). Its sessions are unavailable. Its sandbox-specific workarounds (portable Node directory, pytest `--basetemp`, scoped Playwright execution) do not apply to a normal Windows PowerShell checkout and are no longer documented as requirements.
- This session implements two sequential stages, approved by the user: **Stage 1 · V0.1.1** data-model corrections (migration `0002`) and **Stage 2 · V0.2a** Personal Record Engine and strength estimation without charts. One agent works sequentially. Independent read-only reviews follow each stage.
- **Close of session, 2026-12-13:** both stages are implemented and pass every automated check. They are committed separately on the branch `feat/v0.1.1-v0.2a`: Stage 1 as `f0cbea0`, and Stage 2 in the commit after it. `main` still points at `dd65503`. The Stage 1 review was done and its findings were fixed. **The Stage 2 independent review was not performed.** The review agent hit the usage limit before reporting anything, and the user decided not to restart it in this session. See "Stage 2 · Independent review" below. Nothing was pushed or published.
- **Stage 2 review, 2026-12-13 (later session):** a separate read-only session reviewed `dd65503..25063b3`. It found no blockers, 2 should-fix methodology findings and 9 nits. The user accepted all 11 and chose option (a) for finding 1. None is fixed yet. See "Stage 2 · Independent review" below.
- **Review fixes, 2026-12-13:** the user closed finding 2 by keeping `ast-strength-v1` (DECISIONS 029). The user asked for finding 1 option (a), every nit, a separate body-measurement CSV export and import, the missing tests, full verification including the frontend, and one commit on `feat/v0.1.1-v0.2a` without merging to `main`. All of it is done and verified. See "Stage 2 · Review fixes" below. At that time `main` still pointed at `dd65503` and nothing was pushed.
- **Merged, observed 2026-12-14:** `main` is at `cb5de29` (the V0.2a review fixes) and tracks `origin/main`, so the user merged and pushed V0.1.1 and V0.2a. Statements below that say "not merged" describe the state on 2026-12-13.
- **V0.2b, 2026-12-14:** in progress on branch `feat/v0.2b`, created from `cb5de29`. See "Stage 3 · V0.2b" below.
- **V0.2b, 2026-12-15:** implemented and verified on `feat/v0.2b` (backend, frontend, docs, versions 0.2.0a2 / 0.2.0-alpha.2). Not merged, not pushed. The independent review is pending; its checklist is under "Stage 3 · V0.2b".
- **Multi-user readiness audit, 2026-12-15:** read-only audit of owner scoping, with no code changed. The rule went into AGENTS.md and DECISIONS 039, and the requirement and open decisions into PROJECT_SPEC and ROADMAP V0.6. These doc edits are committed on `feat/v0.2b`. See "Multi-user readiness audit" below.
- **Merge, 2026-12-15 (user decision):** the user asked to merge `feat/v0.2b` into `main` without waiting for the independent V0.2b review. The merge is a local fast-forward from `cb5de29`. Nothing was pushed. The review checklist under "Stage 3 · V0.2b" still applies. Its scope is now `cb5de29..main`, and findings are fixed on a new branch.
- **V0.2b review and fixes, 2026-12-15:** a read-only review of `cb5de29..main` found no P1, 2 P2 and 6 P3 findings. The user accepted all of them and chose option (a) for P2-2. All 8 are fixed and verified on `fix/v0.2b-review` (rules `ast-training-v2`, DECISIONS 040). At the user's request they are committed there, merged into `main` by fast-forward and pushed, and the branch is deleted. One known P3 issue remains: E2E tests are not isolated under `--repeat-each`. See "Stage 3 · V0.2b · Independent review and fixes".

- **Owner scoping and demo material, 2026-12-20:** done and verified on `chore/owner-scoping-and-demo`, created from `5d2af48`. Two commits. Later observed on `main` and `origin/main` (`08d42f8`), so the user merged and pushed them. See "Maintenance · owner scoping and demo material" below.
- **V0.2c, 2026-12-20:** implemented and verified on `feat/v0.2c-muscle-map`, created from `08d42f8`. Not merged, not pushed, no independent review yet. See "Stage 4 · V0.2c" below.
- **V0.2c review and fixes, 2026-12-21:** verified on `feat/v0.2c-muscle-map`, then fast-forwarded into `main` and pushed at the user's request (see "Integration" under "Stage 4 · V0.2c · review and fixes"), after a system crash on 2026-12-20 that damaged nothing. The first backup is made and checked, and the weekly backup task is registered and ran once with result 0. The user accepted all review findings (P2-1, P3-1 to P3-3, equal-threshold legend) and asked for a richer demo, a backup script and a working database. See "Stage 4 · V0.2c · review and fixes" below.
- **Starter catalog additions, 2026-12-21:** 26 exercises authored for AST appended to the starter catalog (30 → 56) and verified on `feat/starter-catalog-additions`, created from `8ff8274`. The working database was backed up and seeded with them, and the user's corrections were applied to both. Fast-forwarded into `main` and pushed at the user's request; the branch is deleted. See "Maintenance · starter catalog additions" below.
- **V0.3, 2026-12-21:** implemented and verified on `feat/v0.3-progression` from `57bea76` (0.3.0a1, checkpoints 0–5 committed). Reviewed read-only (no P1, 1 P2, 5 P3, all accepted); fixes verified on 2026-12-22, then merged into `main` by fast-forward and pushed at the user's request. See "Stage 5 · V0.3" and "Stage 5 · V0.3 · review and fixes" below.
- **V0.3.1, 2026-12-22:** in progress on `feat/v0.3.1-quick-entry` from `020c389`. Personal repetition ranges are set in the working database. See "Stage 6 · V0.3.1" below.
- **E2E temporary folders (known P3), 2026-12-22:** fixed and verified on `fix/e2e-temp-cleanup` from `07c2b30`, in an unattended session. Merged into `main` by fast-forward and pushed on 2026-12-23 at the user's request. See "Maintenance · E2E and screenshot server folders (known P3)" below.
- **User guide, 2026-12-22:** written and checked on `docs/user-guide` from `07c2b30`, in an unattended session. README section shortened, rebased, merged into `main` by fast-forward and pushed on 2026-12-23 at the user's request. See "Documentation · user guide" and "Integration of the unattended session's branches" below.
- **V0.4 plan draft, 2026-12-22 (unattended session):** `plans/V0.4-draft.md` (now [plans/V0.4.md](plans/V0.4.md)) on `docs/v0.4-plan-draft` from `07c2b30`. Documentation only, awaiting the user's decisions D1–D17. Rebased onto `main` and pushed to `origin` for review on 2026-12-23 at the user's request; not merged. See "V0.4 · plan draft" below.
- **V0.4 decisions and checkpoint 1, 2026-12-23:** the user decided D1–D17 (D4, D5 and D7 changed). Branch `feat/v0.4-goal-forecasting` from `1385f67`: the plan as [plans/V0.4.md](plans/V0.4.md) and the research replay of checkpoint 1, verified (676 pytest, Ruff). Research only; its proposal awaits the user's acceptance before any product code. Not merged, not pushed. See "V0.4 · decisions and checkpoint 1" below.
- **V0.4 implementation, 2026-12-23:** the user accepted P1–P7, D18, P5 per horizon and two additions, and asked for checkpoints 2–5 on `feat/v0.4-goal-forecasting`, one commit each, without merge or push. The working database is not touched, and migration 0005 is applied to it only after the merge and at the user's request. Checkpoints 2–5 are done and verified, with a review checklist at the end of "V0.4 · implementation (checkpoints 2–5)" below. Not merged, not pushed, migration 0005 not applied to the working database.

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

## Stage 2 · V0.2a · committed as `25063b3`, reviewed, review findings fixed in the commit after it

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

### Stage 2 · Independent review · 2026-12-13

A separate read-only session (Claude, no edits to the repository) reviewed `dd65503..25063b3`.
- **Reviewed against:** METHODOLOGY, DECISIONS 014–028, the ARCHITECTURE contract and the checklist written at the close of the implementation session (formulas, arithmetic, effective load, records, API serialization, tests and docs).
- **Also re-checked:** migration 0002 and AST CSV v1 and v2 import.
- **Outcome:** no blockers. The user accepted all 11 findings on 2026-12-13 and chose option (a) for finding 1. All 11 are now resolved: finding 2 by a user decision, the others by fixes. See "Stage 2 · Review fixes" below.

| Check | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 139 passed, 1 HTTPX deprecation warning |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 33 files already formatted |
| Ad-hoc probe of `ast_app.analytics` with synthetic sets (temporary script, not kept) | Values quoted in the findings below |
| Ad-hoc API probe on a temporary database (not kept) | After a merge, the source exercise returns 404 and the target's records include the source's sets. `window=365` with `as_of` 2027-11-20 gives `window_start` 2026-11-21. |
| `git status` afterwards | Clean |

**Not covered:**
- The frontend checks were not run (ESLint, `tsc`, Vitest, Playwright).
- Migration 0002 was not rehearsed again by hand on the V0.1 reference database. The review relied on `tests/test_migration_0002.py` and the Stage 1 review.

**Confirmed:**
- **Migration 0002:**
  - Every V0.1 muscle label survives. It becomes either an `exercise_muscles` row with `source_label` or an entry in `unmapped_muscle_labels` with its role and position.
  - Nothing is guessed: `shoulders` is reported as ambiguous.
  - The downgrade restores values, named constraints and column order. It refuses half-step RIR.
  - Row counts and foreign keys are checked.
- **CSV import:**
  - The version (v1 or v2) is detected from the exact header and checked on every row.
  - v1 accepts only whole RIR, and every numeric cell must use ASCII notation.
  - Existing workout IDs are skipped.
- **Required regression:**
  - 80×9 → 103.43 (Epley 104.00, Brzycki 102.86).
  - 95×8 → 119.13 (Epley 120.33, Brzycki 117.93, divergence 2.40).
  - 100×1 → 100.
  - Weight and single records are 100 kg, set volume 760 and workout volume 1580. The warm-up and the failed 105 kg attempt change nothing.
- **RIR:** missing RIR gives no adjusted estimate and never counts as 0. RIR 0.5 on 95×8 gives n = 8.5 and 120.96.
- **Confidence boundaries:** n = 0.5, 1, 10, 10.5, 15 and 15.5 behave as METHODOLOGY states.
- **Comparison key:** exercise, equipment, loading convention and execution of the logged entry. An unknown convention is excluded. A merge moves history to the target.
- **Recomputation and windows:**
  - Records follow edits, deletions and body-measurement changes.
  - A window of N days covers the reference date and the N−1 days before it.
  - Drafts and later workouts are ignored.
- **Scope:** no charts, SVG map or recommendations were added.
- **Import purity:** the test rejects relative imports and every import outside the standard library and `ast_app.domain`.

| # | Finding | Severity | Resolution |
| --- | --- | --- | --- |
| 1 | **Body mass alone creates records for the body-mass conventions.** The same +20 kg × 5 at a body mass of 80 kg and later 83 kg gives a new weight record of 103 kg (+3), e1RM +3.44 kg and set volume +15 kg. Relative strength meanwhile falls from 1.25 to 1.24. With `bodyweight`, e1RM and set and workout volume follow body mass too. METHODOLOGY omits load-only bodyweight records because they would track body mass, but does not apply that reasoning to the other records or to `added` and `assistance`. DECISIONS 026 does not address it. Code: `analytics/records.py`, `_analyze_group`. | Should fix (methodology) | Accepted. **User decision: option (a).** Keep the effective-load records and document the behaviour in METHODOLOGY and DECISIONS 026. In the Records UI, mark an improvement that comes only from a body-mass difference, that is, the record and the previous result have the same recorded weight and repetitions. `PreviousResult` keeps only value and date, so it also needs the previous evidence (recorded weight, repetitions, body mass). Option (b), records limited to rep PRs and relative strength for these conventions, was not chosen. **Fixed** (DECISIONS 030, METHODOLOGY "Records that change with body mass"). The pure package sets `improvement_from_body_mass_only`; the API exposes it with `previous.body_mass_kg`; the Records page shows "Body mass only: 80 kg → 83 kg". Tests: 5 in `test_analytics.py`, 1 API test, 1 Vitest case, 1 E2E test. |
| 2 | **Epley jumps at n = 1.** The override to `w` applies only at exactly n = 1, and Epley just above n = 1 is 103.33 % of the load. 100 kg × 1 at RIR 0 → 100.00. At RIR 0.5 → 103.20 (Epley 105.00, Brzycki 101.41, divergence 3.59). For comparison, 100 kg × 2 at RIR 0 → 104.76. The first half repetition adds 3.20 kg and the next only 1.56 kg. This affects heavy singles logged at RIR 0.5. The code matches METHODOLOGY, but neither the docs nor the tests cover the effect. Code: `analytics/estimation.py`, `epley`. | Should fix (methodology) | Accepted. Minimum: describe the discontinuity in METHODOLOGY (Estimation) and add a test for 100 × 1 at RIR 0.5 with the values above. Whether to change the formula is still the user's open decision. Any change needs model version `ast-strength-v2`. **Closed by user decision:** keep `ast-strength-v1` (DECISIONS 029). The effect is limited to n in (1, 2), that is, singles at RIR 0.5. A model change needs a comparison on the user's data (V1.0). The discontinuity is described in METHODOLOGY and covered by `test_single_with_half_step_rir_keeps_the_epley_convention`. |
| 3 | **Exclusion counts mix whole-set and partial exclusions.** With a recorded load, `no_body_mass` is counted for the group (`records.py`, the `LoadBasis.RECORDED` check), but it is missing from that set's `notes`. Group counts therefore cannot be reconciled with the per-set notes. Without body measurements, every set of a barbell exercise is listed under `no_body_mass`. | Nit | **Fixed.** `no_body_mass` is now a per-set note, and group counts are derived from the notes. `WHOLE_SET_EXCLUSIONS` separates whole-set reasons from partial ones. METHODOLOGY and ARCHITECTURE describe both; the UI adds a hint under the excluded list. Test: `test_group_counts_equal_the_per_set_notes`. |
| 4 | **0 kg with a recorded load.** The API accepts `weight_kg` 0 with `total`, `per_hand` or `per_side`. Such a set is counted as `non_positive_load`, which the UI labels "no load records or estimates". It still yields 0 kg weight, load-for-reps, set-volume and workout-volume records. | Nit | **Fixed.** A recorded load of 0 kg or less now has no load (`non_positive_load`), like a non-positive effective load. It gives no load records, no estimates and no workout volume; the repetition record stays. DECISIONS 026 and 027, METHODOLOGY. Test: `test_zero_recorded_load_gives_no_load_records`. |
| 5 | **No note when only the RIR-adjusted estimate is out of range.** 60 × 12 at RIR 4 (n = 16) gives a low-confidence raw estimate, no adjusted estimate and empty `notes`. The UI shows "No estimate" without a reason. Code: `estimation.py`, `set_strength`. | Nit | **Fixed.** New note `adjusted_above_estimation_range` (OpenAPI enum, `types.ts`, UI copy). The per-set table now says why an estimate is missing: no body mass, no positive load, RIR not recorded, or too many repetitions. Tests: `test_group_counts_equal_the_per_set_notes` (60 × 12 at RIR 4), Vitest `records-format.test.ts`. |
| 6 | **Rounding of the improvement.** `value`, `previous.value` and `improvement` are rounded separately (`strength.py`, `record_read`). 100.005 and 90.004 are shown as 100.01, 90.00 and +10.00. | Nit | **Fixed.** The API computes the improvement as the difference of the rounded values (DECISIONS 028, METHODOLOGY, ARCHITECTURE). Test: `test_improvement_is_the_difference_of_the_rounded_values` (90.004 → 100.005 gives 100.01, 90.0 and +10.01). |
| 7 | **Contradictory hint in `assistance` groups.** The group hint says "Loads in this group are effective loads computed from body mass", but "Most repetitions at 30 kg" shows the recorded assistance, not an effective load. The same applies to `added`. Code: `messages.ts`, `effectiveLoad` and `repsAt`. | Nit | **Fixed.** The labels read "Most repetitions with 20 kg added" and "Most repetitions with 30 kg assistance". The group hint says that loads, estimates and volumes are effective loads and that repetition records use the weight as recorded. Tests: Vitest `records-format.test.ts`, E2E. |
| 8 | **DECISIONS 025 range.** It says "from 11 to 15 effective reps". With half-step RIR, n = 10.5 already has low confidence. METHODOLOGY correctly says `10 < n ≤ 15`. | Nit | **Fixed.** DECISIONS 025 now says "above 10 and up to 15", with 10.5 as the half-step example. |
| 9 | **Windows defined twice.** `RECORD_WINDOWS_DAYS` in `analytics/model.py` is unused, and `strength.py` repeats the windows in `Window`. | Nit | **Fixed.** `RECORD_WINDOWS_DAYS` was removed. The API's `Window` enum is the only source; the pure package takes any positive window. |
| 10 | **Body measurements are not in AST CSV v2.** README ("The CSV covers workout history …") does not say so. Since V0.2a, records for `bodyweight`, `added` and `assistance` depend on body mass, so a CSV round trip does not reproduce them. | Nit | **Fixed by a new feature, at the user's request.** A separate AST body CSV v1: `GET` and `POST /transfer/body-measurements.csv`, with Import and Export buttons on the Body measurements page (DECISIONS 031, ARCHITECTURE "AST body CSV v1", README). Tests: new `tests/test_body_transfer.py` (12), extended `e2e/body.spec.ts` (export, delete, import). |
| 11 | **Test gaps.** Missing tests:<br>• a merged exercise returns 404 and the target's records include the source's history (both work in the probe);<br>• the 365-day window (90 days is tested only in the pure package);<br>• 100 × 1 at RIR 0.5 (finding 2);<br>• `typeof` after downgrade: the snapshot compares values with `==`, so INTEGER 0 and REAL 0.0 are not distinguished;<br>• edits of date, status and convention: the edit tests change only the weight. | Nit (tests) | **Fixed.** New tests:<br>• `test_merged_exercise_returns_404_and_its_history_moves_to_the_target`;<br>• `test_windows_of_90_and_365_days`;<br>• `test_single_with_half_step_rir_keeps_the_epley_convention`;<br>• `storage_types` comparison in `test_upgrade_downgrade_upgrade_preserves_v01_history`;<br>• `test_editing_date_status_and_convention_changes_records`. |

### Known limitations after Stage 2

- Records are computed on every request over the exercise's full history, with no pagination of per-set estimates. Performance on large histories is unmeasured. Add a cache only after measurement (DECISIONS 013).
- Equipment mechanical ratio is not applied. Per-hand and per-side loads, including relative strength, stay in the logged convention.
- The Records page opens only from the library, not from a workout or history entry. Its labels and missing-estimate reasons are covered by Vitest (`records-format.test.ts`); the rest of its formatting is covered by E2E.
- The Records page shows the body-mass window from the API's model. The Body measurements page still states the default 30 days.
- The browser sends its local date as `as_of`. Without `as_of`, the API uses the server's local date.
- The Epley jump between n = 1 and n = 1.5 stays in `ast-strength-v1` by user decision (DECISIONS 029). It is to be compared on the user's data in V1.0.
- The body-mass-only marking compares the recorded inputs of the record and its previous result. An improvement from more load at a lower body mass, or from body mass and load together, is not marked (DECISIONS 030).
- Body measurements and workouts are two separate CSV files. A full restore needs both imports. The workout CSV does not contain body measurements.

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

### Stage 2 · Review fixes · 2026-12-13

One agent (Claude) worked sequentially in this session, with no subagents. The user's instructions:
- finding 2: keep `ast-strength-v1` and record it as a closed decision;
- finding 1: option (a);
- fix every nit;
- add a separate body-measurement CSV;
- add the missing tests;
- run the full verification, including the frontend;
- make one commit on `feat/v0.1.1-v0.2a`, without merging to `main`.

The resolution of each finding is in the review table above.

Versions stay 0.2.0a1 and 0.2.0-alpha.1. The fixes are listed under 0.2.0a1 in CHANGELOG.

| Area | Files |
| --- | --- |
| Pure package | `observations.py` (per-set `no_body_mass`, non-positive recorded load, `ADJUSTED_ABOVE_ESTIMATION_RANGE`, `WHOLE_SET_EXCLUSIONS`), `estimation.py` (notes, n = 1 docstring), `records.py` (previous evidence, body-mass-only flag, counts from notes), `model.py` (windows constant removed), `__init__.py` |
| API | `strength.py` (`previous.body_mass_kg`, `improvement_from_body_mass_only`, improvement from rounded values), `transfer.py` (AST body CSV v1, shared CSV helpers) |
| Backend tests | `test_analytics.py` (29 → 37), `test_strength_api.py` (9 → 14), `test_migration_0002.py` (`typeof` comparison), new `test_body_transfer.py` (12) |
| Frontend | new `records-format.ts`, `csv-import.tsx` and `tests/records-format.test.ts`; `records.tsx`, `body.tsx`, `history.tsx` (shared import dialog), `api.ts`, `types.ts`, `messages.ts`; E2E `records.spec.ts` (body-mass-only test) and `body.spec.ts` (CSV round trip) |
| Docs | DECISIONS 025–028 amended, new 029–031; METHODOLOGY V0.2a; ARCHITECTURE (contract, "AST body CSV v1"); README; CHANGELOG; ROADMAP; this file and PROJECT_STATUS |

#### Verification · 2026-12-13, final state (commands from the repository root)

All of these ran after the last code change. Only HANDOFF and PROJECT_STATUS changed afterwards.

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pip check` | No broken requirements |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 34 files already formatted |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 164 passed, 1 HTTPX deprecation warning. Per file: analytics 37, workouts 30, transfer 22, body measurements 21, muscles 18, strength API 14, body transfer 12, migration 6, catalog 4. |
| `alembic upgrade head`, `alembic check`, `alembic downgrade 0001_v01`, `alembic upgrade head`, `alembic current` on a scratch database (`AST_DATABASE_URL`, deleted afterwards) | No drift. Ends at `0002_v011 (head)`. |
| `npm.cmd --prefix frontend run lint` | Passed |
| `npx tsc --noEmit` in `frontend/` | Passed |
| `npm.cmd --prefix frontend run test` | 3 files, 9 tests passed |
| `npm.cmd --prefix frontend run build` | Built |
| `npm.cmd --prefix frontend run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 10 passed: body, catalog, workout and 2 records tests, each on desktop and mobile. It passed twice; the second run followed the last documentation change before this file. |

The frontend checks used the local Node 24.23.0 from the ignored `.tools/` directory, put on PATH for the session.

### Commits · 2026-12-13

The user asked for one commit per stage, and later for one commit with the review fixes. All three commits are on the branch `feat/v0.1.1-v0.2a`, created from `dd65503`. `main` is unchanged, and nothing was pushed or published.

| Commit | Content | Verified tree |
| --- | --- | --- |
| `f0cbea0` · V0.1.1 | Stage 1 only, versions 0.1.1 | The exact committed tree, tested on its own in a separate copy: 101 pytest, Ruff, ESLint, `tsc`, 6 Vitest, build and 6 Playwright passed |
| `25063b3` · V0.2a | Stage 2 on top of `f0cbea0`, versions 0.2.0a1 / 0.2.0-alpha.1 | The full working tree from the Stage 2 verification table |
| Commit after `25063b3` · review fixes | The Stage 2 review record, its fixes, the body CSV and the docs | The working tree from the review-fix verification table above |

How the split was made: several files held changes from both stages, because the Stage 1 review fixes landed after Stage 2 work began. So the Stage 1 tree was built as a copy outside the repository:
- the Stage 2-only files were left out;
- the Stage 2 additions in the shared files were removed with exact, checked edits;
- the versions were set to 0.1.1, and the Stage 1 versions of the docs were written.

That copy was tested, staged with `git --work-tree=<copy> add -A` and committed. `git diff HEAD` against the copy was then empty. The working tree in the repository was never modified during the split.

## Stage 3 · V0.2b · in progress · 2026-12-14

One agent (Claude) works sequentially, with no subagents. Base commit `cb5de29`, branch `feat/v0.2b`, clean worktree at the start.

### Scope approved by the user

- (a) Strength over time per comparison group: per-session best measured load and best raw and RIR-adjusted e1RM, with measured and estimated values visually distinct and a selectable window. Recharts is introduced as a supplement to DECISIONS 008.
- (b) Weekly volume per muscle from `exercise_muscles`: direct sets (primary), weighted sets (stored weights, 1.0 and 0.5 by default) and volume load where loads are comparable, that is, per comparison group only.
- (c) Comparison of two periods per comparison group and per muscle, with counts, no significance tests, no causal wording and "insufficient data" with fewer than 2 sessions per period.
- (d) A few dashboard indicators drawn from (a)–(c).
- Out of scope (to ROADMAP): the SVG muscle map (V0.2c), current strength estimate and EWMA trends, estimated stimulus, balance, fatigue and recommendations.

The user approved the plan with three changes:
1. After the backend (pure package, `observation_store`, router `training.py`, pytest and Ruff), make a checkpoint commit on `feat/v0.2b` and update PROJECT_STATUS and HANDOFF before starting the frontend.
2. Sets with status `failed` and at least one completed repetition count toward direct and weighted sets and toward volume load (load × completed repetitions). They stay excluded from session bests, records and e1RM. `failed_attempt` sets and sets with 0 repetitions stay excluded. Record this in METHODOLOGY and DECISIONS, with tests.
3. README instructions must work with a normally installed Node.js. The ignored `.tools/` directory may be used only for local verification and must not be required.

### Baseline before changes · 2026-12-14

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 164 passed, 1 HTTPX deprecation warning |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 34 files already formatted |

The full approved plan, with these changes, is in [plans/V0.2b.md](plans/V0.2b.md).

### Session stop · 2026-12-14

The user ended the session after the backend and asked for a WIP commit, `wip: v0.2b in progress`, on `feat/v0.2b`. There is no merge and no push. This commit also serves as the backend checkpoint of change 1.

#### Done and verified

- **Pure package** in `backend/ast_app/analytics/`:
  - `sessions.py`: `session_bests`, `group_sessions`
  - `volume.py`: `volume_exclusion`, `MuscleShare`, `VolumeTally`, `weekly_muscle_volume`, `training_weeks`
  - `periods.py`: `Period`, `check_periods`, `difference`, `compare_periods`
  - `overview.py`: `training_overview`, `overview_periods`
  - `model.py`: `TrainingAnalyticsConfig`, `DEFAULT_TRAINING_CONFIG` (`ast-training-v1`)
  - `observations.py`: new helpers `key_order`, `observation_order`, `window_start`, `group_by_key`
  - `records.py`: now uses those helpers; `_evidence` is renamed to the public `set_evidence`. Behavior is unchanged, and the existing tests pass.
  - `__init__.py`: exports.
- **Database layer:** new `backend/ast_app/observation_store.py` with `load_observations` (optional `exercise_id` and `since`), `load_body_mass`, `load_muscles`, `load_muscle_assignments`, `exercise_names` and `equipment_names`. `strength.py` now uses it, gains `strength_model`, `window_days` and `key_read`, and `header` accepts a `SessionHistory`.
- **Router** `backend/ast_app/training.py`, registered in `main.py`:
  - `GET /exercises/{id}/session-bests`
  - `GET /analytics/muscle-volume`
  - `GET /analytics/period-comparison`
  - `GET /analytics/overview`
- **Tests:** new `tests/test_training_analytics.py` (30) and `tests/test_training_api.py` (9).
- **Docs:**
  - METHODOLOGY: new section "V0.2b training analytics (rules `ast-training-v1`)", including the failed-set table of change 2; "Deferred" updated.
  - DECISIONS 032–037.
  - New `docs/plans/V0.2b.md`.
  - PROJECT_STATUS and this file.

#### Verification · 2026-12-14 (commands from the repository root)

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 203 passed, 1 HTTPX deprecation warning (164 before plus 30 pure and 9 API) |
| The same, limited to `test_training_analytics.py`, `test_training_api.py`, `test_analytics.py` and `test_strength_api.py` | 90 passed |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 42 files already formatted |
| `.\.venv\Scripts\python.exe -m pip check` | No broken requirements (run before the last small backend edit) |
| `alembic upgrade head`, `alembic check`, `alembic current` on a scratch database in the session scratchpad (deleted afterwards) | No new upgrade operations; `0002_v011 (head)`. No migration in V0.2b. This ran before the last small backend edit, which changed no model. |

The frontend was not changed, so ESLint, `tsc`, Vitest, the build and Playwright were not run in this session.

#### Not done yet

- ~~**ARCHITECTURE:** the contract of the four new endpoints and `observation_store`.~~ Done on 2026-12-15, see below.
- **Frontend** (the whole of it):
  - Recharts
  - `charts.tsx`, `analytics-format.ts`, `progress.tsx`, `muscle-volume.tsx`, `period-comparison.tsx`
  - the dashboard section
  - links, navigation, messages and types
  - Vitest and `e2e/analytics.spec.ts`
- **Docs:**
  - DECISIONS 038 (Recharts, a supplement to 008)
  - SOURCES (license review)
  - ROADMAP (V0.2c muscle map, deferred items)
  - README (new pages; normal Node.js only, change 3)
  - CHANGELOG 0.2.0a2
- **Versions:** 0.2.0a2 and 0.2.0-alpha.2.
- **Final checks:** screenshots, the timing measurement, the review checklist and the final verification.

#### Session · 2026-12-15 · ARCHITECTURE

The session resumed from `cec23af` with a clean worktree. The user asked to stop before the frontend if Node.js was not normally installed, rather than use `.tools/`.

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 203 passed, 1 HTTPX deprecation warning |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 42 files already formatted |
| `Get-Command node`, `Get-Command npm`; machine and user PATH; `C:\Program Files\nodejs`, `%LOCALAPPDATA%\Programs\nodejs`, nvm, fnm, Volta | Not found. No normally installed Node.js. |

The frontend was therefore not started. At the user's request, this session did only the ARCHITECTURE step and committed it:
- **Runtime boundaries:** `training.py` next to `strength.py`, and `observation_store.py` with its loaders.
- **Endpoint table:** the four V0.2b endpoints with their parameters, 404 and 422.
- **Contracts:** `TrainingModelRead`, `SessionPointRead`, `SessionBestRead`, `DifferenceRead`, `SessionBestsResponse`, `MuscleVolumeResponse`, `PeriodComparisonResponse` and `TrainingOverviewResponse`, taken from `backend/ast_app/training.py` and checked against the pure package (orders, null volume load, exclusion reasons, overview periods and look-back) and rounding.

Only documentation changed, so no check was repeated after the edit.

**Environment for the next session:** the user will install Node.js 24 normally, on PATH, before the next session. Check with `node --version` and `npm.cmd --version` before starting. Do not use `.tools/`.

#### Session · 2026-12-15 · frontend

The session resumed from `62dda4a` with a clean worktree. Node.js is now normally installed (`C:\Program Files\nodejs`); `.tools/` is not used.

| Command | Result |
| --- | --- |
| `node --version`, `npm.cmd --version` | v24.24.0, 11.21.3 |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 203 passed, 1 HTTPX deprecation warning |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 42 files already formatted |
| `npm.cmd --prefix frontend run lint`, `npx tsc --noEmit`, `npm.cmd --prefix frontend run test` (before any change) | Passed, passed, 3 files and 9 tests passed |

User checkpoints for this session: (1) commit after the strength chart page with Vitest, ESLint and `tsc`; (2) commit after the volume, comparison and dashboard parts; then the full verification, the remaining docs, the version bump and a final commit. No merge and no push.

##### Checkpoint 1 · strength chart

- **Recharts:** `npm.cmd --prefix frontend install recharts@^3` installed 3.11.3 and 36 transitive packages. The lock file only gained entries. npm reformatted the `engines` line in `package.json`; it was restored to one line. Licenses read from each package's `package.json`: MIT (recharts, redux, @reduxjs/toolkit, react-redux, redux-thunk, reselect, immer, es-toolkit, eventemitter3, decimal.js-light, tiny-invariant, react-is, use-sync-external-store, @standard-schema/utils, the @types/d3-* packages), ISC (d3-array, d3-color, d3-format, d3-interpolate, d3-path, d3-scale, d3-shape, d3-time, d3-time-format, d3-timer, internmap), BSD-3-Clause (d3-ease) and MIT AND ISC AND BSD-3-Clause (victory-vendor). To be recorded in SOURCES with DECISIONS 038. npm 11 warned that `esbuild`'s existing install script is not covered by `allowScripts`; the build still works.
- **Palette:** the first three dark slots of the dataviz reference palette (`#338ced`, `#e76624`, `#00a888`) passed `validate_palette.js --mode dark --surface #181d19 --pairs all`: worst CVD ΔE 12.8, worst normal-vision ΔE 19.4, all at least 3:1. Recorded in `chart-theme.ts`.
- **New files:** `chart-theme.ts` (kept out of `charts.tsx` because the React Refresh lint rule allows only primitive constant exports beside components), `charts.tsx` (`Marker`, `LegendKey`, `ChartFigure`), `analytics-format.ts`, `progress.tsx`, `tests/analytics-format.test.ts` (7 cases), `e2e/analytics.spec.ts` (strength chart test).
- **Changed files:** `types.ts` (all V0.2b response types), `messages.ts` (`charts`, `progress`, `records.viewProgress`), `navigation.ts` (`links.progress`), `app.tsx` (route `#/exercises/{id}/progress`, loaded with `React.lazy` inside `Suspense`), `records.tsx` ("Strength chart" link; `groupKey`, `groupTitle` and the exclusion label moved to `records-format.ts` for reuse), `catalog.tsx` ("Progress" link on library cards), `styles.css`.
- **Chart:** one kg axis, days on a linear time axis computed in UTC. Measured best load: solid line, filled circles. Raw e1RM: dashed line, hollow circles. RIR-adjusted e1RM: dashed line, hollow diamonds. The legend says "Measured: …" and "Estimated: …". The tooltip and the data table give the set behind each point and Epley, Brzycki and model divergence. The figure caption summarizes the span and each series' count, lowest and highest value. Series without a point are not drawn.
- **Finding:** the opened data table widened the figure (page 1341 px on a 1280 px viewport); the E2E overflow check caught it. Fixed with `grid-template-columns: minmax(0, 1fr)` on `.chart-figure`, as for `.records-group` in V0.2a.
- **Observed in screenshots** (temporary spec, deleted): where the raw and RIR-adjusted session bests are equal (the regression session, 119.13 kg), the diamond covers the hollow circle. The tooltip and table show both values. Left as is.

| Command | Result |
| --- | --- |
| `npm.cmd --prefix frontend run test` | 4 files, 16 tests passed |
| `npx tsc --noEmit` in `frontend/` | Passed |
| `npm.cmd --prefix frontend run lint` | Passed |
| `npm.cmd --prefix frontend run build` (before the last CSS fix) | Built. Main chunk 303.35 kB, `progress` chunk 430.53 kB with Recharts, no chunk warning |
| `npx playwright test e2e/analytics.spec.ts` with `AST_E2E_BROWSER_CHANNEL=chrome` | 2 passed (desktop, mobile), after the overflow fix |

Committed as `0800dec`.

##### Checkpoint 2 · muscle volume, period comparison, dashboard

- **New files:** `analytics-nav.tsx` (links between the two analytics views, `aria-current`), `muscle-volume.tsx` (route `#/analytics/volume`, lazy), `period-comparison.tsx` (route `#/analytics/compare`, lazy, tables only).
- **Changed files:** `app.tsx` ("Analytics" navigation item, current for every `#/analytics/` route; two lazy routes), `dashboard.tsx` (section "Training analytics" from `GET /analytics/overview`), `analytics-format.ts` (presets, week labels, trained muscles, groups per muscle, volume load text, volume summary, signed differences, `n`), `messages.ts` (`analytics`, `volume`, `compare`, dashboard copy), `navigation.ts`, `styles.css`, `tests/analytics-format.test.ts` (7 → 12 cases), `e2e/analytics.spec.ts` (comparison and volume tests).
- **Muscle volume:** reference date, 4–52 weeks, Direct or Weighted sets. A table of the muscles with counted sets × weeks, with the week in progress labelled and an "Exercises without muscles" row when there are unassigned sets; muscles without sets are named below. Selecting a muscle (a button with `aria-pressed`) shows its bar chart (one series, 24 px bars, the week in progress as a dashed outline), its data table, and the comparison groups that train it with their weekly volume load, never summed.
- **Period comparison:** presets "Last 4 weeks and the 4 before" and "Last 12 weeks and the 12 before" from a reference date (B ends on it, A is as long and just before), or four custom dates. Tables for all training, each comparison group and the muscles, with `n` (sessions) next to each value and "Insufficient data" where the API says so. Best load is omitted for `bodyweight` groups. The copy says the comparison is descriptive, with no significance test and no cause.
- **Dashboard:** sessions and counted sets in the last 28 days with the 28 days before and the difference, the top 5 muscles by weighted sets as CSS bars (no chart library on the dashboard), and the latest session of up to 3 comparison groups with best load (Measured) and best e1RM (Estimated), linked to the strength chart.
- **Findings:**
  - `sr-only` text in the week headers is absolutely positioned. `.table-scroll` was not a containing block, so that text escaped the scrolling region and widened the mobile page to 688 px on a 412 px viewport. Fixed with `position: relative` on `.table-scroll`; this applies to every scrolling table.
  - The muscle button's `aria-label` replaced the row header's name; removed, the visible name and `aria-pressed` remain.
  - The volume section and its table region had the same accessible name; the section is now "Muscles by week".
  - Two expected values in my tests were wrong and the code right: 90 × 5 gives 103.13 (mean of 105 and 101.25), and 84 days ending 2026-12-15 start on 2026-09-23.
- **Screenshots** (temporary spec, deleted): volume, comparison and dashboard on desktop and mobile. Wide comparison tables scroll within their region on mobile.

| Command | Result |
| --- | --- |
| `npm.cmd --prefix frontend run test` | 4 files, 21 tests passed |
| `npx tsc --noEmit`, `npx eslint .` in `frontend/` | Passed, passed |
| `npx playwright test` (whole suite) with `AST_E2E_BROWSER_CHANNEL=chrome` | 16 passed: analytics (3 tests), body, catalog, records (2), workout, each on desktop and mobile |

Committed as `3770d59`.

##### Final stage · docs, versions, full verification

- **Docs:** DECISIONS 038 (Recharts, supplementing 008, lazy loading, three channels besides color); SOURCES "Chart library (V0.2b)" (the license table above and WCAG 1.4.1); ROADMAP (V0.2b as delivered, new row V0.2c muscle map, "Out of scope after V0.2b", next step); README (version, steps 7–9 for the strength chart, Analytics and the dashboard, Node.js from the normal installer on PATH; the portable-Node sentence was removed, and no file outside HANDOFF and the plan names `.tools/`); CHANGELOG 0.2.0a2; ARCHITECTURE (frontend pages and lazy loading).
- **Versions:** 0.2.0a2 in `pyproject.toml` and `ast_app.__version__`; 0.2.0-alpha.2 in `frontend/package.json` and both root entries of `package-lock.json`.
- **Findings in the final screenshots and keyboard probe** (temporary spec, deleted):
  - Recharts focuses `svg.recharts-surface` (role `application`), and the arrow keys move the tooltip. My CSS hid the focus outline on that element; it now shows on `:focus-visible`.
  - With RIR 0, the raw and RIR-adjusted session bests are equal, and the RIR-adjusted line hid the raw one completely. The raw series is now drawn over the adjusted one; hollow markers have no surface ring, the diamond is 1.75 × the radius so its outline clears the circle, and the two estimate lines use different dashes (`6 4` and `2 3`).
  - Recharts 3.11.3 marks `Cell` as deprecated (removed in 4.0). The in-progress week's bar now uses the `shape` prop with `Rectangle` instead; a screenshot with sets in the week in progress shows the dashed outline. `.chart-canvas` lost its fixed 300 px height, which left a gap under the 260 px bar chart.
  - The strength chart's column "Counted sets" used the records' counting, in which failed sets do not count, while "counted sets" in Analytics includes failed sets with repetitions. It is renamed "Sets for bests". The E2E assertion for that column was too weak (`toContainText('2')` matched "2026"); it now checks the cell: 3 sets on Jan 15 and 1 on Feb 1.
- **Bundle:** main chunk 299.17 kB (gzip 89.98) at `cb5de29`, measured in a temporary worktree, and 315.68 kB (gzip 94.98) now. The 16.5 kB come from the dashboard section, the shared formatting and the copy. Recharts is in the lazy `charts` chunk (408.18 kB, gzip 118.01), shared by `progress` (29.57 kB) and `muscle-volume` (34.93 kB). No chunk-size warning.
- **Timing** (one-off script in the session scratchpad, not kept): a temporary database with the starter catalog, 104 weekly body measurements and 416 workouts of 5 exercises × 5 sets = 10,400 sets over 104 weeks, with some failed sets and missing RIR. Seven in-process requests (FastAPI TestClient) per endpoint:

| Endpoint | Median | Max | Response |
| --- | --- | --- | --- |
| `GET /exercises/{id}/records` (V0.2a, reference) | 75 ms | 127 ms | 231 KiB |
| `GET /exercises/{id}/session-bests`, all time | 54 ms | 56 ms | 239 KiB |
| `GET /analytics/muscle-volume`, 8 weeks | 28 ms | 67 ms | 23 KiB |
| `GET /analytics/muscle-volume`, 52 weeks | 167 ms | 217 ms | 103 KiB |
| `GET /analytics/period-comparison`, 12 vs 12 weeks | 124 ms | 191 ms | 39 KiB |
| `GET /analytics/period-comparison`, 366 vs 366 days | 575 ms | 606 ms | 39 KiB |
| `GET /analytics/overview` | 253 ms | 287 ms | 5 KiB |

  All stay under 1 s on this history, so no cache was added (DECISIONS 013). The longest comparison is the slowest; it reads two years of observations. Re-measure if histories grow well beyond this size.

**Final verification · 2026-12-15** (commands from the repository root; all ran after the last code change)

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 203 passed, 1 HTTPX deprecation warning |
| `.\.venv\Scripts\python.exe -m ruff check backend tests` / `ruff format --check backend tests` | All checks passed / 42 files already formatted |
| `.\.venv\Scripts\python.exe -m pip check` | No broken requirements found |
| `alembic upgrade head`, `alembic check`, `alembic current` with `AST_DATABASE_URL` on a scratch database (deleted afterwards) | No new upgrade operations; `0002_v011 (head)` |
| `npm.cmd --prefix frontend run lint`, `npx tsc --noEmit` | Passed, passed |
| `npm.cmd --prefix frontend run test` | 4 files, 21 tests passed |
| `npm.cmd --prefix frontend run build` | Built, no chunk-size warning (sizes above) |
| `npm.cmd --prefix frontend run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 16 passed |
| Screenshots of the strength chart, muscle volume, period comparison and dashboard on desktop and mobile, and a keyboard probe of the chart (temporary spec, deleted) | Reviewed; findings above |

pytest, Ruff, `pip check` and Alembic ran after the version bump. The later changes (focus outline, marker drawing, the "Sets for bests" label, the E2E assertion, `Cell` replaced, chart height) touched only the frontend, and every frontend check above ran after them.

#### Known issues and notes

- `GET /exercises/{id}/session-bests` has no merge test of its own. It uses the same `get_catalog_exercise` as records, whose merge test passes. (Fixed by review finding P3-6.)
- A week or period without sets of a key has a volume load of 0 kg. "No data" (`null`) means a counted set without a positive load. METHODOLOGY says so, and the change was made late in the session: the period comparison first returned `null` for an empty period.
- The overview's latest sessions use records counting. A key trained only with failed sets in the look-back does not appear there, although those sets count in the overview's set totals.
- Muscle assignments are not versioned (DECISIONS 035).

#### Commits on `feat/v0.2b` · not merged, not pushed

| Commit | Content |
| --- | --- |
| `cec23af` | WIP: backend, METHODOLOGY, DECISIONS 032–037, plan |
| `62dda4a` | ARCHITECTURE contracts |
| `0800dec` | Checkpoint 1: Recharts, types, strength chart page |
| `3770d59` | Checkpoint 2: muscle volume, period comparison, dashboard section |
| Commit after `3770d59` | Docs, versions 0.2.0a2 / 0.2.0-alpha.2, final fixes and verification |

#### Checklist for the independent review (separate session, read-only)

Review `cb5de29..feat/v0.2b` against the plan, METHODOLOGY "V0.2b training analytics", DECISIONS 032–038 and the ARCHITECTURE contracts.

1. **Definitions against code:** session bests use exactly the records' counted sets, loads and normal-confidence estimates (`analytics/sessions.py`); ties keep the first set; two workouts on one date are two sessions.
2. **Counted-set rule (change 2):** failed sets with ≥ 1 repetition count toward direct and weighted sets, volume load (load × completed repetitions), sessions and the dashboard; never toward session bests, records or e1RM. `failed_attempt`, warm-ups, planned sets and 0-repetition sets are excluded. Check `analytics/volume.py` `volume_exclusion` and the tests.
3. **Weights and weeks:** direct sets = primary only; weighted sets = stored weights (1.0 / 0.5 default, custom values); Monday-start weeks; the week of `as_of` is incomplete before Sunday; later sets ignored; unassigned exercises reported.
4. **Volume load never summed** across comparison keys or into a muscle, in the API and in the UI (`muscle-volume.tsx` lists groups per muscle with their own totals). "No data" when a counted set lacks a positive load; 0 kg when there are no sets.
5. **Sufficiency threshold:** a difference needs ≥ 2 contributing sessions in each period, per metric (for bests: sessions with that best). Check that the UI shows `n` next to every compared value.
6. **No causal or evaluative wording:** "Difference (B − A)", never "improvement" or "progress" in comparison copy (`messages.ts` `compare`, `dash`). Note: the strength chart's link label "Progress" in the library is a page name.
7. **Measured and estimated in three channels besides color:** solid vs dashed line, filled vs hollow markers, circle vs diamond and two dash patterns for the two estimates; legend text says "Measured" / "Estimated". The palette was validated against `#181d19` (`chart-theme.ts`).
8. **Text alternatives and keyboard:** every chart has a figure caption summary and a "Data table" with all plotted values; Recharts' keyboard layer focuses the SVG surface with a visible `:focus-visible` outline; tables scroll in focusable labelled regions; the muscle buttons use `aria-pressed`.
9. **Rounding:** API rounds kg, weighted sets and per-week rates to 0.01; a difference is the rounded B minus the rounded A. The UI does not re-derive any value.
10. **Package purity:** `ast_app.analytics` imports only the standard library and `ast_app.domain` (`test_analytics.py` import test covers the new modules).
11. **Recharts:** licenses (SOURCES), the lock file gained only Recharts and its dependencies, and the bundle: Recharts only in the lazy `charts` chunk; the main chunk grew 16.5 kB from app code (see above).
12. **Scope:** no SVG muscle map, no current-strength estimate, EWMA, stimulus, balance, fatigue or recommendations; no migration; no cache.
13. **Known points to judge:**
    - The strength chart's "Sets for bests" differs from Analytics' "counted sets" by design; is the label clear enough?
    - The overview's latest sessions follow session-bests counting, so a key trained only with failed sets in the look-back is missing there although its sets count in the tiles (see "Known issues and notes").
    - Muscle volume lists every muscle with any direct or weighted set, so a muscle with only secondary sets shows 0 direct sets per week.
    - Two `Loading…` statuses can appear together on the dashboard (dashboard and overview requests).

### Next executable step

1. `feat/v0.2b` was merged into `main` locally on 2026-12-15 at the user's request, before the review. Pushing `main` needs the user's explicit authorization.
2. An independent read-only review of `cb5de29..main` in a separate session, with the checklist above. Fix accepted findings on a new branch.

## Multi-user readiness audit · 2026-12-15

One agent (Claude) worked alone, with no subagents. At the user's request it audited readiness for several users without implementing login, which belongs to V0.6. It read `models.py`, the migrations, every router, `observation_store.py`, `transfer.py` and the tests, and searched `backend/` and `tests/` for `user_id`, `LOCAL_USER_ID` and `owner`. The audit itself ran no checks and changed no code.

### Tables

| Table | Owner | Note |
| --- | --- | --- |
| `workouts`, `body_measurements`, `equipment`, `gyms` | `user_id` (FK `users`, not null) | Unique keys and the workout index include `user_id` |
| `workout_exercises`, `workout_sets`, `readiness_logs` | Inherited from `workouts` | Every read in the code joins or loads through an owner-filtered `Workout` |
| `exercises`, `exercise_aliases`, `exercise_muscles`, `exercise_requests` | None | Shared catalog. No creator or requester is recorded |
| `muscles`, `users` | None | Reference data or the owner itself |

Every personal-data endpoint filters by `LOCAL_USER_ID`. That covers workouts and the dashboard, body measurements, equipment and gyms, CSV export and import, and the analytics loaders `load_observations` and `load_body_mass` used by records, strength, session bests, muscle volume, period comparison and the overview. `get_workout`, `get_measurement` and `find_equipment` return 404 for another owner. With one owner, no data crosses owners today.

### Gaps and proposed fixes

Update 2026-12-20: gaps 1, 2, 4, 5 and the ARCHITECTURE sentence of 9 are fixed, and 3 and 6 have tests of the current behavior. The decisions on 3, 6, 7 and 8 and the profile setting of 9 stay for V0.6. See "Maintenance · owner scoping and demo material".

| # | Gap | Proposed fix |
| --- | --- | --- |
| 1 | The owner is the module constant `LOCAL_USER_ID`, imported in `body.py`, `equipment.py`, `workouts.py`, `observation_store.py` and `transfer.py`. It is not a request dependency. | Add a FastAPI dependency `current_user_id` that returns `LOCAL_USER_ID` for now, and pass `user_id` explicitly to helpers and loaders. V0.6 then replaces only the dependency. |
| 2 | No test uses a second user. | Add a synthetic second owner with data in a fixture. Assert 404 or absence on every personal-data endpoint, in analytics, on the dashboard and in the CSV export. |
| 3 | The database does not require same-owner references: `workout_exercises.equipment_id` and `equipment.gym_id` could point at another owner's row. Only `find_equipment` and `get_or_create_gym` prevent it. | Add a test now. Decide on composite `(user_id, id)` keys in V0.6. |
| 4 | `observation_store.equipment_names` looks equipment up by ID only. | Add an `Equipment.user_id` filter as defense in depth. |
| 5 | `transfer.export_csv` reads equipment with `session.get(Equipment, …)`, without an owner filter. Together with gap 3, it could export another owner's equipment. | Use `find_equipment`. |
| 6 | CSV import: a workout, measurement or equipment ID owned by someone else gives 409 "identity is unavailable", which confirms that the ID exists (low risk, UUIDs). A colliding workout-exercise or set ID gives the generic `IntegrityError` 409. | Add tests now. Decide the response in V0.6. |
| 7 | The catalog is global and open to every caller: creating exercises, editing muscle weights, adding and removing aliases, approving and merging. A weight edit changes everyone's muscle-volume analytics. A merge bumps the revision of every owner's affected workouts. Alias uniqueness is global. A CSV import adds pending exercises to the shared catalog. | Open decisions: shared or private catalog, and roles (PROJECT_SPEC "Multiple users (V0.6)"). |
| 8 | No creator is recorded on `exercises` and no requester on `exercise_requests`. `GET /exercise-requests` lists everyone's requests. | A migration adding nullable `exercises.created_by_user_id` and `exercise_requests.requested_by_user_id`, backfilled with `LOCAL_USER_ID`. Depends on the open decision on the administrative queue. |
| 9 | Minor: `AST_BODY_MASS_MAX_AGE_DAYS` is global and belongs in a future user profile. ARCHITECTURE "Write consistency and access" says the local user owns "workouts and equipment" and omits gyms and body measurements. | Move the setting to `user_profiles` in V0.6. Correct the ARCHITECTURE sentence. |

### Docs changed

- AGENTS.md: owner-scoping rule.
- DECISIONS 039.
- PROJECT_SPEC: section "Multiple users (V0.6)" and the nonfunctional line on owner scoping.
- ROADMAP V0.6: the requirement, the open decisions and two-user ownership tests.
- This file and PROJECT_STATUS.

### Next executable step

Done on 2026-12-20 for the gaps that need no migration. The rest waits for the V0.6 decisions.

## Stage 3 · V0.2b · Independent review and fixes · 2026-12-15

### Review (read-only, `cb5de29..main` at `a5ea80f`)

One agent (Claude) worked alone, with no subagents. It reviewed `main` after the merge against the plan, METHODOLOGY "V0.2b training analytics", DECISIONS 032–038, the ARCHITECTURE contracts and the checklist under "Stage 3 · V0.2b". The worktree was clean before and after. The probes ran only in the session scratchpad.

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 203 passed, 1 warning |
| `ruff check backend tests` / `ruff format --check backend tests` / `pip check` | All checks passed / 42 files already formatted / no broken requirements |
| `npm.cmd --prefix frontend run lint`, `npx tsc --noEmit` | Passed, passed (Node.js 24.24.0, installed normally) |
| `npm.cmd --prefix frontend run test` | 4 files, 21 tests passed |
| `npm.cmd --prefix frontend run build` | Built, no chunk warning. Main chunk 315.68 kB (gzip 94.98). Recharts only in the lazy `charts` chunk (408.18 kB), imported by `progress` and `muscle-volume` and never by the main chunk or `period-comparison`. |
| `npm.cmd --prefix frontend run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 16 passed |
| License walk of the lock file from `recharts` (non-peer dependencies), compared with each package's `package.json` | 37 packages, all MIT, ISC, BSD-3-Clause or `MIT AND ISC AND BSD-3-Clause` |
| API probe on a temporary synthetic database (TestClient) | Values quoted in the findings |

**Confirmed:**
- The counted-set rule matches DECISIONS 034. A failed 100 × 3 counted 1 direct set and 300 kg of volume load and gave no session best.
- Weights 1.0 and 0.5, Monday-start weeks, and a week ending on a Sunday `as_of` is complete.
- Volume load is never summed across keys or into a muscle, in the package, the API or the UI.
- The comparison has `n` next to every compared value and no causal or evaluative copy.
- Measured and estimated values are distinguished by line style, marker fill and marker shape as well as color. Each chart has a data table, a caption summary and a `:focus-visible` outline.
- The three analytics pages are lazy. README and CI need only a normally installed Node.js. Package purity holds. Scope as planned.

| # | Priority | Finding | Resolution |
| --- | --- | --- | --- |
| P2-1 | P2 | An early reference date gives 500 instead of 422: `as_of=0001-01-10` on `/analytics/muscle-volume`, `/analytics/overview`, `/exercises/{id}/session-bests?window=365` and (V0.2a) `/exercises/{id}/records?window=365`. Date arithmetic raises `OverflowError`. The date input allows such a year. | Accepted. **Fixed:** `strength.require_calendar_span` and `require_window` return 422 before any date arithmetic can overflow, on records, strength, session bests, muscle volume (also near 9999-12-31) and the overview. The frontend `dayNumber` mapped years 0–99 to 1900–1999 (a `Date.UTC` quirk) and now uses `setUTCFullYear`. Tests: `test_reference_dates_at_the_ends_of_the_calendar_return_422` (6 cases), `test_early_reference_dates_that_fit_the_calendar_still_work`, Vitest `dayNumber`/`presetPeriods` for years 50 and 60. |
| P2-2 | P2 | Count differences depend on the session threshold. 0 sessions before and 8 now give "Difference: Insufficient data" on the dashboard tiles; the same applies to sessions and sets per week in "All training". | Accepted. **User decision: option (a)**, counts always get a difference, rules `ast-training-v2`. At the user's request, the review also assessed whether the threshold should cover only bests (recommendation below). **Fixed** per DECISIONS 040: `periods.total_difference` (no threshold) and `best_difference` (`min_sessions_for_bests`, 2); the API field `min_sessions_per_period` is renamed. Tests: `test_one_session_in_a_period_compares_totals_but_not_bests`, `test_a_key_or_muscle_trained_in_one_period_only_has_a_total_difference`, the overview test (0 → 4 sessions gives +4), the API comparison and overview tests, and the E2E comparison (squat 0 → 0.5 sets per week gives +0.5, volume load +250 kg, best load still "Insufficient data"). |
| P3-1 | P3 | A volume-load difference is `insufficient_data` when the cause is a missing load: a bodyweight key with 2 sessions per period and no body mass. | Accepted. **Fixed:** new status `no_data`, shown as "No data" and muted. Tests: `test_an_unknown_volume_load_has_no_data_rather_than_insufficient_data`, `test_unknown_volume_load_difference_is_no_data`, Vitest `differenceText`. |
| P3-2 | P3 | The library button says "Progress", while the page and the Records link say "Strength chart". "Progress" is also evaluative. | Accepted. **Fixed:** `messages.progress.open` is "Strength chart"; README step 7 follows. The accessible name was already "Strength chart for …", which the E2E test uses. |
| P3-3 | P3 | SOURCES omits `@standard-schema/spec` 1.1.0 (MIT), a runtime dependency of `@reduxjs/toolkit`. | Accepted. **Fixed:** added to the MIT row; license read from the installed `package.json`, dependency path confirmed with `npm ls`. |
| P3-4 | P3 | Keyboard access to the chart has no automated test, only the earlier manual probe. | Accepted. **Fixed:** the strength chart E2E test tabs back onto the chart surface from "Data table", checks the solid focus outline and the tooltip of the first session, and moves with ArrowRight and ArrowLeft. The pointer is first moved off the chart, because Recharts lets a hovering pointer override the keyboard index (this made the desktop run fail at first). |
| P3-5 | P3 | Dashboard: two "Loading…" statuses at once; "Sets logged" (all sets, warm-ups included) stands next to "Counted sets" without an explanation; `noLatest` speaks of a best load or estimate although a listed session can have neither. | Accepted. **Fixed:** the analytics status is shown only after the dashboard has loaded; "Sets logged" has the note "All time, including warm-ups and failed attempts"; `noLatest` says that no completed sets fall in the last 365 days and that warm-ups and failed sets are not listed. Copy only: no test asserts these texts; the dashboard E2E still passes. |
| P3-6 | P3 | `session-bests` has no merge test of its own. | Accepted. **Fixed:** `test_session_bests_of_a_merged_exercise_return_404_and_move_to_the_target`. |

Checklist item 13 was judged acceptable as designed: the "Sets for bests" label, keys trained only with failed sets missing from "Latest sessions", and 0 direct sets for muscles with only secondary assignments.

**Threshold scope (recommended in this session, before the change):** apply `min_sessions` only to the bests (best load, raw and RIR-adjusted e1RM). Sessions, sets, direct and weighted sets and volume load, per week too, are exact totals of logged data, so their difference is always reported, with `no_data` when a volume load is unknown. A best is a maximum over sessions: it rises with the number of sessions alone and one session is one day's form, so the threshold stays there. The comparison is descriptive (DECISIONS 036), so a threshold on totals protects no inference. Recorded as DECISIONS 040.

### Fixes · verified on `fix/v0.2b-review`

Branch `fix/v0.2b-review` was created from `main` at `a5ea80f`. Versions stay 0.2.0a2: the version has no tag or release (no tags locally or on `origin`, checked 2026-12-15), so the fixes go under 0.2.0a2 in CHANGELOG, as for the V0.2a review fixes. One agent (Claude) worked alone, with no subagents.

- **Code:**
  - `analytics/periods.py`, `overview.py`, `model.py` (rules `ast-training-v2`, `min_sessions_for_bests`, `DifferenceStatus.NO_DATA`) and `volume.py` (docstring).
  - `strength.py` (`require_calendar_span`, `require_window`) and `training.py` (calendar checks, `no_data` in `DifferenceRead`, renamed field).
  - Frontend: `types.ts`, `analytics-format.ts`, `period-comparison.tsx`, `dashboard.tsx` and `messages.ts`.
- **Tests:** `tests/test_training_analytics.py` (32, was 30), `tests/test_training_api.py` (18, was 9), `frontend/tests/analytics-format.test.ts` and `frontend/e2e/analytics.spec.ts`.
- **Docs:**
  - DECISIONS 040, with notes on 032, 036 and 037.
  - METHODOLOGY: rules v2, the comparison rule, dashboard indicators and what changed from v1.
  - ARCHITECTURE: endpoint 422s, `TrainingModelRead`, `DifferenceRead` and the comparison rule.
  - README steps 7 and 8, SOURCES, ROADMAP row V0.2b and CHANGELOG 0.2.0a2.
- **No migration.** No schema change; a stored row has no rules version.

| Command (2026-12-15) | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 214 passed, 1 warning (HTTPX deprecation) |
| `ruff check backend tests` / `ruff format --check backend tests` / `pip check` | All checks passed / 42 files already formatted / no broken requirements |
| `npm.cmd --prefix frontend run lint`, `npx --no-install tsc --noEmit` in `frontend` | Passed, exit 0 |
| `npm.cmd --prefix frontend run test` | 4 files, 21 tests passed |
| `npm.cmd --prefix frontend run build` | Built, no chunk warning. Main chunk 316.30 kB (gzip 95.16), `charts` 408.18 kB, `period-comparison` 6.44 kB |
| `npm.cmd --prefix frontend run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 16 passed |
| `npx playwright test e2e/analytics.spec.ts:29` three separate times | 2 passed each time (desktop and mobile) |

Alembic was not run, because no migration was added.

**Integration (user decision, 2026-12-15):** the user asked to commit the fixes on `fix/v0.2b-review`, merge them into `main` by fast-forward, push `main` to `origin` and delete the local branch `fix/v0.2b-review`. Before the push, `origin/main` was at `a5ea80f`, so the user had already pushed V0.2b (observed with `git fetch` on 2026-12-15).

#### Known issues

- **P3 · E2E tests are not isolated under `--repeat-each`** (found while verifying P3-4, accepted by the user as a known issue). The specs create equipment with fixed names, for example per project, in the one temporary database of a run, so a repeat within the same run gets 409 "Equipment at this location already uses that name." and every repeated test fails. Separate runs pass, because each starts a fresh database. Fix when convenient, for example with names made unique per run or per repeat (`testInfo.repeatEachIndex`, a run ID or a timestamp), so that flakiness checks can use `--repeat-each`.

**Fixed on 2026-12-20**, see "Maintenance · owner scoping and demo material".

## Maintenance · owner scoping and demo material · 2026-12-20

One agent (Claude) works alone, with no subagents. Base commit `5d2af48`, branch `chore/owner-scoping-and-demo`, clean worktree at the start. The user approved two stages, each with its own commit, without merge or push. V0.2c and V0.3 are not started.

- **Stage A:** audit gaps 1, 2, 4, 5 and 9 (documentation sentence only), tests that document gaps 3 and 6, and E2E isolation under `--repeat-each`. No migration. Gaps 7 and 8 stay open for V0.6.
- **Stage B:** synthetic demo database script, screenshot script and a README "Screenshots" section. No feature change.

Baseline on 2026-12-20: 214 pytest passed, Ruff check and format clean (42 files).

### Stage A · owner scoping and E2E isolation · verified, committed as `1f1d154`

| Item | Change |
| --- | --- |
| Gap 1 | New `backend/ast_app/identity.py` with the dependency `current_user_id` and the alias `CurrentUserId`. All 25 personal-data endpoints take it and pass `user_id` as a keyword to queries, helpers and loaders. Helpers that hold an owned row use its `user_id`. `LOCAL_USER_ID` is read only in `identity.py` (DECISIONS 041). |
| Gap 2 | Fixture `other_client` in `tests/conftest.py` (second synthetic owner through a dependency override) and `tests/test_owner_scoping.py`, 27 tests. Both owners use the same dates, equipment name and gym name, and most tests run in both directions. |
| Gap 3 | Tests only. The database accepts a workout entry that points at another owner's device, or a device in another owner's gym. `GET /workouts/{id}` then shows that device's name and `GET /equipment` that gym's name. Analytics and the CSV export do not show the device. |
| Gap 4 | `observation_store.equipment_names` filters by owner. |
| Gap 5 | `transfer.export_csv` uses `find_equipment`. A foreign reference is omitted and the entry and its sets are kept. |
| Gap 6 | Tests only. A foreign workout, equipment or measurement ID in an import gives 409 "identity is unavailable"; a foreign exercise-entry or set ID gives the generic 409. Nothing is written. |
| Gap 9 | ARCHITECTURE "Write consistency and access" names everything the owner owns. Moving `AST_BODY_MASS_MAX_AGE_DAYS` to a profile stays in V0.6. |
| E2E (P3) | `frontend/e2e/isolation.ts`: `runLabel` for names and `runSlot` for dates and years, unique per project, repeat and retry. Playwright ports can be overridden, and such a run uses its own Vite cache (`AST_VITE_CACHE_DIR`). |

**Check of the tests:** on copies of the repository, each of these owner filters was removed on its own: equipment names, export equipment, observations, body mass, dashboard. Each removal made 2 to 7 of the 27 tests fail.

**Verification · 2026-12-20**, after the last code change. The parts ran at the same time, as independent processes.

| Check | Result |
| --- | --- |
| pytest, five groups of files | 241 passed (214 before plus 27) |
| `ruff check` / `ruff format --check` on `backend tests`, `pip check` | All checks passed / 44 files already formatted / no broken requirements |
| `alembic upgrade head`, `check`, `current` on a scratch database | No new upgrade operations; `0002_v011 (head)` |
| ESLint, `tsc --noEmit`, Vitest, build | Passed, passed, 21 passed, built without chunk warning |
| Playwright with `AST_E2E_BROWSER_CHANNEL=chrome`, desktop and mobile as two runs | 8 + 8 passed |
| Playwright with both projects in one run and one database (before the Vite cache setting was added) | 16 passed |
| Playwright with `--repeat-each=3`, desktop and mobile in one database per run | 30 passed (body, catalog, records, workout) and 18 passed (analytics) |

**Found on the way:** Vite servers started at the same time must not share `node_modules/.vite`. Three parallel runs did, and one failed completely with `EPERM` on a rename. That is why a run on its own port now has its own cache.

### Stage B · demo database and screenshots · verified, committed after `1f1d154`

| Area | Files |
| --- | --- |
| Demo data | `scripts/seed_demo.py` (pure generator, writing through migrations, Pydantic inputs and the application's write functions), `research/demo-data.md` (model and manifest), `tests/test_seed_demo.py` (7) |
| Screenshots | `scripts/serve_demo.py` (temporary demo database and API), `frontend/playwright.screenshots.config.ts`, `frontend/screenshots/readme.spec.ts`, npm script `screenshots`, 14 images in `docs/images/` (7 views, desktop and mobile) |
| Shared setup | `frontend/e2e/serve-api.mjs` takes the Python script as an optional argument, `tsconfig.json` includes `screenshots`, and CI and README run Ruff on `scripts` too |
| Docs | README "Screenshots" and "Try the demo data", research/README, CHANGELOG, ROADMAP next step |

- The default output is `.ast-local/ast-demo.sqlite3`, ignored by Git. The script refuses the configured working database and any file whose workouts or measurements lack the demo label, also with `--replace`. It builds a partial file first and then moves it into place.
- The browser clock is fixed to the last demo day (2026-12-16), so the images do not depend on the date of the run. The day is written in both `seed_demo.py` (`DEFAULT_END`) and `readme.spec.ts` (`demoDay`); change both together.
- The screenshots are not part of CI. Each image must stay under 300 KiB; the spec checks it.

**Verification · 2026-12-20**, after the last code change, in independent parallel parts:

| Check | Result |
| --- | --- |
| pytest, six groups of files | 248 passed (241 plus 7) |
| `ruff check` / `ruff format --check` on `backend scripts tests`, `pip check` | All checks passed / 47 files already formatted / no broken requirements |
| Alembic `upgrade head`, `check`, `current` on a scratch database | No new upgrade operations; `0002_v011 (head)` |
| ESLint, `tsc --noEmit`, Vitest, build | Passed, passed, 21 passed, built without chunk warning |
| Playwright, desktop and mobile as two runs, then both in one run as in CI | 8 + 8 passed, then 16 passed |
| `playwright test --config playwright.screenshots.config.ts`, desktop and mobile | 7 + 7 passed, images reviewed |
| README demo commands in PowerShell with today's end date | Database created, API served it, dashboard and overview filled |

### Open points

- V0.6 decisions: same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), the shared catalog (7), requesters (8) and the body-mass setting in a profile (9).
- CI has not run on this branch, because nothing was pushed.

### Next executable step

The user reviews `5d2af48..chore/owner-scoping-and-demo` and decides on the merge and push. V0.2c (muscle map) follows on a new branch.

## Known issue · P3 · test servers leave temporary folders, and an aborted run leaves servers · 2026-12-20

Found while cleaning up after tests. **Fixed on 2026-12-22 on `fix/e2e-temp-cleanup`**, see "Maintenance · E2E and screenshot server folders (known P3)" below. The text of this section describes the state on 2026-12-20.

**Observed on Windows** (Playwright 1.65.2, uvicorn 0.42.0, `e2e/body.spec.ts` on desktop with separate ports and temporary directory):

| Case | Servers afterwards | Folder `ast-e2e-*` |
| --- | --- | --- |
| Normal run, 1 passed | None | Left behind with its database |
| Only the Playwright process killed during startup | `serve-api.mjs` and both `serve_e2e.py` processes kept running, API still listening | Left behind |

**Causes**

1. Every run leaves a folder. `tests/serve_e2e.py` and `scripts/serve_demo.py` rely on `TemporaryDirectory`, which cleans up only when Python leaves the `with` block. On Windows Playwright ignores `gracefulShutdown` ("Graceful shutdown is not supported on Windows") and runs `taskkill /T /F`, so Python never gets there. The screenshot configuration reuses the same server entry and has the same problem.
2. A graceful SIGTERM would not be enough either. After its shutdown uvicorn raises the captured signal again with the default handler, which ends the process inside the `with` block. Checked on Windows with `signal.raise_signal(SIGTERM)`: the folder stayed; with a SIGTERM handler that calls `sys.exit(0)`, installed before `uvicorn.run`, it was removed. Linux (CI) was not measured.
3. Servers survive only when the Playwright process itself is killed (closed terminal, tool timeout, Task Manager), because then no teardown runs. Nothing tells `serve-api.mjs` or the Python server that their parent is gone.

**Proposed fix**

- Let the Playwright configurations own the folder: create it once per run, pass its path to the server (for example `AST_E2E_DATA_DIR`), and remove it after the servers have stopped. Check the order first: a `globalTeardown` may run before the web servers are stopped, and the open database would then block the removal on Windows. If so, use a small wrapper script around the Playwright command.
- In both Python servers, install a SIGTERM handler that calls `sys.exit(0)` before `uvicorn.run`.
- For aborted runs, let the Python server exit when its parent disappears, for example with a pipe on stdin from `serve-api.mjs` and a thread that stops the server at end of file. `serve-api.mjs` needs the same check against Playwright. As a fallback, remove `ast-e2e-*` and `ast-demo-*` folders older than one day at startup and ignore the ones that cannot be removed.
- Done when a normal run, a failed run and a killed Playwright process leave no server and no new folder, on desktop, mobile and the screenshot run.

**Two folders that could not be removed:** `%TEMP%\ast-e2e-wnew_o1v` and `%TEMP%\ast-e2e-wx1d5648`. No running process is left from AST tests, and Windows was restarted on 2026-12-20, after the folders were created on 2026-12-04, so a hung server does not explain them and another restart is not expected to help. The current user may not even read their permissions. The likely cause is that a sandbox account created them (`CodexSandboxOffline` and `CodexSandboxOnline` exist on this computer) with access for that account only; the owner could not be read, so this is not confirmed. They are harmless. Removing them needs an administrator, by the user's decision.

## Stage 4 · V0.2c · muscle map · verified · 2026-12-20

One agent (Claude) works alone, with no subagents. Base commit `08d42f8`, branch `feat/v0.2c-muscle-map`, clean worktree at the start. The approved plan, with the user's decisions, is [plans/V0.2c.md](plans/V0.2c.md).

### Baseline · 2026-12-20

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 248 passed, 1 HTTPX deprecation warning |
| `ruff check` / `ruff format --check` on `backend scripts tests` | All checks passed / 47 files already formatted |
| `npm.cmd --prefix frontend run lint`, `run test`, `run build` | Passed, 21 passed, built without chunk warning (main chunk 316.30 kB) |

### Checkpoint · figure drawn and approved by the user

- New `frontend/src/body-shapes.ts` (region IDs and original paths) and `frontend/src/body-figure.tsx` (one view as an SVG whose regions are buttons), with styles in `styles.css`. About 6 KB of source.
- Level colors `#f5d75c`, `#e87c1e` and `#c92f3d` on `#181d19`: `validate_palette.js --mode dark --pairs all` passed chroma, color-vision separation (worst ΔE 15.2), normal vision (17.6) and contrast (at least 3:1). It failed only its lightness band for categorical colors, because of the yellow. Accepted: the levels are ordered, their lightness falls from low to high, and the level is always given in words too.
- Screenshots with made-up levels on desktop and mobile were taken outside the repository and reviewed. ESLint on both files, `tsc` and the build passed.

### Delivered after the checkpoint

| Area | Files |
| --- | --- |
| Pure package | New `analytics/muscle_map.py` (`build_muscle_map`, `volume_level`, `days_before`). `model.py`: `BodyRegion`, `BODY_REGIONS` (the only mapping) and `MuscleMapConfig` (`ast-muscle-map-v1`). |
| API and settings | `training.py`: `GET /analytics/muscle-map`. `config.py`: `muscle_map_moderate_from`, `muscle_map_high_above` and the check of their order. `.env.example`. |
| Backend tests | New `tests/test_muscle_map.py`; the endpoint added to `test_owner_scoping.py` and `test_training_api.py` (422) |
| Frontend | New `muscle-map.tsx`, `excluded-notes.tsx` (shared with `muscle-volume.tsx`); `body-figure.tsx` (tooltip link, Escape), `analytics-format.ts`, `analytics-nav.tsx`, `app.tsx`, `navigation.ts`, `messages.ts`, `types.ts`, `styles.css` |
| Frontend tests | New `tests/muscle-map.test.ts` and `e2e/muscle-map.spec.ts`; `screenshots/readme.spec.ts` |
| Docs and versions | METHODOLOGY V0.2c, DECISIONS 042–045, ARCHITECTURE, ROADMAP, SOURCES, DATA_DICTIONARY, README, CHANGELOG; 0.2.0a3 and 0.2.0-alpha.3 |

### Findings while implementing

- The middle of a region's box is not always inside the region: between the shoulders it is the neck. Tests therefore click one path of a region.
- The tooltip could fall below the window for low regions. It now moves above the region when there is less than 320 px below. It is measured in the next frame, because focus can still scroll the page.
- The second column of weights in the details was cut off on desktop, and so were the last columns of the 28-day table. Their headers wrap now.
- The screenshots of history (mobile), strength chart (mobile) and workout editor (desktop) came out with 4 to 74 slightly different pixels. This is rendering noise, so the committed versions were kept.

### Verification · 2026-12-20, after the last code change

| Check | Result |
| --- | --- |
| pytest, five groups of files at the same time | 276 passed (248 before plus 28), 1 known warning per group |
| `ruff check` / `ruff format --check` on `backend scripts tests`, `pip check` | All checks passed / 49 files already formatted / no broken requirements |
| Alembic `upgrade head`, `check`, `current` on a scratch database | No new upgrade operations; `0002_v011 (head)` |
| ESLint, `tsc --noEmit` (in the build), Vitest | Passed, passed, 5 files and 26 tests passed |
| Build | No chunk warning. `muscle-map` 11.28 kB (gzip 3.90), without an import of `charts`. Main chunk 319.96 kB (316.30 before). |
| Playwright with `AST_E2E_BROWSER_CHANNEL=chrome`, both projects in one run as in CI | 20 passed |
| `e2e/muscle-map.spec.ts` with `--repeat-each=3`, desktop and mobile | 6 + 6 passed |
| Screenshot run, desktop and mobile | 8 + 8 passed; map, muscle volume and period comparison reviewed |

### Known limitations

- CI has not run, because nothing was pushed.
- The adductors are a narrow target on a phone. The table selects the same regions.
- The response time and the demo are covered in "Stage 4 · V0.2c · review and fixes" below.

#### Checklist for the independent review (separate session, read-only)

Review `08d42f8..feat/v0.2c-muscle-map` against [plans/V0.2c.md](plans/V0.2c.md), METHODOLOGY "V0.2c muscle map", DECISIONS 042–046 and the ARCHITECTURE contract of `MuscleMapResponse`.

1. **Mapping:** each of the 21 vocabulary muscles is in exactly one of the 15 regions, and only `BODY_REGIONS` holds the mapping. The drawing (`body-shapes.ts`) has exactly those regions and views. A vocabulary that differs from the mapping is an error, not a silent gap.
2. **Value per set:** each counted set adds the largest weight among its muscles in a region, never their sum. A region with one muscle equals that muscle's weighted sets in muscle volume, and the contributions of the exercises add up to the region.
3. **Counting:** which sets count is the V0.2b rule `ast-training-v2` (`counted_in_range`). Warm-ups, failed attempts, planned sets and sets with 0 repetitions are left out and listed.
4. **Periods:** the last 7 days are the default; the current week runs from Monday to the reference date and is never extrapolated; 28 days are divided by 4. Check the first and last day of each, and the 422 at the ends of the calendar.
5. **Levels:** decided on the value rounded half up to 0.01, as shown (DECISIONS 043, amended). Boundaries 0.005, 9.995 and 20.005. Limits come from the settings with at most two decimal places, and their order is checked at startup. With equal limits the legend says "Moderate: 10".
6. **Effort split:** RIR 4 or less, over 4 and not recorded add up to the counted sets, a missing RIR is never 0, and the split never changes the value or the level.
7. **Wording:** the legend, METHODOLOGY and README call the levels a volume heuristic, not a measure of overtraining, fatigue or recovery, and red is not a warning.
8. **Access:** regions are buttons named with their value and level in words. Tab, Enter, Space and Escape work. The tooltip stays in the window and can be hovered (WCAG 1.4.13, DECISIONS 046). The table lists the same numbers. Over 28 days every sum says "in 28 days". Color is never the only channel.
9. **Owner scoping:** the endpoint takes `CurrentUserId`, and `test_owner_scoping.py` shows that another owner's sets never appear, for all three periods.
10. **Package and bundle:** `ast_app.analytics` imports only the standard library and `ast_app.domain`. The map is a lazy chunk without Recharts, well under 100 KB.
11. **Response time:** see the measurement below. Re-measure if histories grow well beyond it.
12. **Scope:** no migration and no new dependency; versions 0.2.0a3 and 0.2.0-alpha.3; documents consistent with the code.
13. **Demo and backup:** the demo stays labeled and reproducible, adds the dumbbell shrug only through the application's function, and shows every level. `scripts/backup_db.py` never overwrites, checks each copy, deletes only its own copies with `--keep`, and refuses a folder in the repository.

### Next executable step

See "Stage 4 · V0.2c · review and fixes" below.

## Stage 4 · V0.2c · review and fixes · 2026-12-21

### Check after the system crash

The computer stopped responding on 2026-12-20 after `dd0dcee` was committed at 20:03 (Kernel-Power 41, restart at 20:13). On 2026-12-21, before any change:

| Check | Result |
| --- | --- |
| `git fsck --full`, `git status`, branches | Only dangling objects from earlier `git add`; clean tree; `main` = `08d42f8` = `origin/main`, `feat/v0.2c-muscle-map` = `dd0dcee`; no lock files or interrupted operations |
| Local databases | No working database existed (see 2026-12-13 above: an empty file from `alembic check` was deleted). The 7 old check databases in `.ast-local` pass `integrity_check` and `foreign_key_check` on copies. |
| `pip check`, `npm ls --depth=0` | No broken requirements; all 20 packages present |
| Processes | No AST test server left |
| pytest, Ruff, ESLint, `tsc`, Vitest, build, Playwright | 276, passed, passed, passed, 26, identical to the build before the crash, 20 passed |

### Review (read-only, `08d42f8..dd0dcee`)

Done by the session that wrote V0.2c, so it is not fully independent. There was no checklist yet; it followed the plan and the V0.2b checklist. No P1.

| ID | Priority | Finding | Resolution (user accepted all on 2026-12-21) |
| --- | --- | --- | --- |
| P2-1 | P2 | Over 28 days the exercise contributions (tooltip, details) and the muscle counts were period sums, labeled only "Weighted sets" or "Direct sets" next to the value per week. Demo: chest 7.25 per week, tooltip "Barbell Bench Press: 21". | Every sum over 28 days says "in 28 days" (columns, rows, tooltip heading). E2E checks the labels for 7 and 28 days. |
| P3-1 | P3 | The level was decided before rounding, so 9.9975 (39.99 over 28 days with a weight of 0.33) was shown as 10 and was low. | The level is decided on the value rounded half up to 0.01. Limits have at most two decimal places. METHODOLOGY, DECISIONS 043 and the boundary tests updated. |
| P3-2 | P3 | The tooltip disappeared when the pointer moved toward it (WCAG 1.4.13). | The map tooltip takes the pointer and stays 300 ms; a region crossed on the way waits as long. The Recharts tooltips are accepted as they are (DECISIONS 046). |
| P3-3 | P3 | No V0.2c checklist in HANDOFF, and an outdated note that the response time was not measured. | Checklist added under "Stage 4 · V0.2c"; the note replaced by the measurement below. |
| Nit | – | With equal limits the legend said "Moderate: 10 to 10". | It says "Moderate: 10". |

**Response time** (in-process TestClient, 7 requests after a warm-up, median / maximum, synthetic databases outside the repository):

| Database | 7 days | Current week | 28 days | Muscle volume, 8 weeks |
| --- | --- | --- | --- | --- |
| Demo: 1,062 sets, 542 in 28 days | 13 / 19 ms | 13 / 87 ms | 22 / 23 ms | 34 / 38 ms |
| Demo copied eightfold in SQL: 8,496 sets, 4,336 in 28 days | 37 / 41 ms | 27 / 93 ms | 92 / 148 ms | 178 / 269 ms |

No cache is needed (DECISIONS 013).

### Fixes and additions

- **Backend:** `shown_value` and `MAP_VALUE_STEP`; `volume_level` uses the shown value; `MuscleMapConfig` and the settings refuse limits with more than two decimal places; the API returns the shown value.
- **Frontend:** `periodTotal` labels sums over 28 days; the tooltip has a heading for its exercise list; `BodyFigure` reports pointer enter and leave separately, and the page keeps the tooltip 300 ms and delays a switch while a tooltip is open. Found by the new E2E test: with the tooltip above the chest, the way to it crosses the traps region, whose tooltip replaced the open one.
- **Demo:** the last block rotates accessories (knee raises and dumbbell shrugs for calf raises, hip thrusts for leg curls), and its last week adds rows and face pulls. The last 7 days show every level: calves none, upper back high (21). The dumbbell shrug is added through `create_exercise` with the source "Synthetic demo data"; `starter.json` is unchanged. Same seed; 73 completed workouts instead of 74.
- **Backup:** new `scripts/backup_db.py` (SQLite backup API, date and time in the name, reserved name so nothing is overwritten, `integrity_check` before the final name, `--keep`, refuses a folder in the repository except `.ast-local`) and `tests/test_backup_db.py`. README describes it and a weekly task in Windows Task Scheduler.
- **Working database:** created on 2026-12-21 at the user's request in `.ast-local/ast.sqlite3` with `alembic upgrade head` and `python -m ast_app.seed`: revision `0002_v011`, 30 starter exercises, 21 muscles, 1 local user, no workouts, measurements or equipment; `integrity_check` ok. No demo or test data.
- Removed at the user's request: `%TEMP%\ast-e2e-_lujdxz_`.

### Verification · 2026-12-21, after the last code change

| Check | Result |
| --- | --- |
| pytest, four groups of files at the same time | 294 passed (276 + 9 map + 8 backup + 1 demo) |
| `ruff check`, `ruff format --check` on `backend scripts tests`, `pip check` | Passed, 51 files formatted, no broken requirements |
| Alembic `upgrade head`, `check`, `current` on a scratch database | No new upgrade operations; `0002_v011 (head)` |
| ESLint, `tsc --noEmit`, Vitest | Passed, passed, 27 passed |
| Build (to a scratch folder) | No chunk warning. `muscle-map` 11.88 kB (gzip 4.11), main chunk 320.15 kB |
| Playwright, desktop and mobile in one run | 21 passed, 1 skipped (hover needs a mouse, desktop only) |
| `e2e/muscle-map.spec.ts --repeat-each=3` | 15 passed, 3 skipped (the hover test on mobile) |
| Screenshots, desktop and mobile | 16 passed. Reviewed: map desktop and mobile, dashboard, muscle volume, strength chart and period comparison on desktop. Three images are pixel-identical to the old ones. |

A mistake of mine during the run: a background command lost its variables, so one Playwright run wrote `e2e.log` and `e2e-full` to the Git installation folder (`G:\Git`) and failed to start a browser. Both were deleted; the run was repeated correctly (above).

### First backup and weekly task · 2026-12-21

The user chose a backup folder outside the repository and approved the task. The folder is on the user's machine and is not recorded in the repository; the task's action shows it.

| Step | Result |
| --- | --- |
| Folder | Created, it did not exist |
| `scripts/backup_db.py --to <folder> --keep 8` | Exit 0, one copy of 241,664 bytes. `PRAGMA integrity_check` on the copy: ok; revision `0002_v011`; 30 exercises, no workouts, sets or measurements |
| `Register-ScheduledTask`, the command in README with that folder | Task "AST weekly database backup", state Ready: `pythonw.exe scripts\backup_db.py --to <folder> --keep 8` in the repository folder, user's account, interactive logon, limited rights, Sundays at 20:00, start when available, 10-minute limit. Next run 2026-12-27 20:00. |
| `Start-ScheduledTask`, then `Get-ScheduledTaskInfo` | `LastTaskResult` 0. A second copy appeared, 32 seconds after the first; `integrity_check` ok |

The task runs from this working tree with its `.venv`. Moving the repository or deleting `.venv` breaks it; `LastTaskResult` then is not 0. README says how to check, run and remove it.

### Integration (user decision, 2026-12-21)

The user accepted the screenshots and decided that no review in a separate session is needed. At the user's request `main` is fast-forwarded from `08d42f8` to `feat/v0.2c-muscle-map` (this commit), `main` is pushed to `origin` and the local branch is deleted. CI runs on that push.

### Next executable step

Check the CI run of the push to `main`. V0.3 follows on a new branch.

## Maintenance · starter catalog additions · 2026-12-21 · verified

On branch `feat/starter-catalog-additions`, created from `main` at `8ff8274` (clean, in sync with `origin/main`). The user supplied 26 exercises authored for AST in an ignored local file and asked to append them to `data/exercises/starter.json` without changing slugs or names: the user's workout import refers to exercise IDs derived from the slugs. Metadata and muscles are to be checked, with any change asked first. Then full verification and a commit on this branch, without merge; then a backup of the working database and the seed on it. Workouts are not imported by the agent; the user imports them through the interface.

### Check of the 26 entries

A script validated the 30 existing and 26 new records together with the seed's own model (`StarterExercise`) and its duplicate rules: all 56 pass. Every field and value is valid, every muscle is in the 21-muscle vocabulary, no muscle is both primary and secondary, and no slug, name or alias collides after name normalization. Muscles and metadata are plausible. Nothing was changed: the entries are appended exactly as supplied, and the first 30 are byte-for-byte unchanged (the diff is additions only). Observations reported to the user, not acted on:

- Captain's Chair Leg Raise has the category "Strength", while Hanging Knee Raise, Push-Up and Pull-Up use "Bodyweight". The similar Hanging Knee Raise is also "compound" with hip flexors primary; the new exercise is "isolation" with hip flexors secondary, which gives the quadriceps region 0.5 per set instead of 1.0 on the muscle map.
- Machine Row (aliases Iso-Lateral Row, Plate-Loaded Row) and Cross Cable Lat Pulldown use the loading convention "total". It is only the exercise's default: each set records its own convention, and analytics compare loads in the recorded convention.
- The new pulldowns have no forearms as secondary muscle, unlike Lat Pulldown and the pull-ups.

### Changes

- `data/exercises/starter.json`: 26 entries appended, 30 → 56.
- `tests/test_catalog.py`: a new test seeds an empty database (56, then 0) and checks for every record that the exercise's ID is derived from its slug, with its name, source, aliases and muscle roles. No existing test depended on the count; the fixtures only check that the seed adds something.
- The demo's dumbbell shrug is now a starter exercise, so `scripts/seed_demo.py` no longer creates its own (its existence check would have skipped it anyway), and `tests/test_seed_demo.py` expects the source "AST starter catalog v1". The demo history is otherwise identical.
- README (56 definitions, running the seed again after a catalog update), SOURCES (provenance: authored for AST, no third-party dataset, IDs from slugs), research/demo-data.md, CHANGELOG ("Unreleased"). `CATALOG_SOURCE` stays "AST starter catalog v1". No migration and no version change.

### Verification · 2026-12-21, after the last code change

| Check | Result |
| --- | --- |
| pytest, 4 parallel groups | 295 passed (53 + 85 + 72 + 85) |
| Ruff check and format, `pip check` | Clean after formatting `scripts/seed_demo.py` (two blank lines) |
| Alembic `upgrade head`, `check`, `current` on a scratch database | No new operations, `0002_v011` |
| `python -m ast_app.seed` twice on that database | "Added 56 starter exercises.", then "Added 0 starter exercises."; 56 exercises, 164 muscle assignments, `integrity_check` ok |
| ESLint, `tsc --noEmit`, `npm run test` | Clean, clean, 27 passed. A first call of `npx vitest run` without the `tests` folder also collected the Playwright files and failed on them; the project script is the valid check |
| Vite build to a scratch folder | Passed; muscle map chunk 11.88 kB, main chunk 320.15 kB, as before |
| Playwright, desktop and mobile, installed Chrome | 21 passed, 1 skipped (the hover test on mobile) |

README screenshots show no exercise list, so they were not taken again. The run left one temporary server folder (known P3); it held only the synthetic test database and was deleted.

### Commit, backup and seed of the working database

The changes above are committed as `69fbf59`. Then, at the user's request:

| Step | Result |
| --- | --- |
| Working database before, read-only | `.ast-local/ast.sqlite3`: 30 exercises, 69 aliases, 100 muscle assignments, 1 user, no workouts, sets, measurements or equipment |
| `scripts/backup_db.py --to <the user's backup folder> --keep 8` | Exit 0, one new copy of 241,664 bytes, three copies in the folder. A separate read-only check of the copy: `integrity_check` ok, `0002_v011`, 30 exercises, no workouts |
| `python -m ast_app.seed`, no `AST_DATABASE_URL` | "Added 26 starter exercises." |
| Working database after, read-only | 56 exercises, 129 aliases, 164 muscle assignments, still no workouts, sets, measurements or equipment; `integrity_check` ok, `foreign_key_check` empty. All 56 catalog entries are found under the ID derived from their slug, with their canonical name |

Workouts were not imported: the user imports them through the interface.

### Next executable step

The user imports the workouts through the interface (the observations below are decided, and the branch is merged). Check the CI run of the push to `main`. V0.3 follows on a new branch, then the user guide (ROADMAP).

### Decisions on the observations · 2026-12-21

The user decided: (1) Captain's Chair Leg Raise gets the category "Bodyweight", its muscles unchanged; (2) the loading conventions stay; (3) the three new pulldowns get the forearms as a secondary muscle. Both go into `starter.json` and into the working database without changing IDs. The administration API has no endpoint to change an active exercise's category, so the user chose one SQL `UPDATE` of that field, after a backup; the muscles go through `PUT /exercises/{id}/muscles`. The user also asked for a roadmap item after V0.3: `docs/USER_GUIDE.md` in English with screenshots from the demo data, and a Polish version outside the repository. Then full verification, a commit on this branch, a fast-forward of `main`, a push of `main` to `origin` and deletion of the branch.

- `data/exercises/starter.json`: the category and the three forearms entries, nothing else.
- `tests/test_catalog.py`: the contract test also compares category, pattern, equipment type, mechanics, execution and loading convention with the catalog.
- ROADMAP: row "After V0.3 · User guide"; the stale "Next step" corrected. CHANGELOG under "Unreleased".

| Check, 2026-12-21, after the last change | Result |
| --- | --- |
| pytest, 4 parallel groups | 295 passed (53 + 85 + 72 + 85) |
| Ruff check and format, `pip check` | Clean |
| Alembic `upgrade head`, `check`, `current`, then the seed twice, on a scratch database | No new operations, `0002_v011`; 56 then 0 exercises added, 167 muscle assignments, `integrity_check` ok |
| ESLint, `tsc --noEmit`, `npm run test`, Vite build to a scratch folder | Clean, clean, 27 passed, passed |
| Playwright, desktop and mobile, installed Chrome | 21 passed, 1 skipped (the hover test on mobile). The temporary server folder of the run held only the synthetic database and was deleted |

Working database, at the user's request:

| Step | Result |
| --- | --- |
| `scripts/backup_db.py --to <the user's backup folder> --keep 8` | Exit 0, a copy of 282,624 bytes, integrity ok |
| API on `127.0.0.1:8410` against the working database, `PUT /exercises/{id}/muscles` for the three pulldowns with their assignments plus forearms secondary | 200 each, same IDs; lats primary 1.0, upper back, biceps and forearms secondary 0.5. The server process was then stopped by its ID |
| One transaction: `UPDATE exercises SET category = 'Bodyweight' WHERE id = <ID of captains-chair-leg-raise> AND category = 'Strength'` | 1 row changed |
| Read-only check | `integrity_check` ok, `foreign_key_check` empty; 56 exercises, 167 muscle assignments, no workouts, sets, measurements or equipment. All 56 catalog entries match the database under the ID derived from their slug: name, category, pattern, equipment type, mechanics, execution, loading convention and muscle roles |

## Stage 5 · V0.3 · Adaptive Progression · verified, awaiting review · 2026-12-21

One agent (Claude) works sequentially, with no subagents. Base commit `57bea76` (clean, in sync with `origin/main`), branch `feat/v0.3-progression`. The plan was approved after three rounds of user changes: [plans/V0.3.md](plans/V0.3.md). No merge and no push without the user's request.

### Baseline · 2026-12-21

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 295 passed, 1 HTTPX deprecation warning |
| `ruff check` / `ruff format --check` on `backend scripts tests` | All checks passed / 51 files already formatted |
| `npm.cmd --prefix frontend run lint`, `run test` | Passed, 5 files and 27 tests passed |

### Checkpoints

| # | Content | State |
| --- | --- | --- |
| 0 | Branch, baseline, plan, status and handoff | Committed |
| 1 | Pure package, scenario tests, METHODOLOGY, DECISIONS | Committed, see below |
| 2 | Migration 0003, router, API, owner and migration tests, ARCHITECTURE, DATA_DICTIONARY | Committed, see below |
| 3 | Walk-forward replay and report | Committed (`a3711ab`), see below |
| 4 | Frontend: Next session, print, history, Vitest, Playwright | Committed (`1ca2b63`), see below |
| 5 | Docs, versions 0.3.0a1, screenshots, full verification | Committed, see below |

### Checkpoint 1 · pure package

- `analytics/model.py`: `ProgressionConfig` (`ast-progression-v1`), with `payload()` and `payload_hash()` for `model_versions`; `BARBELL_BENCH_PRESS_ID` from the slug, as in `seed.py`.
- `analytics/observations.py`: optional `muscular_failure` and `discomfort` on `SetObservation`. Existing analytics ignore them.
- New `analytics/loads.py`: candidates, minimum step, harder, easier, round down, assistance mirrored.
- New `analytics/progression.py`: sessions, rhythm T, rules 1–8 with the gap override, warm-ups, reason codes, `next_session` and `snapshot`.
- New `analytics/outcomes.py`: next session, decision, result.
- Tests: `tests/test_progression.py` (36) and `tests/test_progression_outcomes.py` (9). The outcome tests import helpers from `test_progression.py`.
- Docs: METHODOLOGY "V0.3 adaptive progression"; DECISIONS 047–052.

Choices made while implementing, within the plan:
- A workout counts as a session of a group only with at least one working set.
- The bodyweight decline uses its own action `hold_decline`.
- No heavier candidate at the top gives `top_no_load` with `no_heavier_load`. This also covers assistance at 0.
- The snapshot lists the last 3 sessions. `input_workout_ids` holds those and any session dated on the reference date.

| Command (2026-12-21) | Result |
| --- | --- |
| `pytest -q -p no:cacheprovider` | 340 passed (295 + 36 + 9), 1 known warning |
| `ruff check` / `ruff format --check` on `backend scripts tests` | All checks passed / 56 files already formatted |

### Checkpoint 2 · storage and API

- Migration `0003_v03` (`backend/migrations/versions/0003_v03_progression.py`): four new tables, no change to existing ones. The downgrade logs the rows it drops.
- `models.py`: `ModelVersion`, `ProgressionRepRange`, `Recommendation`, `RecommendationOutcome`. `domain.py`: `RecommendationStatus`. `models.py` now imports the action, decision, result and range-source enums from `ast_app.analytics` for its CHECK constraints; the migration repeats the values literally.
- `observation_store.py`: `load_observations` fills `muscular_failure` and `discomfort`; new `exercise_profiles`, `device_profiles` and `workout_titles` (the last two owner-filtered).
- New router `progression.py` with 8 owner-scoped endpoints (ARCHITECTURE "API contract"). `catalog.merge_exercise` moves saved targets and repetition ranges.
- Tests: new `tests/test_progression_api.py` (11) and `tests/test_migration_0003.py` (10). `tests/test_owner_scoping.py`: scoped endpoints 26 → 34, next-session in the personal reads, and a two-owner test for saved targets and ranges. `tests/test_migration_0002.py`: tests that downgrade to 0001 or check 0002 alone now upgrade to `0002_v011` instead of `head`; the two that compare the schema with the models still use `head`.
- Docs: ARCHITECTURE (runtime, API contract, write consistency, migrations) and DATA_DICTIONARY (schema at 0003_v03).

Choices made while implementing, within the plan:
- Only groups with a target are saved, so every stored row has a target and the target columns are non-null except `load_kg` (bodyweight).
- Statuses shown in responses follow the live outcome: a stored `open` target whose next session exists is shown as `evaluated`, and the save stores it. A stored `evaluated` target whose session was deleted returns to `open` at the next save.
- A save with no group to save gives 422 and changes nothing. A save supersedes every open target of the saved groups (a merge can leave several).
- A manual decision may be set before the next session; it is kept in the outcome row with empty computed fields. Marking a superseded target gives 409.
- The next-session page lists a saved target under a group only while it is open and has no next session.
- Exports and imports do not include saved targets or ranges in this release.

| Command (2026-12-21) | Result |
| --- | --- |
| `pytest -q -p no:cacheprovider` | 363 passed, 1 known warning |
| `ruff check` / `ruff format --check` on `backend scripts tests` | All checks passed / 60 files already formatted |
| `alembic upgrade head`, `check`, `downgrade 0002_v011`, `upgrade head` on a scratch database in the session scratchpad (`AST_DATABASE_URL`) | Upgrade and downgrade ran; `check`: "No new upgrade operations detected."; current `0003_v03 (head)` |

### Resumed session · 2026-12-21

The previous session stopped on its token limit during checkpoint 3. On resuming: checkpoints 0–2 were committed (`c09003b`, `2e1d5b6`, `8201ebc`). The only uncommitted file was an untracked, not yet run `research/progression_replay.py`. Nothing was removed or reset. The frontend was not changed yet, so no frontend checks were run.

| Command (2026-12-21, on resuming) | Result |
| --- | --- |
| `pytest -q -p no:cacheprovider` | 363 passed, 1 known warning |
| `ruff check backend scripts tests research` | All checks passed |
| `ruff format --check backend scripts tests research` | 1 file would be reformatted (the new replay script), 62 formatted; formatted afterwards |

### Checkpoint 3 · walk-forward replay

- `research/progression_replay.py`: builds the demo database with `scripts/seed_demo.py` (default seed `20261216`, end 2026-12-16) in a temporary folder, or opens `--database` read-only (SQLite `mode=ro`). For every session D of every group it runs `recommend_next` on the sets dated before D with `as_of = D`, then `evaluate_outcome` on the group's sets. `--output` defaults to `research/progression-replay.md` for the demo and `.ast-local/progression-replay.md` for a database; a private report inside the repository (outside `.ast-local`) or onto any database file is refused.
- `research/progression-replay.md`: generated report with manifest (input, seed, end date, rules version and configuration hash, strength version, base commit), summary, the count of every action, the T distribution and a per-group table.
- `tests/test_progression_replay.py` (9): no look-ahead (editing later sessions leaves earlier targets unchanged), each step judged by its own session, a deterministic report under permuted input, a read-only replay of an API-built database (file bytes unchanged), and the output checks.
- research/README: the replay and how to run it on your own database.

Observed on the demo (VERIFIED, report generated twice and compared byte for byte, identical): 17 groups, 293 replayed sessions, 260 with a target, all with a following session. Followed 50 (19%), modified 115 (44%), not followed 95 (37%); met when followed 42 of 50. Actions: `recalibrate` 138, `increase_reps` 54, `increase_load` 38, `insufficient_data` 33, `hold_effort` 9, `top_no_load` 8, `hold_single_weaker` 6, `hold_discomfort` 4, `hold_after_gap` 3, `recalibrate_break` 0; 12 sessions under the gap override. T was 7 days at 145 sessions, 3–5 days at 94, 10.5 at 5.

Finding for review (no rule changed): most `recalibrate` actions come from groups the demo trains at about 5 repetitions (back squat, deadlift and similar) under the default range 8–10. Both S1 and S2 are then far below the range, so the rule recalibrates every session to a lighter load for 10 repetitions. This is the approved behavior; with a personal range (for example 4–6) these groups would follow double progression. The user may want to decide whether the defaults should differ by exercise beyond Bench 5–8. The demo's two October weeks without training gave no `recalibrate_break`: the groups' gaps stayed at or below max(28, 2 × T) days.

| Command (2026-12-21) | Result |
| --- | --- |
| `python research/progression_replay.py`, twice, and `cmp` | Identical reports |
| `pytest -q -p no:cacheprovider tests/test_progression_replay.py` | 9 passed |
| `pytest -q -p no:cacheprovider` (full) | 372 passed, 1 known warning |
| `ruff check` / `ruff format --check` on `backend scripts tests research` | All checks passed / 65 files already formatted |

### Checkpoint 4 · frontend

- `next-session.tsx` (lazy, `#/progression`, nav item "Next session" after History, highlighted for `#/progression/…`): reference date, Save targets, Print and a link to the saved targets. Sections by the title of the workout each group was last trained in, longest ago first, in that workout's exercise order. Each row: exercise (link to its progress page), group, action badge with text, warm-ups, target line, aim and RIR, the main reason and the saved state. "Why this target" (`details`) holds every reason, the last session, the rhythm and the repetition-range editor (save, or "Use default" for a personal range).
- Print: a separate `.print-sheet` (Exercise | Warm-up | Target | Done, the last column blank), headed by the date and rules version; `@media print` hides the sidebar, notifications and the screen content.
- `progression-history.tsx` (lazy, `#/progression/history`): saved targets newest first with group, target, the next session as done, computed decision and result, and a select for the manual decision ("Use computed" clears it).
- `progression-format.ts`: convention-aware loads, target and aim lines, warm-ups, the text of every reason code, the main reason, action tones, set summaries, outcome lines and sections. `types.ts`, `messages.ts` (`labels.progressionAction`, `rangeSource`, `recommendationStatus`, `outcomeDecision`, `outcomeResult`; `messages.progression`), `navigation.ts`, `app.tsx`, `styles.css`.
- Tests: `tests/progression-format.test.ts` (18, including a check that every reason code the rules give has its own text) and `e2e/progression.spec.ts` (2 tests × desktop and mobile). The e2e tests train in their own year from 2600 on their own bar and titles; the range test resets the Barbell Bent-Over Row range before and after, because ranges belong to the exercise.
- No `api.ts` change was needed: the generic `read` and `write` cover the new endpoints.

| Command (2026-12-21, PowerShell for npm) | Result |
| --- | --- |
| `npm.cmd --prefix frontend run lint`, `npx tsc --noEmit` | Passed |
| `npm.cmd run test` (Vitest) | 6 files, 45 tests passed (27 + 18) |
| `npm.cmd run build` | Passed. `next-session` 12.0 kB and `progression-history` 3.0 kB chunks import only the main chunk (and history the next-session chunk), not Recharts |
| `AST_E2E_BROWSER_CHANNEL=chrome npx playwright test e2e/progression.spec.ts` | 4 passed |
| same with `--repeat-each=3` | 12 passed |
| full `npx playwright test` | 25 passed, 1 skipped (the existing hover test on mobile) |

### Checkpoint 5 · docs, versions, screenshots, verification

- Screenshots: `frontend/screenshots/readme.spec.ts` gained "next session" (the first target's "Why this target" open) and "next session print" (print media emulation, desktop only). Only these were run (`--grep "next session"`), so the 16 existing images are unchanged. New: `docs/images/next-session-desktop.png`, `next-session-mobile.png` and `next-session-print-desktop.png`, reviewed on desktop, mobile and in print.
- Finding from that review, fixed: under `hold_after_gap` the "Why" list showed "Next load 45 kg, from 42.5 kg", while the target held 42.5 kg. The `next_load` reason keeps the load the rule would have given (unchanged backend). The interface now renders it with the action, as "The load would rise to 45 kg; after the gap it stays at 42.5 kg this time." (`next_load_held` in `messages.ts`; `reasonText` and `mainReason` take the optional action; one more Vitest assertion).
- ROADMAP: V0.3 row describes what was delivered, a new "Out of scope after V0.3" (Mode B, updates between sets, fatigue and deloads, training profiles, LLM, saved targets in CSV, defaults for ranges beyond Bench 5–8), next step.
- README: version text, the Next session steps (rules, holds, Why, Print, Save targets and Saved targets, the replay on your own database), the upgrade note for migration `0003_v03`, two screenshot rows and the mobile image, Ruff commands with `research`.
- CHANGELOG: 0.3.0a1. Versions: `backend/ast_app/__init__.py` and `pyproject.toml` 0.3.0a1; `frontend/package.json` and `package-lock.json` (two places) 0.3.0-alpha.1.

| Command (2026-12-21, after the last code change) | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 372 passed, 1 known HTTPX deprecation warning |
| `ruff check` / `ruff format --check` on `backend scripts tests research` | All checks passed / 65 files already formatted |
| `pip check` | No broken requirements found |
| `alembic upgrade head`, `check`, `downgrade 0002_v011`, `upgrade head`, `current` on a scratch database in the session scratchpad (`AST_DATABASE_URL`) | All ran; `check`: "No new upgrade operations detected."; `0003_v03 (head)` |
| `npm.cmd run lint`, `npx tsc --noEmit` (PowerShell, `frontend`) | Passed |
| `npm.cmd run test` | 6 files, 45 tests passed |
| `npm.cmd run build` | Passed; `next-session` 12.1 kB and `progression-history` 3.0 kB chunks, neither contains Recharts |
| `AST_E2E_BROWSER_CHANNEL=chrome npm.cmd run test:e2e` | 25 passed, 1 skipped (the existing hover test on mobile) |
| `npx playwright test --config playwright.screenshots.config.ts --grep "next session"` | 3 passed, 1 skipped (print on mobile); images reviewed |

Not rerun in checkpoint 5: the replay (no rule or loader changed since checkpoint 3, and its manifest names the base commit), and `progression.spec.ts --repeat-each=3` (checkpoint 4, 12 passed; the spec and the page behavior did not change, only one reason text).

### Known limitations after V0.3

- The default range 8–10 made demo groups trained at about 5 repetitions recalibrate every session (checkpoint 3 finding). Resolved for back squat and deadlift by the review (5–8, DECISIONS 053); other exercises keep 8–10 unless a personal range is set.
- Saved targets and repetition ranges are not in CSV export or import.
- The one-line reason under a target was the first reason code. Resolved by the review: it follows the action.
- The working database `.ast-local/ast.sqlite3` is still at `0002_v011`. Back it up and migrate it only at the user's request after the merge.

### Checklist for the independent review (separate session, read-only)

Scope: `57bea76..feat/v0.3-progression`.
1. The rules against [plans/V0.3.md](plans/V0.3.md) and METHODOLOGY "V0.3 adaptive progression": decision order, the gap override and relative thresholds (T, max(14, 1.5 × T), max(28, 2 × T), active window max(42, 3 × T)), minimum step per equipment and dumbbell threshold, conventions `added` and `assistance`, RIR validity, warm-ups.
2. `loads.py` rounding directions, including the assistance mirror and loads from history never giving a smaller step.
3. Outcomes: next-session selection (input workouts excluded, same-day sessions entered after saving), the followed / modified / not followed boundaries, result only at the target load, manual override.
4. Migration `0003_v03`: CHECKs match `models.py`, downgrade counts and drops only the new tables, `alembic check` clean; DATA_DICTIONARY matches.
5. Owner scoping of all 8 endpoints, including saving (no foreign target superseded or evaluated) and `model_versions` as the only unscoped new table; the 409 on a configuration hash change.
6. `catalog.merge_exercise` with saved targets and ranges (target keeps its own range).
7. Replay: no look-ahead, read-only opening, refusal of private output inside the repository; report wording (plausibility, not validity).
8. Frontend: every reason code has text (including `next_load_held`), convention-aware loads, the print sheet, keyboard use and narrow screens; screenshots match the page.
9. Docs: README, CHANGELOG, ROADMAP, ARCHITECTURE, DECISIONS 047–052; versions 0.3.0a1 / 0.3.0-alpha.1.
10. No personal data: `research/progression-replay.md` is from the synthetic demo only.

### Next executable step

Independent review of `57bea76..feat/v0.3-progression` in a separate session, with the checklist above. After it and the user's merge decision: back up the working database and migrate it to `0003_v03` only on the user's request, then optionally run the replay on it (`--database .ast-local\ast.sqlite3`, report in `.ast-local/`).

## Stage 5 · V0.3 · review and fixes · 2026-12-21 to 2026-12-22

### Review (read-only, `57bea76..ccbfb9b`)

A separate read-only session of the same agent (Claude) reviewed the branch with the checklist above. It ran pytest (372 passed), Ruff, `pip check`, the Alembic round trip on a scratch database, the replay twice into the scratchpad (identical, and equal to the committed report except the commit line), the replay refusals from the command line, ESLint, `tsc`, Vitest (45), build, `progression.spec.ts --repeat-each=3` (12 passed) and the full e2e (25 passed, 1 skipped). No P1.

| ID | Finding | User decision |
| --- | --- | --- |
| P2-1 | `recalibrate_break` after a session far above the range took 90 % of the e1RM load, which can exceed W: 60 × 15 for 8–10 gave 62.5 kg after 30 days, and 60 × 14 gave 60 kg, no cut at all. A shorter gap capped the same case at 60 kg. | Limit the base, not the result: base = min(W, e1RM load), then × 0.90 and a cut of at least one minimum step below W. 60 × 12, 14 and 15 after 30 days must give clearly less than 60 kg. |
| P3-1 | `increase_reps` could aim below the range: 80 × 9, 9, 6 for 8–10 gave aim 7, while a worse session (`hold_single_weaker`) aims at 8. | Aim no lower than L. |
| P3-2 | The range editor hint said a new range recalibrates when the last session is outside it, but only a range that differs from the last saved target's does. | Correct the hint. |
| P3-3 | Targets could be saved for a past reference date. They were then judged at once by a session already recorded and superseded newer open targets. | 422 only when a group being saved has a session dated strictly after the reference date; a session on that date is a normal input. Test both. |
| P3-4 | For a target of 0 kg (no added load, no assistance) the 10 % band is 0, so any other load was not followed. | Use a minimum-step margin for a 0 kg target. |
| P3-5 | Near zero, +1 kg added could not be cut to 0 and 1 kg assistance could not progress to 0, because the minimum step went past the end of the scale. | Allow 0 when the step passes it. |

User decisions with the fixes: default range 5–8 also for Barbell Back Squat and Barbell Deadlift (others 8–10); the one-line reason under a target follows the chosen action (for `recalibrate_break`, the restart after a break of N days), with the full list kept under "Why". The rules stay `ast-progression-v1` (nothing released; the working database has no `model_versions` row yet).

### Fixes · verified 2026-12-22

- **P2-1** (`analytics/progression.py`, `_after_break`): the base is W, or the unrounded e1RM load when S1 was far outside the range and that load is lighter than W; the restart is `reduced(0.10, base)`, a cut at least one minimum step below W. `estimate_load` was split so `estimated_load` gives the unrounded value. 60 × 12, 14 and 15 for 8–10 after 30 days now give 52.5 kg (were 55, 60 and 62.5); 80 × 5 twice gives 60 kg from the e1RM base.
- **P3-1:** `increase_reps` aims at max(L, min(U, lowest + 1)); the gap override reuses that aim.
- **P3-2:** the range editor hint names the saved target's range.
- **P3-3** (`progression.py`, `save_targets`): 422 listing the exercises when a group being saved has a session dated after `as_of`, checked before anything is written. A session on `as_of` stays an input.
- **P3-4:** `Recommendation.zero_margin_kg` (the lightest candidate at least one minimum step above 0, for a 0 kg target) is stored in the snapshot as `zero_margin_kg`, and `evaluate_outcome` takes it; the API and the replay pass it. With the 2 kg step and the 2.5 kg grid it is 2.5 kg, so +2.5 kg is modified and +5 kg not followed. A plain 2 kg margin would still have judged +2.5 kg as not followed.
- **P3-5** (`loads.py`): `easier` stops at 0 for added load, `harder` at 0 assistance.
- **Defaults:** `BARBELL_BACK_SQUAT_ID` and `BARBELL_DEADLIFT_ID` from their slugs, 5–8 in `exercise_rep_ranges`. The configuration hash changes; the version stays `ast-progression-v1` (user decision).
- **One-line reason** (`progression-format.ts`, `mainReason`): the reason behind the action, for example `top_reached` for `increase_load`, the recalibration cause for `recalibrate` even after a gap, and new texts for `recalibrate_break` ("Restart after a break of N days: the load starts at least 10% lower than last time", or lighter, or at the bottom of the range) and `hold_after_gap`.
- **Tests:** `test_progression.py` +5 (break base three cases, break from the e1RM base, break cut of one step, zero steps with the margin, aim within the range) and the default ranges; `test_progression_outcomes.py` +1 (0 kg target); `test_progression_api.py` +1 (refused save and a same-day session as input); Vitest `mainReason` rewritten for the action-based choice.
- **Docs:** METHODOLOGY (defaults, rule 3, rule 8, breaks, zero, outcomes, reference date of a save), DECISIONS 053, ARCHITECTURE (POST 422, the one-line reason), README, CHANGELOG, ROADMAP (defaults item). Screenshots of the Next session page retaken and reviewed on desktop, mobile and print. The replay report is regenerated in the commit after the fixes, so its manifest names that commit.
- **Demo replay after the fixes** (scratchpad run, the committed report follows): `recalibrate` 138 → 105, `increase_reps` 54 → 69, `hold_single_weaker` 6 → 23, `hold_after_gap` 3 → 4; followed 50 → 51, modified 115 → 128, not followed 95 → 81 of 260.

| Command (2026-12-22, after the last code change) | Result |
| --- | --- |
| `pytest -q -p no:cacheprovider` | 379 passed, 1 known HTTPX deprecation warning |
| `ruff check` / `ruff format --check` on `backend scripts tests research`; `pip check` | All checks passed / 65 files already formatted; no broken requirements |
| Alembic `upgrade head`, `check`, `downgrade 0002_v011`, `upgrade head` on a scratch database | All ran; no drift; `0003_v03 (head)` |
| `npm.cmd run lint`, `npx tsc --noEmit`, `npm.cmd run test` | Passed; 45 Vitest passed |
| `npm.cmd run build` | Passed; `next-session` 13.0 kB, `progression-history` 3.0 kB |
| `npx playwright test e2e/progression.spec.ts --repeat-each=3` (Chrome) | 12 passed |
| `npm.cmd run test:e2e` | 25 passed, 1 skipped (existing mobile hover test) |
| Screenshots `--grep "next session"` | 3 passed, 1 skipped (print on mobile); reviewed |

### Integration and the working database (user request, 2026-12-22)

- **Commits and merge:** `35518f2` (fixes) and `7c1109c` (replay report regenerated on `35518f2`, two runs identical apart from the commit line). `main` fast-forwarded from `57bea76` to `7c1109c` and pushed to `origin/main`; `feat/v0.3-progression` deleted (it was never pushed).
- **Working database** (`.ast-local/ast.sqlite3`, no API or dev server running, `AST_DATABASE_URL` unset): before, `0002_v011`, 35 workouts, `integrity_check` ok. `scripts/backup_db.py --to <backup folder>` wrote `ast-backup-20261222-001221.sqlite3` (471,040 bytes, integrity ok); opened read-only, it shows `0002_v011` and 35 workouts. `alembic upgrade head` gave `0003_v03 (head)`; after it: 35 workouts, `integrity_check` ok, `foreign_key_check` empty, the four new tables empty.
- **Replay of the working database:** the first run failed with `TypeError: '<' not supported between instances of 'ComparisonKey'`. The real history has two groups of one exercise without a device that differ only in execution; `replay()` sorted keys by exercise and equipment and then compared the keys themselves. The report's per-group label also lacked the execution, so such groups would have shared a label and been ordered by hash. Fixed on `main` in the working tree, **not committed**: sorting by `key_order`, the execution in the label, and a regression test (`test_groups_differing_only_in_execution_are_replayed_apart`). The committed demo report predates the label change, so it must be regenerated with the fix. With the fix the replay ran read-only (SHA-256 of the database unchanged) and wrote `.ast-local/progression-replay-own.md` (Git-ignored, not committed). Its figures stay out of the repository.

| Command (2026-12-22, fix in the working tree) | Result |
| --- | --- |
| `pytest -q -p no:cacheprovider` | 380 passed, 1 known warning |
| `pytest tests/test_progression_replay.py` | 10 passed |
| `ruff check` / `ruff format --check` on `backend scripts tests research` | All checks passed / 65 files already formatted |

### Next executable step

Done: the replay fix (`e4f7ac1`) and the regenerated report (`020c389`) are on `origin/main` (observed with `git ls-remote` on 2026-12-22). The personal ranges followed in "Stage 6 · V0.3.1".

## Stage 6 · V0.3.1 · quick entry, notebook import and convenience · verified, awaiting review · 2026-12-22

One agent (Claude) works sequentially, with no subagents. Base commit `020c389` (clean, equal to `origin/main`), branch `feat/v0.3.1-quick-entry`. The approved plan, with the user's decisions and additions, is [plans/V0.3.1.md](plans/V0.3.1.md). Checkpoints 0–6 each end with a commit. No merge and no push.

### Baseline · 2026-12-22

| Command | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 380 passed, 1 known HTTPX deprecation warning |
| `ruff check` / `ruff format --check` on `backend scripts tests research` | All checks passed / 65 files already formatted |
| `npm.cmd --prefix frontend run lint`, `run test` | Passed, 6 files and 45 tests passed |

### Checkpoint 0 · personal repetition ranges in the working database

At the user's request, set through the API and not in code. The endpoint is `/api/v1/progression/rep-ranges/{exercise_id}`; the router has the prefix `/progression`.

| Step | Result |
| --- | --- |
| Processes and ports | No uvicorn or Vite process; ports 8000, 8410 and 5173 free; `AST_DATABASE_URL` unset |
| `scripts/backup_db.py --to <backup folder> --keep 8` | `ast-backup-20261222-010003.sqlite3`, 544,768 bytes, integrity ok. Opened read-only: `0003_v03`, 35 workouts, no ranges |
| uvicorn on `127.0.0.1:8410` against `.ast-local/ast.sqlite3`; `PUT …/rep-ranges/{id}` `{"rep_min":10,"rep_max":15}` for Dumbbell Lateral Raise, Reverse Pec Deck, Cable Face Pull and Machine Standing Calf Raise | 200 each; `GET /api/v1/progression/rep-ranges` lists the four at 10–15. The server tree was stopped with `taskkill /T /F` and no process or listener was left |
| Read-only check of the working database | `integrity_check` ok, `foreign_key_check` empty, 35 workouts, exactly those 4 ranges |

All other exercises keep their defaults: 8–10, and 5–8 for Barbell Bench Press, Barbell Back Squat and Barbell Deadlift.

### Checkpoint 1 · parser and notation guide

- New pure package `backend/ast_app/notation/`:
  - `issues.py`: `IssueCode`, severities, English messages;
  - `sets.py`: the set grammar, `parse_sets(text, convention, drop_set=)`;
  - `document.py`: notebook structure, `parse_notebook(text, year=, today=)`, `exercise_sets`, `superset_notes`, name modifiers;
  - `render.py`: canonical text.

  It imports only the standard library and `ast_app.domain` (purity test).
- New `docs/NOTEBOOK_NOTATION.md`, the user guide. Its 44 examples run as tests (`tests/test_notation_guide.py`), which also fails on an example without a result block. The guide has an example for every set-grammar issue code.
- Tests: `tests/test_notation_sets.py` (69) and `tests/test_notation_notebook.py` (37).

Choices made while implementing, within the plan:
- An explicit `DD.MM.YYYY` also sets the year for the dates below it, as a year line does.
- A date that does not exist (31.02) never moves the year.
- After a set, a comma between digits always separates sets, as in the user's `75x9,9`: `80x8, 72,5x8` is 80 × 8, 80 × 72 and 5 × 8, and the preview shows it. The decimal-comma ambiguity applies to weights before the group's first `x`, where `72,5x8` and `70,75x9` are reported.
- Unrecognized text is reported once, from where it starts to the end of the entry (`80 kg x 8` gives `kg x 8`).
- `drop-set` with a hyphen counts as `drop set`.
- A line of sets after a cardio line, or after any skipped line, has no exercise above it: `sets_without_exercise`.

| Command (2026-12-22) | Result |
| --- | --- |
| `pytest tests/test_notation_sets.py tests/test_notation_notebook.py tests/test_notation_guide.py` | 151 passed |
| `ruff check` / `ruff format --check` on `backend scripts tests research` | All checks passed / 73 files already formatted |

A deliberately wrong expected result made the guide comparison fail. That was a one-off check, not kept.

### Checkpoint 2 · quick entry

- API: new router `notation_api.py`, `POST /api/v1/notation/sets` `{text, loading_convention}` → `{sets, issues, has_errors}`. With errors, `sets` is empty. It stores nothing and reads no data, so it is in `UNSCOPED` of `tests/test_owner_scoping.py`. `IssueRead` and `ParsedSetRead` are shared with the notebook import.
- Frontend:
  - new `quick-entry.tsx` in each exercise of the workout editor: a textarea, a hint, a status line, the issues, a preview table in a scrolling region and "Add N sets" (also Ctrl+Enter);
  - new `notation-format.ts`;
  - `usePreview` in `hooks.ts`, a POST that stores nothing and is requested again 200 ms after the text changes;
  - `write` accepts an abort signal;
  - `types.ts`: `notationIssueCodes` and the parse types;
  - `messages.ts`: `workout.quickEntry` and `notation` (issue texts by code);
  - `styles.css`.

  The added sets are appended to the draft, and the workout is saved as before.
- Tests:
  - `tests/test_notation_api.py` (6), including a check that `types.ts` lists exactly the parser's issue codes;
  - Vitest `tests/notation-format.test.ts` (5), which also checks that every code has a text;
  - `e2e/quick-entry.spec.ts`: a blocked ambiguous entry, the preview before adding, Add, Ctrl+Enter, save, reopen, values, failure flag and notes, no overflow.

| Command (2026-12-22) | Result |
| --- | --- |
| `pytest tests/test_notation_api.py tests/test_owner_scoping.py` | 34 passed (before the frontend-codes test, then 6 of 6 in `test_notation_api.py`) |
| `npm.cmd --prefix frontend run test`, `npx eslint .`, `npx tsc --noEmit` | 7 files, 50 tests passed; clean; clean |
| `npx playwright test e2e/quick-entry.spec.ts` (Chrome) | 2 passed (desktop, mobile), after a fix of the test's own locator, which also matched "Add set" |

### Checkpoint 3 · notebook import backend

The user paused the work after the first draft of the router and resumed it the same day. Nothing written before the pause was lost or damaged: the draft was reviewed, completed and tested.

- Migration `0004_v031` adds the owner-scoped table `user_exercise_aliases` (model `UserExerciseAlias`):
  - unique `(user_id, normalized_name)`;
  - the downgrade logs the dropped rows;
  - `catalog.merge_exercise` moves the rows to the target.
- New router `notebook.py`, owner-scoped: `POST /api/v1/notebook/preview` and `POST /api/v1/notebook/import`.
  - The body is `{text, year, today, names, equipment, workouts}`. Both endpoints parse the text again and apply the choices; the preview writes nothing.
  - Matching order: personal alias, exact catalog name or alias, up to 3 candidates (uncertain), else unrecognized.
  - A choice is an exercise ID or `new` (a provisional exercise, only for a name the catalog does not give), plus `remember`. Remembering skips names the catalog already gives and updates an alias that pointed elsewhere.
  - Equipment per (name, gym). The suggestion is the owner's equipment last used for the exercise: at the line's gym when one is named, else the most recent. The convention follows the equipment, else the exercise. An explicit `equipment_id: null` means no equipment.
  - Dates and titles can be changed per workout. A changed date replaces the parser's date issues and is checked against today.
  - Duplicates match the date plus exercise, weight and reps, against the owner's workouts or an earlier workout in the paste. A duplicate is left out unless included.
  - Errors block only included workouts, plus issues outside every workout. Unresolved names block only when they appear in included workouts.
  - The import refuses with 422 `NOT_IMPORTABLE`, or writes pending exercises, workouts (completed) and aliases in one `session.begin()`.
- Tests:
  - new `tests/test_migration_0004.py` (4);
  - new `tests/test_notebook_import_api.py` (20, including the merge test and a write failure midway that leaves nothing);
  - `test_owner_scoping.py`: notebook test in both directions; the scoped count is 34 → 36;
  - `test_migration_0003.py`: now upgrades to `0003_v03` instead of head and expects only 0004's table and index as differences from the models.
- Negative check: removing the owner filter on aliases, then on the equipment history, made the owner test fail each time. Both filters were restored and checked with `grep`.

| Command (2026-12-22) | Result |
| --- | --- |
| `pytest tests/test_notebook_import_api.py tests/test_migration_0003.py tests/test_migration_0004.py` | 34 passed |
| `pytest tests/test_owner_scoping.py` | 31 passed |
| `pytest -q -p no:cacheprovider` (full) | 563 passed, 1 known warning |
| `ruff check` and `ruff format --check` on `backend scripts tests research` | clean, 79 files |

### Checkpoint 4 · notebook import page

- New lazy page `notebook-import.tsx` at `#/history/notebook`, opened by "Import notebook" in Training history. The History navigation item stays current on the page.
  - The text and Year field are previewed automatically (400 ms after a change), with no Preview button.
  - Status lines: found, blocking or ready, warnings.
  - Problems outside workouts.
  - Exercise names: match pill, a select with the recognized exercise or "Choose an exercise", candidates, an exercise picked from the catalog search and "New provisional exercise", plus "Remember" (on by default after a choice). The catalog search only chooses; it creates nothing.
  - Equipment and loading per name and gym: equipment, convention, execution, and a "Suggested" pill.
  - Workout cards: include checkbox, duplicate notice, date, title, written date, issues, exercises with logged name, equipment, convention, superset note and sets in canonical words.
  - "Import N workouts" is enabled only when the server says `can_import` and no preview is pending. After the import it goes to history with a notice.
- A change of the text clears the per-workout choices (they are keyed by position). Name and equipment choices stay.
- The pure logic is in `notebook-format.ts` and the copy in `messages.notebook`, with a local `count()` plural helper. The API adds `matched_exercise_name` to each name. The types are in `types.ts`, and the styles are in `styles.css` under "Notebook import".
- Tests:
  - Vitest `tests/notebook-format.test.ts` (6);
  - `e2e/notebook-import.spec.ts`: year `1950 + runSlot`, names, gym and equipment per run. It confirms an uncertain name from the search (remembered), makes a new exercise, chooses equipment, checks the preview and imports. It then checks the history and the stored values through the API. A second paste shows a duplicate left out, the names recognized and the equipment suggested. It also checks for horizontal overflow.

| Command (2026-12-22) | Result |
| --- | --- |
| `npm.cmd --prefix frontend run test` | 8 files, 56 tests passed |
| `npx eslint .`, `npx tsc --noEmit -p .` | clean |
| `npx playwright test e2e/notebook-import.spec.ts` (Chrome) | 2 passed (desktop, mobile) |
| the same with `e2e/quick-entry.spec.ts`, `--repeat-each=3` | 12 passed |
| full `npx playwright test` | 29 passed, 1 skipped (the existing hover test on mobile) |
| `pytest tests/test_notebook_import_api.py tests/test_owner_scoping.py` after `matched_exercise_name` | 51 passed; Ruff clean |

### Checkpoint 5 · start script

- New `scripts/start.ps1`, ASCII only, because Windows PowerShell 5.1 reads a file without a BOM as ANSI. Parameters: `-ApiPort 8000`, `-ClientPort 5173`, `-NoBrowser`, `-Check` and `-TimeoutSeconds 60`.
- Before starting it checks:
  - `.venv`, `frontend\node_modules\vite` and `node` exist;
  - the two ports differ and are free, by `Get-NetTCPConnection` and a loopback bind;
  - read-only, that the database is at the newest migration. Otherwise it stops and points to backup and `alembic upgrade head`; it never migrates.

  The Python code of that check has no double quotes, because PowerShell 5.1 passes them unescaped. Error output is read under `Continue`.
- It starts uvicorn and `node vite.js --strictPort` with `-NoNewWindow`.
  - It sets `VITE_API_PROXY_TARGET`, and `AST_FRONTEND_ORIGINS` when the frontend port is not 5173 and the variable is unset.
  - It waits for `/api/v1/health` directly and through the Vite proxy.
  - It opens the browser and waits.
  - In `finally` it stops both process trees with `taskkill /T /F`, also when one server exits.
- README: a new section "Start with one command", including the `-ExecutionPolicy Bypass` form.

| Check (2026-12-22, scratch databases in the session scratchpad, ports 8517 and 5517) | Result |
| --- | --- |
| `-Check`, database at head | exit 0 in about 3 s; health 200 directly and through the proxy; afterwards no listening port, and the python and node processes are the same as before |
| `-Check` with port 8517 held by a test listener | exit 1, "Port 8517 is in use…" |
| `-Check` with an invalid `AST_DATABASE_URL` | exit 1, "The database could not be read…" (before the revision check existed, the API exited and the script stopped Vite: exit 1) |
| `-Check`, database at `0003_v03` | exit 1, "The database is at revision 0003_v03, but this version needs 0004_v031…" |
| Ctrl+C sent to the script's own console (classic conhost, through `GenerateConsoleCtrlEvent`), run twice | the console ended; 0 server processes and 0 listening ports left |
| `WM_CLOSE` to the script's console window, run twice | the same |

Not verified: Windows Terminal as the console host. The working database was not used, and a default-port run was not made, because the working database is still at `0003_v03`.

### Checkpoint 6 · docs, versions, screenshots, full verification

- Docs:
  - README: version and notation link, quick entry and notebook import in the tour and in "Log a session", the start script (checkpoint 5), and "Upgrade a V0.3 database" (backup, then `alembic upgrade head` to `0004_v031`);
  - ARCHITECTURE: the `notation` package and `notebook.py`, the three endpoints and their contracts, transactions, ownership of personal aliases, migration 0004;
  - METHODOLOGY: "Notebook notation (V0.3.1)" under Observations, covering how marks become stored values and supersets as notes only;
  - DATA_DICTIONARY (checkpoint 3);
  - DECISIONS 054–057;
  - ROADMAP: the V0.3.1 row, "Out of scope after V0.3.1" and the next step;
  - CHANGELOG 0.3.1a1;
  - PROJECT_STATUS.
- Versions: 0.3.1a1 in `pyproject.toml` and `ast_app/__init__.py`; 0.3.1-alpha.1 in `frontend/package.json` and in both places of `package-lock.json`.
- Screenshots (`frontend/screenshots/readme.spec.ts`), desktop and mobile, reviewed:
  - `workout-editor` retaken: quick entry with a preview of `85x5, 82.5x6(!), 6(X)`, nothing added;
  - new `notebook-import`: synthetic text with two dates in the demo period, a gym, recognized, uncertain (confirmed) and unrecognized names, a superset, assistance with a name line, a dropset and a cardio line. The mobile image shows the first workout card.

  Sizes 76–153 KB, all under 300 KB.

| Command (2026-12-22, after the last code change) | Result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider` | 563 passed, 1 known HTTPX deprecation warning |
| `ruff check` / `ruff format --check` on `backend scripts tests research`; `pip check` | All checks passed / 79 files already formatted; no broken requirements |
| Scratch database: `alembic upgrade head`, `check`, `downgrade 0003_v03`, `upgrade head`, `current` | clean, "No new upgrade operations detected", ends at `0004_v031 (head)` |
| `npm.cmd --prefix frontend run lint`, `run test`, `run build` | clean; 8 files, 56 tests passed; built, `notebook-import` chunk 10.16 kB without Recharts |
| `npm.cmd --prefix frontend run test:e2e` (Chrome) | 29 passed, 1 skipped (the existing hover test on mobile) |
| `npx playwright test e2e/quick-entry.spec.ts e2e/notebook-import.spec.ts --repeat-each=3` | 12 passed |
| `npx playwright test --config playwright.screenshots.config.ts --grep "workout editor\|notebook import"` | 4 passed, images reviewed |
| `scripts\start.ps1 -ApiPort 8527 -ClientPort 5527 -Check` on a scratch database at head | exit 0 in 5 s, health 200 directly and through the proxy, no listening port afterwards |
| Read-only check of the working database | `integrity_check` ok, still `0003_v03` (not migrated, no alias table), 35 workouts, the 4 ranges at 10–15 |

This session's `%TEMP%\ast-e2e-*` folders and the scratch databases were removed. 10 older folders remain (known P3).

### Check after the pause (user request, 2026-12-22)

Each plan item is in a commit on this branch:
- items 1–6 and additions 9–13 (`Super set`, `Super seria`, `Superseria`, `do odciny`, `(BARK!)` and `(ZA DUŻO!)` as notes, a name line followed by its sets, the rep-range endpoint) have tests and guide examples;
- the commits since `020c389`: `28f8b2c`, `6791e37`, `e37c6da`, `7572bd9`, `a448dd1`, `7c7ae26` and the checkpoint 6 commit.

The full verification above ran after the last change, so nothing written before the pause is broken.

### Known limitations after V0.3.1

- Remembered names cannot be listed or removed in the UI yet. Supersets are notes and order, not a model field. Personal aliases are not part of the CSV export. See ROADMAP, "Out of scope after V0.3.1".
- `start.ps1` was not tried under Windows Terminal as the console host, nor on the default ports with the working database, which is still at `0003_v03`.

### Next executable step

A review of `020c389..feat/v0.3.1-quick-entry`, then a merge only at the user's request (no push without it). Before using 0.3.1 with the working database, the user backs it up (`scripts/backup_db.py --to <backup folder> --keep 8`) and runs `alembic upgrade head` to `0004_v031`; `start.ps1` refuses to start until then.

## Stage 6 · V0.3.1 · review and fixes · verified · 2026-12-22

### Review (read-only, `020c389..bf91448`)

A separate read-only session of the same agent (Claude) reviewed the branch. Part A was an acceptance test on the user's own 2026 notebook: a copy of the working database, migrated to `0004_v031` in the scratchpad, with the API running on it and `POST /notebook/preview` of the notebook text. The working database was not changed (same SHA-256 before and after). The detailed report, which holds personal data, is `.ast-local/review-v031-20261222.md` (Git-ignored). Only counts are recorded here:
- workouts: 36 previewed against 35 stored, all 35 dates equal;
- sets: 399 of 405 comparable sets equal on the original text, 472 of 490 after mechanical corrections of the text;
- names: of 79 distinct names, 2 were recognized, 28 uncertain and 49 unrecognized (no personal aliases existed yet).

Part B was a code review. It re-ran the full verification of Checkpoint 6 with the same results (563 pytest, 56 Vitest, 29 + 1 skipped e2e, 12 in the repeat run, Alembic round trip clean, `start.ps1 -Check` exit 0).

| ID | Finding | User decision |
| --- | --- | --- |
| P1-1 | A set line whose weight looks like a date (`12.5 x 12, 10`, `22.5 x 10`) was read as a date line: a new workout on 12.05 with the "gym" `x 12, 10`, the following exercises moved to it and its sets were lost, with at most warnings | Fix |
| P1-2 | The import page unmounted the whole preview on every choice: typing in a title lost characters and focus, and a checkbox made the cards vanish for a moment | Fix |
| P2-1 | Implausible repetitions passed silently (`74x121`) | Fix: a warning above 30 repetitions |
| P2-2 | Sets glued to a name were lost with a warning (`Bench-80x8`); `{70x5` became an exercise name | Fix: an error; a leading `{` outside a superset is `stray_brace` and the rest is read |
| P2-3 | Equipment was suggested from another gym, or from the most recent use when the line names no gym | Suggest only from the same gym named on the date line; no gym, no suggestion. Correct DECISIONS 057 |
| P2-4 | A different workout on a date that already has one was not signalled; a second paste imported 22 second workouts | Fix: a visible notice |
| P3-1 | A trailing comma was an error, contrary to the code comment | Accept it quietly |
| P3-2 | `ł` was not folded in name keys | Fold it in notebook and personal-alias keys |
| P3-3 | Weak fuzzy candidates | Fuzzy-only candidates need a score of at least 80 |
| P3-4 | Convention-dependent errors before a name is resolved; `+14 x 8, 9` cascaded into an error for `9` | Hide them for unresolved names; stop the cascade |
| P3-5 | No upper limit: a 400-digit weight gave `null` in quick entry; the import's 422 gave no reason | Weight and repetitions at most 1000, with an issue code; the 422 names the reason |
| P3-6 | The 422 for "no workout included" reused the "resolve errors" text | Its own text |
| P3-7 | `start.ps1` created an empty database when the file was missing | Check that the file exists first |
| P3-8 | `start.ps1` left environment variables in the session | Restore them in `finally` |
| P3-9 | Cardio with units (`600m x25 min`) was read as an exercise | A line with time or distance units and no digit-x-digit is cardio |
| P3-10 | Every title was "Notebook workout", with no provenance | The date in the default title and a provenance note |
| P3-11 | An invalid Year showed "paste text" | Its own status |
| D1 | `70x12 (X)`: the database has 11 | Keep DECISIONS 055 (the number is the reps done, the next one failed); correct the stored set in the working database to 12 through the API, after a backup |
| D2 | `do odciny` in a name was only removed from the name | RIR 0 and failure for every set of that exercise, with a test and a guide example |
| D3 | 14 notebook lines such as `70,80,80 x12` were blocked as ambiguous decimal commas | A comma separates sets; only `<digits>,<one digit>x` (`72,5x8`) is ambiguous. Guide and tests, including the 14 set patterns |
| Add | Personal aliases from history | A one-off script that stores an alias for each unambiguous name in the owner's workouts and lists conflicts for a decision; run on the working database after a backup and the migration, then preview the notebook again on a copy (goal: about 0 unrecognized names) |

### Plan of the fixes

1. Parser (`notation/`): P1-1, P2-1, P2-2, P3-1, P3-4, P3-5, P3-9, D2, D3, with tests and guide examples.
2. `notebook.py`: P2-3, P2-4, P3-2, P3-3, P3-6, P3-10 and the 422 reason.
3. Frontend: P1-2, P3-11, the new codes and texts, e2e for typing in a title.
4. `start.ps1`: P3-7, P3-8.
5. `scripts/backfill_personal_aliases.py` with tests on synthetic data.
6. Full verification, docs, commit on this branch. No merge and no push.
7. Working database: backup, `alembic upgrade head`, backfill, D1 through the API, read-only checks; a preview of the notebook on a fresh copy.

All seven steps are done. The agent was the same Claude session throughout, with no subagents.

### Fixes as implemented

- **Parser** (`notation/sets.py`, `document.py`, `issues.py`):
  - `date_line` rejects a date whose rest starts like a set or with `,` or `;` (P1-1). `12.5 x 12, 10` and `12.10 x10` are sets; `12.10 Gym name` stays a date.
  - `MANY_REPETITIONS` is a warning above 30 repetitions (P2-1). `NUMBER_OUT_OF_RANGE` refuses a weight or repetitions above 1000 (P3-5).
  - `SETS_IN_NAME` is an error, and the exercise is refused. A leading `{` with more text is `stray_brace` (or `nested_superset`), and the rest of the line is read (P2-2).
  - A trailing comma is accepted quietly (P3-1). A refused `WxR` keeps its weight for the following numbers, so the errors no longer cascade (P3-4).
  - Time and distance units without a digit-x-digit set make the line cardio (P3-9).
  - `do odciny` sets `to_failure`: RIR 0 and failure for every set. `(!)` or a non-zero RIR is `conflicting_marks` (D2).
  - The comma check flags only `<digits>,<one digit>x` with tight commas (D3). The 14 review lines are `REVIEW_COMMA_PATTERNS` in `tests/test_notation_sets.py`, kept as numbers only, with the one personal note replaced by `(note)`.
- **Import** (`notebook.py`, `domain.py`):
  - Equipment is suggested only from the owner's history at the gym named on the date line (P2-3, DECISIONS 057 corrected).
  - `same_date` on workouts and in the summary: a different workout on a date that already has one (P2-4).
  - `personal_name_key` folds `ł`, `đ` and `ø` for notebook and personal-alias keys; catalog keys are unchanged (P3-2).
  - Fuzzy-only candidates need a score of at least 80 (P3-3).
  - `CONVENTION_DEPENDENT` issues wait while a name is unresolved (P3-4).
  - The 422 refusals: `NOTHING_INCLUDED` has its own text (P3-6). A validation failure names the workout, the line and the field (P3-5).
  - The default title is the gym, else "Notebook workout DD.MM.YYYY". Imported workouts carry the note "Imported from a notebook." (P3-10).
- **Page:**
  - `usePreview` returns `latest`, so the cards stay mounted while a new preview is pending. A choice shows at once through `groupValues` and `choice?.include` (P1-2).
  - `inputStatus` reports an invalid year before any request (P3-11). There are a same-date notice and a summary line.
- **`start.ps1`:** a missing database file stops the script with a message and is not created (P3-7). `VITE_API_PROXY_TARGET` and `AST_FRONTEND_ORIGINS` are restored in `finally` (P3-8).
- **`scripts/backfill_personal_aliases.py`:**
  - For each name in the owner's workouts it takes the name part of `original_name` as the parser splits it (`split_name`, then `match_name`). It normalizes that part with `personal_name_key`, and follows catalog merges.
  - A name is stored only when all its entries are one exercise. Conflicts are listed and never stored: several exercises; remembered for another exercise; the catalog gives another exercise. A name the catalog already gives to the same exercise is counted and not stored.
  - It is a dry run unless `--apply`. `--report` is refused inside the repository outside `.ast-local`. The script stops when the alias table is missing.
  - Tested by 14 tests on synthetic data, including owner scoping and merges.
- **Tests added:** e2e "notebook import keeps typed text and focus while the preview updates" (typing into a title, unticking a workout, an invalid year, the same-date notice, the stored note). A negative check confirmed that the test catches P1-2: it failed with `result = preview.data` and passed after the fix was restored.

### Verification after the last code change (VERIFIED, 2026-12-22)

| Check | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | 636 passed, 1 known HTTPX warning |
| `ruff check backend scripts tests research`; `ruff format --check …` | Passed; 81 files formatted |
| `pip check` | No broken requirements |
| Alembic on a scratch database: `upgrade head`, `check`, `downgrade 0003_v03`, `upgrade head`, `check` | All exit 0; `0004_v031 (head)`; no new operations |
| `npm.cmd run lint`, `npx tsc --noEmit`, `npm.cmd test`, `npm.cmd run build` | Clean; 8 files and 58 Vitest tests passed; build passed. (A plain `npx vitest run` also collects the Playwright specs and fails on them; use `npm.cmd test`.) |
| `npm.cmd run test:e2e` with `AST_E2E_BROWSER_CHANNEL=chrome` | 31 passed, 1 skipped |
| `playwright test e2e/notebook-import.spec.ts e2e/quick-entry.spec.ts --repeat-each=3` | 18 passed |
| `start.ps1 -Check -ApiPort 8611 -ClientPort 5611 -NoBrowser` on a scratch database, run inside a PowerShell session | Exit 0, both servers stopped. Afterwards `VITE_API_PROXY_TARGET` kept its earlier value and `AST_FRONTEND_ORIGINS` was unset again. |
| `start.ps1 -Check` with `AST_DATABASE_URL` at a missing file | Exit 1, "There is no database at …", the file was not created |

Screenshots in `docs/images` were not regenerated: the review fixes change no layout shown in them.

### Working database (VERIFIED, 2026-12-22)

The detailed outputs, which hold personal data, are in `.ast-local/` (`aliases-dry-run-20261222.txt`, `aliases-applied-20261222.txt`, `d1-dry-20261222.txt`, `d1-applied-20261222.txt`, `acceptance-after-fixes-20261222.txt`, and the review report with its section "Po poprawkach"). Only counts are recorded here.

1. No API or frontend was running, and `AST_DATABASE_URL` was unset. Backup with `scripts/backup_db.py --to <backup folder> --keep 8`: `ast-backup-20261222-154116.sqlite3`, integrity ok, with the same counts as the working database (`0003_v03`, 35 workouts, 187 entries, 496 sets, 4 repetition ranges, 1 user).
2. `alembic upgrade head` gave `0004_v031`. Afterwards integrity was ok, there were 0 foreign-key violations and 0 aliases.
3. `scripts/backfill_personal_aliases.py` dry run: 72 new aliases, 0 already remembered, 2 names already given by the catalog, 0 conflicts. With `--apply`, 72 aliases were stored. (A first dry run showed the earlier rule, which kept set text in some names; the rule was changed to the parser's split before anything was written.)
4. D1 through the API: uvicorn on 127.0.0.1:8410, `GET` then `PUT /api/v1/workouts/{id}` with the stored revision, 200, revision 1 → 2. Only the one set named by D1 changed, from 11 to 12 repetitions. Its weight, RIR 0, failure and the set note were kept. The server was stopped and the port freed.
5. Read-only checks: integrity ok, 0 foreign-key violations, `0004_v031`, 35 workouts, 187 entries, 496 sets, 4 ranges, 72 aliases.
6. Acceptance preview on a fresh copy, on port 8619, with the first block skipped as in the original import. The copy was deleted afterwards.

| Measure | Review | After the fixes |
| --- | --- | --- |
| Distinct names | 79: 2 recognized, 28 uncertain, 49 unrecognized | 74: 72 personal alias, 2 catalog, 0 uncertain, **0 unrecognized** |
| Workouts previewed against 35 stored | 36 | 35, all dates equal |
| Errors / warnings | 35 / 7 | 19 / 10 |
| Comparable sets equal | 399 / 405 | 443 / 448 |
| Existing duplicates / same date | 7 / not reported | 10 / 25 |

The 5 remaining set differences:
- 4 are the `x121`-style lines, which now carry the `many_repetitions` warning.
- 1 is the D1 set, where the comparison script reads the stored note.

The 19 errors are real gaps in the notebook notation, listed in the local report. Nothing was imported from the preview.

### Known limitations after the review

- The working database is now at `0004_v031`; the earlier note that it was at `0003_v03` no longer holds. `start.ps1` was still not tried with Windows Terminal as the host, nor on the default ports with the working database.
- The HANDOFF text of Stage 6 · V0.3.1 above describes the earlier equipment rule (the most recent use when no gym is named). DECISIONS 057 and 058 hold the current rule.
- Remembered names still cannot be listed or removed in the UI, and personal aliases are not in the CSV export.
- `many_repetitions` is a warning only, so `74x121` imports as 121 repetitions if the user does not correct the text.

### Next executable step

The user decides about merging `feat/v0.3.1-quick-entry` into `main` and pushing; neither happens without their request. The 19 notation errors in the notebook can be corrected in the text by the user before an import, using the local report. The working database is ready for 0.3.1: `scripts\start.ps1`.

## V0.3.1 closed · merged and pushed · 2026-12-22

At the user's request:
- `feat/v0.3.1-quick-entry` was fast-forwarded into `main` (`020c389..4e7f059`) and `main` was pushed to `origin`.
- The branch was deleted locally. It had never been pushed, and `git ls-remote --heads origin feat/v0.3.1-quick-entry` returned nothing.

### CI (VERIFIED)

`gh` is not installed. The public GitHub API (`/repos/…/actions/runs?head_sha=4e7f059…`) showed one run, "Verify", for the push to `main`. Its job `verify` ran from 15:34:11 to 15:37:53 UTC and completed with `success`.

### `start.ps1` on the working database and default ports (VERIFIED)

1. Before the test: ports 8000 and 5173 had no listener, `AST_DATABASE_URL` was unset and there is no `.env`, so the default `.ast-local/ast.sqlite3` applied. The SHA-256 of the database began with `2F337B4B4954B706`. The only Python processes running were four VS Code Black formatter servers.
2. `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start.ps1 -Check -NoBrowser` exited with 0. The revision check passed (`0004_v031`). Uvicorn ran on 127.0.0.1:8000. `GET /api/v1/health` gave 200 directly and 200 through the Vite proxy on 5173, and both servers were stopped.
3. After the test:
   - the same four formatter processes and no others;
   - no listener on 8000 or 5173, only TIME_WAIT sockets owned by PID 0;
   - the database SHA-256 unchanged (`2F337B4B…1090`).

This closes the known limitation "default ports with the working database". Windows Terminal as the console host is still not tried.

### Polish notation guide

The Polish notation guide is `.ast-local/NOTEBOOK_NOTATION.pl.md`. It stays outside Git, because AGENTS.md keeps repository documentation in English and the file quotes the user's notebook.
- It has a cheat sheet, a section "Czego unikać" with the remaining patterns from the user's notebook, and a translation of every description.
- The 104 fenced examples and results are byte-identical to `docs/NOTEBOOK_NOTATION.md` at `4e7f059`.
- Every suggested rewrite was checked with `parse_sets`.
- The copy is not tested, so a later change to the notation can make it stale.

### Next executable step

1. A user guide: how to start the tracker, log a workout, use quick entry and the notebook import, read progression targets and back up the database. Agree on its scope and language with the user first.
2. Then V0.4, following [ROADMAP.md](ROADMAP.md), after a plan approved by the user.

## Maintenance · E2E and screenshot server folders (known P3) · fixed · 2026-12-22

Unattended session (Claude, no subagents). Branch `fix/e2e-temp-cleanup` from `main` at `07c2b30`, clean worktree at the start. Not merged, not pushed. The user's working database and `.ast-local/` were not opened.

### Baseline

`%TEMP%` held 19 folders `ast-e2e-*` and `ast-demo-*`, none with a marker, and no AST server process was running. Playwright 1.65.2 source (`node_modules/playwright/lib/runner/index.js`) confirms the order: web servers start first, so they stop last, after global teardown; reporter `onEnd`/`onExit` run after that. A web server gets a standard input pipe from Playwright (`launchProcess`, stdio `pipe`) and runs through a shell (`cmd.exe /d /s /c`).

### Causes (confirmed)

1. On Windows Playwright stops web servers with `taskkill /T /F` and ignores `gracefulShutdown`, so `TemporaryDirectory` in the Python servers never cleaned up. On a graceful stop, uvicorn raises the captured signal again with the default handler, which also ends the process inside the `with` block.
2. When only the Playwright process was killed, nothing told `serve-api.mjs`, Python or Vite that their parent was gone. Observed in this session before the Vite fix: after killing only Playwright's main process, the API had stopped (new stdin watch) but `vite.js --port 5517` kept running. That Vite process was stopped by its PID.

### Changes

| File | Change |
| --- | --- |
| `scripts/server_lifecycle.py` (new) | `exit_on_stop_signals()` ends the process through `SystemExit` on SIGTERM, SIGINT and SIGBREAK. `server_folder(prefix)` is the temporary folder with the marker `ast-server.json` (server PID and `AST_E2E_RUN_ID`). `serve()` runs uvicorn and, with `AST_EXIT_ON_STDIN_EOF=1`, stops at the end of standard input (read with `os.read`, not the buffered `sys.stdin`). |
| `tests/serve_e2e.py`, `scripts/serve_demo.py` | Use the helper. Same database, seed and port as before. |
| `frontend/e2e/parent-exit.mjs` (new) | Calls a stop function once when the wrapper's standard input from Playwright ends. |
| `frontend/e2e/serve-api.mjs` | Gives Python a stdin pipe and `AST_EXIT_ON_STDIN_EOF=1`. When Playwright is gone it ends that pipe, so Python stops and removes its folder; a kill after 15 s is the fallback. |
| `frontend/e2e/serve-ui.mjs` (new) | Wraps Vite the same way and kills it when Playwright is gone. The `Test UI` command now uses it. |
| `frontend/e2e/server-folders.ts` (new) | `removeStoppedServerFolders()`: removes `ast-e2e-*` and `ast-demo-*` folders in the temporary folder whose marker names a stopped process. It waits up to `waitMs` for the servers of its own run. Folders without a valid marker, with another name or with a running server are never touched. |
| `frontend/e2e/global-setup.ts` (new) | In Playwright's main process: a sweep at start (leftovers of aborted runs) and a synchronous sweep in a process `exit` handler, which runs after the web servers have stopped, whatever reporter is chosen. |
| `frontend/playwright.config.ts` | `globalSetup`, `AST_E2E_RUN_ID` (a UUID per run, inherited by workers and servers), the Vite wrapper. The screenshot configuration inherits all of it. |
| `tests/test_server_lifecycle.py` (new) | 5 tests: the marker and removal in process; both servers started as subprocesses with `TEMP` in a pytest folder, stopped by end of input and by a stop signal (CTRL_BREAK_EVENT on Windows, SIGTERM elsewhere), each must exit 0 and leave nothing. |
| `frontend/tests/server-folders.test.ts` (new) | 5 Vitest tests: stopped and running servers, invalid or missing markers and other names untouched, waiting for its own run, a wait that runs out, a missing folder. |

A negative check: with the signal handlers and the stdin watch disabled, 4 of the 5 pytest cases failed; with the fix restored all passed.

### Verification · Windows, 2026-12-22, after the last code change

| Scenario (installed Chrome, `AST_E2E_BROWSER_CHANNEL=chrome`) | Folders afterwards | Servers afterwards |
| --- | --- | --- |
| `body.spec.ts --project=desktop`, 1 passed | No new folder | None |
| Same spec with `--timeout=1`, 1 failed; a watcher saw the marked folder during the run | No new folder | None |
| `workout.spec.ts catalog.spec.ts`, only Playwright's main `node.exe` killed with `Stop-Process -Force` during the run | No new folder (the Python server removed it) | None, 15 s later: no `cmd.exe`, wrapper, Python, Vite or esbuild process |
| Playwright killed with `taskkill /T /F` (nothing can clean up), then a normal run | The marked folder stayed after the kill and was removed by the next run | None |
| Screenshot run (`playwright.screenshots.config.ts`), 21 passed, 1 skipped; a watcher saw one marked `ast-demo-*` folder with the run ID | No new folder | None |
| Two suites at once (ports 5527/8520 and the defaults): the first one finished while the second ran | The second suite's folder was kept while it ran, then removed by its own run; both passed | None |
| `npm run test:e2e` (full suite, desktop and mobile) | No new folder | None |

`docs/images` was rewritten by the screenshot runs and restored with `git checkout -- docs/images`; no image changes on this branch.

| Check | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | 641 passed, 1 known HTTPX warning |
| `ruff check backend scripts tests research`; `ruff format --check …`; `pip check` | Passed; 83 files formatted; no broken requirements |
| `npm run lint`, `npm test`, `npm run build` (includes `tsc --noEmit`) | Clean; 9 files and 63 Vitest tests passed; built |
| `npm run test:e2e` | 31 passed, 1 skipped |
| `node --check` on the three `.mjs` wrappers | Passed (ESLint covers only `*.ts` and `*.tsx`) |

The first Vitest run of the new file in Git Bash failed once with "vitest is imported inside …" before any test ran; the next five runs and `npm test` passed. This looks like the lower-case drive letter issue under "Environment notes".

### Not verified

- Linux (CI) was not run locally: the graceful SIGTERM path there is covered by the pytest stop-signal case, which uses SIGTERM on Linux, but the whole Playwright run on Linux is only exercised by CI after a push. Nothing was pushed.
- macOS was not tried.

### Decisions pending user review

1. **Old folders without a marker are not removed.** The 19 folders that existed before this fix (17 from earlier runs and the two that need an administrator, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`) carry no marker, so the sweep leaves them, and this session did not delete them because they were not created by its tests. Safest variant chosen: no age-based deletion in code. To remove them by hand, from PowerShell: `Get-ChildItem $env:TEMP -Directory -Filter 'ast-e2e-*' | Where-Object { -not (Test-Path (Join-Path $_.FullName 'ast-server.json')) } | Remove-Item -Recurse -Force`, and the same with `ast-demo-*`. Alternative: add a rule that removes unmarked folders older than one day. **Resolved 2026-12-23:** at the user's request 17 were removed; the 2 that deny access remain.
2. **Folder location unchanged.** The folders stay in the system temporary folder with the same prefixes, rather than moving to a repository folder such as `frontend/test-results/`. Alternative: a repository folder, which is easier to find but sits inside the checkout. **Resolved 2026-12-23:** accepted unchanged by the user.
3. **A shell value of `AST_E2E_RUN_ID` is reused.** If someone sets it permanently, two concurrent suites share it; the only effect is that the first one to finish waits up to 10 s for the other's server and prints "still in use". Not worth extra code unless the user wants it. **Resolved 2026-12-23:** accepted unchanged by the user.

### Next executable step

The user reviews `fix/e2e-temp-cleanup` and decides about merging and pushing. CI on the push exercises the Linux path. Done on 2026-12-23: see "Integration of the unattended session's branches".

## Documentation · user guide · checked · 2026-12-22

Unattended session (Claude, no subagents). Branch `docs/user-guide` from `main` at `07c2b30`. Not merged, not pushed. The user's working database, its backups and `.ast-local/` were not opened; every check used scratch databases in the session's temporary folder.

### Delivered

- `docs/USER_GUIDE.md`, task-oriented, in English, 16 sections: install and start (`start.ps1`), first run, equipment, workout editor and quick entry, notebook import (links to NOTEBOOK_NOTATION.md and its sections), history, exercise library and administration (requests, aliases, muscle assignments, merges), body measurements, records and the strength chart (what is measured and what is estimated), muscle volume, muscle map, period comparison, Next session (how targets are made, Why this target, repetition ranges, printing, saving targets, Saved targets with computed and manual decisions), CSV, backups and restoring, demo data.
- README: a link under the introduction and in "Project reference"; the screenshot sentence names the guide.
- `frontend/screenshots/readme.spec.ts`: a "user guide" block with four desktop-only shots (`exercise-library`, `administration`, `equipment`, `body-measurements`), skipped on mobile through the `isMobile` fixture, read-only on the demo database.
- `docs/images`: the four new images and all README images retaken. Several existing images still showed the navigation from before V0.3 (no "Next session" item, observed in `records-desktop.png`), so the retaken ones were kept. 2.9 MB in total; every image is under the script's 300 KB limit.
- ROADMAP "Next step" and CHANGELOG updated.

### How each step was checked (VERIFIED, 2026-12-22)

| Area | Check and outcome |
| --- | --- |
| First run | Scratch database: `alembic upgrade head`, `python -m ast_app.seed` added 56 exercises, a second run added 0 |
| Start script | `start.ps1 -Check -NoBrowser` on ports 8611/5611 with a demo database by absolute URL, and on 8621/5621 with `sqlite:///./frontend/test-results/guide-demo.sqlite3` (a temporary copy, deleted afterwards): both exit 0 |
| Walkthrough 1 (Playwright library script against uvicorn 8612 and Vite 5612 on a fresh demo database ending 2026-12-22) | Dashboard; Add equipment with increment, refused invalid available loads; Start workout from History, fuzzy search `bench pres`, equipment copies the convention, Add set, RIR 2.5; Quick entry `70, 75x9, 80x8(!)` → "3 sets ready to add.", Add 3 sets, `80x8x3` blocked; unrecognized exercise; readiness; Save draft; reopen and Finish workout; discomfort listed in History; calendar day and Clear selected day; Copy gives planned sets without discomfort; Delete with confirmation; notebook import with a gym date line, candidate chosen, Remember, "Imported from a notebook." note; a second paste marked as a duplicate; library search and links; Review dialog of a request; Add alias then search by it; Muscle assignments; Merge with the warning text and "Logged as …" kept. 21 checks pass. |
| Walkthrough 2 | Remembered name in a later import; no equipment suggested without a gym; body measurement added, policy text, CSV controls; records Measured and Estimated, reference date, periods, estimates per set, exclusions; Strength chart link and data table; muscle volume weeks and count, muscle selection; muscle map periods, region details, All regions, 28-day average text; period comparison presets, n, custom dates, Insufficient data; Next session sections, Why this target, last session and rhythm, a range saved and reset; print sheet with Done; saving for 2026-12-10 refused with HTTP 422 naming the exercises with later sessions; saving for 2026-12-22; Saved targets "Awaiting the next session."; a session on 2026-12-23 gave "Computed: Followed" and "Result: Met", and the manual decision changed; workout CSV export then import → "0 workouts imported"; body CSV the same. |
| Walkthrough 3 | History newest first (78 rows); a copy keeps the equipment; a "New provisional exercise" from an import appears under Exercise requests |
| CSV into a fresh database | The exported workout CSV into a copy of the first-run database: 77 created, then 77 skipped; body CSV 40 created. Equipment that no workout used was not in the export. |
| Backups | `backup_db.py --database <demo> --to <scratch> --keep 2` three times: "integrity ok" each time, the oldest copy deleted; `--to ./docs` refused. Restore: API stopped, database renamed, backup copied in its place, API restarted: 77 workouts served through the proxy. |
| Links | A script checked 64 links in the guide and 56 in the README (files, images, `#anchors` with GitHub slugs): 0 broken. A probe file with a broken anchor and a missing image made it fail as expected. |
| Screenshots | `npm run screenshots`: 25 passed, 5 skipped; the guide block alone: 4 passed, 4 skipped, images unchanged. All four new images and the retaken records and dashboard images were looked at. |
| Frontend | `npm run lint` clean (after replacing an empty destructuring pattern with the `isMobile` skip), `npx tsc --noEmit` clean |

The first runs of the walkthrough scripts had failures caused by the scripts' own assumptions (an ambiguous "Add set" match, a candidate that was not offered, the order of period options, a check made before the page loaded); each was investigated on the running tracker, the six affected checks of walkthrough 2 were corrected and re-run (all pass; muscle rows use vocabulary names such as "Pectorals"), and the guide follows what the tracker does. In total 43 checks: 21 in walkthrough 1, 18 in walkthrough 2, 3 in walkthrough 3 and the ordering check. Observed details now in the guide: the records periods are listed as last 30, 90, 365 days and all time; the map periods as last 7 days, last 28 days and current week; a workout imported with a gym is titled with the gym name, otherwise "Notebook workout DD.MM.YYYY".

Each screenshot run on this branch (without the fix on `fix/e2e-temp-cleanup`) left one `ast-demo-*` folder in `%TEMP%`; the four folders created by this session's runs were removed by name. The 19 older folders were not touched.

### Not verified

- The weekly Task Scheduler task was not registered again: the guide links to the README instructions, which were run on 2026-12-21. Registering a task changes the system, so it was left out.
- Mobile layouts of the new pages (the guide shows them on desktop only).

### Decisions pending user review

1. **Screenshots retaken.** All README images were replaced by current ones from the demo database, because several were stale. Alternative: keep the old images and retake only the stale ones; that would leave mixed versions. **Resolved 2026-12-23:** the user keeps them.
2. **New images are desktop-only.** Alternative: also take mobile versions (about 0.5 MB more). **Resolved 2026-12-23:** accepted unchanged by the user (desktop only).
3. **No Polish version.** ROADMAP says a Polish version is kept outside the repository; `.ast-local/` was off limits in this session, so it was not written. **Resolved 2026-12-23:** later, at the user's request.
4. **Overlap with the README.** The README keeps its "Log a session" section, which now partly repeats the guide. Alternative: shorten that README section to a summary with links into the guide. **Resolved 2026-12-23:** the README section is shortened.

### Next executable step

The user reads `docs/USER_GUIDE.md` on `docs/user-guide` and decides about merging and pushing. Done on 2026-12-23: see "Integration of the unattended session's branches".

## Integration of the unattended session's branches · 2026-12-23

At the user's request (2026-12-23):

| Branch | Outcome |
| --- | --- |
| `fix/e2e-temp-cleanup` | Fast-forwarded into `main` (`07c2b30..b8fad2f`), `main` pushed, branch deleted. It was never pushed, so there was no remote branch. |
| `docs/user-guide` | The README section "Log a session" was shortened to a summary with links into the guide (`6a9a943`). The branch was then rebased onto `b8fad2f`. Conflicts in CHANGELOG, HANDOFF and PROJECT_STATUS were resolved by keeping both entries. It was fast-forwarded into `main` (`b8fad2f..6a9a943`), `main` was pushed and the branch deleted. The new screenshots stay. |
| `docs/v0.4-plan-draft` | Rebased onto `main` after this section was committed and pushed to `origin` for review. **Not merged.** In the ROADMAP "Next step" conflict the V0.4 sentence was kept. |

### Checks (VERIFIED, 2026-12-23)

- **Documentation on the rebased `docs/user-guide`:**
  - The link checker (relative files, image paths and `#anchors` with GitHub slugs) covered README (67 links), USER_GUIDE (64), NOTEBOOK_NOTATION, HANDOFF, PROJECT_STATUS, ROADMAP and CHANGELOG. 0 broken.
  - All 25 images in `docs/images` are referenced by README or the guide.
  - No conflict markers are left in any Markdown file.
  - ESLint on `screenshots`, `e2e` and `playwright.config.ts` is clean, and `tsc --noEmit` is clean.
- **Old temporary folders:** the folders without a marker were removed from `%TEMP%` (decision 1 under "Maintenance · E2E and screenshot server folders"). No AST test server was running at the time. 17 were removed. 2 were skipped because access is denied even for listing them: `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, both from 2026-12-04. Removing them needs an administrator.
- **CI "Verify":** runs for `b8fad2f` and `6a9a943` had started (in progress when this was written). **Outcome, checked on 2026-12-23 through the public GitHub API (`/repos/…/actions/runs?head_sha=…`; `gh` is not installed):** the push runs for `b8fad2f`, `6a9a943` and `c256a34` on `main` each completed with `success` (finished 23:55, 23:56 and 23:58 UTC on 2026-12-22). The workflow runs on pushes to `main` and on pull requests only, so the pushed `docs/v0.4-plan-draft` has no run.

### Decisions taken by the user

- The E2E fix and the user guide are merged.
- The old unmarked folders are removed.
- The retaken screenshots stay.
- The README overlap is removed by shortening "Log a session".
- The Polish version of the guide comes later, outside the repository.

### Waiting for review

- **V0.4 plan draft** on `docs/v0.4-plan-draft` (on `origin`): `docs/plans/V0.4-draft.md` on that branch, with decisions D1–D17. No V0.4 code before the plan is approved.
- **From the E2E fix** (resolved 2026-12-23, accepted unchanged):
  - decision 2: the folder location stays in `%TEMP%`;
  - decision 3: a shell value of `AST_E2E_RUN_ID` is reused.
- **From the user guide** (resolved 2026-12-23, accepted unchanged): decision 2, the new images are desktop only.

### Next executable step

1. The user reviews the V0.4 draft on `docs/v0.4-plan-draft` and decides D1–D17.
2. The Polish version of the user guide, outside the repository, when the user asks for it.

## V0.4 · plan draft · written, awaiting the user's decisions · 2026-12-22

Unattended session. The user asked for a V0.4 Goal Forecasting plan draft with no implementation. Branch `docs/v0.4-plan-draft` from `main` (`07c2b30`), rebased onto `c256a34` and pushed to `origin` for review on 2026-12-23 at the user's request. Not merged.

### What was done

- `plans/V0.4-draft.md`, commit `d987835` on `docs/v0.4-plan-draft` after the rebase onto `c256a34` (it was `3e7f136` before the rebase; the status commit is `1385f67`), has 13 sections. On `feat/v0.4-goal-forecasting` the file is renamed to [plans/V0.4.md](plans/V0.4.md) with the user's decisions (see "V0.4 · decisions and checkpoint 1"):
  1. Goals from PROJECT_SPEC, ROADMAP and METHODOLOGY, and the principles (no probability of reaching a goal).
  2. Available data and its limits, checked on the demo data.
  3. Goal types and measurability.
  4. Baseline models (naive, moving average, linear regression, simple and Holt exponential smoothing), the evidence gates, the past-error band, the longest horizon and walk-forward rules without leakage.
  5. Stagnation detection.
  6. Plan effectiveness.
  7. Data model (migration `0005_v04`: `goals`, `goal_forecast_snapshots`, a `model_versions` row `ast-forecast-v1`, owner-scoped per DECISIONS 039).
  8. API.
  9. Interface.
  10. Tests.
  11. Checkpoints 0–6.
  12. Risks.
  13. Decisions D1–D17 for the user, each with a recommendation and alternatives.
- PROJECT_STATUS (header and a row "IN PROGRESS"), ROADMAP "Next step" and this section.

### Exploration behind section 2 (synthetic data only)

- Database: a fresh demo database made with `scripts/seed_demo.py` in the session scratchpad (outside the repository; demo end date 2026-12-16). The working database and `.ast-local/` were not opened.
- Method: a scratch Python script read session bests per comparison group from the V0.2b endpoint `/exercises/{id}/session-bests` through the application, then ran a walk-forward replay. Every forecast from an origin date t used only sessions dated on or before t, and its error was measured against the first later session h to h + 7 days after t. The script is not committed (decision D17).
- Observed (demo data, 17 groups):
  - 16–36 sessions per group, about 0.85–1.7 sessions a week.
  - 3 groups have no e1RM (more than 15 repetitions or no load); RIR-adjusted e1RM is sparse in machine groups.
  - Median session-to-session change of raw e1RM: 5.4% (90th percentile 16.7%, 167 pairs).
  - Walk-forward mean absolute error in kg, naive / MA3 / linear 56 days / SES 0.3 / Holt:
    - 14 days: 8.38 / 7.23 / 7.74 / 7.34 / 6.99 (n 115)
    - 28 days: 8.24 / 6.56 / 7.26 / 6.77 / 6.58 (n 103)
    - 56 days: 4.37 / 5.49 / 7.37 / 5.22 / 4.80 (n 70)
  - Every model had negative bias.
- These figures describe the generator of the demo data, not real training. The draft says so and proposes replacing them with a committed replay report in checkpoint 1.

### Checks

| Check | Result |
| --- | --- |
| Links in the draft (scratch link checker, also used for the user guide) | VERIFIED: 5 links, 0 broken |
| Cited decision numbers against DECISIONS.md | VERIFIED by reading: 012, 013, 024, 039, 041, 047, 049, 052. One wrong citation (missing RIR cited as 024) was corrected to METHODOLOGY "Estimation" before the commit. |
| No probability or likelihood wording in recommendations | VERIFIED by search: the only matches state that no probability is shown |
| Tests | Not run: the branch changes documentation only |

### Decisions pending user review

- **D1–D17 in section 13 of the draft.** Each has a recommendation and alternatives. Nothing in V0.4 should be built before the user decides them and approves the plan (AGENTS.md: build and test the current release before the next one).
- **decision pending user review:** the file is named `V0.4-draft.md`, not `V0.4.md` as earlier plans were. The safest variant keeps "draft" in the name until approval; rename it on approval. **Resolved 2026-12-23:** renamed to `V0.4.md` with the user's decisions on `feat/v0.4-goal-forecasting`; the status stays "proposal" until the user accepts checkpoint 1.
- **decision pending user review:** ROADMAP "Next step" is edited on this branch and on `docs/user-guide`. Merging both gives a one-line conflict; keep the V0.4 sentence and drop "The user guide follows" once the guide is merged. **Resolved 2026-12-23:** in the rebase onto `main` the V0.4 sentence was kept, as the user asked.

### Next executable step

1. The user reviews the draft and decides D1–D17.
2. Rename the draft to `plans/V0.4.md` with the decisions applied, then start checkpoint 0 on a new branch from `main`. Done on 2026-12-23 on `feat/v0.4-goal-forecasting`: see the next section.

## V0.4 · decisions and checkpoint 1 (research only) · done, awaiting the user's acceptance · 2026-12-23

Session with the user (Claude, no subagents). Branch `feat/v0.4-goal-forecasting` from `docs/v0.4-plan-draft` at `1385f67`, clean worktree at the start. No product code in this stage: the user accepts checkpoint 1 before any of it. Not merged, not pushed.

The user's decisions: D1–D3, D6 and D8–D17 as recommended; D4, D5 and D7 changed (recorded in [plans/V0.4.md](plans/V0.4.md), section 13). Tasks: the plan with the decisions; `research/forecast_replay.py` with leakage tests and a demo report, including why naive at 56 days had a smaller error than at 14 days in the draft; a read-only replay of the working database written only to `.ast-local/`; a proposal of model, parameters and thresholds; the stale CI status and draft hash in this file (fixed above); E2E decisions 2 and 3 and the desktop-only screenshots accepted unchanged (marked above).

### Delivered

| Item | Where |
| --- | --- |
| Plan with the decisions, renamed from `V0.4-draft.md` | [plans/V0.4.md](plans/V0.4.md): sections 2–5, 8–13 revised; section 14 holds the results and proposals P1–P7 and the open decision D18 (current level). The pure rename was staged by `git mv` and landed in the research commit `4e82944`; the content changes are in the docs commit after it. |
| Replay script | `research/forecast_replay.py` (commit `4e82944`). Reuses the progression replay's database reading and output rules (`check_output`, `read_only_engine`, `load_inputs`) by loading that script. |
| Demo report | [research/forecast-replay.md](../research/forecast-replay.md), generated on a clean tree at `4e82944` |
| Tests | `tests/test_forecast_replay.py`, 35 tests (25 of them the generated-history leakage property) |
| Private report | `.ast-local/forecast-replay.md` (Git-ignored, `git check-ignore` confirms); not committed, and its counts are not copied into the repository |
| Docs | PROJECT_STATUS (header and two rows), ROADMAP "Next step", CHANGELOG "Unreleased", research/README |

### Findings

- **The draft's naive figures are reproduced exactly** (8.38, 8.24, 4.37 kg; n 115, 103, 70), so the smaller 56-day error is not a bug. It comes from the demo's deload cycle (the raw e1RM ignores RIR; 8 weeks is the distance between two deloads) and from a smaller, earlier set of 56-day forecasts. On common origins naive is 4.1 / 5.3 / 4.1% at 14 / 28 / 56 days. Plan section 14.2.
- **Repetition changes create artificial jumps:** at constant strength 12 → 8 repetitions moves the raw e1RM by −8.7% to +3.7% depending on the person's curve. Proposal: a current repetition range (±2 around the median of the last 3 points) for level, trend, pace and stagnation, with `rep_range_changed`. Plan section 14.4.
- **Proposed trend (fixed before the user's replay):** least squares over the last 84 days of the current range, ≥ 6 points spanning ≥ 42 days. Gate per horizon: ≥ 20 forecasts, ≥ 3 groups with ≥ 3 each, ≥ 10 distinct target dates, MAE ≥ 10% below naive. On the demo it passes only at 14 days (skill +0.1009) and 84 days (+0.16).
- **The user's database is too short and sparse for a trend:** no horizon meets the gate's evidence with either series. Counts per threshold are in the private report and in the session's final message.
- **Data-quality observations** from the private replay were given to the user in the session only.

### Checks (VERIFIED, 2026-12-23)

| Check | Outcome |
| --- | --- |
| `python -m pytest -q -p no:cacheprovider` | 676 passed (641 before + 35 new), 1 known HTTPX warning |
| `ruff check backend scripts tests research`; `ruff format --check …` | All checks passed; 86 files already formatted |
| Negative leakage checks (temporary edits of the script, restored byte for byte from a scratch copy) | A forecast that saw the next point: 25 of 25 leakage cases failed. A load that used the latest body mass of all: 25 of 25 failed, at the assertion on points up to the cutoff. Restored: 35 passed. |
| Demo report determinism | A second run gave a byte-identical file |
| Working database read-only | SHA-256 of `.ast-local/ast.sqlite3` identical before and after every replay; no `-wal` or `-shm` file appeared |
| Links (scratch link checker: files and `#anchors`) | plan, HANDOFF, PROJECT_STATUS, ROADMAP, CHANGELOG, research README, the report and README: 96 links, 0 broken |
| CI status of `b8fad2f`, `6a9a943`, `c256a34` | `success` each (public GitHub API) |

Not run: the frontend checks and Playwright, because no frontend file changed; Alembic, because no migration changed.

### Decisions pending user review

1. **Accept or change proposals P1–P7** (plan section 14.6): model, series, gate, horizons, past error, measurability.
2. **D18, the current level:** median of the last 3 points of the current range (recommended) or the last point.
3. **P5, gate per horizon or the stricter rule** (every shorter horizon must pass too).
4. **The plan's own approval** (checkpoint 0), together with the above.

### Next executable step

1. The user reviews plan section 14 and the demo report, and decides P1–P7 and D18.
2. Then: METHODOLOGY "V0.4 goal forecasting" and DECISIONS entries for the accepted values (D1–D18, P1–P7), and checkpoint 2, the pure package `ast_app.forecasting`, on this branch. Done on 2026-12-23: see the next section.

## V0.4 · implementation (checkpoints 2–5) · done, awaiting review · 2026-12-23

Session with the user (Claude, no subagents) on `feat/v0.4-goal-forecasting` from `7b8d358`, clean worktree at the start.

### The user's instructions (2026-12-23)

- **Decisions:**
  - P1–P7 accepted.
  - D18: the median of the last 3 points.
  - P5: the gate per horizon. For a deadline between evaluated horizons the next longer horizon decides, and beyond the longest evaluated horizon no trend is shown.
- **Addition 1:** in stagnation, a noise band above a configured limit gives "not assessed" with `inconsistent_history`, never "stalled". The limit is to be proposed from a starting point of 15%. Test: a very noisy group is neither stalled nor declining.
- **Addition 2:** a target outside the group's current repetition range (105 kg × 1 against sets of 6–8) gets `target_outside_rep_range`. It carries a note that the remaining difference depends on the e1RM conversion and can be understated or overstated by a few percent, and the best measured result always beside it. Tests.
- **Order of work:** first the accepted values in the plan, METHODOLOGY and DECISIONS; then checkpoints 2–5, a commit after each; USER_GUIDE and the demo replay updated too.
- **Working database:** not touched. Migration 0005 is applied to it only after the merge and at the user's request.
- **Verification:** pytest, Ruff, Alembic up and down, ESLint, `tsc`, Vitest, build, and Playwright with `--repeat-each=3` for the new tests. Screenshots of the new pages are reviewed.
- **Limits:** stop after a finished checkpoint if the limit nears, with the next step here. No merge, no push. A review checklist here at the end.

### Stage 0 · accepted values in the documents · done

- METHODOLOGY: new section "V0.4 goal forecasting (rules `ast-forecast-v1`)". "Deferred" (V0.2a) and the planned-work paragraph now point to it.
- DECISIONS 059–065.
- Plan: status approved, D18 and the additions in section 13, a new section 14.7 (P8 noise limit 10%, P9 spread of `target_outside_rep_range`, choices made while implementing), measurability table and checkpoint states.
- PROJECT_STATUS: header and rows.
- **The noise limit (P8): 10%, not 15%.** Demo bands are 3.7–7.1% (pooled 5.4%). At 15%, a four-week fall of up to 15%, more than a deload week, would read as "stalled". For the user to confirm (review checklist).
- **The spread in addition 2, computed:** for 1 against 7 repetitions, 0.15 / 1.37 / 1.90% of the level under Lombardi / Brzycki / Epley. For 8 against 12, −2.44 to +8.03% (scratch computation with `estimate_e1rm`, the same as the replay's constant-strength table).
- **Choices for the user's review:**
  - Repetition goals show no trend scenario (`trend_not_validated`).
  - A forecast's gate horizon counts from the last point.
  - "Recent break" is a note, not a state.
  - `no_recent_session` makes a goal partly measurable.

### Checkpoint 2 · pure package `ast_app.forecasting` · done

- **Files:**
  - `backend/ast_app/forecasting/config.py`: `ForecastConfig` `ast-forecast-v1` and its payload hash.
  - `series.py`: group histories, the e1RM series with the 11–15 fallback, the current range, the level, the rhythm and breaks.
  - `evaluation.py`: the trend `fit_trend`, `walk_forward`, past error and the per-horizon gate with `Gates.judged_at`.
  - `stagnation.py`: ordered checks, with the noise limit before any label.
  - `goals.py`: `GoalSpec`, attainment, the best measured result, the repetition series, measurability, the conversion spread, forecasts at the display dates and the deadline, the fastest pace, the schedule, plan effectiveness and `forecast_goal`.
  - `__init__.py`.
- **Imports:** only the stdlib, `ast_app.domain` and `ast_app.analytics`. A test enforces this.
- **Tests:** `tests/test_forecasting.py`, 80 tests:
  - equality with the research replay's `naive` and `linear_84_range`, including the gates, on 12 random histories without low points;
  - nothing after as_of changes the gates or a goal forecast (10 seeds);
  - stagnation scenarios: steady gain, plateau, five sessions without a best, one weak session, sustained decline, a very noisy flat or falling group (not assessed, `inconsistent_history`; stalled or declining without the limit), after a break, repetition change, sparse history, old last session;
  - `target_outside_rep_range` for 105 × 1 against 6–8 (spread 0.2–1.9%, best measured result beside it, still measurable) and within tolerance (no note);
  - the spread table from P9;
  - attainment (working, AMRAP, back-off only; assistance; bodyweight);
  - measurability codes, gates, horizons, schedule, effectiveness.
- **Findings while testing:**
  - The longest horizon (min(182, span)) always comes before the evaluated horizons, because the config forbids `max_horizon_days` above the longest evaluated horizon. Beyond it, both forecasts are empty (`beyond_longest_horizon`). `beyond_evaluated_horizons` remains only as a defensive branch.
  - Without the noise limit, the very noisy falling test history reads as "stalled", not "declining": its four-week change stays inside a 25% band. This is the case the limit exists for.
- **VERIFIED, 2026-12-23:**
  - `.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`: 756 passed.
  - `ruff check backend scripts tests research`: clean.
  - `ruff format --check backend scripts tests research`: 93 files formatted.
- **Next step:** checkpoint 3 (done, below).

### Checkpoint 3 · migration 0005, models, API, owner scoping · done

- **Migration `0005_v04`** (`backend/migrations/versions/0005_v04_goals.py`):
  - creates `goals` (owner FK, choice and range checks, `revision`) and `goal_forecast_snapshots` (`goal_id` with ON DELETE CASCADE, `model_version_id`, `generated_on`, JSON);
  - rebuilds `ck_model_versions_kind` to accept `forecast`;
  - the downgrade logs the counts of goals, snapshots and forecast rules versions, deletes those versions and restores the 0004 check.
- **Models:** `Goal`, `GoalForecastSnapshot`; `domain.GoalRecordStatus` (`active`, `abandoned`).
- **API** `backend/ast_app/goals.py`, 10 owner-scoped endpoints:
  - `GET`/`POST /goals`, `POST /goals/preview` (writes nothing);
  - `GET`/`PUT`/`DELETE /goals/{id}`, with `PUT` refusing a stale `revision` with 409;
  - `GET /goals/{id}/forecast`;
  - `POST`/`GET /goals/{id}/forecast-snapshots`;
  - `GET /analytics/stagnation`.
  - A foreign or unknown goal returns 404, and foreign equipment returns 404 "Equipment not found.".
  - A merged exercise resolves to the survivor.
- **Next session:** each group carries `stagnation` (`StagnationRead`, shared from `progression.py`).
- **Progression:**
  - `progression.model_version` takes `kind`, so the forecast rules get a `forecast` row on the first snapshot.
  - Its 409 text is now generic: "Nothing is saved, so saved results stay reproducible." The existing test checks only the first sentence.
- **Catalog merge:** moves goals to the surviving exercise and raises their revision.
- **Performance:** the 10,000-set forecast took 1.09 s at first, against the plan's 1 s.
  - `walk_forward` and the fastest pace now read only each origin's windows by bisection.
  - This is equivalent: a window of fewer than 3 points cannot hold the 6 a trend needs. The replay-equality and leakage tests pass unchanged.
  - Measured afterwards: 0.54 s.
- **Tests:**
  - `tests/test_goals_api.py`, 26 tests: CRUD, validation, preview, revision, abandon, reached and expired, `as_of`, recomputation after a workout edit, snapshots with the 409 on a changed hash, merge, stagnation in both places, plateau, calendar ends, performance.
  - `tests/test_migration_0005.py`, 5 tests.
  - `test_owner_scoping.py`: 36 → 46 scoped endpoints; `/goals` and `/analytics/stagnation` added to the personal reads; a two-way goals test. The "every response differs" check skips `/goals`, which is empty for both owners in that test.
  - `test_migration_0003/0004`: pinned to their own revision, and expect 0005's tables in the difference from head.
- **VERIFIED, 2026-12-23:**
  - `pytest`: 789 passed.
  - `ruff check` and `ruff format --check`: clean.
  - Alembic on a scratch database in the session scratchpad: `upgrade head`, `check` gave "No new upgrade operations detected", `downgrade 0004_v031`, `current` gave `0004_v031`, `upgrade head`, `current` gave `0005_v04 (head)`, `check` clean.
  - The working database was not opened.
- **Next step:** checkpoint 4, the frontend.
  - Types and `messages.goals`.
  - Goals page and form with preview.
  - Goal page with chart and table.
  - The stagnation line in Next session.
  - Vitest and Playwright `goals.spec.ts` with `--repeat-each=3`.

### Checkpoint 4 · frontend · done

- **Types and copy:**
  - `types.ts`: the goal, forecast, gate, schedule, effectiveness and stagnation types; `GroupTarget.stagnation`.
  - `messages.ts`: `goalLabels` and `messages.goals`. No probability words. A Vitest scan of the whole goals copy enforces this, allowing only "low confidence".
- **Formatting:** `goals-format.ts` holds the pure helpers.
  - Target, remaining difference, deadline, the best set, reasons, notes with the conversion spread, pace, forecasts, the gate result, stagnation, the chart data and its summary, and the form state to `GoalInput`.
  - Tested in `tests/goals-format.test.ts`.
- **Pages:**
  - `goals.tsx` (lazy) holds the list, active and abandoned.
    - The form picks the exercise and a group from the exercise's session bests.
    - A live check (`POST /goals/preview`, 300 ms debounce) shows measurability, the reasons, the `target_outside_rep_range` note and the best measured result before saving.
  - `goal.tsx` (lazy) is the goal page:
    - the state, measurability and facts;
    - a Recharts chart with the noise band, target, deadline, no-change and trend lines, and the series with low-confidence and outside-range points marked;
    - a data table twin;
    - forecasts by date;
    - "Evidence from your history", the gate per horizon;
    - effectiveness and saved forecasts;
    - Edit, Abandon or Make active again, and Delete behind a dialog.
  - Navigation: a "Goals" item (`Flag` icon), `#/goals` and `#/goals/{id}`.
- **Next session:**
  - A stalled or declining group shows one line: "Stagnation: …" under its target, and the same in the "Why" list.
  - Other states show nothing.
- **Found by E2E:**
  - Long group names in the form's select, and the wide gate table, widened the page: 691 px at 412 px on mobile, and 1422 px at 1280 px on desktop.
  - Fixed as for `.records-group`: `minmax(0, 1fr)` columns on `.goal-page-wrapper`, `.goal-form` and `.goal-page`, and the form's selects shrink.
- **Existing test adjusted:** `e2e/muscle-map.spec.ts` (mobile) failed in the full suite.
  - Cause: the extra navigation item makes the mobile header taller. Focusing the chest region scrolls the page, and the pointer left over the shoulders by the earlier tap then hovers that region and swaps the tooltip.
  - As in the strength chart test (P3-4), the pointer moves off the figure before the focus.
  - The app is unchanged.
- **VERIFIED, 2026-12-23** (from `frontend` in PowerShell):
  - `npx.cmd tsc --noEmit`: clean.
  - `npm.cmd run lint`: clean.
  - `npm.cmd test`: 10 files, 78 tests passed.
  - `npm.cmd run build`: built, no chunk warning.
    - Main chunk 349.82 kB (gzip 106.02). The last recorded size was 320.15 kB, at V0.2c; V0.3 recorded none. `messages.ts`, with V0.4's goals copy, is in the main chunk.
    - Lazy chunks: `goals` 7.87 kB, `goals-format` 12.34 kB, `goal` 34.56 kB (Recharts stays in `charts`).
  - `npx.cmd playwright test e2e/goals.spec.ts --repeat-each=3` (`AST_E2E_BROWSER_CHANNEL=chrome`): 12 passed.
  - `e2e/muscle-map.spec.ts --repeat-each=3`: 15 passed, 3 skipped (the hover test on mobile, as before).
  - Full Playwright suite, once: 35 passed, 1 skipped (the hover test on mobile).
- **Next step:** checkpoint 5.
  - Docs: ARCHITECTURE, DATA_DICTIONARY, USER_GUIDE, README, CHANGELOG, ROADMAP, PROJECT_STATUS.
  - Versions 0.4.0a1 / 0.4.0-alpha.1.
  - Demo goals in `scripts/seed_demo.py`.
  - Screenshots of the new pages, reviewed.
  - The replay regenerated with the accepted config and a stagnation section.
  - Full verification and the review checklist.

### Checkpoint 5 · demo goals, versions, screenshots, replay, docs · done

- **Demo goals** (`scripts/seed_demo.py`, D16):
  - `GOALS` holds five goals, saved through `GoalInput`, `checked_group` and `apply_goal` with the demo note. Deadlines count from the end date, so other `--end-date` values still work.
  - Bench press 115 kg × 1 shows `target_outside_rep_range` against the demo's 3–7, spread −2.5 to +1.8%, best measured 105 × 1.
  - Back squat 135 × 5, within its range.
  - 15 pull-ups, a repetition goal.
  - Incline 32 × 8, reached on 2026-12-10.
  - Deadlift 180 × 4, abandoned, with `faster_than_history`.
  - `is_demo_database` still checks only workouts and measurements, so an older demo without the goals table can still be replaced.
  - New test `test_the_demo_goals_fill_the_goals_pages`.
- **Versions:** 0.4.0a1 in `pyproject.toml` and `ast_app/__init__.py`; 0.4.0-alpha.1 in `frontend/package.json` and both places of `package-lock.json`.
- **Screenshots:** `goals` and `goal` (desktop and mobile) added to `screenshots/readme.spec.ts`. Every other image was retaken because the navigation gained "Goals".
- **Found in the screenshots, fixed:**
  - A reached goal also showed "Remaining: +2.51 kg", the estimated level against the target. That contradicts a goal a logged set already reached. `remainingText` now gives nothing for a reached goal, and the goal page hides the required pace and the schedule for it (Vitest case added).
  - In the list, "Current level: 143.23 kg" next to "135 kg × 5" read like a load. The list now uses the goal page's wording: "… estimated 1RM (median of the last 3 sessions)".
  - The forecasts table was wider than its panel on desktop. Its past-error cell puts the two forecasts on labeled lines, which wrap.
- **Replay** (`research/forecast_replay.py`, `research/forecast-replay.md`):
  - The configuration is labeled "ast-forecast-v1 (accepted 2026-12-23)".
  - A test checks every shared value against the product's `ForecastConfig`.
  - New section "Stagnation" counts the product's `assess_stagnation` states of every active group every 7 days. The demo gives:

    | State | Group-dates |
    | --- | --- |
    | Stalled | 31 (3 in deload weeks) |
    | Declining | 6 |
    | Not stalled | 131 |
    | Not assessed, `few_sessions` | 100 |
    | Not assessed, `inconsistent_history` | 16 |
    | Not assessed, `rep_range_changed` | 8 |

  - Noise bands reached 13.8% (leg press) at some dates. METHODOLOGY's paragraph on the noise limit now says so.
  - Two new tests, 37 in the file.
  - The report was regenerated on the clean tree after the checkpoint 5 commit `f833198`, so its manifest names that base commit. It is committed on its own, together with this note.
- **Docs:**
  - ARCHITECTURE: the forecasting package and router, 10 endpoints, the goal contracts, write consistency, owner scoping and migration 0005.
  - DATA_DICTIONARY: schema at `0005_v04`, `goals`, `goal_forecast_snapshots`, and the `model_versions` kinds; `goals` removed from the planned extensions.
  - USER_GUIDE: new section 14 "Set goals and follow their forecasts", the stagnation line in section 13, sections 15–17 renumbered with their links, the demo goals, and "goals are not in CSV".
  - README: version, summary, screenshots, "Upgrade a V0.3.1 database", guide links.
  - Also CHANGELOG 0.4.0a1, ROADMAP (V0.4 row, "Out of scope after V0.4", next step), PROJECT_STATUS, `research/README.md` and `research/demo-data.md`.
- **VERIFIED, 2026-12-23**, after the last code change (repository root unless noted):
  - `pytest -q -p no:cacheprovider`: 792 passed.
  - `ruff check` and `ruff format --check` (backend, scripts, tests, research): clean, 97 files.
  - `pip check`: no broken requirements.
  - Alembic on a new scratch database in the session scratchpad (`AST_DATABASE_URL`):
    - `upgrade head`, then `check`: "No new upgrade operations detected";
    - `downgrade 0004_v031`, then `current`: `0004_v031`;
    - `upgrade head`, then `current`: `0005_v04 (head)`; `check` clean.
  - From `frontend`:
    - `npx.cmd tsc --noEmit` and `npm.cmd run lint`: clean.
    - `npm.cmd test`: 78 passed.
    - `npm.cmd run build`: no chunk warning; main chunk 349.82 kB; `goal` 34.75 kB, `goals` 7.89 kB, `goals-format` 12.36 kB.
  - `npx.cmd playwright test e2e/goals.spec.ts --repeat-each=3`: 12 passed.
  - Full Playwright suite, once: 35 passed, 1 skipped (the hover test on mobile).
  - `npm.cmd run screenshots`: 29 passed, 5 skipped (desktop-only and print cases), then the goals cases again after the fixes, 4 passed. Every new image reviewed on desktop and mobile; each is under 300 KB.
  - The working database `.ast-local/ast.sqlite3` was not opened. Migration 0005 is not applied to it.

### Review checklist · V0.4 (for the user, or a separate read-only session)

Review `7b8d358..feat/v0.4-goal-forecasting` against [plans/V0.4.md](plans/V0.4.md) sections 13–14, METHODOLOGY "V0.4 goal forecasting" and DECISIONS 059–065.

1. **The noise limit (P8): 10%, not the suggested 15%.** Confirm or change `stagnation_max_noise_pct`.
   - At the demo's end date bands are 3.7–7.1%.
   - Over its history they reach 13.8%, and 16 of 300 group-dates are `inconsistent_history` (replay, "Stagnation").
   - A change needs a new rules version, because the config hash is stored with saved forecasts.
2. **Choices made while implementing** (plan 14.7), each to confirm:
   - Repetition goals show no trend (`trend_not_validated`).
   - A forecast's gate horizon counts from the series' last point, not from the reference date. In the demo screenshot, the date "in 4 weeks" is judged at 56 days, because the last point is 2 days before the reference date.
   - "Recent break" is a note, not a state.
   - `no_recent_session` makes a goal partly measurable.
3. **Reached goals** hide the remaining difference, the required pace and the schedule. This was decided from the screenshots, not in the plan.
4. **`target_outside_rep_range`:**
   - The text on the bench press goal page: "may be understated or overstated by a few percent", the range "2.5% smaller and 1.8% larger", and the best measured result beside it.
   - The sign convention of `conversion_spread`: positive means the true difference is larger than shown.
5. **No probability:**
   - read `messages.goals` and both pages;
   - the Vitest scan bans probability words except "low confidence";
   - the past error is labeled "80% of past forecasts were closer", which describes past errors and makes no claim about the goal.
6. **Owner scoping** (DECISIONS 039):
   - `goals.user_id` is not null;
   - snapshots are reached only through `get_goal`;
   - a foreign goal or equipment returns 404;
   - `tests/test_owner_scoping.py` counts 46 scoped endpoints.
7. **Migration 0005:**
   - Upgrade, downgrade and upgrade on V0.3.1 data (`tests/test_migration_0005.py`).
   - The downgrade deletes the forecast rows of `model_versions` before restoring the kind check.
   - The rebuild of `ck_model_versions_kind` is a batch operation with foreign keys off (ARCHITECTURE "Write consistency").
8. **Performance:** 10,000 sets in 0.54 s (`test_goals_api.py`). `walk_forward` and the fastest pace read each origin's windows by bisection; the equality and leakage tests guard this.
9. **Frontend:**
   - The goal chart's band appears only at distances with evidence (4 and 8 weeks in the demo), so it is a trapezoid rather than a full band.
   - Keyboard access to the data table and the evidence `details`.
   - No horizontal overflow at 412 px (E2E).
10. **Main chunk** 349.82 kB (320.15 kB last recorded, at V0.2c). `messages.ts` with the goals copy is in it; the pages are lazy.
11. **Changed outside V0.4's files:**
    - `e2e/muscle-map.spec.ts` moves the pointer off the figure before focusing a region (the strength chart test's P3-4 pattern). The extra navigation item had shifted the mobile layout under the resting pointer.
    - The progression 409 text is now generic.
    - `test_migration_0003/0004` are pinned to their own revisions.
12. **After the review, at the user's request only:**
    - merge;
    - back up the working database: `.\.venv\Scripts\python.exe scripts\backup_db.py --to <backup folder>`, which checks the copy with `PRAGMA integrity_check`;
    - `.\.venv\Scripts\python.exe -m alembic upgrade head` to `0005_v04`;
    - push.

## V0.4 · independent review (checkpoint 6) · findings recorded and fixed; work paused · 2026-12-23/24

A separate read-only session (Claude) reviewed `c256a34..3a966d5` against plan sections 13–14, METHODOLOGY "V0.4 goal forecasting" and DECISIONS 059–065, with an acceptance test on a copy of the user's database (copy made with `scripts/backup_db.py`, migrated up, down and up, API on loopback; working database opened read-only, hash unchanged). Personal figures are only in `.ast-local/review-v04-20261223.md`.

### Result

- **No P1.** 5 P2 and 15 P3.
- **VERIFIED in the review, 2026-12-23:** 792 pytest, Ruff check and format, `tsc`, ESLint, 78 Vitest, build (main chunk 349.82 kB), `e2e/goals.spec.ts --repeat-each=3` (12 passed).
- **Confirmed correct:** no future leakage (code and a probe on the user's history at three reference dates with later sets changed and a later body mass added); relative errors pooled only in percent; attainment only by a logged working, AMRAP or back-off set; recomputation after a workout edit and a delete; body mass on or before each date; inverted hardness of assistance; catalog merge; migration 0005 both ways, also with goals and a snapshot; owner scoping on the running API with a second owner (all 404); no probability or causal wording.
- **Accepted by the user (before the review):** noise limit 10%; reached goals hide the remaining difference; no trend for repetition goals; "recent break" as a note; main chunk size.

### Findings (all accepted by the user on 2026-12-23, with the clarifications below)

| # | Finding | Where | Fix (accepted) |
| --- | --- | --- | --- |
| P2-1 | The walk-forward scores horizon h on targets h to h + 7 days after the origin, but `Gates.judged_at` picks the smallest h ≥ H, so a forecast 29–35 days after the last point is judged at 56 days. | `forecasting/evaluation.py` `walk_forward`, `Gates.judged_at` | Judge H at the smallest h with H ≤ h + `target_window_days`. Boundary tests 28, 35, 36 (and 21, 22, 63, 64, 189, 190). |
| P2-2 | `rep_range_changed` fires for a single session outside the range (a one-rep test day among sets of 4–8, one 13-rep set among 8–12); `previous_repetitions` can lie inside the current range. On the user's data both `rep_range_changed` groups were such cases. | `forecasting/goals.py` measurability, `forecasting/stagnation.py`, `forecasting/series.py` `current_range` | A change only when most of the last points before `changed_on` (2 of 3) are outside the range and their median is too; `previous_repetitions` from outside points only; otherwise `few_sessions`. Tests: single test day, single AMRAP, real 12 → 8, alternating 5/10. |
| P2-3 | The past-error band and the "No change" error column use naive (the last point), but the no-change line is the median of the last 3 points. | `forecasting/goals.py` `_forecast_at`, `frontend/src/goals-format.ts` `goalChartData` | **User clarification:** the median of 3 becomes a walk-forward model; the band and the no-change error use it. The trend passes a gate only if its MAE is at least 10% below both naive and the median of 3. |
| P2-4 | `faster_than_history` can rest on one fitted window, and gives no count. | `forecasting/goals.py` `_fastest_pace`, `forecast_goal` | Report the number of fitted windows and their span; the note needs at least 4 windows whose origins span at least 28 days, otherwise `fastest_pace` is reported as not comparable. |
| P2-5 | The gate pools every series quality: on the user's data all forecasts came from low-confidence fallback series, several from a group above the noise limit, and some compare points outside the origin's current range. | `forecasting/evaluation.py` `walk_forward`, `gate` | **All four points:** evidence only from the goal series' confidence class (normal or low-confidence fallback); groups whose noise band is above the limit at the origin are left out; targets outside the origin's current range are skipped, and naive is the last current-range point; the evidence table shows the class. |
| P3-1 | "Not assessed: Not assessed: …" on the goal page. | `frontend/src/goal.tsx` (stagnation row of `Facts`) | Label only once. |
| P3-2 | Stagnation returns `few_sessions` when there is no level 28 days earlier, whose text ("fewer than 6 sessions in the last 8 weeks") is then false; `level_before` has no recency limit. | `forecasting/stagnation.py` | Own reason `no_level_before`; the earlier level only from points within the stagnation window. |
| P3-3 | "Too far ahead … (more than N days)" for a deadline fewer than N days ahead (the limit counts from the last session); "more than 0 days" for one session. | `messages.ts` `forecastReasons.beyond_longest_horizon`, `forecasting/goals.py` | Say "more than N days after your last session on …"; for a series spanning 0 days, its own reason `single_session`. |
| P3-4 | The default rhythm (7 days) is called "your usual rhythm" with fewer than 2 gaps; "median of the last 3 sessions" with fewer than 3. | `messages.ts` `scheduleLine`, `levelValue`; schedule in `forecasting/goals.py` | Flag a default rhythm and the number of points behind the level. |
| P3-5 | A reached goal still shows the `target_outside_rep_range` note about the hidden remaining difference. | `forecasting/goals.py` notes | No such note for a reached goal. |
| P3-6 | Percent per week rounded to one decimal gives "+0%". | `frontend/src/goals-format.ts` `paceText`, `noteText` | Two decimals for weekly paces. |
| P3-7 | The stalled line reads "level X kg–X kg" (both ends equal) for estimates. | `messages.ts` `stagnationText.stalled`, `goals-format.ts` | "estimated 1RM …", one value when equal, low-confidence flagged. |
| P3-8 | `not_stalled` text is generic; with a band near 0 a tiny change decides between stalled, not stalled and declining. | `forecasting/stagnation.py`, `forecasting/config.py`, `messages.ts` | **User decision:** a lower bound of the noise band, 2% (`stagnation_min_noise_pct`); the text says which condition holds. |
| P3-9 | The form preview shows "Current level" without "estimated 1RM". | `frontend/src/goals.tsx` preview | Use `levelValue`. |
| P3-10 | "a logged set reaches the goal" reads like a promise. | `messages.ts` `alreadyAbove` | "only a logged set … counts". |
| P3-11 | "a few percent" next to a spread that can be larger than the remaining difference itself. | `messages.ts` `notes.target_outside_rep_range` | Drop "a few percent"; give the spread. |
| P3-12 | A normal point is preferred on a date even when only its low-confidence set lies in the range, so the date drops out. | `forecasting/series.py` `build_histories`, `e1rm_series` | **User decision:** in the low-confidence fallback series a date's point is the highest e1RM of its sets up to 15 repetitions; the normal series still uses only sets up to 10. |
| P3-13 | The goal page and the walk-forward choose points, the trend window and the horizon differently (trend window from the reference date, horizon from the last in-range point, naive from any range). | `forecasting/goals.py`, `forecasting/evaluation.py` | **User decision:** one set of functions for both: points, trend window anchored at the last point, horizon from it. |
| P3-14 | No API test for a delete, or an edit lowering a load, reverting a reached goal; an assistance target at or above body mass gives no target value without a reason. | `tests/test_goals_api.py`, `forecasting/goals.py` `effective_target_load` | Tests; reason `assistance_above_body_mass`. |
| P3-15 | DECISIONS 063 still says repetition goals are pending review. | `docs/DECISIONS.md` | Record the user's acceptance. |

### Session paused by the user · 2026-12-24 · status of the stages

The user gave an unattended five-stage instruction (0, A, B, C, D, then a final report) and paused the session on 2026-12-24 during stage A. Its full text, translated, is kept below so that a new session needs nothing else.

| Stage | Status | Commits |
| --- | --- | --- |
| 0 · Record the review findings in HANDOFF.md with code locations | **Done** | `dfadda0` |
| A · Implement the fixes, tests, docs, replay, screenshots, full verification, repeat the acceptance test on a fresh copy of the user's database | **Done** (resumed 2026-12-24; repeat of the acceptance test below) | `e015c97` backend, `edcd625` frontend, `d3b59bd` perf, `958b0d3` docs and replay section, `8a90ef4` replay regenerated, `d90da3d` screenshots and copy, then this handoff |
| B · Merge, push, CI; back up and migrate the working database; delete the scratch copies | **Done** (2026-12-24) | `main` = `origin/main` = `7c9060b`, record `65f18f9` |
| C · Polish user guide in `.ast-local/USER_GUIDE.pl.md` | **Done** (2026-12-24) | none by design: the file is Git-ignored |
| D · Draft plan for V0.5 on `docs/v0.5-plan-draft` | **Done** (2026-12-24) | `5ea1863` on `docs/v0.5-plan-draft`, pushed, not merged |

**State at the pause on 2026-12-24** (historical; the current state is under "Stages C and D" below):
- `main` and `origin/main` at `c256a34`. `feat/v0.4-goal-forecasting` is 17+ commits ahead, **not merged, not pushed**. `docs/v0.4-plan-draft` exists locally (pushed earlier, not merged).
- The user's working database `.ast-local/ast.sqlite3` is **unchanged at migration `0004_v031`**: SHA-256 equal to the value recorded before the review, size and mtime unchanged (2026-12-22). No goals in it.
- Scratch copies of the user's database (made with `scripts/backup_db.py`, outside the repository) are in this session's scratchpad folder `review-v04`, including `review-v04/rerun/copy.sqlite3`, migrated to `0005_v04` for the repeat of the acceptance test. They contain personal data; stage B deletes them. No server or background job is running.

**Verification of stage A, VERIFIED on 2026-12-24** (after commit `d90da3d`; nothing changed in code since):
- `pytest`: 823 passed (110 in `test_forecasting.py`, 27 in `test_goals_api.py`). Ruff check and format clean; `pip check` clean.
- Alembic on a scratch database: `upgrade head`, `check` ("No new upgrade operations detected"), `downgrade 0004_v031`, `upgrade head`, `current` = `0005_v04 (head)`.
- `tsc --noEmit` and ESLint clean; Vitest 82 passed; `npm run build` passed, main chunk 351.31 kB (was 349.82 kB; size accepted by the user).
- Whole Playwright suite (installed Chrome): 35 passed, 1 skipped (the known hover test on mobile). `npm run screenshots`: 29 passed; `goal-desktop.png` and `goal-mobile.png` retaken.
- Research replay regenerated at a clean commit (`8a90ef4`); `tests/test_forecast_replay.py` and `tests/test_seed_demo.py` pass.
- The final check runs at the pause are recorded below under "Checks at the pause".

**What the fixes changed on the demo** (not tuned, as the user asked): the trend now passes the gate only at 84 days in the normal class (skill +0.12 against naive, +0.11 against the median of 3). At 14 days it is +0.10 against naive but −0.16 against the median of 3, so it is no longer shown there. The low-confidence class has evidence at 14 and 28 days and does not pass. Details in plan section 14.8 and `research/forecast-replay.md`, "Product gates".

**Timing:** `test_the_forecast_answers_within_a_second_on_10000_sets` measured 0.65–0.75 s (limit 1 s) and failed once at about 1 s while the machine was busy right after a Playwright run; three reruns passed. The gates take about 0.4 s of it, the rest is loading. `current_range` was made a single pass (`d3b59bd`). Watch this test; if it flakes again, profile `walk_forward` (the per-origin `e1rm_state`) before changing the limit.

**Checks at the pause, VERIFIED on 2026-12-24:** `pytest` 823 passed; Ruff check "All checks passed!", format "118 files already formatted"; `tsc --noEmit` exit 0; Vitest 82 passed. No failures to record. Working database SHA-256 unchanged.

### Repeat of the acceptance test · 2026-12-24 · VERIFIED

Resumed session. First the recorded state was checked: branch, `main` = `origin/main` = `c256a34`, origin branches `main` and `docs/v0.4-plan-draft`, working database read-only at `0004_v031` with `integrity_check` ok, `foreign_key_check` empty, 35 workouts and an unchanged SHA-256; 823 pytest and Ruff passed. No discrepancy.

On the scratch copy (made on 2026-12-24 with `scripts/backup_db.py`, migrated to `0005_v04`, API on loopback, stopped afterwards; code `00c1584`; reference date 2026-12-23 as in the review), the same five goals were created and compared with the review's private results. Personal figures are only in `.ast-local/review-v04-rerun-20261224.md`. Summary without them:
- Measurability, levels, best measured results, required paces and states of the five goals are unchanged.
- **P2-2:** the two spurious `rep_range_changed` groups are gone (now `few_sessions`); no group has `rep_range_changed`.
- **P2-1:** the forecasts at 4, 8 and 12 weeks are judged at 28, 56 and 84 days (they were judged one horizon longer).
- **P2-4:** `faster_than_history` disappeared from the two bench goals, whose fastest pace rests on one window (reported as not comparable).
- **P2-5:** the normal class has no forecasts; the low-confidence class has fewer, without the group above the noise limit and without targets across the range, and still no evidence. No trend is shown for any goal, as before.
- **P3-3, P3-4, P3-5:** `single_session` for the one-session repetition goal; the deadline text counts from the last session; the default rhythm is flagged; the reached goal has no rep-range note.
- **P3-8, a visible consequence of the 2% floor:** one low-confidence group whose band is below 2% changed from "not stalled" to "stalled" (its level rose by less than 2% in 4 weeks without a new best in 9 sessions). Stalled 2, declining 0, not stalled 0, not assessed 27 of 29 active groups. Not tuned; for the user's review.
- Working database unchanged (SHA-256 equal) after the test.

**Full verification after the history rewrite, VERIFIED on 2026-12-24** (at `80bb59a`): 823 pytest; Ruff check and format clean; `pip check` clean; Alembic on a scratch database `upgrade head`, `check` clean, `downgrade 0004_v031`, `downgrade base`, `upgrade head` = `0005_v04 (head)`; ESLint and `tsc` clean; 82 Vitest; build (main chunk 351.31 kB); whole Playwright 35 passed, 1 skipped (the known mobile hover test). Stage B may start.

### Decisions pending user review (made by the agent under "choose the safest variant")

**All 11 accepted by the user on 2026-12-24** (DECISIONS 067). Note added on that date.

1. **Version name stays `ast-forecast-v1`**; only the configuration hash changed. V0.4 was never released, so no stored data uses the old hash. A local demo or test database that saved a forecast snapshot under the old hash refuses new snapshots with 409 until it is reseeded. Alternative: rename to `ast-forecast-v2`.
2. **Change of repetition range (P2-2):** implemented as "a run of at least 2 consecutive points outside the range, on the same side, just before the current points", not the recorded "2 of the last 3 before the change and their median outside". It is simpler and gives the same result on every test case (single test day, single AMRAP, alternating 5/10, real 12 → 8).
3. **Walk-forward target:** the first point of the origin's current range within [h, h + 7] days; points outside the range are skipped, not ended on.
4. **`assistance_above_body_mass` is a blocking reason** (not measurable), because the target has no comparable load.
5. **Fastest-pace thresholds:** 4 windows whose dates span at least 28 days (`fastest_min_windows`, `fastest_min_span_days`), as proposed in the finding.
6. **Trend window anchored at the last current-range point** (P3-13), not at the reference date. With an old last session the page still fits the window that ends there; such a goal is already partly measurable through `no_recent_session`.
7. **Origins only where the origin's own point is in its current range**, and `min_history_points` (4) counts current-range points.
8. **The decisive band (with the 2% floor) is also the band shown** in the "declining" and "level rise" texts; `inconsistent_history` uses the raw band.
9. **Copy:** `gate_not_passed` and the forecasts intro name both reference models; the fastest pace line names its windows and dates; "Not stalled" texts say which condition holds.
10. **The 2% noise floor turns one low-confidence group of the user's history from "not stalled" to "stalled"** (level change below 2% in 4 weeks, no new best in 9 sessions). Accepted rule, not tuned; the user may prefer a lower floor.
11. **Branch history rewritten before the first push** (2026-12-24): a few figures from the user's data (one estimated level, day counts, a spread) and the list of the user's acceptance-test goals had been written into HANDOFF.md and a Vitest case in commits `60eee9f`…`ceb1547`, none of them pushed. They were replaced by synthetic values or a pointer to `.ast-local` in every one of those commits with `git filter-branch --tree-filter` (the diff to the original is those 7 lines only). The rewritten commits are `dfadda0`…`5b14660`. The original is kept only locally as branch `backup/v0.4-before-scrub` (and `refs/original/`), never to be pushed; delete it once the user agrees.

### Stage B · 2026-12-24 · VERIFIED

1. `git merge --ff-only feat/v0.4-goal-forecasting` on `main` (`c256a34` → `7c9060b`), `git push origin main`. CI "Verify" run 17 for `7c9060bf…` (push to `main`, 09:40:40–09:44:31 UTC): **success**, read through the public GitHub API (`/repos/…/actions/runs?head_sha=…`; `gh` is not installed). The local branch `feat/v0.4-goal-forecasting` was deleted (it was never on origin). `backup/v0.4-before-scrub` stays local only (decision 11).
2. Working database, with no server listening on 8000, 5173 or 8799 and `AST_DATABASE_URL` unset:
   - before: `0004_v031`, `integrity_check` ok, `foreign_key_check` empty, 35 workouts;
   - `scripts/backup_db.py --to <backup folder> --keep 8` wrote `ast-backup-20261224-105005.sqlite3` (585,728 bytes, integrity ok) and deleted the oldest copy, so 8 remain; the copy opened read-only shows `0004_v031`, 35 workouts, no foreign-key violation;
   - `alembic upgrade head` → `0005_v04 (head)`;
   - after: `0005_v04`, `integrity_check` ok, `foreign_key_check` empty; the row count of every existing table is unchanged (35 workouts); `goals` and `goal_forecast_snapshots` exist and are empty. No goal was created.
3. The scratchpad folder `review-v04` with the review's copies of the user's database (four copies and the rerun copy) was deleted. The other databases under `.ast-local` are synthetic test databases of earlier sessions, Git-ignored and left alone.

### Stages C and D · 2026-12-24

- **C:** `.ast-local/USER_GUIDE.pl.md` written, a Polish translation of `docs/USER_GUIDE.md` (the same 38 headings, including the goals section) with button and field names in English, as in the app. Image links point to `../docs/images/`. The file is Git-ignored (`.gitignore` `.ast-local/`) and not committed, as instructed.
- **D:** `docs/plans/V0.5-draft.md` on branch `docs/v0.5-plan-draft` (`5ea1863`, from `main` at `65f18f9`), pushed to origin, **not merged**. It covers:
  - six stages, starting with a next-workout proposal;
  - relative regional balance against the owner's set budget;
  - a greedy heuristic with a swap pass, checked against exact enumeration, with no OR-Tools or scipy;
  - a deload suggestion only from two of four signal families;
  - stability and decision rules, and the migration `0006_v05` as a proposal;
  - ten decisions for the user, each with a recommendation.

**State after stage D:** `main` = `origin/main`; the branches on origin are `main`, `docs/v0.4-plan-draft` and `docs/v0.5-plan-draft`. The working database is at `0005_v04`, with no goals.

**Next executable step:** wait for the user's review of the pending decisions 1–11 above and of the V0.5 draft's decisions (plan section 10). Do not start V0.5 before the user accepts the plan. Once the user agrees (decision 11), delete the local branch `backup/v0.4-before-scrub` and `refs/original/`.

### Final control · 2026-12-24 · VERIFIED

Checks run at `16ca224` (with the two test edits below):
- **Backend:** `pytest` 823 passed (120 s), including the timing test; Ruff check "All checks passed!", format "118 files already formatted"; `pip check` "No broken requirements found".
- **Migrations:** Alembic on a temporary database (`AST_DATABASE_URL` pointed at the scratchpad): `upgrade head`, `check` ("No new upgrade operations detected"), `downgrade 0004_v031`, `downgrade base`, `upgrade head` = `0005_v04 (head)`.
- **Frontend:** ESLint and `tsc --noEmit` clean; Vitest 82 passed; build passed (main chunk 351.31 kB); whole Playwright suite in installed Chrome: 35 passed, 1 skipped (the known mobile hover test); `e2e/goals.spec.ts` rerun after the edit, 4 passed.
- **Start script:** `scripts/start.ps1 -Check` exits 0 ("Check passed: both servers answered", both servers stopped). Nothing is listening on 8000, 5173 or 8799 afterwards.
- **CI:** "Verify" run 18 for `65f18f9`: success. Run 19 for `16ca224` started.
- **Working database:** read-only, `0005_v04`, `integrity_check` ok, `foreign_key_check` empty, 35 workouts, 496 sets, no goals. The pre-migration backup `ast-backup-20261224-105005.sqlite3` opens at `0004_v031` with 35 workouts.
- **Branches:** `docs/v0.5-plan-draft` is on origin and not merged into `origin/main`.
- **Private data:** the pushed branches were searched for the figures and goal list removed in decision 11. None remain.
  - A Vitest case had used 98 days from the last session, a number that also occurs in the user's private results (its other values were synthetic). It now uses 90.
  - Two items for the user's review:
    - the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and plan V0.4 is the user's own wording of their rule, and was on `main` before this session;
    - the backup folder path in the backup commands has been in the repository since V0.3.1.
- **Review item without a dedicated test (P3-9):** the form preview's "estimated 1RM (median of the last 3 sessions)" now has an assertion in `e2e/goals.spec.ts` for the preview and the goal list.

### Full instructions for the unfinished stages (translated from the user's message of 2026-12-23)

General rules: work without supervision; do not wait for decisions, choose the safest variant and record it in HANDOFF.md as "decision pending user review"; commit after each stage; the repository stays in English and holds none of the user's private data; if a limit approaches, stop after a stage and describe the next step.

**Stage A, remaining part:** repeat part A of the review on a fresh copy of the user's database and compare with the review's results.
- Part A of the review, as the user wrote it: no writes to the working database, results only in `.ast-local/`. Copy the database to a scratch folder with the backup script, migrate the copy to 0005 and run the API on it on loopback. Create the five goals the user listed (four exercises with chosen loads, repetitions and one deadline, plus one goal already reached), recorded in the private `.ast-local/review-v04-20261223.md`. For each goal show measurability and its reasons, the current level, the best measured result, the required pace, the sessions, the forecasts and stagnation. Count the groups that are stalled, declining or not assessed.
- State: the copy exists and is migrated (`review-v04/rerun/copy.sqlite3` in the scratchpad), and the review's scripts are copied into `review-v04/rerun/` and adapted to the new fields (`api.py`, `create_goals.py`, `dump.py`, `stag.py`). No goal was created yet.
- Compare with `.ast-local/review-v04-20261223.md` and write the result to `.ast-local/review-v04-rerun-<date>.md` (private, Git-ignored). Expected changes: the bench groups' spurious `rep_range_changed` disappear; gates are per class; the noise floor may change the stalled group whose band was 0.
- Then record the comparison here without personal figures and commit.

**Stage B** (only if all of stage A passes):
1. Merge `feat/v0.4-goal-forecasting` into `main` by fast-forward, push `main`, delete the branch, check CI (workflow "Verify"). If CI fails, do not do point 2.
2. Back up the user's working database with `scripts/backup_db.py --to <backup folder> --keep 8` (integrity check), then `alembic upgrade head` to `0005_v04`. Check `integrity_check`, `foreign_key_check` and row counts before and after (35 workouts unless the user added some). Create no goals in it. No API or dev server may run on it meanwhile; `AST_DATABASE_URL` unset.
3. Delete the `review-v04` folder from the session's scratchpad (it holds copies of the user's database). The folder is in this session's scratchpad; a new session will not have it. Then check for any other copies made during the review.

**Stage C:** a Polish user guide in `.ast-local/USER_GUIDE.pl.md`, based on `docs/USER_GUIDE.md`, with a section on goals. Button names stay in English, as in the app. Do not commit.

**Stage D:** a draft plan for V0.5 · Intelligent Training Planning, with no implementation, on a branch `docs/v0.5-plan-draft` from the current `main`: `docs/plans/V0.5-draft.md`.
- Scope from ROADMAP and PROJECT_SPEC: estimated fatigue, deload suggestions from many signals, exercise substitutes, exercise selection and plan optimization, training profiles.
- Assumptions: the user has no fixed plan and trains 2–3 times a week, usually one exercise per muscle group with 3 sets, at different gyms; the plan should help balance neglected muscle groups. Simplicity: split V0.5 into small stages, each useful on its own, starting with a proposal of the next workout; compare a simple heuristic with an optimizer and justify whether an extra dependency (for example OR-Tools) is needed. The plan stays stable between sessions and can be accepted, changed or rejected, with a justification. Heuristics are described as heuristics, with no medical claims and no injury probabilities.
- End with at most 10 decisions for the user, each with a recommendation.
- Push this branch to origin without merging.

**Final report** (to the user, in Polish): results per stage, commit hashes, CI, the state of the user's database, decisions for review.

### Next executable step (superseded on 2026-12-24 by the stage B record below)

Resume stage A: start the API on loopback against the migrated scratch copy (if the scratchpad was cleared, make a new copy with `scripts/backup_db.py --to <scratch folder>` and migrate the copy, never the working database), run the adapted scripts (create the five goals, dump the forecasts, the stagnation list), compare with the review's private results and record the outcome. Then stage B.

## Environment notes

- Use the commands in README.md from a normal Windows PowerShell at the repository root.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs` (observed 2026-12-15) and was used for all V0.2b frontend checks. Earlier frontend checks (up to 2026-12-13) ran with a local Node 24.23.0 in the ignored `.tools/` directory, which is not a project requirement and was not used for V0.2b.
- Vitest fails with "Cannot read properties of undefined (reading 'config')" when the working directory has a lower-case drive letter (`g:\`), as Git Bash can give. A normal PowerShell uses `G:\` and passes (observed 2026-12-20).
- npm 11 warns that the existing `esbuild` install script is not covered by `allowScripts`. Builds and tests still pass.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may also warn that it cannot write `.pytest_cache` on this checkout because of directory permissions left by the earlier sandbox. Neither warning affects results.

## V0.5a checkpoint 1, pure rules and replay (2026-12-24)

User request: rules with tests, a replay on the demo, and four proposed workouts on a copy of the user's database, with the result only in `.ast-local/`. No API or interface, no merge and no push of the branch. Then stop for the user's acceptance.

- **Built:** `backend/ast_app/planning/` (pure), `research/planning_replay.py`, `tests/test_planning.py`, `tests/test_planning_replay.py`. No migration, no new dependency, no change in existing product code.
- **Checks run:**
  - 885 pytest passed in parallel groups (823 before, 62 new); Ruff check and format; `pip check`; Alembic upgrade, check, downgrade and upgrade on a scratch database.
  - Demo replay, twice with byte-identical reports: 59 proposals, 0 broken limits, 0% gap to the optimum. On 300 random synthetic histories the largest gap was 1.4%.
  - ±20% on each of 22 values: 13% of the proposals and 3% of the items change. The weight of the calves is the most sensitive.
  - Four consecutive workouts on the copy: 0 broken limits. The report is `.ast-local/next-workouts.md`. The copy was made with `scripts/backup_db.py` and deleted afterwards; the working database was not changed.
- **Found and fixed on the way:** the weekly frequency came from the median gap and was twice too high for training on consecutive days. It now uses the mean gap, capped at 7 days.
- **Not run:** the frontend suites, because no frontend file changed.

## V0.5a review, fixes and release · done · 2026-12-24

Moved from HANDOFF.md on 2026-12-24 after the release. The two sections are word for word, except for the state of stage C and the report in the table; the results of stage C are added at the end.

## Active stage · V0.5a review, fixes and release (2026-12-24)

The user asked for an independent review of `main..feat/v0.5a-next-workout`, the fixes, and the release. Commit and update this file after each stage.

| Stage | Content | State |
| --- | --- | --- |
| A | Read-only review of the whole branch, and the whole flow on a copy of the user's database | Done, findings below |
| B | Fix every P1, P2 and P3 that changes no accepted rule, with tests. Remarks that need a decision about the method: "decision pending user review", not built. Build the five decisions below. Full verification with the whole Playwright and the new tests with `--repeat-each=3`. Repeat the 4 workouts on a copy of the user's database and check that they still satisfy the skeleton | Done, results below |
| C | Only when the whole verification passed and no P1 or P2 is open. (1) Fast-forward `main`, push `main`, delete the branch, check CI; without a green CI stop before 2. (2) Working database: `backup_db.py` to the user's backup folder with `--keep 8` and its integrity check, then `alembic upgrade head` and `python -m ast_app.seed`; check integrity, foreign keys and that the numbers of workouts and sets are the same; save no proposal in it. (3) `start.ps1 -Check`; delete the copies of the user's database from the scratchpad | Done, results at the end |
| Report | Findings and fixes, the 4 workouts, test results, hashes and CI, state of the working database, decisions for the user | Done |

### The user's decisions built in stage B (2026-12-24, DECISIONS 071)

1. With a gym, the same preference for the history as without one; exercises outside the history mainly as substitutes.
2. One navigation entry with two tabs for Next workout and Next session. Old addresses keep working. Update USER_GUIDE and the screenshots.
3. Workouts of 4 or fewer exercises may have no abdominal work: no change in the code, record the decision.
4. Dumbbell Standing Calf Raise becomes a basic exercise.
5. The timing test of the forecasts must not fail because the computer is busy (for example a relative measure or processor time), but must still find a large slowdown.

### Stage B: results

- **R1–R12:** all fixed, with tests. Two more texts were corrected on the way: a ticked exercise can come back at once when nothing fits its place better (the dialog promised "less often"), and only exercises logged on a registered device count as always available at its gym. The sections of both tabs now have the same spacing as other pages.
- **Decisions 1, 2, 4 and 5** are built, 3 is recorded. The tabs are named "Proposed workout" and "All targets".
- **Speed tests:** `tests/processor_time.py` compares the processor time of the work with a fixed calculation. The forecast costs 1.6–1.9 (limit 3.5), the gates 0.6–0.8 (limit 1.6), the same when idle and with 12 busy processes. With the rules run three times both tests fail.
- **The tests find the old behaviour:** in copies of the code, substitutes without equipment, the free choice at a gym, and a list without the calf raise fail 10, 6 and 2 tests.
- **Verification (2026-12-24), VERIFIED:**
  - 954 pytest in five parallel groups, including both speed tests under that load. Ruff check and format, `pip check`.
  - Alembic upgrade, check, downgrade to `0005_v04` and upgrade on a scratch database; seed 57, then 0.
  - ESLint, `tsc`, 102 Vitest, build.
  - Whole Playwright: 43 passed, 1 skipped (hovering on a phone, as before). `next-workout`, `progression` and `goals` with `--repeat-each=3`: 48 passed.
  - Two tests failed first and were corrected: both expected a result of the rules that depends on the history that other tests leave in the shared database. The rules are tested in pytest.
  - Demo replay generated again: the same results, 0 broken limits. 38 screenshot tests; those of both tabs, the print sheet, the muscle volume and the dashboard were viewed.
- **A fresh copy of the user's database:** the migration changed no existing table, seed 1, then 0. The 4 workouts are the same as before the fixes, every place filled, 0 broken limits; direct work biceps 2, triceps 1, shoulders 1. The scenario (proposal, swap, accept, workout, outcome, next proposal, rejection) works, and at the user's gym no substitute needs other equipment. The working database was only read; its SHA-256 did not change.

### Stage A: findings

Checked by reading the code and by running it: 1–8 exercises without a history and with discomfort everywhere, 400 random histories at 4–7 exercises with the independent checker (0 broken limits), merges, swaps, outcomes and dates through the API. On a copy of the user's database: migration up, down and up again (every existing table identical, integrity and foreign keys ok), then proposal, swap, accept, logged workout, outcome and the next proposal (as designed). The working database was only read; its SHA-256 did not change. Owner scoping, `ast-progression-v2` next to v1 targets, and the texts (no medical claim) gave no finding.

No P1.

| # | P | Finding | Where |
| --- | --- | --- | --- |
| R1 | P2 | With a gym, substitutes can need equipment that the gym does not have, for example a cable exercise where only barbells, dumbbells and body weight are listed. The swap is accepted | `candidates.py`, `substitutes.py` |
| R2 | P2 | "Reject" without a ticked exercise proposes the identical workout, while the dialog, the notice and USER_GUIDE promise another one. Only ticked exercises get the penalty (DECISIONS 070), so the texts are wrong, not the rule | `messages.ts`, USER_GUIDE 13 |
| R3 | P2 | "Turn of the …, the longest among arms and shoulders" is false for the second place (every workout of 6 or more) and when a region was passed over | `messages.ts` |
| R4 | P3 | Usual sets above 8 fit no limit: with a median of 9 sets the proposal has 1 exercise of 4, or none | `regions.py` (`typical_size`) |
| R5 | P3 | After a merge, a substitute keeps the merged ID and swapping it in gives 409; merging two exercises of one proposal lists the target twice | `catalog.py` |
| R6 | P3 | A swapped-in exercise from the rest of the catalog is later "gone (not available)", although it is available | `proposal.py` (`compare_proposals`) |
| R7 | P3 | With a gym, "You have not logged this exercise yet" also for an exercise logged on a device of another gym | `proposal.py` (`_load_reason`) |
| R8 | P3 | A swap keeps the old notes of the workout, for example the number of exercises without a substitute | `next_workout.py` (`swap_item`) |
| R9 | P3 | The note about a passed-over turn is hidden when any place is empty, also an unrelated one | `proposal.py` (`_notes`) |
| R10 | P3 | `as_of` in the first four weeks of year 1 gives a 500 | `next_workout.py` |
| R11 | P3 | The basis reads only counted sets, so a later edit of a failed set, a failure mark or discomfort on a warm-up does not renew a saved proposal, although the targets and the hold read them | `proposal.py` (`_history_hash`) |
| R12 | P3 | "At its share" is said also far above the share. After a refused save or decision the page keeps the outdated proposal | `messages.ts`, `next-workout.tsx` |

**Decisions pending user review:** see "Open decisions".

## Implementation stage under review · V0.5a, revised rules, then migration, API and interface (2026-12-24)

The user resumed the stage on 2026-12-24 after an interrupted session. No merge and no push. Commit and update this file after each checkpoint. Stop only if the skeleton or the repeat limit cannot be met.

### Requirements and state

State found when the work was resumed: stage 1 committed in `2e626f2`; the backend of stage 2 written, tested and not committed; the interface not started.

| # | Requirement | State |
| --- | --- | --- |
| 1.1 | Skeleton in the configuration. With 5: 1 legs or glutes, 1 chest, 1 back, 1 direct for biceps, triceps or shoulders (the one trained the longest ago), 1 by the largest need. From 6 a second place for arms or shoulders; with 4 or fewer, drop places from the end. At most 2 for legs and glutes. An impossible place goes to the largest need, with the reason | Done, `2e626f2` |
| 1.2 | The same exercise in at most 2 of 3 consecutive workouts when an alternative exists; the user's own exercises preferred | Done, `2e626f2` |
| 1.3 | Captain's Chair Leg Raise and Hanging Knee Raise 12–20 as `ast-progression-v2`; saved v1 targets stay readable | Done, `2e626f2` |
| 1.4 | Dumbbell Standing Calf Raise in the catalog (per hand, calves) | Done, `2e626f2` |
| 1.5 | Optimum and tests under the new limits; demo replay, sensitivity, 4 workouts on a copy of the user's database (`.ast-local/next-workouts.md`) | Done, `2e626f2` |
| 2.1 | Migration `0006_v05a` | Done, checkpoint 2 |
| 2.2 | API: optional gym, exercises and sets, reasons, substitutes, accept, change, reject, save, outcome; owner scoping with tests | Done, checkpoint 2 |
| 2.3 | Next workout page with all of 2.2 and a print view | Done, checkpoint 3 |
| 2.4 | The difference between Next workout (what to train) and Next session (targets per exercise) explained in the interface and in USER_GUIDE. If two pages confuse, propose a merge here, do not build it | Done; the proposal is under "Open decisions" |
| 2.5 | Vitest and Playwright on desktop and mobile; demo screenshots, viewed | Done, checkpoint 3 |
| 2.6 | Documentation and version 0.5.0a1 | Done, checkpoint 4 |
| 3 | Full verification: whole Playwright, new tests with `--repeat-each=3` | Done, results below |
| 4 | Delete the local branch `docs/v0.4-plan-draft` | Done (`1385f67` was an ancestor of `main`) |
| 5 | Final report with the 4 workouts, test results, decisions for the user, and a review checklist in this file | Done |

### Results

- **Stage 1:** demo replay 59 proposals, 0 broken limits, 0% gap to the optimum; ±20% on a value changes 9% of the proposals. Four workouts on a copy of the user's database: every place filled, 0 broken limits, direct work biceps 2, triceps 1, shoulders 1. The working database is unchanged (same SHA-256).
- **Checkpoint 2:** `ast_app/next_workout.py` with 9 owner-scoped endpoints, `planning/outcomes.py`, `swap_exercise` (DECISIONS 070). 939 pytest in five parallel groups, all but the timing test under "Open issues" passed in the last run; Ruff check and format. (The message of `7de4fb4` and its version of this file said that test passed alone. It did not.)

- **Checkpoints 3 and 4, full verification (2026-12-24), VERIFIED:**
  - 939 pytest: 938 in five parallel groups and the timing test alone. Ruff check and format, `pip check`.
  - Alembic upgrade, check, downgrade to `0005_v04` and upgrade on a scratch database; seed 57, then 0.
  - ESLint, `tsc`, 99 Vitest, build.
  - Whole Playwright in two parallel halves: 39 passed, 1 skipped (hovering on a phone, as before). `next-workout.spec.ts` with `--repeat-each=3`: 12 passed. After a last change of copy, `next-workout` and `progression` again: 8 passed.
  - 32 screenshots from the demo taken again, because the navigation has a new entry; those of Next workout, Next session and the dashboard were viewed.
  - A fresh copy of the user's database: upgrade, seed, a saved proposal, integrity and foreign keys. The API gives the same exercises, sets and loads as workout 1 of the private report. The copies are deleted and the working database has the same SHA-256.
  - Found by viewing the pages: the text said that the targets of both pages are the same, but the number of sets can differ (plan 3.7). The texts now say so. The gym rule under "Open decisions" was found the same way.

### Review checklist

| Area | Check | Where |
| --- | --- | --- |
| Rules | Skeleton for 1–7 exercises, turns, reasons for an empty place | `planning/config.py`, `planning/selection.py`, `tests/test_planning.py` |
| Rules | At most 2 in 3 workouts; own exercises before basic ones before the catalog | `planning/candidates.py` (`_repeated`, `_vary`) and the simulation test |
| Rules | v1 targets stay readable and evaluated under `ast-progression-v2` | `tests/test_progression_api.py` |
| Migration | Upgrade changes no row; downgrade restores 0005 and logs what it drops | `0006_v05a`, `tests/test_migration_0006.py` |
| Ownership | Every query limited to the owner; foreign proposal, item and gym give the same 404 as an unknown one | `next_workout.py`, `tests/test_owner_scoping.py` |
| API | A GET writes nothing; saving stores exactly what was shown; a decided or trained proposal is closed | `tests/test_planning_api.py` |
| API | Reuse and regeneration, also after an edit of an old workout or of the gym's equipment | `reasons_to_replace`, DECISIONS 070 |
| Outcome | First later workout; listed substitute before same region; nothing stored | `planning/outcomes.py` |
| Interface | Accept, swap and back, reject with exercises to avoid, print; keyboard and narrow screen | `next-workout.tsx`, `e2e/next-workout.spec.ts` |
| Copy | No load invented; the balance is not called a recommended volume; the two pages explain each other | `messages.planning`, USER_GUIDE section 13 |
| Privacy | No private data in the repository; only synthetic history | diff against `main` |

### Stage C: results

- **Git:** `main` fast-forwarded from `5907e0c` to `7bdc159` and pushed; the local branch `feat/v0.5a-next-workout` deleted (it was never on origin). CI "Verify" run 22 for `7bdc159` succeeded.
- **Working database, VERIFIED:** backup with `--keep 8` (integrity ok, content equal to the database; the oldest copy, of 2026-12-21, was removed by the limit), then `alembic upgrade head` (`0005_v04` to `0006_v05a`) and `python -m ast_app.seed` (1 exercise added).
  - Table by table, the migration changed only `alembic_version` and added three empty tables. The seed changed only the exercises (56 → 57), their muscles (+1) and aliases (+2).
  - 35 workouts, 187 workout exercises and 496 sets, the same content as in the backup. Integrity ok, 0 foreign key errors, `alembic check` finds nothing. No saved proposal.
- **`start.ps1 -Check`:** passed; both servers stopped.
- The copies of the user's database in the scratchpad are deleted.

## V0.5a decisions, `ast-plan-v2`, and the V0.6 draft · done · 2026-12-24

**V0.5a decisions, `fix/v0.5a-decisions` from `e11c0d9` (user request, 2026-12-24, unattended).** Commit and update this file after each stage.

| Stage | Content | State |
| --- | --- | --- |
| A | Build the user's three decisions listed under "Open decisions": (1) the place "legs or glutes" needs quadriceps, hamstrings or glutes, and calves compete only for a free place; (2) a rejected exercise without an alternative in the history opens the basic exercises, then the rest of the catalog, with the gym's equipment respected; (3) only a workout dated on or after the day a proposal was saved can be its outcome, with tests of a late entry and of an older proposal. The configuration changes, so new rules `ast-plan-v2` and version 0.5.0a2. Demo replay, documentation, full verification with the whole Playwright. Then fast-forward `main`, push, delete the branch, check CI. No merge if a migration were needed | Done, `835a03a` and the commit with this file. Results below |
| B | Bring the private Polish user guide in `.ast-local/` up to the current USER_GUIDE.md. No commit | Done. The same sections, images and links as the English guide, checked by a script |
| C | V0.6 draft without implementation on `docs/v0.6-plan-draft` (`docs/plans/V0.6-draft.md`), V0.5b moved after V0.6 in the roadmap. Push the branch, no merge | Done. Results below |

The working database is not opened for writing in any stage.

### Stage A: results (2026-12-24), VERIFIED

- **Built:** `ast-plan-v2` with a new configuration hash, version 0.5.0a2, DECISIONS 072 with the exact semantics. The day of saving comes from the existing `created_at`, so no migration is needed. Rejections are now part of the inputs of the rules (`prepare(rejections=…)`).
- **Checks:** 973 pytest in eight parallel groups; Ruff check and format; `pip check`; Alembic upgrade, check, downgrade to `0005_v04` and upgrade on a scratch database; seed 57, then 0; ESLint, `tsc`, 102 Vitest, build; whole Playwright in four parallel groups 43 passed, 1 skipped (hovering on a phone, as before); `next-workout`, `progression` and `goals` with `--repeat-each=3` 48 passed.
- **The tests find the old behaviour:** five copies of the code, each with one old or wrong rule (place for legs, no alternatives after a rejection, no day of saving, no last known workout, alternatives without equipment), fail 17, 8, 4, 1 and 9 tests.
- **Measured** on 60 random synthetic histories: a rejected exercise returns at once in 2% of the cases (15% before), and in 5% at a gym with free weights (22% before).
- **Demo replay** generated again: 59 proposals, 0 broken limits, 0% gap. Three screenshots of Next workout taken again and viewed.
- **A private copy of the user's database:** the next four workouts are the same under v1 and v2, 0 broken limits. The copy is deleted; the working database has the same SHA-256 as before.
- **Consequence for the user to know:** a workout of 4 or fewer exercises has no calf raise unless another place is empty, as with abdominals.

### Stage A: CI

"Verify" run 24 for `a039bc7` on `main` succeeded (2026-12-24).

### Stage C: results (2026-12-24)

- **Written:** [plans/V0.6-draft.md](plans/V0.6.md) with five stages, ten decisions with recommendations, three hosting variants, the threats and the checklist before a public start. No code, account or server.
- **VERIFIED:** prices and limits read on the providers' own pages on 2026-12-24; the price of a `.com` domain and the lack of background synchronization on iOS come from independent pages. Every cited link answered 200.
- **Measured** with 74 synthetic workouts on Windows: about 100 MB of memory for the API, 5–62 ms for eight pages and endpoints after the first request.
- **Not checked:** the size and speed on a Linux server, the migrations on PostgreSQL, whether Hetzner CPX02 can be ordered.
- No test suite was run for stage C, because only documents changed.

## V0.6a · Workout screen: built, reviewed and fixed · done · 2026-12-24

### V0.6a: independent review, findings (2026-12-24, before any fix)

Read: all changed code, its tests and the rules it depends on. P1 loses or falsifies data in ordinary use, P2 in a plausible situation, P3 is small.

| # | Level | Finding |
| --- | --- | --- |
| R1 | P1 | **A workout can go to the wrong database.** Browser storage belongs to the address, and the demo database of the README runs at the same address as the user's own. Catalog identities are the same in both. An unsent demo workout is stored in the user's database at the next start (confirmed with two temporary databases: 201), and an unsent real one goes to the demo and then leaves the device |
| R2 | P2 | **Storage cleared while a tab is open.** The page still holds the workout, but it drops it and shows "Workout not found"; unsent sets are gone |
| R3 | P2 | **The day of an opened workout.** The date is set at the start. A workout opened on Monday without a set and trained on Wednesday is recorded on Monday, also for the outcome of the proposal |
| R4 | P2 | **Convention after a change of equipment.** Choosing a device with "per side" and then none, or one with an unknown convention, keeps "per side". The full form goes back to the convention of the exercise. The load would be read as twice as much or half |
| R5 | P2 | **The workout fills the storage itself.** Every attempt without an answer keeps a full copy of the workout. An hour without a connection, with notes typed, can use up the few megabytes a browser gives |
| R6 | P2 | **A frozen tab stops the others.** Sending waits for a lock without a limit. A tab that the phone froze during a request keeps it, and another tab says "Sending…" for as long as that lasts |
| R7 | P3 | The answer to the first request is lost and the only set is removed: the device says "Nothing recorded yet" and the draft with the set stays on the server |
| R8 | P3 | **Discard** while the first request is under way can leave the draft on the server |
| R9 | P3 | An entry made during a request that is then refused is not tried until the next change |
| R10 | P3 | "Keep the version of the server" shows the version from the moment of the question, not a newer one |
| R11 | P3 | **Train** offers **Continue** for a workout that was finished or deleted a moment ago in the full form or the history |
| R12 | P3 | The bottom line gives a time without a date, also for a workout of an earlier day |
| R13 | P3 | Two versions that differ in the convention, the execution or a muscular failure are marked "Different" with the same text on both sides; a different order of exercises is not mentioned |
| R14 | P3 | When the browser stores nothing, closing the page loses unsent sets without a question |

**Fixed, each with a test** (choices: DECISIONS 076): R1 the log of a workout has a name (`GET /log`, header `X-AST-Log`, 412 for another one, no migration); R2 an open page writes a cleared workout back; R3 the first entry decides the day; R4 the usual loading returns; R5 digests instead of copies; R6 the lock is waited for at most 20 seconds; R7 to R14 as described.

**Found while fixing:** the browser test of the accepted proposal passed alone and failed in a whole run, because the usual size of a workout also depends on the workouts of other tests. CI would have failed. The test now names the size.

**Checked and in order:** a reload, a closed tab, two tabs with the same button, a double tap, a lost answer, a late first request after a second one (the revision and the identities refuse it), a conflict in both directions, a deleted workout, a set of the full form without an identity, midnight during a workout (it keeps the day of its start), assistance (**+** is more assistance), bodyweight without a load, dumbbells per hand with the ladder of the rules, a swapped or substituted exercise in the outcome.

**Not fixed, harmless:** an exercise merged in the catalog between a lost answer and its repetition gives one needless question about two versions.

### V0.6a · Workout screen (0.6.0a1): results

Commits on `feat/v0.6a-workout-screen`: `f2f449b` exact plan (V0.6.md, section 14), `66b35f8` API, logic, storage and sending, `59ea4e5` pages, then the release commit of checkpoint 3. No migration. Agent's choices: DECISIONS 074.

VERIFIED on 2026-12-24, each command run on the final code:

| Check | Result |
| --- | --- |
| pytest, in 3 parallel groups | 981 passed |
| Ruff check and format, `pip check` | clean |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| ESLint, `tsc`, build | clean |
| Vitest | 156 passed |
| Playwright without `train`: desktop, mobile | 22 passed; 21 passed and 1 skipped |
| `train.spec.ts` with `--repeat-each=3`: `iphone`, `mobile`, `desktop` | 39 passed each |
| Workout form, next workout, quick entry and notebook import with `--repeat-each=3`, desktop and mobile | 24 passed each |
| `train.spec.ts` in WebKit (Safari's engine, on Windows), three repeats | 39 passed. The engine was downloaded to a temporary folder and removed; it is not in CI |
| 13 deliberate faults (number of the set not checked, lost answers forgotten, conflict overwritten, RIR 0 for a skipped one and others) | each fails at least one unit test |
| Relative links in the documents | 262, none broken |
| Screens viewed at 375 and 412 pixels and on a desktop: start page, sets, correction, substitutes, finish, conflict, no connection | fixed what was found, see below |

Found and fixed while testing: with some contents the page was wider than the phone; a tab that missed a change of another tab refused the press but kept showing the old number; "Start empty" moved while the cards above it loaded, so a quick tap could miss it; an older message took space on the workout screen.

### V0.6a: review checklist

To look at the pages without touching your data, use the demo database (README, "Try the demo data"), and the device view of the browser (F12, then the phone icon) with "iPhone 14" or "Pixel 7".

- [ ] **Three starts.** Accept a proposal on Next workout and select **Start this workout**; on **Train**, repeat the last workout; start an empty one. Are the target, the last result and the filled-in values what you expect?
- [ ] **A set exists only after Save set.** Open a workout, change numbers, leave. History shows nothing. Save one set: a draft appears.
- [ ] **RIR.** Save a set without choosing it: the full form shows an empty field. Is **4+** as "4", corrected with ±½, right for you?
- [ ] **Interrupted connection.** In the browser's tools set the network to "Offline", save two sets, read the bottom line, go online: the line changes to "Saved on the server".
- [ ] **Closed tab.** Save a set and close the tab at once. **Train** offers **Continue** with the set.
- [ ] **Two versions.** Offline, save a set; in another browser change the same draft in the full form; go online. Both versions are shown, and nothing changes until you choose.
- [ ] **Finish.** Skip one exercise on purpose. Is leaving it out, with its name shown, right?
- [ ] **Full form, quick entry, notebook import** work as before.
- [ ] **In the hand.** Are the buttons and numbers large enough? The real phone follows in V0.6c.

Known limits: a reload without a connection cannot load the page before V0.6c (the sets stay); the screen is reachable only on the PC; clearing the site data of the browser deletes a workout that was not sent; muscular failure and notes on single sets are entered in the full form.

### V0.6a after the review: results (2026-12-24), VERIFIED

| Check | Result |
| --- | --- |
| pytest, 5 parallel groups | 982 passed |
| Ruff check and format, `pip check`, ESLint, `tsc`, build | clean |
| Vitest | 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| Playwright, whole suite | desktop 40 passed; mobile 39 passed and 1 skipped; iPhone in WebKit 40 passed |
| `train.spec.ts` with `--repeat-each=3` | mobile 54 and iPhone 54 passed; desktop 53 passed and 1 failed, see below |
| The failed test after its fix, `--repeat-each=12` | desktop, mobile and iPhone 36 passed each (the three tests about lost entries) |
| 15 deliberate faults in a copy | each fails a unit test |

**The failure was in the test.** After a second lost answer AST tries again 4 seconds later. The trace shows the accepted request just inside the 5 seconds of the test, with the right data. The test now waits up to 15 seconds.

## V0.6c, checkpoint 1 · Hosted mode: built, reviewed and fixed · done · 2026-12-24

### V0.6c, checkpoint 1: independent review, findings (2026-12-24, before any fix)

Hosted mode itself cannot be started without a sign-in: no setting, variable or command leads around the refusal. The weak place is local mode, which has no sign-in by design. Findings marked "confirmed" were shown on the unchanged code with synthetic data.

| # | Level | Finding |
| --- | --- | --- |
| H1 | P2 | **Local AST can still be exposed by hand.** `python -m ast_app.serve` refuses a network address, but `uvicorn --host 0.0.0.0`, Vite with `--host` or a tunnel do not use it. The only guard is the host name, which the client chooses: another computer that sends `Host: localhost` reads and changes everything (confirmed: 200) |
| H2 | P2 | **No limit on the size of a request.** The body is read into memory before the sign-in is asked, so anybody could fill the memory of a small server (confirmed: 30 MB is read, then 401). The limit of the CSV import is checked only after reading |
| H3 | P2 | **Training data in the log of the server.** A database error names the values of its statement, such as notes (confirmed). The access log holds identities of records and the text of searches |
| H4 | P2 | **The database in the folder of the page.** With `AST_STATIC_DIR` pointing at a folder that also holds the database, hosted mode starts and serves the file to everybody (confirmed: it starts). The source folder `frontend/` also passes as a built page |
| H5 | P3 | A websocket request passes the checks for host name, origin and headers. AST has no websocket, so nothing leaks, but the refusal is an error in the log |
| H6 | P3 | No test says that headers of a proxy (`X-Forwarded-For`, `X-Forwarded-Host`, `Forwarded`) change nothing |

**Fixed, each with a test:** H1 `LocalClients` answers this computer only, by the address of the client and the headers of a proxy, and Vite passes the address on; H2 `LimitedBodies`, 2 MB and 20 MB for a CSV file; H3 no access log and no statement values in hosted mode; H4 both refused at the start; H5 refused cleanly; H6 tested. Two limits stay, both in section 15: a tunnel that adds no headers cannot be recognized, and the trace of an unexpected error can still hold a value.

**Checked and in order:** the settings and their refusals; the security headers, also on refusals and errors; the host name, with a port, a trailing dot and several names; changes from another or a missing origin; every endpoint but the health check asks for the sign-in, also the new `GET /log`; no API documentation, no cause of an error in an answer; an address with a last slash does not redirect to HTTP; caching. **The client address behind a proxy** is not used for anything yet, so nothing can be forged; reading it belongs to the limits on requests, with the sign-in.

### V0.6c, checkpoint 1 · Hosted mode: results before the review

Built from `main` (`b325f88`), without the workout screen. What it does and refuses: [plans/V0.6.md](plans/V0.6.md), section 15. Agent's choices: DECISIONS 075. **Hosted mode cannot be started yet**, because AST has no sign-in and every configuration without one is refused. No version change, no migration, no deployment.

VERIFIED on 2026-12-24, on the final code:

| Check | Result |
| --- | --- |
| pytest, in 4 parallel groups | 1041 passed, 68 of them new (`tests/test_hosted_mode.py`) |
| Ruff check and format, `pip check` | clean |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| ESLint, `tsc`, build, Vitest | clean, 102 passed |
| Playwright without `hosted`: desktop, mobile | 22 passed; 21 passed and 1 skipped |
| `hosted.spec.ts` with `--repeat-each=3`: 15 pages of the built page under the real content policy, foreign and inline scripts blocked | 6 passed (desktop only; the mobile project skips it) |
| Local mode with `start.ps1 -Check` on a scratch database | passed, both servers answered and stopped |
| 13 deliberate faults (starts without a sign-in, a change without an origin, an open catalog, any host, errors without headers and others) | each fails at least one test |

**To review:** the table of settings and the list of refusals in section 15; the first two paragraphs of DECISIONS 075. Try `$env:AST_MODE = 'hosted'` and `.\.venv\Scripts\python.exe -m ast_app.serve` in a separate terminal: it lists what is missing and stops.

### V0.6c, checkpoint 1 after the review: results (2026-12-24), VERIFIED

| Check | Result |
| --- | --- |
| pytest, 5 parallel groups | 1067 passed, 85 of them in `tests/test_hosted_mode.py` |
| Ruff check and format, `pip check`, ESLint, `tsc`, build | clean |
| Vitest | 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| Playwright, whole suite | desktop 42 passed; mobile 39 passed and 3 skipped; iPhone in WebKit 40 passed and 2 skipped (`hosted.spec.ts` is for the desktop only) |
| `hosted.spec.ts` with `--repeat-each=3`, now also **Train** | 6 passed |
| `start.ps1 -Check` on a scratch database | passed |
| Local mode with real servers on a scratch database | 200 directly and through Vite; 403 for an address of the home network through Vite, for the headers of a tunnel and of Cloudflare |
| 12 deliberate faults in copies | each fails a test; the one about websockets only after its test was made stricter |

## V0.6, second unattended session: overview · done · 2026-12-24

**V0.6, second unattended session (user request, 2026-12-24).** Rules: English in the repository, no private data, the working database is not changed, no accounts and no paid services. Commit and update this file after each stage. When the limit is near, write the full content of the remaining stages here and stop. Final report to the user: review findings, hashes, tests, CI, decisions.

| Stage | Content | State |
| --- | --- | --- |
| A | Independent review of V0.6a, first without changes in the code. In particular: lost or doubled sets (reload, closed tab, two tabs, no connection, sending again, full or cleared browser storage), version conflicts, editing the same workout in the full form, a change of the day during a workout, agreement with the proposal and its outcome, conventions (bodyweight, assistance, dumbbells). Findings go here first; then fix P1, P2 and unambiguous P3 with tests. The user's decisions: (1) the RIR button "4+" becomes "4", higher values by halves up to 10; (2) on a narrow screen the main button of the dashboard is **Log set by set**, on a wide one nothing changes; (3) leaving out exercises without a set, note or rating when finishing is accepted; (4) the iPhone is the main phone: WebKit tests stay in the suite and in CI if the CI time stays reasonable, Android stays in the tests, one web application for both and no native versions. Full verification. If it passes with no open P1 or P2: merge into `main`, push, delete the branch, check CI | Done, merged into `main` and pushed |
| B | The same for `feat/v0.6c-hosted-mode` after moving it onto the new `main`. In particular: can AST really not be exposed without a sign-in, headers, host name, client address behind a proxy, size limits, no API documentation and no error details, local mode unchanged. Merge on the same conditions | Done, merged into `main` and pushed |
| C | V0.6b · Backup in a second place, `feat/v0.6b-offsite-backup` from `main`. Add the exact plan to V0.6.md and build without waiting, only what needs no account: a copy to any chosen folder (another disk or a folder synchronized with a cloud) as the simplest variant, and S3-compatible storage as the second, tested locally against a stand-in; one command that restores the newest copy to a new file and checks integrity, foreign keys, schema version, row counts and the age of the newest entry; deleting copies older than 30 days but never the only good one; a clear error when a copy fails; no keys and no private paths in the repository; step-by-step instructions for the user. The user's scheduled task is not changed: prepare commands to paste. Full verification, no merge and no push | Done on `feat/v0.6b-offsite-backup`, not merged, not pushed. Results below |

### Stage A: done

The findings (R1 to R14, all fixed), the results and the review checklist are in the [archive](handoff-archive.md), "V0.6a · Workout screen: built, reviewed and fixed". Choices: DECISIONS 074 and 076.

**Known limits of V0.6a:** a reload without a connection cannot load the page before V0.6c (the sets stay); the screen is reachable only on the PC; clearing the site data of a closed browser deletes a workout that was not sent; muscular failure and notes on single sets are entered in the full form. WebKit on Windows is not Safari on a phone; the trial on real phones is in V0.6c.

### Stage B: done

The findings (H1 to H6, no P1; all fixed) and the results are in the [archive](handoff-archive.md), "V0.6c, checkpoint 1 · Hosted mode". Choices: DECISIONS 075. **Hosted mode cannot be started yet**, because AST has no sign-in.

**Known limits:** a tunnel that passes raw connections on and adds no header looks like a program on this computer, so do not run one to a local AST. The trace of an unexpected error can hold a value of a request.

**Next checkpoints of V0.6c**, not started: sign-in, sessions and the first administrator; limits on requests, sizes and time; the container; Fly.io after its prices and free plan are read again (fallback Mikrus with the same container); the PWA; the trial on real phones with synthetic data; then the move of the user's data.

## V0.6b · Backup in a second place (0.6.0a2): reviewed, built and fixed · done · 2026-12-25

### V0.6b: independent review, findings (2026-12-25, before any fix)

Each finding was shown on the unchanged script by a test with synthetic data. No P1: nothing found loses the working database or the only good copy.

| # | Level | Finding |
| --- | --- | --- |
| B1 | P2 | **A copy of another database becomes the newest one.** With the demo running in the same terminal (`AST_DATABASE_URL`) or with `--database`, `copy` stores the demo among the real copies, and the next `restore` returns the demo. With as many workouts as the real log it also lets the real old copies be deleted. The guard only compares numbers |
| B2 | P2 | **Half a file after a restore without space.** When the disk is full in the middle, the cut file keeps the name of a database |
| B3 | P2 | **A restore next to leftovers of another database.** A file `…-journal` or `…-wal` with the name of the new file would be applied to it by SQLite and damage it |
| B4 | P2 | **The scheduled task can fail in silence.** An unexpected error, an answer of the storage that breaks off, or a date that cannot be read ends without a message, and `pythonw.exe` shows nothing. The raw text of such an error could hold a value of the database or a header of a request |
| B5 | P3 | A damaged working database or a full temporary folder is reported without saying which file it is about, and without "THE BACKUP FAILED" |
| B6 | P3 | When a bad copy cannot be removed, the reason of the failure is lost. When old copies cannot be deleted, the message does not say that the new one is good |
| B7 | P3 | "No space" is shown as a system error, and the `.partial` file of an interrupted copy (power cut) stays forever |

**Fixed, each with a test:** B1 the training log is compared before anything is stored; B2 a file is written whole or not at all; B3 such a name is refused; B4 every error is shown, an unexpected one only by its kind and place; B5 to B7 clear messages, and a `.partial` file older than a day is removed.

**Checked and in order:** a damaged, cut or empty copy is refused by the check and its file removed; a missing folder is an error and is not created; copies are deleted only after the new one was read back and checked, only by the script's own names, and not with a wrong clock or far fewer workouts; a restore refuses an existing file and the working database; no message holds the secret; a changed name in the list of the storage cannot leave the folder of the copies.

### Stage C · V0.6b, a backup in a second place (0.6.0a2): results

Built from `main` (`f6676d6`). Plan: [V0.6.md](plans/V0.6.md), section 16. Agent's choices: DECISIONS 077. The steps for the user: [USER_GUIDE.md](USER_GUIDE.md#keep-a-copy-in-a-second-place). The user's scheduled task, `.env` and database were not touched, and no account was opened.

VERIFIED on 2026-12-24, on the final code:

| Check | Result |
| --- | --- |
| pytest, 5 parallel groups | 1118 passed, 51 of them in `tests/test_offsite_backup.py` |
| Ruff check and format, `pip check`, ESLint, `tsc`, build, Vitest | clean, 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| Playwright, whole suite | desktop 42 passed; mobile 39 passed and 3 skipped; iPhone in WebKit 40 passed and 2 skipped |
| Signatures against the two examples that Amazon publishes | equal |
| The commands on the demo database: `copy` to a folder and to the stand-in, `list`, `restore`, a wrong secret, a missing folder | as described, exit codes 0 and 1 |
| The command of the scheduled task with `pythonw.exe`, without `--window` | exit code 0 |
| The objects of the scheduled task built in memory, not registered | accepted by PowerShell |
| 21 deliberate faults in copies | each fails a test |

**Not checked:** real storage (Cloudflare R2, Backblaze B2), because it needs an account; a folder that a cloud program synchronizes; the window of `--window` on the screen; a registered task.

**To review:** set a folder in `.env`, run `copy` and `restore` (guide, section 17), then paste the commands of the task.

### V0.6b after the review: results (2026-12-25), VERIFIED

| Check | Result |
| --- | --- |
| pytest, 5 parallel groups | 1137 passed, 70 of them in `tests/test_offsite_backup.py`. One test was added after the whole run, and its file was run again |
| Ruff check and format, `pip check`, ESLint, `tsc`, build | clean |
| Vitest | 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| Playwright, whole suite | desktop 42 passed; mobile 39 passed and 3 skipped; iPhone in WebKit 40 passed and 2 skipped |
| 30 deliberate faults in copies | each fails a test; the one about unexpected errors only after a test was added |

## Second copy on the user's computer · 2026-12-25

### Stage B: the second copy on the user's computer (2026-12-25), VERIFIED

| Check | Result |
| --- | --- |
| `Get-Partition`, `Get-Disk` | The database and the folder of the copies are on two different physical disks |
| `.env` | Did not exist. Created with one line, `AST_BACKUP_FOLDER`; ignored by Git |
| `copy` | Exit code 0, the copy read back and checked |
| `restore` to a temporary file | Exit code 0. The numbers of rows are equal in every table, and so is the content of all 24 tables. The file was deleted |
| New scheduled task "AST copy in a second place" | Every day at 20:30, started later when missed. Run once by the scheduler: result 0, a new copy in the folder |
| The present weekly task and the working database | Unchanged: the exported task and the hash of the database are the same before and after |

The weekly task keeps its copies on the same disk as the database, so only the new one protects against the failure of that disk. Both are in the same PC: neither protects against theft, fire or malware. The window that shows a failure was not seen on the screen, because nothing failed.

## Housekeeping moved from the handoff · 2026-12-25

- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Change of course, stages A to C (2026-12-25)

**Change of course, third unattended session (user request, 2026-12-25).** AST stays an application for the PC: before a workout the user looks up what to do, after it they enter the results. Phone, server, sign-in and accounts are postponed, not removed. Rules: English in the repository, no private data and no private paths, no accounts and no paid services, no work on the sign-in. Commit and update this file after each stage. When the limit is near, write the full content of the remaining stages here and stop. Final report: findings, hashes, tests, CI, state of the backup, decisions.

| Stage | Content | State |
| --- | --- | --- |
| A | Independent review of V0.6b. In particular: a damaged or incomplete copy, no space, a folder that is not available, deleting old copies (never the only good one), a restore that never overwrites an existing database, no keys and no data in logs. Fix P1, P2 and unambiguous P3 with tests. If the full verification passes: merge into `main`, push, delete the merged branch, check CI | Done, merged into `main` and pushed |
| B | Only after a successful stage A: switch the second copy on for the user, on another local disk than the database, because they have no cloud disk. Check with `Get-Partition` and `Get-Disk` that the two disks are different and report it (if they are one disk, still switch it on and say clearly that it does not protect against a disk failure). Folder `AST-Backups` in the user's profile, created, and `AST_BACKUP_FOLDER` added to `.env` without a change of other entries. Run `copy`, then `restore` to a temporary file, compare the numbers of rows with the user's database, delete the temporary file. Add a new scheduled task, every day at 20:30, started later when missed; run it once and check the result 0. The present weekly task is not changed | Done. Results in the archive, "Second copy on the user's computer" |
| C | Documentation on `main`: the rest of V0.6c, V0.6d and V0.6e as "postponed by the user" in ROADMAP, PROJECT_SPEC, PROJECT_STATUS, DECISIONS and V0.6.md. New order: an audit of convenience on the PC, additions on the PC, V0.5b, then the stages that wait for data. README and USER_GUIDE describe the main flow: the proposal before the workout, the notebook import or quick entry after it. **Train** stays as an option, hosted mode on `main` stays switched off. Verification, commit, push, CI | Done, results below |

### Stage A: done

The findings (B1 to B7, no P1; all fixed) and the results are in the [archive](handoff-archive.md), "V0.6b · Backup in a second place". Choices: DECISIONS 077.

**Known limits:** the copy is read back through Windows, which may answer from its memory and not from the disk. Copies are not encrypted. Real storage compatible with S3 was not tried, because it needs an account.

### Stage C: the new course in the documentation (2026-12-25)

Changed: ROADMAP (new order, section "Postponed by the user"), PROJECT_SPEC, PROJECT_STATUS, DECISIONS 078, ARCHITECTURE, both plans, README ("How it is used") and USER_GUIDE ("The usual way: before and after a workout"). No application code changed.

No test covered the usual way from one end to the other, so `tests/test_planning_api.py` has a new one: an accepted proposal, pasted notes, the outcome of the proposal, and a new proposal that takes the workout into account.

| Check | Result (VERIFIED 2026-12-25) |
| --- | --- |
| pytest, five groups at the same time | 1138 passed |
| Ruff, `pip check`, ESLint, type check and build, Vitest | clean; 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0) | clean |
| Playwright, desktop and mobile | 42 passed; 39 passed and 3 skipped |
| Playwright, iPhone in WebKit | 40 passed and 2 skipped, on the fourth attempt, see below |
| Links in the documents | 284, none broken |

**The iPhone suite depends on a free processor.** Three earlier runs each lost 1 to 4 tests, mostly other ones each time, all by a time limit. Other work on the PC kept the processor at 92 % then. The same suite passed in 2.7 minutes instead of 5 to 8 when the load had fallen below 55 %. The application code is the one of `f26d2c6`, which passed here and in CI. The tooltip test of the muscle map needs the pointer to cross a gap in 300 ms; it passed 16 of 16 repetitions. No test was changed.

**Consequences of `ast-plan-v2` for the user to know:** a workout of 4 or fewer exercises has no calf raise unless another place is empty, as with abdominals. A workout dated before the day a proposal was saved is never compared with it.

## Audit of convenience on the PC, first part (2026-12-25)

**Audit of convenience on the PC (user request, 2026-12-25).** Branch `fix/ux-audit` from `d3d1f9f`, on synthetic demo data only; the user's database is never opened for writing. Two scenarios on a computer:

1. Before the workout: `start.ps1`, check the proposal, swap an exercise, accept, print or photograph. Goal: under one minute.
2. After the workout: paste notes or use quick entry, settle the doubts, save, see the outcome of the proposal, the new records and what comes next. Goal: 5 exercises in under two minutes.

Deliverables: [ux-audit.md](ux-audit.md) with levels, fixes of P1, P2 and unambiguous P3 with tests, clicks and time before and after, USER_GUIDE, a commit. Changes to the layout of whole pages are only described. No merge and no push.

| Step | State |
| --- | --- |
| Walk through both scenarios, count and time them before the changes | VERIFIED |
| Fixes with tests | VERIFIED: 3 P1, 9 P2, 4 P3 (DECISIONS 079). No migration, no new dependency |
| Measure again, full verification, guide, screenshots, commit | VERIFIED, see below. Not merged and not pushed |

**Results** (estimated time for a practised person, 1366 × 768, the start of AST not included): swap and print 29.7 → 25.6 s; import with outcome and records 159.6 → 41.3 s, 24 → 4 clicks; quick entry until saved 166.7 → 87.4 s, 17 → 3 clicks. Method, assumptions and proposals A to G: [ux-audit.md](ux-audit.md).

**Checks, 2026-12-25:**

- `pytest` in four groups at the same time: 1141 passed (314, 255, 311, 261). New: three tests of `GET /workouts/{id}/records`, which is also in the owner test.
- `pip check`, `ruff check`, `ruff format --check`, `alembic upgrade head`, `check`, `downgrade base`, `upgrade head` and `ast_app.seed` on a scratch database: clean.
- ESLint, `tsc`, build: clean. Vitest: 181 passed.
- Playwright: desktop 48 passed; mobile 44 passed, 4 skipped; iphone (WebKit) 45 passed, 3 skipped. New: `pc-flow.spec.ts`, one test in `next-workout.spec.ts`. After these runs only one status text of the import changed ("shown at its workout") with its two tests; Vitest and the import and PC tests on the desktop were repeated and passed.
- axe-core 4.10.3 on six pages: no violation (one before).
- 11 screenshots in `docs/images` taken from synthetic data (one is new) and viewed, also the changed pages at 1366, 1920 and 390 pixels and the printed sheet as a PDF.
- Not done: a trial with a person, printing on paper, a screen reader.

## Audit of convenience on the PC, independent review (2026-12-25)

**Stage A: independent review of `fix/ux-audit` (`2b6f59b`) and its fixes (user request, 2026-12-25).** On synthetic demo data in a temporary folder; the user's database is not opened. The review was done first, without a change of the code. Each finding was reproduced in Chrome, or in the code where that is said.

| # | Level | Finding | Fix |
| --- | --- | --- | --- |
| 1 | P1 | The wheel over the focused number field changes its value while the page scrolls (82.5 → 79.5 kg after three steps), and Chrome in English drops a decimal comma (72,5 → 725 kg). Both are older than the branch | fixed |
| 2 | P1 | The answer to **Finish workout** is lost: a second click records the workout twice | fixed |
| 3 | P1 | The same in the notebook import when a workout was ticked by hand; without the tick, the message asks for exactly that tick | fixed |
| 4 | P2 | **Ctrl+Enter** right after typing in quick entry does nothing, because the preview is not read yet | fixed |
| 5 | P2 | A value out of range in a folded section stops the saving without any message | fixed |
| 6 | P2 | **Enter** in a field of a set saves a draft and leaves the form | fixed |
| 7 | P3 | AST asks about unsaved entries after a change was undone | fixed |
| 8 | P3 | After staying on the page at a link, **Back** leads to the refused page | fixed |
| 9 | P3 | An internal error of a running API is reported as a stopped one, and a failed preview has no way to try again | fixed |
| 10 | P3 | The focus is lost after a failed save | fixed |
| 11 | P3 | "After this workout" keeps a workout deleted in the list below it | fixed |
| 12 | P3 | "First results, nothing to compare with yet" is wrong for an older workout and unclear for an exercise with other equipment | fixed |
| 13 | P3 | "Accept and print" prints the page before the stored proposal is read again; only the exercises are compared, not the loads (code) | fixed |
| 14 | P3 | A workout entered with an earlier date replaces an accepted proposal, and the result does not say so | fixed |
| 15 | P3 | The result looks for the proposal among the last 20 only (code) | fixed |

Checked without a finding: a double click on **Finish workout**, **Import** and **Accept and print** stores once; a reload, **Back** and a link ask; a refused save keeps the entries; accepting for another gym, after a lost answer or after a rejection leaves one open proposal, the earlier one is "replaced"; the result of a proposal, the records and the next workout agree with their own pages, also for a workout dated earlier.

**Results of stage A (VERIFIED 2026-12-25),** no migration and no new dependency, DECISIONS 080:

- `pytest`, six groups at the same time: 1141 passed. `pip check`, `ruff check`, `ruff format --check`: clean. Alembic on a scratch database: `upgrade head`, `check`, `downgrade base`, `upgrade head`, the seed twice (57, then 0): clean.
- ESLint, `tsc`, build: clean. Vitest: 188 passed (7 new).
- Playwright, six parts at the same time: desktop and mobile 101 passed, 5 skipped. New: `entry-safety.spec.ts` (5 tests). One test of `next-workout.spec.ts` was extended afterwards and repeated on both. The iPhone suite runs in CI only.
- Number fields were tried in Chrome in English and in Polish. In Polish the comma worked before too; the wheel changed the value in both.

## Additions on the PC: rows of sets and a gym, with their review (2026-12-25)

The section of the handoff, unchanged. The branch `feat/entry-rows-and-gym` was fast-forwarded into `main` as `905968f`.

### Stage A, review (2026-12-25), before any change of the code

VERIFIED on a temporary copy of the user's database (read-only source, its hash is unchanged): 122 responses (records and strength of every exercise, targets, next workout, stagnation, volume, map, overview, dashboard, goals) are identical on `main` and on the branch. An import without a gym asks nothing, blocks nothing and adds every entry to a group that existed; no group is new, no target and no record moves.

| # | Finding | Severity |
| --- | --- | --- |
| 1 | A suggestion can start a new group: equipment whose loading differs from the one it was recorded with is filled in with the new loading | P2 |
| 2 | A suggestion moves an exercise out of the group without equipment without a word, also when the later and more numerous entries are there. On the copy that is so for every suggestion | P2 |
| 3 | Nothing says that the chosen equipment starts a separate group, or how many entries stay behind: form, import and **Train** | P2 |
| 4 | One device can be a question that blocks finishing (sets typed with another loading, or a draft opened again). The user wants the question for two or more | P2 |
| 5 | **Enter** removes the last set when only an incomplete number is typed in it ("-", "8e") | P3 |
| 6 | While the list of equipment is read again after **Add equipment**, the gym and the open questions disappear, and finishing is not stopped | P3 |
| 7 | The hint of **Gym** in the import promises it for every date line without a gym, but one with other words is left out on purpose | P3 |

**All seven are fixed (DECISIONS 082), VERIFIED 2026-12-25.** A device is filled in only when that goes on with a comparison group; otherwise it is offered with a button. One device is never a question. The form, the import and **Train** say before saving that a separate group starts, with the number of earlier entries. `GET /equipment/suggestions` became `GET /equipment/history`. No migration.

- `pytest`, eight groups at the same time: 1148 passed. `pip check`, `ruff check`, `ruff format --check`, Alembic `upgrade head` and `check` on a scratch database: clean. ESLint, `tsc`: clean. Vitest: 201 passed.
- Playwright as in CI, one run with one database for each device: desktop 62 passed, mobile 57 passed and 5 skipped, no failure. The first run had two failures on each device: two tests used an exercise shared with others, whose later entries have no equipment, so nothing is filled in any more. They have exercises of their own now (`ownExercise` in `e2e/isolation.ts`).
- Trials on a temporary copy of the user's database, through the API and the form: without a gym no question, no offer and no message; with the gym both exercises that have a device there are offered it and stay without equipment, because their later entries have none; an own choice for an exercise without equipment names the number of its earlier entries. After finishing, the number of groups is the same (48). The 122 responses are identical to `main` with the fixes, too. axe-core on the form at 1366 and 390 pixels: no violation. Screenshots viewed.
- **Left for the user:** a draft opened again shows the gym of its equipment, and then the question counts as if the gym had been chosen.

Checked without a finding: set rows from 320 to 1920 pixels (every field reachable, a filled one shown, no overflow, axe-core clean), a decimal comma, the order of gyms in the import, the title, owner scoping, merged exercises, saving an old workout unchanged.

### The reviewed stage

**Part A, one row for each set: done, VERIFIED 2026-12-25.** Three sets take 192 pixels instead of 762 at 1366 × 768, one exercise 805 instead of 1,441. New: `set-rows.tsx`, `set-rows.spec.ts` (2 tests). ESLint, `tsc`, build: clean. Vitest: 190 passed. Playwright on desktop and mobile, eight parts at the same time: 105 passed, 5 skipped. axe-core on the form at 1366 and 390 pixels: no violation. Screenshots viewed at 1366, 1000 and 390 pixels. No change of the backend.

**A test of stage A was wrong:** "one click accepts and prints…" (`next-workout.spec.ts`) expected that no saved proposal was waiting, but tests before it leave theirs behind. It passed alone and fails in a whole run. The expectation is removed (`e2d5107` on `main`); the program was right.

**Part B, a gym for the whole workout: done, VERIFIED 2026-12-25.** New: `GET /equipment/suggestions`, `gym_id` in the notebook import, `gym-equipment.ts`, `gym-fields.tsx`, `test_equipment_suggestions.py` (4 tests), `gym.spec.ts` (3 tests). No migration and no new dependency.

- `pytest`, six groups at the same time: 1145 passed; the four files with later changes or documents were repeated: 118 passed. `pip check`, `ruff check`, `ruff format --check`: clean. Alembic on a scratch database: `upgrade head` and `check` clean.
- ESLint, `tsc`, build: clean. Vitest: 196 passed.
- Playwright as in CI, one run with one database for each device: desktop 58 passed, mobile 53 passed and 5 skipped. An earlier run in groups found that the new tests left workouts behind that changed what **Train** fills in; they delete them now. The iPhone suite has not run on this branch: it runs in CI, which starts only on `main` and on pull requests.
- axe-core on the form and the import with a gym: no violation. Screenshots viewed at 1366, 1280 and 390 pixels.
- Times and clicks: [ux-audit.md](ux-audit.md#proposals-a-and-b-implemented). With equipment, quick entry takes 93 s instead of 122 s and 5 clicks instead of 15; the import without a gym in the text 36 s instead of 56 s.
- History without equipment is only [described](plans/PC-entry-rows-and-gym.md#history-without-equipment). The user's database was not opened.

**Checklist for the review of `feat/entry-rows-and-gym`:**

1. **Rows:** no set is lost or doubled by **Enter**, **Add set** and removing; **Enter** never removes a set in which something was typed, also a planned one of a draft.
2. **Rows:** each field can be reached by keyboard at 1366 pixels, between 900 and 1100 pixels and on a phone; a filled type, status, failure or note is never hidden.
3. **Gym:** a suggestion is made only for one device in completed workouts of this owner; drafts, equipment without a gym and other gyms do not count.
4. **Gym:** changing it never touches an own choice or a finished workout; saving an old workout unchanged stores the same exercises.
5. **Questions:** **Finish workout** and the import wait, a draft does not; "No equipment" is accepted; the message leads to the question.
6. **Loading:** equipment chosen after the sets never changes their convention, and the form says so when it differs.
7. **Import:** the order "this workout, date line, whole text"; the default title; words on the date line that are no gym; an own choice of equipment after a change of the gym; one answer for several workouts.
8. **Same rule** in the form and the import, also after a merge of two exercises in the catalog.
9. **Owner:** another owner's gym gives the same 404 as an unknown one; no foreign equipment in the suggestions.
10. **Comparison groups** and their rules are unchanged; the change of 057 (no more "last used") is what the user wants.

## Names, the proposal at once, a shortcut · 2026-12-25 (branch `feat/pc-names-proposal-shortcut`)

DECISIONS 083; measurements in [ux-audit.md](ux-audit.md#proposals-d-e-and-f-implemented). No migration, no new dependency, no change of the API.

- **D:** **Enter workout** for the form, **Log set by set** for the screen, in the navigation, on every page, in the guides and the tests.
- **E:** at 1366 × 768 the proposal starts at 312 pixels instead of 483, and at a gym without a list of equipment at 315 instead of 805. Two exercises with reasons and substitutes are in the window.
- **F:** `scripts/create_shortcut.ps1`, `scripts/ast.ico`, `tests/test_create_shortcut.py`; `start.ps1` opens AST that runs already. **Run on the user's computer:** the shortcut is on the desktop with the icon. Started by a double click it answered after 16 s; another click opened the running AST and ended after 5 s. The trial used an empty temporary database, which is deleted; the user's database was not opened, and its hash is unchanged.
- **Checks, all run on 2026-12-25:** 1151 pytest, 201 Vitest, Ruff, ESLint and TypeScript without findings. Whole Playwright in one run on one database, as in CI: 119 passed, 5 skipped, 0 failed (6.9 min). The same run before the fix of the gym test: 1 failed, 118 passed. axe without a violation on Next workout at 1366, 1920, 1024 and 390 pixels. 25 README screenshots from demo data are new.
- **Git:** `f925364` (the test of the gym), `3c16196` (D, E and F) and the commit of these documents, fast-forward to `main` and pushed. The branch is deleted. The result of CI follows with the next commit.
- **CI:** run 33 for `905968f` (stage A) had failed in `verify`: one test of the gym used the bench press shared by all tests, and in CI both devices run after each other on one database. The entries of the first device without equipment stopped the suggestion on the second one, as the rule says. Run 34 for `77a168d`: `verify` succeeded in 8 min 59 s, `iphone` in 4 min 7 s.

## Completions on the PC · 2026-12-25 (branch `feat/pc-completions`)

Plan: [plans/PC-completions.md](plans/PC-completions.md). One commit for each point.

- **Point 1, Settings: done** (DECISIONS 084). Migration `0007_settings`, `user_settings.py`, GET and PUT `/settings`, the page `#/settings`, tests on both sides. Checks on 2026-12-25: 1180 pytest, 207 Vitest, Ruff, ESLint, TypeScript; Playwright for settings, Next workout, the map and progression on both devices.
- **Point 2, remembered names: done** (DECISIONS 085). `remembered_names.py` with GET, PUT and DELETE `/notebook/names`, the list on Settings and a link from the import. No migration. 1188 pytest, 208 Vitest; Playwright for settings and the import on both devices.
- **Point 3, everything in one file: done** (DECISIONS 086). `data_file.py`, "AST data" v1, export, preview and import on Settings. No migration. 1241 pytest (53 new), 210 Vitest, Ruff, ESLint, TypeScript; Playwright for settings on both devices. On demo data (451 KiB) the import takes about 1.2 s. On a temporary copy of the user's database: exported (282 KiB), imported into an empty database with the catalog, exported again with the same rows; all 122 API responses are the same, and a second import adds nothing.
- **Point 4, obliques: done** (DECISIONS 087). Migration `0008_obliques`, the region on the map, two leg raises and three new exercises in the catalog, no share in the proposals.
  - **Comparison before and after**, 256 responses each on demo data and on a temporary copy of the user's database (volume, map, overview, targets and proposals for 16 weeks, sizes, gyms, records, goals): the only differences are the rows of the obliques, the two exercises and the version of the map. After the seed with the three new exercises nothing else changes either. The hash of `ast-plan-v2` is the same, and `research/planning_replay.py` gives the committed report again.
  - **The copy of the user's database** goes up from `0006_v05a` and down again with the same rows in every table.

**Checks of the whole branch, 2026-12-25:** 1252 pytest in seven groups, 210 Vitest, Ruff, ESLint, TypeScript, build, `pip check`; Alembic on a scratch database up, `check`, down to `0006_v05a` and to base, up; seed 60, then 0. Playwright as in CI, one run and one database for both devices: 129 passed, 5 skipped. The run before it had found that a new settings test depended on a proposal another test had accepted; the program was right, and the test no longer depends on it. axe-core on Settings, its three dialogs, the map and Next workout at 1366 and 390 pixels: no violation, nothing to scroll sideways, no error in the console. Six deliberate faults in point 4 were all found. The images of README and USER_GUIDE are new, from demo data. The iPhone suite has not run on this branch. The temporary copies of the user's database are deleted, and the original was only read.

**Checklist for the review of `feat/pc-completions`:**

1. **Settings:** an empty field follows `.env` or the default, as on `main`; a value of one owner never reaches another; the limits of the map are set together or not at all.
2. **Settings:** the body-mass age reaches every page that uses body mass (records, strength, targets, proposals, goals, dashboard, workout result), and no page still reads `Settings` directly.
3. **Size:** a choice on **Next workout** goes first, then the own default, then the medians; a waiting proposal keeps its size.
4. **Remembered names:** a change or removal touches no saved workout; a merged exercise stands for its target; the pasted text survives the visit to the list.
5. **File, export:** every table and column with personal data is in the file or named with a reason; no other owner's row and no user ID.
6. **File, import:** nothing here is changed or deleted; matching by name never joins two different exercises; stored documents point to the right exercises and equipment; a broken file stores nothing; the preview and the import agree.
7. **File, limits:** a file of 20 MiB, a damaged or foreign JSON, a file from a newer version, and the rules versions in it (shared by all owners later, V0.6c–d).
8. **Obliques:** the migration on a database with edited, renamed and merged exercises; the downgrade; whether the assignments in the catalog are right.
9. **Obliques:** proposals do not change, also when the history has an exercise only for the obliques.
10. **Migrations** `0007_settings` and `0008_obliques` on a copy, before the user's database is migrated.

## Review of the completions · 2026-12-26 (stage A)

An independent review of `77a168d..6f903a7` with the checklist above, first without changing code, on demo data and on a temporary copy of the user's database. No P1. Rules in DECISIONS 088.

| # | Severity | Finding | Result |
| --- | --- | --- | --- |
| 1 | P2 | A data file with missing tables (even none at all) or a missing nullable column was imported as if it were right | Refused as a whole |
| 2 | P2 | The same workouts under other identities were doubled, for example a notebook imported on two computers and then joined by a file (20 workouts instead of 10) | Recognized by date and sets |
| 3 | P2 | Rows with other values here, and new parts of something here, were counted as "Here already", and a later saved forecast of a goal was lost without a word | Column **Different here**; forecasts join |
| 4 | P2 | An own exercise whose name is a second name of another exercise here joined it silently | Named in the preview |
| 5 | P2 | A planning test depended on the date of the computer and failed from 2026-12-26 on, also on `main`; two goal tests would have followed on 2027-01-16. The program was right | Fixed dates in the tests |
| 6 | P2 | A draft opened again counted its gym as chosen, so old questions about equipment stopped **Finish workout** | The user's decision is built |
| 7 | P3 | Settings that were all cleared here stopped the settings of the file | Fixed, in both directions |
| 8 | P3 | A saved forecast that is no readable object was accepted and would have broken the page of the goal | Refused |
| 9 | P3 | A wrong message for a file with version 0, a text or no version | Fixed |
| 10 | P3 | The API of the settings took `true` for 1 and `"3"` for 3 | Refused; heading of the data dictionary corrected too |
| 11 | P3 | Settings shows the default of an empty field, but not whether it comes from `.env` or from AST | Part of V0.5b, where a third source follows |

**No finding in:** remembered names (saved workouts do not change), owner scoping, the order own value, environment, default, the migrations, and backups of an older version (`offsite_backup.py` names the older revision and asks for the migration).

**Checks, all run on 2026-12-26:**

- Migration on demo data and on the copy of the user's database, up to `0008_obliques` and down to `0006_v05a`: integrity ok, 0 foreign key violations, 24 of 24 tables the same after the way back, the schema too. Upwards only the muscle, its two assignments and the empty table of settings are new.
- `main` against the branch: 234 responses on demo data and 258 on the copy. The only differences are the rows of the obliques, the version of the map and the two new fields of the size.
- Settings: values outside the limits, NaN, one limit of the map alone and unknown keys are refused; own value before `.env` before the default, and a choice on **Next workout** before all.
- Round trips after the fixes: demo data (1,710 rows) and the copy (1,060 rows) into an empty database and into each other. All 17 tables with personal data are the same in the empty one, a second import adds nothing, and in the database with other data no row changed or went.
- Damaged files (cut, wrong UTF-8, infinity, deep nesting, wrong dates, double rows, missing parts, foreign JSON, other versions): 422, nothing stored.
- 1267 pytest in nine groups, 210 Vitest, Ruff check and format, ESLint, `tsc`, build, `pip check`; Alembic on a scratch database up, `check`, down to `0006_v05a`, up, down to base, up; seed 60, then 0. Playwright in four parts with a database each: 131 passed, 5 skipped (corrected later: 141 was written here first, because `next-workout.spec.ts` ran in two of the four parts and was counted twice). axe-core on the import dialog at 1366 and 390 pixels: no violation, nothing to scroll sideways, no error in the console.
- **CI:** "Verify" run 35 for `e4f0ff2` on `main`: both jobs succeeded, `verify` in 11 min 47 s and `iphone` in 4 min 17 s.
- **Git:** `1c0f425` (dates in tests), `cbf46f8` (the draft), `0dea69b` (the import) and `e4f0ff2` (documents), fast-forward to `main` with the five commits of the completions, pushed. The branch is deleted.

## The user's database at `0008_obliques` · 2026-12-26 (stage B)

At the user's request, after stage A with a green CI. AST was stopped: no listener on its ports and no process of it.

- **Backup** in the backup folder of the weekly task: integrity ok, 24 of 24 tables and the schema the same as in the database.
- **Trial** on two separate copies of the backup: migration to `0008_obliques`, `python -m ast_app.seed` (3 added), then 296 API responses of the old and the new code on the old and the new copy, for 16 weeks (workouts, records, targets, proposals, map, volume, goals, export). The only differences are the rows of the obliques, the version of the map, the three new exercises and the two new fields of the size.
- **Migration:** the same steps on the database. Integrity ok, 0 foreign key violations, `alembic check` finds nothing to do. No old row of the library is gone or changed; all tables with personal data are the same as in the backup. The 296 responses are those of the trial.
- **Second copy** on the other disk in the new version, stored and read back. `restore --output` into a temporary file: every check passed, 25 of 25 tables and 296 of 296 responses the same as in the database.
- **AST started with the shortcut:** the dashboard, Next workout and Settings open without an error or a failed request. Closed with Ctrl+C in its window; the file of the database has the same checksum as before the start.

## Request of 2026-12-26 for stages A, B and C, as it stood in the handoff

**User request, 2026-12-26, unattended: stages A, B and C, in this order.** Decisions of the user after the last stage:

- **obliques** stay without a share in the proposals;
- **a draft opened again** shows the gym of its equipment and may suggest from it, but the question about equipment stops finishing only when the user chose the gym in this opening of the form.

**Rules for all stages:** repository in English, no private data and no private paths. The user's database changes only in stage B; everything else runs on demo data or on a temporary copy that is deleted at the end. The iPhone suite runs in CI only. A commit and this file after each stage. When the limit comes near: write the full text of the remaining stages here and stop.

**Stage A: independent review of `feat/pc-completions`** with the checklist below, first without changing code. In particular:

- export and import: nothing is lost, doubled or overwritten; a damaged, foreign or older file is refused as a whole with a clear message; an import into a database that is not empty;
- Settings: the defaults give the same results as before, wrong values are refused, and it is clear what wins: the setting, the environment variable or the default;
- remembered names: a change or removal does not change saved workouts;
- the migrations in both directions, the obliques, and backups with their restore.

Also build the decision about the draft. Fix P1, P2 and clear P3 with tests. Full verification, merge to `main`, push, delete the merged branch, check CI with the iPhone job.

**Stage B: the user's database**, only after a successful stage A and a green CI:

- make sure AST is stopped; if it runs, do not close it by force, skip stage B;
- make a backup, check it, and try the migration on a separate copy;
- if the row counts, records, goals and proposals agree, migrate the user's database and add the three new catalog exercises; check the integrity and compare the results before and after;
- make a second copy in the new version on the other disk (the `.env` target) and check its restore into a temporary file;
- start AST with the shortcut, check the dashboard and close it.

At any disagreement leave the database unchanged or put the backup back, and describe it in the report.

**Stage C: V0.5b · Training profiles**, branch `feat/v0.5b-profiles` from the new `main`. Read [plans/V0.5.md](plans/V0.5.md). First add the exact plan, then implement without waiting, a commit after each checkpoint:

- profiles Hybrid (default), Strength, Hypertrophy and Maintenance as versioned parameter sets: region weights, default repetition ranges and number of sets, limits of the muscle map;
- Hybrid gives exactly the results of today (a regression test: proposals, targets, map);
- precedence: the user's settings and ranges, then the profile, then the defaults. Settings shows where each value comes from;
- a change of the profile changes no saved proposal and no saved target. Before saving, show what will change;
- the values are described as heuristics, with sources in SOURCES where they exist;
- migration in both directions, owner scoping, replay and sensitivity for each profile, also on a temporary copy of the user's database, tests, demo screenshots, USER_GUIDE.

Full verification with the whole Playwright suite. No merge and no push, the user's database is not migrated; a checklist for the review here.

**At the end** go back to `main`, so that the shortcut works with the user's database. The report: findings, hashes, tests, CI, the state of the user's database and its copies, an example workout of each profile on demo data, decisions for the user.

### Progress

- **Stage A: done.** The review found no P1, 6 P2 and 5 P3; all are fixed with tests except one P3 (the source of each value on Settings), which belongs to stage C. On `main` and pushed. [Archive](handoff-archive.md), "Review of the completions"; DECISIONS 088.
- **Stage B: done.** The user's database is at `0008_obliques` with the three new exercises. [Archive](handoff-archive.md), "The user's database at `0008_obliques`". This commit is on the local `main` only.
- **Stage C: in progress**, on `feat/v0.5b-profiles` from `fc12e5d`. Plan: [plans/V0.5.md](plans/V0.5.md), section 9.
  - Checkpoint 1, the plan: done, `d2e1dc0`.
  - Checkpoints 2 and 3, rules, migration `0009_profiles`, data file and API: done in one commit. VERIFIED: 1,312 pytest cases (two of them corrected and run again); Ruff; the 63 stored results of Hybrid, which the code of `fc12e5d` writes again byte for byte; every response of `fc12e5d` and of the branch on the same databases (demo 234, temporary copy of the user's database 258): only added fields differ.
  - Checkpoint 4, Settings, Next workout and Next session: done. VERIFIED: 217 Vitest cases, ESLint, tsc; `settings.spec.ts` and `next-workout.spec.ts` on desktop and mobile, 26 passed; axe-core and sideways scrolling on seven states of the three pages at 1366 and 390 px, no violation.

## V0.5b · Training profiles, as it stood before the review · 2026-12-26

Branch `feat/v0.5b-profiles` from `fc12e5d`. Plan: [plans/V0.5.md](plans/V0.5.md), section 9. Rules: DECISIONS 089. The request with stages A, B and C is in the [archive](handoff-archive.md), "Request of 2026-12-26"; A and B are finished and have their own sections there. **No merge, no push and no migration of the working database** before the user asks for it.

| Checkpoint | Commit |
| --- | --- |
| 1 · Plan | `d2e1dc0` |
| 2, 3 · Rules, migration `0009_profiles`, data file, API | `9451803` |
| 4 · Settings, Next workout, Next session | `96581cd` |
| 5 · Replay and sensitivity | `c1d33b3`, `eda4b79` |
| 6 · Documents and screenshots, then the closing checks | `f1ddc12`, `48c5f35` and the last commit of the branch |

**VERIFIED on 2026-12-26:**

- **Hybrid as before.** 63 stored results (proposals, targets, map; 9 dates, 3 sizes), which the code of `fc12e5d` writes again byte for byte. Every API response of `fc12e5d` and of the branch on the same databases (demo 234, temporary copy of the user's database 258): only added fields differ.
- **Backend:** 1321 pytest in five groups at the same time; Ruff check and format; `pip check`; Alembic on a scratch database `upgrade head`, `check`, `downgrade 0008_obliques`, `upgrade head`, `downgrade base`, `upgrade head`; seed 60, then 0.
- **Frontend:** 217 Vitest, ESLint, `tsc`, build. Playwright on desktop and mobile, all 142 cases of the 18 files: 137 passed, 5 skipped, once in five parts with a database each and once in one run as in CI. The iPhone suite was not run; it belongs to CI.
- **Pages:** axe-core on seven states of Settings, Next workout and Next session at 1366 and 390 px: no violation, nothing to scroll sideways, no error in the console.
- **Replay on the demo** ([report](../research/profile-replay.md)): 59 proposals per profile, no broken limit, all equal to the optimum. Values changed by 20% change 8% of the proposals of Hybrid, 3% of Strength, 9% of Hypertrophy and 6% of Maintenance. It ran on a temporary copy of the user's database too, without a broken limit.
- **Found in the closing checks:** a test of the data file from the stage before (`position=1` for the first set) failed about once in 33 runs, on `main` too. The program was right: the changed set could be the only one of its exercise, and then the file was not damaged. The test now always makes two sets share a place. Two cases for an unknown profile in a file were added.

### Checklist for the review

First without changing code.

1. **Hybrid.** `PROFILES[hybrid]` holds nothing; `ast-plan-v2` and `ast-progression-v2` keep the configuration hashes `279b8b5c4489…` and `3f8633a38650…`. Compare `main` and the branch yourself on a copy with values in `.env`, own values and own ranges, not only on the demo. `tests/data/hybrid_results.json` must come from the old code: run `tests/hybrid_results.py` with the code of `fc12e5d`.
2. **Order of the values** (plan 9.2) for each row: a choice for one workout, own, profile, `.env`, default. Both limits of the map come from one place, never one from each. Clear an own value while a profile is active.
3. **The source on Settings** is the true one for each value and range, also with `.env` and with an own value equal to that of the profile.
4. **The lists of exercises** in `planning/profiles.py` against the catalog: is each exercise in the right group; what do own, merged and inactive exercises get?
5. **The preview** is what comes after **Use …**: ranges, next workout, levels of the map, counts. It stores nothing, also when it fails. Look at an empty database and at one with no workout in the last 28 days.
6. **Saved results.** Change the profile with a waiting proposal, an accepted one, saved targets and goals: no stored row changes. Then a new workout, another gym, `profile=current`, a swap and an acceptance under the old profile, and the way back to Hybrid.
7. **Loads after a changed range:** worked out again only when the last session lies outside the new range (the rule of V0.3). Do the texts say the same?
8. **Migration** `0009_profiles` both ways on a copy with settings, and backups of `0008_obliques` with their restore.
9. **Data file:** with a profile, without the column, with an unknown profile in the settings or in a proposal, into an empty database and into one with another profile.
10. **Owner scoping** of `PUT /settings/profile`, `GET /settings/profiles/{name}/preview` and `GET /progression/rep-ranges/in-use`.
11. **Values and sources:** does SOURCES support what the plan, METHODOLOGY and the page say, and is each value called a heuristic? No profile may be called better than another.
12. **Pages** on desktop and mobile with the keyboard: choosing, preview, **Use**, **Keep**, focus afterwards, a failed request in between. Texts in `messages.ts`, USER_GUIDE section 19.
13. **Replay:** run `research/profile_replay.py` again; the report must not change except for the line with the commit. Its checker does not use the code of the planner.

## Review of the training profiles (V0.5b) · 2026-12-26 (stage A of the second request of the day)

Independent review of `feat/v0.5b-profiles` (`8486305`) with the checklist above, first without changing code. The code of `main` (`fc12e5d`) ran from a worktree of its own. **No P1, 1 P2, 2 P3**, all fixed in `c0c0879` with tests; DECISIONS 090.

| # | Finding | Fix |
| --- | --- | --- |
| P2 | **A jump of the load after a change of the profile.** The rule of V0.3 works a load out again from the estimated 1RM and takes the whole difference at once. On synthetic sets: 100 kg × 8 to 3–6 repetitions gave 107.5 kg (+7.5%), 180 kg × 8 gave 195 kg, and from the ranges of Hypertrophy to those of Strength up to +15%. After sets of many repetitions it could be more | `recalibration_max_rise` 5% in Strength and Hypertrophy, or one step where a step is larger. Reason `rise_limited` under **Why this target**; the preview and **All values of …** say it. Hybrid and Maintenance keep `ast-progression-v2` with the same hash |
| P3 | **Settings called a range of 8–10 in Strength the default**, although the profile sets the ranges of all exercises (plan 9.2) | The source is the profile |
| P3 | **Documents said that a load is worked out again whenever the last session lies outside the new range.** It is so when it lies far outside, or outside after a saved target with another range | METHODOLOGY, plan 9.4, USER_GUIDE |

The number 141 of the last review was already corrected to 131 on this branch.

**VERIFIED without a finding:**

- **Hybrid as `main`:** every GET response of both codes in eight variants: demo and a temporary copy of the user's database, each plain, with a saved and swapped proposal and saved targets, with own values and ranges, and with values in `.env`. Only added fields differ, also after the fixes. `tests/hybrid_results.py` with the code of `main` writes the stored baseline byte for byte.
- **There and back:** on copies with a waiting proposal, saved targets and own ranges, Strength, Hypertrophy, Maintenance, Hybrid and then no choice: no stored row outside `user_settings` changed, no preview stored anything, and all pages were the same at the end. The outcome of the proposal and of the targets after a workout is the same under every profile.
- **Order and source** of each value with own values, `.env` and the profile, also an own value equal to that of the profile and `AST_TRAINING_PROFILE`.
- **Migration** up, down and up on copies with settings: every other row and index the same, integrity and foreign keys ok, the warning for a lost choice.
- **Data files:** one of the old code into an empty database (Hybrid, the same rows, a second import adds nothing) and into one with Strength (the choice stays); one with a profile and its results into an empty database (the same rows); the old code refuses it as a whole with a clear message.
- **Preview** on an empty database, with and without the catalog.

**Checks after the fixes:** 1335 pytest in five groups, 217 Vitest, Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to `0008_obliques`, up, down to base, up; seed 60, then 0. Playwright on desktop and mobile in six parts with a database each: 137 passed, 5 skipped. The replay again: the demo report has the new hashes and a row with the largest rise.

**Merge and CI:** `feat/v0.5b-profiles` was fast-forwarded into `main` with the local commit `fc12e5d`, pushed (`debdbc3`) and deleted; it was never on `origin`. CI run 36: `verify` in 13 min 16 s and `iphone` in 4 min, both green.

## The user's database at `0009_profiles` · 2026-12-26 (stage B of the second request of the day)

After stage A with a green CI. AST was stopped: no listener on its ports and no process of it. The file had the same checksum as at the start of the session.

- **Backup** in the backup folder of the weekly task: integrity ok, 0 foreign key violations, 25 of 25 tables and all indexes the same as in the database.
- **Trial** on a separate copy of the backup: migration to `0009_profiles`, `alembic check` finds nothing to do, every row the same and only the empty column new. Then 950 API responses of the code of `fc12e5d` on the old copy and of the present code on the migrated one: only added fields, the renamed `installation` and the time of the export differ.
- **Migration:** the same step on the database. Integrity ok, 0 foreign key violations, all tables the same as in the backup and as in the trial. The 950 responses are those of the trial. The profile is Hybrid as the default; no choice is stored. No new workout since the last migration, and no seed was needed: the 60 exercises were there.
- **Second copy** on the other disk in the new version, stored and read back. `restore --output` into a temporary file: every check passed, 25 of 25 tables the same as in the database.
- **AST started with the shortcut** in 2.5 s: the dashboard, Next workout and Settings ("In use: Hybrid (the default).") open without an error, a failed request or a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.

The temporary copies, responses and pictures are deleted. The scheduled tasks are unchanged.

## Second request of 2026-12-26 for stages A, B and C, as it stood in the handoff

**User request, 2026-12-26 (second one of the day), unattended: stages A, B and C, in this order.** Decisions of the user after the last stage:

- the values of the profiles are accepted as heuristics; **Hybrid** stays the default and is the profile the user trains with;
- a waiting proposal stays after a change of the profile, with a note and a button for a new one;
- order: the user's settings, the profile, `.env`, the defaults;
- the press behind the neck stays without a heavy range; it is written down as a choice of caution, without a source;
- data files from before V0.5b, without a profile, are accepted and get Hybrid.

**Rules for all stages:** repository in English, no private data and no private paths. The user's database changes only in stage B; everything else runs on demo data or on a temporary copy that is deleted at the end. The iPhone suite runs in CI only. A commit and this file after each stage. When the limit comes near: write the full text of the remaining stages here and stop.

**Stage A: independent review of `feat/v0.5b-profiles`** with the checklist below, first without changing code. In particular:

- Hybrid gives the same results as `main` on the demo and on a copy of the user's database;
- the order of the values, and whether Settings shows the true source of each one;
- a change of the profile there and back loses nothing: ranges, goals, proposals, the comparison with the workout;
- a changed repetition range gives no sudden jump of the load, above all in Strength;
- export, import and restore of a backup with a profile and without one, the migration in both directions.

Fix P1, P2 and clear P3 with tests. Also correct the number 141 to 131 in the documents. Full verification, merge to `main` together with the local commit `fc12e5d`, push, delete the merged branch, check CI with the iPhone job.

**Stage B: the user's database**, only after a successful stage A and a green CI:

- make sure AST is stopped; if it runs, do not close it by force, skip stage B;
- make a backup, check it, and try the migration on a separate copy;
- if everything agrees, migrate the user's database to `0009_profiles`, profile Hybrid; compare the results before and after. Workouts added since the last migration are not a disagreement;
- make a second copy on `C:` in the new version and check its restore into a temporary file;
- start AST with the shortcut, check the dashboard and close it.

At any disagreement leave the database unchanged or put the backup back, and describe it in the report.

**Stage C: closing the version**, no new features:

- a new version number and a CHANGELOG that covers everything since 0.6.0a2;
- README, USER_GUIDE, ROADMAP, PROJECT_STATUS and this file agree with the program; screenshots from the demo;
- update the local Polish guides in `.ast-local/` (`USER_GUIDE.pl.md`, `NOTEBOOK_NOTATION.pl.md`): the current names of the buttons, the desktop shortcut, Settings, profiles, export. They stay out of the repository;
- ROADMAP says what waits for data and the concrete condition for each start, such as a number of workouts with RIR.

Verification, commit, push, CI.

**At the end** go back to `main`. The report: findings, hashes, tests, CI, the state of the user's database and its copies, decisions for the user.

### Progress

- **Stage A: review and fixes done**, 1 P2 and 2 P3, no P1 ([archive](handoff-archive.md), "Review of the training profiles"; DECISIONS 090). Merged into `main` with `fc12e5d`, pushed (`debdbc3`), branch deleted, CI green in both jobs.
- **Stage B: done.** The user's database is at `0009_profiles`, backed up before and after ([archive](handoff-archive.md), "The user's database at `0009_profiles`").
- **Stage C: done**, see the next section.

## Release 0.6.0a3 · 2026-12-26 (stage C of the second request of the day)

No new feature and no change of a rule. Version 0.6.0a3 (`0.6.0-alpha.3` for npm); DECISIONS 091.

- **CHANGELOG:** one entry for everything since 0.6.0a2, with the steps of the upgrade. The earlier releases have headings of their own again; since 0.3.0a1 they stood under "Unreleased". The preparation of hosted mode is under 0.6.0a2, the first release with it.
- **ROADMAP:** "What waits for data" with a condition for each stage, and a new "Next step".
- **README and USER_GUIDE:** the version, Settings in the list of the menu, the state "Deadline passed" of a goal (the guide said "Expired"), decimals in fields and in the notation, old data files, what the database holds. Every bold name of the guide was looked up in the texts of the program, and 393 links and anchors of all documents were checked: none is broken.
- **Screenshots** taken again from the demo: 3 of 39 changed (the training profile with the texts of the review; two others by a few pixels), viewed.
- **Local Polish guides**, outside the repository: the user guide goes from 0.5.0a2 to 0.6.0a3, with the shortcut, Settings, profiles, export and second copy. The notation guide has the rule for the gym; its 52 examples and 23 lines from its section of advice were read by the parser with the results that it names.

**Checks (VERIFIED, after the version number was changed):** 1335 pytest in eight groups at the same time, the longest 111 s; 217 Vitest; Ruff check and format; ESLint; `tsc` and build; `pip check`; Alembic on a scratch database up, `check`, down to `0008_obliques`, up, down to base, up; seed 60, then 0; `start.ps1 -Check` on that database exit 0; Playwright on desktop and mobile in six parts with a database each: 137 passed, 5 skipped. The user's database has the same checksum as after stage B.

## Readiness in the notes and the count of the data · 2026-12-26 (third request of the day)

Unattended work on `feat/notes-readiness` from `a648758`. No migration, no new dependency, no new version. DECISIONS 092. The user's decisions in the request: the limit of 5% in Strength and Hypertrophy stays, Hybrid stays without a limit (this settles the open decision "a load after the return to Hybrid"), and the conditions of the roadmap are accepted.

- **Readiness line:** `sen 7, energia 3, zakwasy 2` or `sleep 7, energy 3, soreness 2` below the date (`backend/ast_app/notation/readiness.py`). Every part is optional, with the scales that were there. The preview shows the values; a wrong one is an error and is never guessed.
- **Data for the next stages** at the end of **Settings** (`GET /data-progress`, `backend/ast_app/data_progress.py`): recorded, needed and missing for the conditions of ROADMAP. Numbers only.
- **After an import** the message has the number of working sets without RIR.
- NOTEBOOK_NOTATION, USER_GUIDE, ARCHITECTURE, ROADMAP, three screenshots from the demo, and the two local Polish guides.

**Independent review** of the branch (separate context, read-only): 4 important findings and 6 small ones, all accepted and fixed. The important ones: a Turkish dotless i in a word gave an error 500; older free text beside a value blocked the import; one value on the date line was lost without a word; a wrong value on a day without exercises blocked the other days. The others: `=` between word and number, a value kept from the last profile in Settings, a line between `Superset` and its bracket, these two documents, the separator in one message, the name of the table for a screen reader.

**Checks (VERIFIED, after the fixes):**

- the parser of `main` and of the branch on 16 texts without a readiness line, one of them the user's own notebook, read only: 2353 lines of results, identical;
- 1400 pytest in nine groups at the same time, the longest 86 s; Ruff check and format; `pip check`; Alembic on a scratch database up to `0009_profiles` and `check`: no new operation;
- 219 Vitest, ESLint, `tsc` and build;
- Playwright on desktop and mobile in six parts at the same time, each with its own ports and database: 141 passed, 5 skipped. The iPhone suite runs only in CI, as the user asked;
- 55 examples of each notation guide, the English one and the local Polish one.

The user's database was not opened: tests and screenshots used the demo and temporary databases.

**Merged and pushed as `b9cfdf4`; the iPhone job of CI failed** (run 38, `verify` passed). The log needs a sign-in, so `6d43653` adds the reporter `github` of Playwright in CI: the failed test and its error are now in the public annotations. Run 39 named the cause: the table of the new section made **Settings** wider than the screen of an iPhone, 404 px at 390 px. Every test that measured the width of that page failed.

- **Fixed:** the table scrolls inside its section, as elsewhere, and at 390 px it fits whole.
- **Why the local tests passed:** the phone there is wider (412 px), and they compared the page with `window.innerWidth`, which in Chrome grows with a page that is too wide. They compare with the size of the screen now, and the test of the section measures the page at 390 and 320 px too.
- **Checks (VERIFIED):** the page measured in Chrome at 320, 360, 375, 390 and 412 px before (too wide at the first four) and after (never); 22 tests of Settings and the import on desktop and mobile; 219 Vitest, ESLint, `tsc`, build. The result of CI for the fix is in HANDOFF.

## Active stage · Own training plan, stage 1 (from 2026-12-26)

User request: implement stage 1 without supervision, one commit for each point, no merge and no push. Branch `feat/own-plan` from `main` `2a2ae01`.

**Conditions of the user, checked at the end:**

1. Without a plan that is on, every result is the same as on `main`, on the demo and on a copy of the user's database.
2. Setting up A, B, C takes less than 3 minutes; a change to A, B, A, B is a few clicks.
3. Both examples of the plan work from pasting to the second workout of every module.
4. The user's history has almost no equipment recorded: a plan must not split comparison groups.

The user's database is never changed or migrated. Tests use the demo or a temporary copy, which is deleted at the end.

| Point | State | Result |
| --- | --- | --- |
| A · Documents: draft checked for private data, decisions recorded | VERIFIED | The draft held only numbers of the synthetic demo; no row or date of the private report is in a tracked file. The commit is new, without the history of `docs/own-plan-draft` |
| B1 · Data model, migration, owner scoping, data file, backups | VERIFIED | `0010_own_plans`: five tables and two empty columns of `plan_proposals`; up and down restore every row. `/plans` with revisions and one plan on. The data file carries plans, and one from 0.6.0a3 is still read. A merge moves plan lines. `test_own_plans_api.py`, `test_migration_0010.py`; the migration, data file, owner, backup and catalog tests pass |
| B2 · Pure rules | VERIFIED | `planning/own_plan.py` (which module a workout was, what is next) and `planning/own_workout.py` (the workout of a module) on top of V0.3 and V0.5; V0.3 only got the option to start from one session. `test_own_plan_order.py` has every case of the plan's table, `test_own_plan_workout.py` the loads, substitutes, muscles, gym and comparison groups. Both examples on the demo give the tables of section 6. The tests of V0.3, V0.5 and the profiles pass unchanged |
| B3 · Text format | VERIFIED | `planning/plan_text.py` reads and writes the text, `own_plan_text.py` has `POST /plans/parse` (saves nothing) and `GET /plans/{id}/text`. [PLAN_TEXT.md](PLAN_TEXT.md) is the guide, and its examples are tests. Names go through the same function as in the notes (`match_names`). `test_own_plan_text.py`: every error with its line, 300 random plans written and read back, 3000 random texts |
| B4 · Page of the plan | VERIFIED | **Next workout › My plan** (`#/progression/plan`): the form, pasting with a line-by-line preview, several plans with one switched on, and the order as chips. `own_plan_workouts.py` says which module each workout was and takes a correction (five endpoints; the scoping test counts 84). `test_own_plan_workouts_api.py`, `plan-draft.test.ts` and `e2e/own-plan.spec.ts` pass on the desktop and the phone project; no horizontal overflow at 320–1024 px |
| B5 · Next workout with a plan, Busy, swaps, print | VERIFIED | Server: `GET /planning/next-workout` with `module` and `plan=on/off`, saving a module, a swap once or in the plan (`plan_proposals.py`, 17 cases in `test_own_plan_proposals.py`, both examples from the text to the second workout of every module). Page: `plan-next.tsx` and `counted-as.tsx` (module, what counted, what was skipped, questions, Busy, Undo, keep in the plan, one-page sheet with substitutes and blanks). pytest 1546 passed after the server part; Vitest 255, lint and build clean; Playwright `own-plan next-workout pc-flow`: desktop 16 passed, mobile 15 passed and 1 skipped; no sideways scrolling at 320–1024 px |
| B6 · "Counted as module B · Change" | VERIFIED | `CountedResult` on the result page after saving and after an import, and on the screen of a finished workout logged set by set; a question when two modules fit, **Count it as done** below half, and one line when the workout is from before the plan. A correction moves the next workout at once. Nothing is shown without a plan that is on. New API test with imported notes (7 passed in `test_own_plan_workouts_api.py`); Vitest 255, lint and build clean; Playwright `own-plan pc-flow notebook-import train`: 33 desktop and 32 mobile passed, 1 mobile skipped; no sideways scrolling at 320, 390 and 768 px |
| C · Conditions, guides, screenshots, full verification, checklist for the review | VERIFIED | **Conditions VERIFIED.** 1: every GET endpoint, saving, swapping, accepting, rejecting, an import, changes of the profile and of a range, asked on `main` and on the branch: 929 answers on the demo and 743 on a temporary copy of the user's database differ only in new empty fields and tables, also with a plan that is saved and off. 2: the 12 lines of the first example in the form in 2 min 12 s at the speed of the keystroke model (280 ms a key, 1.35 s a decision, 1.5 s a click), pasted in 26 s; A, B, C to A, B, A, B with 4 clicks on the page. 3: both examples pasted on the page and trained for two rounds. 4: no new group for an exercise with history after two rounds, on both databases. **Documents:** USER_GUIDE section 20, PLAN_TEXT, METHODOLOGY, ARCHITECTURE, DATA_DICTIONARY, README, CHANGELOG, five screenshots of the demo; the tables of plan section 6 are compared with the API by a test. **Full verification:** pytest 1549 passed; Ruff, `pip check`, lint and build clean; Vitest 255 passed; `0010_own_plans` up, down to `0009_profiles`, up, down to base and up on an empty scratch database, `alembic check` clean; whole Playwright 153 passed and 5 skipped (desktop 79 passed; mobile 74 passed, 5 skipped). The iPhone suite did not run: it runs only in CI |

### Checklist for the independent review

The branch is `main..feat/own-plan`, not pushed. The reviewer should not be the author of the code. Use the demo or a temporary copy, never the working database.

1. **Nothing changes without a plan.** Compare the GET endpoints on `main` and on the branch on one demo database, also with a plan that is saved and off. Only new empty fields and tables may differ.
2. **Migration `0010_own_plans`.** Up and down on a copy with data: every row of the older tables stays the same; the downgrade removes only plans. Look at the two new columns of `plan_proposals` and at what happens to a saved proposal of a module after a downgrade.
3. **Owner scoping (DECISIONS 039).** Every endpoint under `/plans`, and `/planning/next-workout` with a module, answers 404 for a plan, revision, workout or proposal of another owner. The data file never carries or takes over foreign plans.
4. **Which module a workout was** (`planning/own_plan.py`). Half of the lines counts, equal modules are a question, a correction wins, and an earlier revision keeps its workouts. Judge one case above all: a workout with a single exercise can count as another module through a similar exercise. Pull-Up alone gives module A with a row (1 of 2 lines) and not module C with the pull-up (1 of 3). **Change** corrects it.
5. **What comes next.** After C instead of B comes A, with the note about B. Also entering for an earlier day, two workouts on one day, deleting, and changing the order in the middle of a round.
6. **Loads** (`planning/own_workout.py`). They are those of **All targets** for the same sets and range. Without history there is never a computed load: only `start`, or results as recorded in at most two similar exercises. The second workout uses the first result.
7. **Comparison groups.** With a history without equipment, every line and substitute goes on in the group trained last.
8. **Text format.** `3x10` is shown as 8–10, `80x8` is refused, each error names its line, and a copied plan reads back the same.
9. **Swaps.** Busy and **Use instead** change only this workout; **Change in the plan** makes a new revision and keeps the next module. A second tab with an old revision gets a conflict and not a silent overwrite.
10. **Discomfort.** The warning stays visible at an exercise named in the plan; for a muscle AST takes another exercise.
11. **Data file and backup.** Export, import into an empty database and export again give the same plans; a file from 0.6.0a3 is still read; a backup from before the migration can be restored.
12. **Pages.** The form with the keyboard only, the preview, the sheet on one page, 320–390 px without sideways scrolling. The iPhone suite in CI after a push.
13. **Privacy.** No load, date or description of a private workout in documents, tests, screenshots or commits.

## Active stage · Review, merge and release of the own plan (from 2026-12-27)

User request, without supervision: **A** independent review of `feat/own-plan`, fixes, merge, push; **B** migration of the working database; **C** a new version. English only in the repository, nothing private in it. The working database changes only in B. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`.

**A · Review by the checklist of 13 points** ([archive](handoff-archive.md), "Own training plan, stage 1"), first without a change of the code. Fix P1, P2 and clear P3 with tests, and the rule for a module: the exact exercise goes before a similar one. Then full verification, merge to `main`, push, delete `feat/own-plan` and `docs/own-plan-draft`, read both CI jobs.

| Point | Result of the review |
| --- | --- |
| 1 Nothing changes without a plan | VERIFIED. 1675 answers of `main` and of the branch on one demo, before and after the fixes: they differ only in new empty fields and tables, also with a plan that is off, and with one that was switched on and off three times |
| 2 Migration | VERIFIED. Up and down keep every row; after a downgrade the code of `main` reads the database, also one with a used plan |
| 3, 7, 10 Owner, groups, discomfort | The code was read and the existing tests pass; no probe of its own |
| 4 Which module | F3, F7 |
| 5 What comes next | F1, F2, F6. Deleted, edited and late workouts, a draft and back, and 12 pairs of workouts on one day are right |
| 6 Loads | VERIFIED. All 17 groups of the demo have the load, repetitions and range of **All targets** |
| 8 Text | F4, F5. Polish letters, decimal commas, tabs, empty modules, unknown names and 20,000 characters are right |
| 9 Two clicks, two tabs | VERIFIED. Of two requests at the same time one succeeds and the other waits or is refused; never two plans on, a double revision or a double proposal |
| 11 Files and copies | VERIFIED. A file of 0.6.0a3 is read; 0.6.0a3 refuses a new file with a clear message; a copy from before the migration is restored, migrated and has the same rows |
| 12 Pages | F8, F9. No sideways scrolling at 320, 360 and 390 px |
| 13 Privacy | VERIFIED. All added text of the 13 commits against a temporary copy of the working database, the metadata and the content of the images |

| Finding | Fix |
| --- | --- |
| F1 · P2: a module chosen in one plan stayed chosen in another plan with the same letter | `module_wanted` looks at the plan of the proposal |
| F2 · P2: with two workouts on one day, an accepted module could belong to the wrong one, by chance | For modules the time of entry decides. Proposals without a plan keep the behavior of `main` (open issue) |
| F3 · rule of the user: a similar exercise counted although another module names it | DECISIONS 094, METHODOLOGY |
| F4 · P3: accents pasted as separate characters and invisible characters broke headings and lines | The text is normalized first |
| F5 · P3: a number of more than 4300 digits was a server error | It is a problem of its line |
| F6 · P3: a module outside the order made the page name a module as skipped that was not | Only modules of the order count for that |
| F7 · P2: after an import of more than 20 workouts the page said of the others that they are from before the plan | Every workout that is asked for is answered; beyond 200 the page says nothing |
| F8 · P3: switching on or removing another plan dropped entries that were not saved | The form stays |
| F9 · P3: `15-20` and `102.5` were cut off in the form at 320 px | Less padding on the phone |

Each fix has a test that fails on the code before it. Not fixed, because it is rare and nothing is lost: if **Save and switch on** saves a changed plan and the connection then fails before it is switched on, the page asks to be loaded again.

**Verification on 2026-12-27, VERIFIED:** 1561 pytest in four parts at the same time; Ruff check and format, `pip check`, ESLint, `tsc` and the build clean; Vitest 255; `0010_own_plans` up, down to `0009_profiles`, up, down to base and up on an empty scratch database, `alembic check` clean; whole Playwright in four parts, each with its own servers and database: desktop 80 passed, mobile 75 passed and 5 skipped. The job `verify` may now take 25 minutes instead of 15, because it needed 14 with fewer browser tests.

**A is done:** on `main` as `400e9ad`, run 42 of "Verify" succeeded: `verify` in 15 min 39 s (155 browser tests passed, 5 skipped), `iphone` in 4 min 47 s (76 passed, 4 skipped). `feat/own-plan` and `docs/own-plan-draft` (`6a59346`) are deleted.

**B · The working database, only after a green CI.** Make sure AST is stopped; if it runs, do not close it by force and skip B. Make a copy, check it and try the migration on another copy. If everything agrees, migrate the working database and compare the results before and after; workouts that the user added meanwhile are no difference. Create or switch on no plan. Make a second copy on `C:` with the new version and check its restore to a temporary file. Start AST with the shortcut, look at the dashboard and My plan, close it. At any difference leave the database as it is or restore the copy, and say so in the report.

**B is done, VERIFIED on 2026-12-27:**

- AST was stopped: no listener on its ports and no process of it. No workout was added since the last migration.
- **Backup** in the folder of the weekly task: integrity ok, 0 foreign key violations, all 25 tables the same as in the database.
- **Trial** on another copy: only the five empty tables of the plans and two empty columns are new, `alembic check` finds nothing to do. 253 answers of the code of `2a2ae01` on the old copy and of `400e9ad` on the migrated one differ only in new empty fields.
- **Migration** to `0010_own_plans`: integrity ok, 0 foreign key violations, every row as in the backup, all 30 tables and all 253 answers as in the trial. No plan was made or switched on.
- **Second copy** in the new version, stored and read back; restored into a temporary file it has the same 30 tables.
- **AST started with the shortcut** in 4.5 s: the dashboard, My plan (an empty form, no saved plan), Next workout and Settings open without an error message and without a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.

The temporary copies of the database are deleted.

**C · Version.** A new number, CHANGELOG from 0.6.0a3, README, ROADMAP and this file as things are. ROADMAP records the decision of the user that stage 2 of the plan is done at once, without waiting for a month of use. The local Polish guides in `.ast-local/` agree with the program. Verification, commit, push, CI. Then delete the temporary copies of the scratchpad and report: findings, hashes, tests, CI, the state of the database and its copies, decisions for the user.

**C is done, VERIFIED on 2026-12-27:** version 0.6.0a4 with CHANGELOG, README, guide, ROADMAP (stage 2 of the plan at once, DECISIONS 095), PROJECT_STATUS and the local Polish guides. 1561 pytest in four parts; Vitest 255; Ruff, ESLint, `tsc`, the build and `pip check` clean; Alembic both ways and `alembic check`; whole Playwright in four parts: desktop 80 passed, mobile 75 passed and 5 skipped; `start.ps1 -Check`; every link between the documents leads somewhere.

## Active stage · Own training plan, stage 2 (from 2026-12-27)

User request, without supervision, on `feat/own-plan-targets` from `main` `76ed5c9`. English only in the repository, nothing private in it. The working database is not changed or migrated: demo data or a temporary copy, deleted at the end. A commit and this file after every point. No merge and no push. End on `main`.

**Decided by the user:** a line with a muscle keeps its rule (DECISIONS 094); two workouts on one day are fixed for proposals without a plan; the 44 old folders `.vite-e2e-*` in `frontend/node_modules` are deleted, only they, after a check that no process uses them.

| Point | Content | State |
| --- | --- | --- |
| A | Two workouts on one day: the rule in METHODOLOGY, tests, proof that nothing else changes | VERIFIED |
| B1 | Target load as steps: the available loads up to the target, done ones and the next one marked. Only the progression raises a load; a target never makes anything faster | VERIFIED |
| B2 | Pace: the needed one beside the recent one, with the rules of V0.4, no chances. With too little data say so, and how many sessions are missing. Without a target date only the steps. "Save as goal" makes an ordinary goal after a click | VERIFIED |
| B3 | Hints for the plan: at most three, each can be hidden. Too few sets for a muscle, a muscle left out completely, an exercise replaced three times in a row by the same other one. A plan changes only after a click, with a preview. The text says that the share is a heuristic and no recommended volume | VERIFIED |
| B4 | The hints already while a plan is put together, before it is saved. They never keep it from being saved | VERIFIED |
| C | USER_GUIDE, METHODOLOGY, the local Polish guides, screenshots of the demo, full verification with the whole Playwright, checklist for the review | VERIFIED |

**Conditions:** without a target and hints a plan works exactly as on `main`, and without a plan every result is the same except for A. Tests for a target below the present result, a reached one, a change of the range or the exercise, a break, no history, body weight, a load per hand and assistance. A hidden hint does not come back until the plan changes. Export, import, copies and a migration, if there is one, in both directions. The iPhone suite only in CI.

**A, VERIFIED on 2026-12-27.** DECISIONS 096. The answers of `main` and of the branch to every GET endpoint, with 35 and 32 saved proposals that were followed by workouts of the history: 339 answers on the demo and 321 on a temporary copy of the working database, not one value differs. With 18 second workouts added to the demo, 5 of 35 proposals changed, all on such a day: the better one is compared now in 9 of 9 cases (8 before) and the worse one in 0 of 9 (4 before). The 44 folders are deleted; no process had a file of them open.

**B1, VERIFIED on 2026-12-27.** DECISIONS 097, no migration. `GET /plans/{id}/targets`, the panel **Steps to your targets** on My plan and one line in Next workout. `tests/test_own_plan_targets.py` has the listed cases: a target below the present result, a reached one, another range, another exercise, a break, no history, body weight, per hand, assistance, added weight, a device whose loads end, two modules, another owner. One test compares the workouts of four plans that differ only in their targets.

**B2, VERIFIED on 2026-12-27.** DECISIONS 098, migration `0011_plan_targets_and_hints` with the empty column `training_plan_items.target_by` (not on the working database). A date in the form or in the text (`by 2027-03-31`, `do 31.03.2027`), `forecasting/target_pace.py`, `pace` and `goal_id` in `GET /plans/{id}/targets`, **Save as goal**. On the demo: 100 kg faster, 105 kg about, 85 kg row slower, face pull not measurable. `tests/test_own_plan_pace.py` compares both paces with those of an ordinary goal and proves the number of missing sessions at six rhythms; `test_migration_0011.py`, the data file with and without the column, the text examples. Checks: the changed backend tests in parallel parts, Vitest for both files, `tsc`, ESLint, Ruff, the plan specs of Playwright on desktop and mobile.

**B3, VERIFIED on 2026-12-27.** DECISIONS 099; the same migration 0011 also has the empty column `training_plan_revisions.hidden_hints`. `planning/plan_hints.py`, `own_plan_hints.py` (`GET /plans/{id}/hints`, `PUT /plans/{id}/hidden-hints`), the panel in the form of My plan and its preview. The first example of the plan gives hamstrings, abdominals and calves with 3 of 6.33 weighted sets, as in section 9. `tests/test_own_plan_hints.py` makes the change of every option and compares the share with the promised one; it covers the order A, B, A, C, a profile, swaps, hiding, a merge and another owner, and that no hint changes a plan or a workout. Checks: 146 backend tests in parallel parts, Vitest, `tsc`, ESLint, Ruff, the plan specs of Playwright on desktop and mobile, screenshots looked at.

**B4, VERIFIED on 2026-12-27.** `POST /plans/hints` reads the plan in the form and stores nothing; `hidden_hints` in `POST` and `PUT /plans` saves what was hidden there. My plan and **Paste a plan** show the hints before saving. `tests/test_own_plan_hints.py` compares the hints of a draft with those of the same plan once it is saved, for four plans, a change of a saved plan, hiding and another owner. Checks: the backend tests of the plan in parallel parts, Vitest, `tsc`, ESLint, Ruff, the plan specs of Playwright on desktop and mobile, screenshots looked at.

**Conditions, VERIFIED on 2026-12-27.** `main` and the branch answered every GET endpoint, and then the same changes (a proposal, a workout, a new name, a change, switching off and deleting the plan), on the demo and on a temporary copy of the working database, which is deleted. Three times each: without a plan, with a plan of three modules and eight workouts since, and with target loads on it. That is 339, 343 and 343 answers on the demo and 321, 325 and 325 on the copy. The only differences are the new empty fields `target_by` and `hidden_hints` and the time of the export, so a plan with target loads also has the same workouts as on `main`. Both copies were migrated from 0010 to 0011.

**C, VERIFIED on 2026-12-27.** README, guides, stage plan, ROADMAP and CHANGELOG; the local Polish guides, with every example of the plan text read by the parser; five pictures of the demo, two of them new (`plan-targets-desktop.png`, `plan-hint-desktop.png`). Full verification of the branch: 1666 pytest, 274 Vitest, Playwright on desktop and mobile 161 passed and 5 skipped, Ruff, ESLint, `tsc`, build, `pip check`, Alembic up, `check`, down to the base and to 0010, and up again. Not run: the iPhone suite, only in CI after a push.

### Checklist for the independent review

The branch is `main..feat/own-plan-targets`, not pushed. The reviewer should not be the author of the code. Use the demo or a temporary copy, never the working database.

1. **Nothing else changes.** Compare every GET answer of `main` (0010) and of the branch (0011) on one database: without a plan, with a plan, and with target loads on it. Only `target_by`, `hidden_hints` and days with two workouts may differ.
2. **Two workouts on one day** (`planning/outcomes.py`, DECISIONS 096). The better fit wins, a tie goes to the one entered first, and the earlier day still goes before the better fit. Try a third workout, a deleted one, one without sets, and entering them in the other order. Modules of a plan keep the order of entry.
3. **A target makes nothing faster.** Look for any path from `target_load_kg` or `target_by` to a proposed load, a number of sets or a choice of exercise. `planning/own_workout.py` must not read them.
4. **Steps** (`forecasting/target_path.py`, `own_plan_targets.py`). They are the loads that the progression could propose, also with a minimum step of one's own, a machine whose loads end, a load per hand, added weight and assistance, where fewer kilograms are more. Judge one rule: a set from long before the plan counts as done, as for a goal.
5. **Pace** (`forecasting/target_pace.py`). The same numbers as a goal with the same date. Is every sentence about the past, without a chance or a promise? Is the number of missing sessions right for somebody who trains the exercise rarely?
6. **"Save as goal".** Only after a click, only with a date that is ahead, once. The goal equals the target. What does the page show when that goal is archived, reached or deleted?
7. **Hints** (`planning/plan_hints.py`). Count one plan by hand: the sets of a round, half for secondary muscles, the share of the profile, 60% and two missing sets. Does each option bring the share that its preview promises? Are three swaps in a row really the last three workouts that trained the line, also over two versions of the plan?
8. **No hint changes a plan.** Neither `POST /plans/hints` nor hiding makes a version. The form alone saves, and a second tab with an old version gets a conflict.
9. **Before saving.** The form and pasted text show what the saved plan then shows. An unfinished line, an exercise named twice, 11 sets, an empty module and a deleted module must neither break the form nor change the wrong line. Saving is possible with every hint open, also while the hints are loading or fail.
10. **Hidden stays hidden** until the content of the plan changes: after a reload, under another name, with another next module, after export and import, and after a merge of exercises.
11. **Migration `0011_plan_targets_and_hints`.** Up and down on a copy with data. The downgrade loses only dates and hidden hints and says how many. A backup from before it can be restored and migrated.
12. **Data file.** A file of 0.6.0a4 is read, a file with dates and hidden hints comes back the same, and a wrong date or key is refused before anything is stored.
13. **Owner scoping (DECISIONS 039).** `/plans/{id}/targets`, `/hints`, `/hidden-hints`, and `plan_id` in `POST /plans/hints` answer 404 for a plan of somebody else.
14. **Text format.** `target 100 by 2027-03-31`, `cel 100 do 31.03.2027`, a date without a target, an impossible day; a copied plan reads back the same.
15. **Pages.** Keyboard only, a screen reader's names of the steps, 320–390 px without sideways scrolling, a long exercise name in the steps and the preview. The iPhone suite in CI after a push.
16. **Privacy.** No load, date or description of a private workout in documents, tests, screenshots or commits.

## Active stage · Review and merge of stage 2, the working database, a larger catalog (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`.

**Decided by the user (DECISIONS 100):** a result from before the plan does a step, with its date in sight; when the progression is clearly lower now, the page says so and never suggests that the target is reached today. The limit of 60% stays, named as a heuristic. Forearms, traps, lower back and adductors stay without hints. A hidden hint comes back only after a change of the plan that is about this hint, for example the number of sets for its muscle.

**A · Independent review of `feat/own-plan-targets`** by the [checklist of 16 points](handoff-archive.md) ("Own training plan, stage 2"), first without a change of the code. Then the decisions above, P1, P2 and clear P3 with tests, full verification, merge to `main`, push, delete the branch, read both CI jobs.

| Finding of the review | State |
| --- | --- |
| R1 · P2: in the Hypertrophy profile the traps got a hint, because the limit was a weight and not the four regions | FIXED |
| R2 · P2: every change of a plan showed all hidden hints again, also a new target load and "Change in the plan" | FIXED |
| R3 · P2: after a break a target counted as done without a word about the present load, the start of the steps had no date, and Next workout said "done" | FIXED |
| R4 · P3: on the target date itself the page said that it had passed | FIXED |
| R5 · P3: **Show again** in a form that is not saved changed the saved plan at once | FIXED |
| R6 · P3: earlier commits of the branch still had a sentence about the user's history, which the last one removed. The branch was not pushed, so it is gone from every commit; `1f6e152` is `302151d` now, with the same files | FIXED |
| R7 · P2: 0 kg as a target or a first load of an exercise with a normal load could be saved, and then the steps of the whole plan failed (HTTP 500) | FIXED |
| R8 · P2: a target with a date failed in the same way for an exercise without history whose load is written in another way than in the library, for example a pull-up with assistance | FIXED |
| R9 · P3: hiding a hint, showing them again and closing a preview lost the place of the keyboard; the last one in every dialog | FIXED |

Without a finding, by own probes: 96 random plans in all four profiles have the same hints before and after saving; "Save as goal" gives the paces of an ordinary goal for total loads, per hand, added weight and assistance; dates in both notations, wrong dates and a second date; a copy of a database at `0010_own_plans` is stored, read back and restored by the present code; 399 steps in 0.03 s.

**A, VERIFIED locally on 2026-12-27.** 1698 pytest in six parts, 275 Vitest, Playwright on desktop and mobile in six parts: 161 passed, 5 skipped; Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0010 and to the base, and up again. The 270 answers of `main` and of the branch on one demo database with two plans: only `target_by`, `hidden_hints`, `/targets` and `/hints` differ. The own-plan pages at 320, 360 and 390 px without sideways scrolling, also after a break and on the target date. No text of the working database is in the changes or commits, except two muscle names.

**B · The working database, only after a successful A and a green CI.** Make sure that AST is stopped; if it runs, do not close it by force and skip B. Make a copy, check it and try the migration on another copy. If everything agrees, migrate the working database and compare the results before and after; workouts or a plan that the user added meanwhile are no difference. Make a second copy on `C:` and check its restore; start AST with the shortcut, check it and close it. At any difference leave the database as it is or restore the copy, and say so in the report.

**A is done:** `feat/own-plan-targets` is merged into `main` (`fc3cde3`, `76ca8b6`), pushed and deleted. Run 45 of "Verify" passed in both jobs.

**B is done, VERIFIED on 2026-12-27:**

- AST was stopped: no listener on its ports and no process of it. No workout and no plan was added since the last migration.
- **Backup** in the folder of the weekly task: integrity ok, 0 foreign key violations, all 30 tables the same as in the database.
- **Trial** on another copy: all 1204 rows the same; new are only the empty columns `target_by` and `hidden_hints`. 237 answers of the code of `76ed5c9` on the old copy and of `76ca8b6` on the migrated one are identical.
- **Migration** to `0011_plan_targets_and_hints`: integrity ok, 0 foreign key violations, `alembic check` clean, every row as in the backup, all 237 answers as before except the time of the export.
- **Second copy** on `C:`, stored and read back; restored into a temporary file it has the same 30 tables and rows.
- **AST started with the shortcut** in 3.7 s: dashboard, My plan (an empty form), Next workout and Settings open without an error message and without a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.

## Active stage · A larger catalog, on `feat/larger-catalog` (2026-12-27)

A (review and merge of stage 2 of the own plan) and B (the working database at 0011) are done and in the [archive](handoff-archive.md), "Active stage · Review and merge of stage 2". This is C. English only in the repository, no private data or paths in it; the demo or a temporary copy only.

**The request:** branch `feat/larger-catalog` from the new `main`, from 60 to about 120 exercises. The number is not the aim: a good choice is, and substitutes when equipment is taken.

- Begin with a table of gaps: muscles and kinds of equipment without two sensible substitutes.
- Popular exercises of ordinary gyms, nothing exotic, no second name of one that is there.
- Each with muscles, equipment, the way its load is counted, a default range and names in English and Polish. Muscles by the present rules, doubtful ones in the report. Own descriptions; no databases, texts or pictures of others.
- The user's notes, remembered names and all examples so far must give the same import. A new name must not take over a match of an old one.
- Show on the demo and on a copy of the working database what changed in proposals and substitutes. Records, goals, map and history must not change. New exercises without history go mainly to the substitutes and do not push out the user's own.
- A way to add the new exercises to an existing database without touching the user's own exercises and changes.
- Search and lists stay comfortable and fast with 120 entries.
- Tests, USER_GUIDE, the local Polish guides, full verification. No merge and no push, nothing is added to the working database. A checklist for the review in this file.

**Report at the end:** findings, hashes, tests, CI, the state of the working database, the new exercises by muscle, doubtful assignments, decisions for the user.

**State: VERIFIED locally, waits for an independent review. Not pushed, not merged, nothing added to the working database.** The gaps, the 61 exercises, the doubtful assignments, the comparison and the open questions are in [plans/larger-catalog.md](plans/larger-catalog.md); DECISIONS 101 and 102.

| Commit | Content |
| --- | --- |
| `198c733` | Catalog, matching, update, ranges and rule versions, order of equal substitutes, lines for forearms and lower back |
| `9ba7e52` | Filters, search, shorter cards, own exercises first in the lists |
| `3d218eb` | An exercise of the first catalog stays before a later one in a search |
| `df07365` and the commit after it | Documents, screenshots, replays |

**Checks, VERIFIED on 2026-12-27 with the code of `df07365`** (all run again by a second session after an interruption):

- 1723 pytest in five parts, 282 Vitest, Playwright on desktop and mobile in six parts: 163 passed, 5 skipped; Ruff check and format, ESLint, `tsc`, build, `pip check`.
- Alembic `check`; the demo down to 0010 and up again with every row as before; an empty database down to the base and up. There is no migration in this stage.
- Old code and catalog against the new ones, on the demo and on a temporary copy of the user's database: 60 of 60 proposals with the same exercises and loads on both; 255 of 267 and 225 of 237 answers the same, the others as listed in the plan. Records, goals, map and history are identical.
- The user's notes give the same preview, and every remembered name the same result. Of the logged names none lost its exercise or the order of its suggestions; 21 that had no suggestion now have one.
- Data files in both directions between the two catalogs, also with a workout on a new exercise.
- 458 links and anchors in the documents. No text of the working database in the changes, except general words for muscles and exercises.
- The working database has 60 exercises and the same checksum as after stage B.

**Found and fixed on the way:** a wrist curl in the library changed which past workout counted for a plan line "forearms" (now a fixed rule); of equally similar substitutes both could need the same equipment; "lateral raise" and Enter gave a new exercise instead of the dumbbell one; "łydki" found names that only sound alike; matching a name took four times as long (now twice, 2 ms).

### Checklist for the independent review

The branch is `main..feat/larger-catalog`. The reviewer should not be the author. Use the demo or a temporary copy, never the working database.

1. **Exercises.** Is each one common, and no second name of another? Muscles against the exercises that were there; the ten doubtful ones in the plan. Way of counting the load and one or two sides.
2. **Names.** Correct and usual Polish names. No name that people use for another exercise.
3. **Import.** Notes with old names, misspellings and remembered names on `main` and on the branch: the same exercise, the same first three suggestions. Try names that a new exercise could take ("dip", "shrug", "lunge", "pompki").
4. **Own plan as text.** A plan written before reads the same. "biceps", "przedramiona" and "dół pleców" are still muscles.
5. **Update.** A database with own exercises, renamed and merged ones, deleted aliases and names that collide: only additions, a clear list of what was left out, nothing at the second run, and all or nothing after an error.
6. **Without the update.** The new code on a database with 60 exercises: only version names differ.
7. **Proposals.** With and without a gym, all profiles, a short and a long history: the exercises and loads of `main`. A new exercise only where the rules of before had no own or basic one.
8. **Substitutes.** Sensible for a taken rack or machine? Look at the tie rule in `planning/substitutes.py` where an own exercise becomes the third.
9. **Counted workouts of a plan** with lines for forearms, lower back and other muscles: the same as on `main`.
10. **Records, goals, muscle map, history, exports** identical before and after the update. A data file of 0.6.0a4 and one from the branch can be imported into the other catalog.
11. **Ranges and versions.** Old exercises keep theirs in every profile. A proposal and targets saved under the earlier rules open and get their outcome.
12. **Search.** Any order, with and without Polish letters, words for muscles, similar letters. The first result for old names is the old one. Offline too.
13. **Owner scoping (DECISIONS 039).** `logged` in `GET /exercises` shows nothing of somebody else, and is not in the slim copy on the device.
14. **Pages.** Filters with the keyboard only, 320–390 px without sideways scrolling, the forms of goals and plans with 121 entries. The iPhone suite in CI after a push.
15. **Provenance and privacy.** Own descriptions, no copied text; no load, date or name from private notes in documents, tests, screenshots or commits.

## Review and merge of the larger catalog, release 0.6.0a5 · 2026-12-27

Stage A of the request "Review and merge of the larger catalog, the working database, a lighter week".

**A · Independent review of `feat/larger-catalog`** by the checklist of 15 points below, first without a change of the code: muscles, way of counting the load, equipment, Polish names, no duplicates, the same import of the user's notes and remembered names, a safe addition to an existing database, also twice in a row and with an own exercise of the same name. **Also with fresh eyes the code of stage 2 of the own plan on `main`** (targets and hints, `fc3cde3`), because its reviewer was its author: does a target influence loads, the pace, hints, hiding or the export? Then the variety decision: a new version of the rules, METHODOLOGY, tests, and a comparison of the proposals before and after on the demo and on a copy of the working database. Fix P1, P2 and clear P3 with tests. Full verification, merge to `main`, push, delete the merged branch, CI with the iPhone. Then a new version number and CHANGELOG since 0.6.0a4.

| Finding of the review of A | State |
| --- | --- |
| A1 · P2: an own exercise written without the letter `ł` was not recognized by the update. The catalog got a second one, and the import then gave the new one | FIXED |
| A2 · P2: in an own plan, a line with only a muscle took a catalog exercise that was never done, when the own one stood in another module. Against the variety decision | FIXED |
| A3 · P2 (`main`): a target or a date added to a plan withdrew an accepted workout, although nothing in it changes | FIXED |
| A4 · P3: a Polish name that was not added, because the user has it for another exercise, was not listed | FIXED |
| A6 · P3 (`main`), found by a browser test under load: what is typed into the form of a plan right after saving was lost, until the list of plans was read again | FIXED |
| A5 · P3: "Bodyweight Calf Raise" was a name of the raise on one leg; mostly it means both legs | FIXED |

**A is VERIFIED locally on 2026-12-27.** 1729 pytest in eight parts, 282 Vitest, Playwright on desktop and mobile in six parts: 165 passed, 5 skipped. In the first run two browser tests failed under load: one showed A6, the other clicked before the page had read its list again (the test waits now). Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0010 and to the base, and up; the update of an empty catalog twice. 584 and 280 past proposals have the same exercises, loads, sets and substitutes with `ast-plan-v3` and `v4`; in 105 simulated workouts on a copy of the working database an exercise that was never done came 6 times before and never after. No match of 4261 and 4502 written names was lost.

Without a finding, by own probes: 80 proposals each on the demo and on a copy of the working database with the same exercises, sets and loads as on `main`; 4502 written names without a lost match or a changed order; the notes with the same preview; a merged own exercise, a second update, an error in the middle, a data file between the catalogs. Of the targets: 14 random plans with targets, dates and hidden hints added in the middle of the history or at its end give the same loads, order, progress, goals, stagnation, hints and CSV as without them.

**CI of A:** run 47 for `3e9bdb4` and run 48 for the release `6907511`: both jobs of both runs succeeded, with the iPhone suite.

## The working database with the larger catalog · 2026-12-27

Stage B of the request "Review and merge of the larger catalog, the working database, a lighter week".

**B · The working database, only after a successful A and a green CI.** Make sure that AST is stopped; if it runs, do not close it by force and skip B. Make a copy, check it, and add the exercises on another copy first. If records, goals, the map, history and remembered names did not change, add them to the working database. Workouts or a plan that the user added meanwhile are no difference. Make a second copy on `C:` and check its restore; start AST with the shortcut, check it and close it. At any difference leave the database as it is or restore the copy, and describe it in the report.

**Done and VERIFIED on 2026-12-27**, with the code of the release 0.6.0a5:

- **Before:** nothing listened on the ports of AST, no process of it ran, and the file was unchanged since the last stage.
- **Copy** with `scripts/backup_db.py` into the folder of the weekly task, without deleting an older one: integrity ok, 30 tables with the same rows as the original.
- **Trial on another copy:** `python -m ast_app.seed` added 61 exercises and 60 names of exercises that were there, a second run nothing. 505 answers of the API before and after, among them every record, workout, goal, the map, the exports, the remembered names and the preview of the notes: 434 are identical. The other 71 are the catalog itself, the ranges by exercise in the settings, the data file and the substitutes of a proposal. 80 of 80 proposals have the same exercises, loads and sets, and 28 lost the note that there is no substitute.
- **The working database:** the same numbers. 27 tables have the same rows; new are 61 exercises, 267 names and 145 muscles, and of the old exercises only the version of the catalog changed. Its answers are those of the trial.
- **Second copy** on `C:` with `scripts/offsite_backup.py copy`, read back; `restore` into a temporary file: integrity ok, all 30 tables the same as the working database.
- **AST started with the shortcut** in 7 s: dashboard, Next workout, My plan, Goals, Muscle map, Exercise library with 121 exercises and Settings open without an error and without a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.

## A lighter week by hand · 2026-12-27

Stage C of the request "Review and merge of the larger catalog, the working database, a lighter week". The first part is the handoff of the session that implemented it, unchanged.

**C is implemented and verified** on the local branch `feat/lighter-week`, not merged and not pushed. Results and the checklist for the review are below, after the task. The task was: **a lighter week by hand,** branch `feat/lighter-week` from the new `main`. A short plan in `docs/plans/`, then implement without waiting:

- The user switches it on, from a chosen day for 7 days, and can end it early or undo it. AST never suggests when to do it and does not judge fatigue.
- During it Next workout, with and without a plan, gives fewer sets and lighter loads for the same exercises. Propose default values, describe them as a heuristic, and let them be changed in Settings.
- These workouts are no decline: they do not lower later loads, do not count as stagnation or a missed target, and do not spoil the pace. After the week the progression returns to the state before it. Records, map and volume show the truth.
- The modules of the plan go on in their order; the print and the dashboard say that it is a lighter week.
- Count such weeks in "Data for the next stages"; export, import, copies, migration in both directions.
- Cases for tests: a workout entered later, changed dates, a heavier workout in spite of the lighter week, two such weeks in a row, a long break right after it. Without a lighter week the results are identical to `main`.
- Tests, USER_GUIDE, METHODOLOGY, the local Polish guides, screenshots of the demo, full verification. No merge and no push, no migration of the working database; a checklist for the review in this file.

**Results of C, VERIFIED on 2026-12-27** (DECISIONS 105, [design](plans/lighter-week.md), migration `0012_lighter_weeks`):

- **Commits** after `main` `bc107a7`: rules and API, screens, documents and screenshots, and a fix found by following a week on a copy of the working database: a lighter session after a long time without an exercise made this break look like an ordinary gap, and the full load came back.
- **Tests:** 1830 pytest in six parts, 291 Vitest, Playwright on desktop and mobile in six parts: 169 passed, 5 skipped. Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0011 and to the base, and up; the seed twice. Screenshots of the demo. **CI and the iPhone suite have not seen the branch,** because it is not pushed.
- **Without a lighter week** compared with `main`: the demo without and with a plan (443 answers each) and a copy of the working database with the 121 exercises (505 answers). 80 of 80 proposals are the same in each. The only differences are the new empty fields `lighter` and `ordinary`, the two shares in the settings, the count for the next stages, the empty table in the data file and the time of the export.
- **A lighter week followed for three workouts and undone:** after it every exercise on the copy has the target from before it (9 of 9), and on the demo 15 of 16. The one that differs crossed the limit of a break in these days, 27 days before and 29 at its lighter session. The modules of the plan went A, B, C.
- **Migration on the copy:** 28 tables with the same rows after 0012, and all 30 after the way back.

**Checklist for the independent review of C.** The branch is `main..feat/lighter-week`. The reviewer should not be the author. Use the demo or a temporary copy, never the working database.

1. **Without a week:** every answer, proposal and export as on `main`, also with a plan, with saved proposals and with past weeks that were undone.
2. **After a week:** the next target is the one from before it for every action: more load, more repetitions, hold, less load, after a gap, after a break, a changed range, one session only. Also for added weight, assistance, body weight alone, and one or two sides.
3. **`set_lighter_aside` in `analytics/progression.py`:** is a session read that should not be, or the reverse? The rule for a heavier workout: the usual sets, and a heavier load or more repetitions in the weakest set. Can a tired but heavier single workout do harm?
4. **Gaps:** a break before the week, right after it, and one between two such weeks. The rhythm comes from before the week until the next ordinary session.
5. **Entered later, moved, changed dates, ended today, undone, two in a row, a week in the past over many workouts:** the results follow at once and a waiting proposal is made again with the reason. An accepted proposal stays.
6. **The lighter workout:** the same exercises, order and substitutes as on an ordinary day; the load is never above the ordinary one and one that the equipment allows; at least one set; swaps, both modules of a day and the start load of a plan.
7. **Goals:** level, trend, pace, forecast, stagnation and the outcome of a saved target do not read the week; a goal that is reached in it counts as reached.
8. **Truth:** records, charts, volume, map, history and CSV with every lighter workout.
9. **Words:** nothing suggests such a week, judges fatigue or promises an effect. The values are called a heuristic in the guide, METHODOLOGY and Settings. SOURCES agrees with the papers; of two of them only the abstract could be read.
10. **Pages:** switching on, ending, correcting and undoing with the keyboard only, 320–390 px without sideways scrolling, the print, the dashboard, the notes in All targets, My plan and Goals. The iPhone suite in CI after a push.
11. **Data:** migration both ways on a copy, a data file of 0.6.0a5 and one with weeks, a week that overlaps one that is there, a file with a wrong week.
12. **Owner scoping (DECISIONS 039):** the weeks of somebody else give 404 and change no target.
13. **Data for the next stages:** which weeks count, and that a future or an empty one does not.
14. **Privacy:** no load, date or name from private notes in documents, tests, screenshots or commits.

**Review of C, done and VERIFIED on 2026-12-27** by a later session, after an interruption of the first one. The worktree was clean and nothing was lost. 1830 pytest and Ruff passed before any change.

| Finding | State |
| --- | --- |
| C1 · P2: in an own plan with another range than before, the target after the week was not the one from before it. The range came from the lighter session, the repetitions from the ordinary one, so the change of the range was not seen and the load was not worked out again. The same for an exercise in two modules with different ranges, when one of them was first trained in the week. In 158 of 400 and 146 of 400 random plans; for example 80 kg instead of 77.5 kg, or 50 kg instead of 72.5 kg | FIXED (`4e90c2b`), 0 of 800 after it, two tests that fail on the code before |
| C2 · P3: "35 days since the last session" was wrong when a lighter session lay after the break. Now "35 days without a session" | FIXED |
| C3 · P3: METHODOLOGY said that all first sessions of an exercise in the week count, but later ones count only when they are heavier; two slips in DATA_DICTIONARY | FIXED |
| C4 · P3 (`main`): the first field of a dialog has no focus | Open, in HANDOFF |
| C5 · P3: a plan with many more sets than usual and a heavier range | Open, in HANDOFF |

**Checks of the review, by number of the checklist:**

- **1:** `main`, the branch, and the branch after four weeks that were switched on and undone, each with its own demo database: 344 answers, among them 29 proposals, every goal, the previews of the profiles, an own plan with its targets and hints, saved targets and proposals, and the exports. The only differences are the new empty fields, the two shares, the count for the next stages, the empty table and times of saving.
- **2, 4:** 7200 random histories with one to three lighter workouts (total load, added weight, assistance, body weight alone, with and without a body mass, changed ranges): the target is the one from before the week in all of them, except where the longer pause alone makes a gap or a break.
- **3:** a heavier workout can only raise or hold a load. It can hold one for a session longer (HANDOFF).
- **5, 6, 7, 8, 12, 13:** the code and its tests read, no finding.
- **9:** the words in the pages and documents read. The sources were not looked up again.
- **10:** Next workout with the open panel, All targets, My plan, dashboard, Log set by set, Settings and two goals at 320, 360 and 390 px without sideways scrolling; switching on, ending and undoing with the keyboard only.
- **11:** Alembic up, `check`, down to 0011 and to the base, and up. A data file written by the code of 0.6.0a5 (74 workouts, 1055 sets, a plan, two proposals) into an empty database, twice: all added, then all present.
- **14:** no private path, address or note in the changes or commit messages.

**After the fixes:** 1832 pytest (nine files at a time, 134 s), 291 Vitest, Ruff check and format, ESLint, `tsc`, build, `pip check`; Playwright on desktop and mobile in six parts (2.4 min): 169 passed, 5 skipped. The working database was not opened: the fixes concern only an own plan, and it has none.

## Request, as it stood in the handoff · Review and merge of the larger catalog, the working database, a lighter week (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`. When a limit comes near, write the whole content of the remaining stages here and stop.

**Decided by the user:**

- The muscles and default ranges of the new exercises are accepted, unless the review finds an error.
- **Variety:** an own exercise rests only when there is another own or basic one for the same region. An exercise from the rest of the catalog that the user never did does not replace an own one; it stays a substitute. The exception is a region for which nothing (own or basic) is available in the chosen gym.

**A is done** on 2026-12-27: `main` at `3e9bdb4` and release 0.6.0a5 (`6907511`) after it, both with a green CI. Findings and checks are in the [archive](handoff-archive.md), "Review and merge of the larger catalog".

**B is done** on 2026-12-27, after the green CI of the release: the working database has the new exercises, and nothing else in it changed. See the archive, "The working database with the larger catalog".

**C is implemented, reviewed and verified** on the local branch `feat/lighter-week` (design, results, checklist and findings in the [archive](handoff-archive.md), "A lighter week by hand"). It is **not merged and not pushed**, because the user asked for neither. CI and the iPhone suite have not seen the branch.

**Review of C on 2026-12-27**, by a later session than the one that wrote it: one error and one wrong sentence, both fixed in `4e90c2b`. The rules without a plan, the answers without a lighter week, the migration, the data file and the pages had no finding.

**Open points of C, none of them blocks the merge:**

- **A plan with many more sets than usual.** With 5 sets in the plan and 3 so far, the lighter workout has 3 sets, which is the usual number. When the plan also asks for a heavier range, its load is above the last ordinary one, so it counts as a heavier workout. After the week the load goes on from it instead of being worked out again. In 25 of 400 random plans of this kind with the exercise in two modules, and in none of 400 with it in one; for example 102.5 kg instead of 115 kg: careful, and never below the last ordinary load. Not changed, because the rule would have to know the plan.
- **A heavier but failed workout in the week** can hold its load for one session longer than on ordinary days, because a load falls only after two weaker ordinary sessions (as decided in 105).

**Report at the end:** each stage apart, findings, hashes, tests, CI, the state of the working database and its copies, decisions for the user.

## The lighter week on `main`, release 0.6.0a6 and the working database at 0012 · 2026-12-27

Stages A and B of the request "The lighter week on `main`, the working database, a simulated year". The tasks and the state of A are moved unchanged.

**Stage A · Bring in the lighter week.** The review is done, so check only its fixes (`4e90c2b`) and that without a lighter week the results are identical to `main`. Also:

- the case that was left open, a more careful load after the week (for example 102.5 kg instead of 115 kg): find the cause. If it can be removed simply and without an effect on other results, fix it with a test; otherwise leave it, describe it in METHODOLOGY and show the reason on the page;
- dialogs: the keyboard starts in the first field and not at **Close**; in dialogs without fields, at the safe action.

Full verification, merge into `main`, push, delete the merged branch, CI with the iPhone suite. Confirm the CI result of the release 0.6.0a5 in this file as well. Then a new version number and the CHANGELOG.

**Stage B · The working database, only after stage A is done and its CI is green.**

- Make sure that AST is stopped. If it runs, do not stop it by force; skip stage B.
- Make a copy, check it, and try migration 0012 on a separate copy.
- When everything agrees, migrate the working database and compare the results before and after. The user may have added workouts or a plan meanwhile; that is no disagreement. Do not switch a lighter week on.
- Make the second copy on C: and check that it can be restored; start AST with its shortcut, check it and close it.
- At any disagreement leave the database unchanged or restore the copy, and describe it in the report.

**State of A, VERIFIED on 2026-12-27:** merged into `main` by fast-forward and pushed (`a58bb0e`), the branch `feat/lighter-week` is deleted.

- **The fixes of the review** (`4e90c2b`): read again, no finding.
- **Without a lighter week as on `main`:** one demo database with a plan, goals, saved targets and proposals, made by the code of `main` and read by both: 327 answers. The only differences are the new empty fields, the two shares, the count for the next stages and the empty table of the data file. After four weeks that were switched on and undone the answers are the same again.
- **The more careful load after the week: found and fixed.** After sets far above the range the ordinary load is worked out again and rises, for example from 100 to 125 kg. Its 90% (112.5 kg) is still above the last load, and with the usual number of sets the workout was read as a heavier one in spite of the week. It happens with one module as well: in 34 of 300 random plans, and in 79 of 300 with the exercise in two modules. A lighter target above the last load now has fewer sets than usual, or with one usual set the last load, so its other results stay as they were. 0 of 1167 and 0 of 720 after it; three more tests. The only targets that still differ are those where the days without the exercise make a gap, as described.
- **Dialogs:** the keyboard starts in the first field, without a field at the button that changes nothing, and in the page to photograph at Close. Checked in nine dialogs by the browser tests.
- 1839 pytest, 291 Vitest, Playwright on desktop and mobile in six parts: 169 passed, 5 skipped. Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0011 and to the base, and up; the seed twice.

**Correction to the comparison of A, on 2026-12-27.** 44 of the 327 questions had a wrong parameter (`plan=false` instead of `plan=off`, and a profile that this address does not take), so both versions refused them and nothing was compared there. Repeated with right questions, and with all four training profiles: 393 answers on the demo, none refused. The only differences are again the new empty fields.

**Release 0.6.0a6** (`f124031`), pushed. CI run 50: `verify` in 20 min 41 s and `iphone` in 7 min 5 s, both succeeded.

**State of B, VERIFIED on 2026-12-27**, with the code of the release 0.6.0a6 and after its CI had passed:

- **Before:** nothing listened on the ports of AST, no process of it ran, and no other program had the file open. The database was unchanged since the last stage: 35 workouts, no plan, no goals and no saved proposal.
- **Copy** with `scripts/backup_db.py` into the folder of the weekly task, without deleting an older one: integrity ok, all 30 tables the same as the original.
- **Trial on another copy:** 0011 to 0012 changes no row. 28 tables are the same, `lighter_weeks` is new and empty, and `user_settings`, which has no row, has two more columns. 392 answers of the API by the old code before and by the new code after, with all four profiles: the only differences are the new empty fields, the two shares, the count for the next stages, the version and the time of the export. 33 questions are refused by both, because they ask for a module and there is no plan.
- **The working database:** the same numbers, and its answers are those of the trial (391 of 392, the other one is the time of the export). No lighter week is switched on.
- **Second copy** on the other disk with `scripts/offsite_backup.py copy`, read back; `restore` into a temporary file: integrity ok, all 31 tables the same as the working database.
- **AST started with the shortcut,** in 33 s while eight processes of the simulation used the processor: twelve pages open without an error and without a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.
- The temporary copies are deleted.

## A simulated year of use · 2026-12-28

The active request "The lighter week on `main`, the working database, a simulated year", with its stage C.

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Stages A and B are done** on 2026-12-27: the lighter week is on `main`, released as 0.6.0a6 with a green CI, and the working database is at 0012. Tasks and results are in the [archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012".

**Stage C · A simulated year of use,** branch `research/year-simulation` from the new `main`. The aim is to find errors and odd behaviour, not to prove that the rules are good for a person; the report says so. First write down what counts as an error, only then run:

- many artificial people for 52 weeks, 2 to 4 workouts a week, with a hidden true strength, fatigue and a random error. The person does what AST proposes, sometimes something else. A fixed seed, a repeatable result;
- situations: a pause of 1, 3 and 8 weeks, an illness, a weaker month, a change of plan and profile, lighter weeks, swaps, no RIR, a mistyped load and its correction, workouts entered later, two gyms, the turn of the year and the change of the clock;
- check: sudden jumps and drops of loads, a standstill while strength grows, loads that cannot be done several times in a row, the order of the modules, muscles left out for weeks, contradictory messages, server errors, export and import after a year;
- the speed of the pages and the size of the database at about 200 workouts and after 5 years;
- walk through some weeks at the end of such a year in the browser and look at the pages that are full by then.

Fix errors that disagree with the described rules, with tests. When an odd result agrees with a rule, do not change the rule: describe an example, how often it happens and a proposal. Results in `research/`, a fast version of the simulation among the tests. No merge and no push; a checklist for the review in this file.

**State of C, VERIFIED on 2026-12-28,** on the local branch `research/year-simulation`, not merged and not pushed. The criteria were committed before the first run (`6e571b0`, [plan](../research/year-simulation-plan.md)); results, examples and proposals are in the [report](../research/year-simulation.md).

- **No error of the program was found,** so no code of it has changed: the branch adds `research/`, one test file and documents. 48 people did 7,398 workouts, and 103,181 targets worked out a second time are all the same, as are 2,683 loads of own plans in a further run.
- **Nine odd results agree with the rules.** The four that matter most: many more repetitions than asked keep the same load (L12); one light session of an exercise, for example in another module of a plan, brings its heavy target down for months (L7); **Save targets** changes the targets after a change of the range (T3, also seen in the browser on the demo); "declining" is shown mostly without a fall of strength (C4).
- **Speed and size:** every answer within 0.64 s after a year and 1.65 s after five; 6 and 10 MB.
- **Browser** (Chrome): 20 full pages, wide and as on a phone, and six weeks of training at the end of a year, without a problem. In an earlier run the tab crashed once, while eight simulations used the whole processor; not seen again.
- **Checks:** 1843 pytest in 69 files, and Ruff over `backend`, `scripts`, `tests` and `research`. Vitest, ESLint, the build and Playwright were not repeated, because nothing that they test differs from `main`.

**Checklist for the review of C:**

1. **The criteria came first.** `6e571b0` is older than the first run. Compare "Later changes" of the plan with the checks: no limit is wider, but 21 results of the first run of 48 people changed their kind from error to odd or to a mistake of the check. D3 with T3 is a matter of opinion: is it an error?
2. **The light session (finding 2):** does it follow from DECISIONS 094, as the report says, or does it break "each line reads the sessions of its own module" in [own-plan.md](plans/own-plan.md)?
3. **The referee is independent.** `year_referee.py` imports nothing from `ast_app`. Read it against METHODOLOGY, "V0.3 adaptive progression". It does not judge a target whose range has just changed, and the loads of a plan only where it is certain which sessions a line reads (`check_plan_load`).
4. **What the checks leave out:** `described_rules`, `UNKNOWN`, and `continue` in `check_targets`, `after_lighter_week`, `saved_targets` and `look_back`. Is something hidden there?
5. **The people:** `Body` and `make_person`. Do they do what the plan says, and does nothing of the hidden strength reach AST?
6. **Repeatable:** the same seed gives the same result (a test, and `--people 2 --weeks 12` twice).
7. **The clock:** `simulated_clock` replaces the date in every module of AST that asks for today. Is one left out?
8. **The tests** take 17 s on an idle computer. `verify` in CI already takes 20 to 22 of its 25 minutes.
9. **The databases are temporary,** and the scripts never open `.ast-local`.

**Decisions for the user:** which proposals of the report become rules (each needs a new version of the rules), first findings 1 to 4; whether the limit of `verify` in CI rises or its tests are split.

**Report at the end:** each stage apart, hashes, tests, CI, the state of the working database and its copies, the errors found by weight, proposals for changed rules with examples, decisions for the user.

**Review and merge, on 2026-12-28:** the independent review is in [year-simulation-plan.md](../research/year-simulation-plan.md#independent-review-2026-12-28), and the branch is merged into `main`. The decisions of the user on the proposals are in the next active request.

## Request, as it stood in the handoff · CI in parts, the simulated year on `main`, changed rules (from 2026-12-28)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is neither changed nor migrated; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every point. When a limit comes near, write the whole content of the remaining points here and stop. End on `main`.

**Stage A · Order, and the simulation on `main`.** Push `402f74b`. Split the job `verify` into parallel parts, each clearly below its limit, without removing or weakening a test. Independent review of `research/year-simulation` by its checklist, above all of the 21 "errors" that stopped being errors: is every reason right? One that is an error after all is corrected with a test in stage B. Then merge into `main`, push, delete the branch, CI with the iPhone.

**Stage B · Changed rules,** branch `feat/rules-after-simulation` from the new `main`, a commit of its own for each and a new version of the rules where it is needed. Before every change, write down how to tell that it helped and what must not get worse. The decisions of the user:

1. **Saved targets after a change of the range** (proposal 3): correct it. **Save targets** alone must not change a target on the page.
2. **The same exercise in two modules of a plan with different ranges** (proposal 2): correct it in both directions. A light workout of another module does not take the heavy line back, and a heavy one does not push the light line up. A real decline in the same module and a break work as before. With the exercise in one module, or with equal ranges, nothing changes.
3. **Repetitions far above the range** (proposal 1): do it. Today 12 kg × 10 raises the load and 12 kg × 13 keeps it. A result above the range gives at least what the top of the range would give, with the same exceptions: low RIR, discomfort, a break, a lighter week. At a large step between dumbbells the page says that there can be fewer repetitions at first. Check whether the load then goes up and down every few workouts.
4. **"Declining"** (proposal 4): a label that is usually wrong cannot stay. Replace it at once by a neutral fact, for example "estimate 4.3% lower than four weeks ago", without a word about a decline. Apart from that, try the comparison of the best results of two periods of 4 weeks in the simulation. Fix the limit before the run and use other seeds than for the design. The label comes back only if the limit is passed; also check how many real declines it misses.

After the changes repeat the whole simulation on new seeds, with a table before and after: standstills, workouts below the range, large drops, circling of the load, strength after a year. A change that breaks more than it mends is taken back, with the reason. On a copy of the user's database show how many targets and proposals change and why; the loads only in the report to the user and in `.ast-local/`, not in the repository.

METHODOLOGY, USER_GUIDE, the local Polish guides, tests, full verification with Playwright. Stage B without merge and push; a checklist for the independent review in this file. **Report at the end:** hashes, tests, CI, the table before and after, the effect on the user's targets, whether a migration is needed, decisions for the user.

**State of A: done.** `402f74b` pushed, CI run 51 succeeded. CI split into `code`, `python` in three parts, `browser` for desktop and for mobile, `verify` as their result, and `iphone` (`tests/parts.py`). 1853 pytest passed in three parts. The review is done: 17 of the 21 reasons are right, the four targets after a lighter week (D3) are an error, corrected by decision 1. Merged and pushed as `cdf1e5e`, branch deleted. CI run 52 succeeded in 5 min 42 s, with the iPhone (5 min 28 s, its longest job).

**State of B** on the local branch `feat/rules-after-simulation`, not merged and not pushed. Criteria before every change: [rules-after-simulation-plan.md](../research/rules-after-simulation-plan.md).

| Point | State |
| --- | --- |
| 1 · Saved targets | Done, `969ede9`, `ast-progression-v4`, DECISIONS 107 |
| 2 · Heavy and light line | Done, `82e12df`, `ast-own-plan-v3`, DECISIONS 108 |
| 3 · Above the range | Done, `1449bca`, `ast-progression-v4`, DECISIONS 109. Kept: no limit for "not worse" was broken |
| 4 · "Declining" | The neutral fact is done, `9034e0e`, `ast-forecast-v2`, DECISIONS 110. The other rule for the label is true in 14% of its weeks, the limit was 70%, so the label stays away |
| Simulation before and after | Done, `f8c53f2`: seeds 20270111 and 20270122, 48 people each, 52 weeks ([report](../research/rules-after-simulation.md)). Standstills 186 → 155 (17%; the aim of 25% is missed), sessions below the range 4.5% → 5.1%, large drops 71 → 14, circling 1.26 → 1.07 per 100 sessions, strength the same by design. All 19 checks for errors silent |
| Copy of the user's database | Done 2026-12-28 on a temporary copy, deleted. 6 of 23 targets of that day change, all by point 3 and none downwards; over 37 dates 286 of 639 (195 heavier loads, 91 with more repetitions at the same load). The choice of exercises does not change. The loads are in `.ast-local/rules-after-simulation-effect.md` |
| Full verification | VERIFIED 2026-12-28 on the branch: 1888 pytest in three parts beside each other (4 min 21 s), Ruff, `pip check`, `alembic upgrade head` on an empty database and `alembic check`, ESLint, `tsc` and build, 292 Vitest, Playwright with Chrome: desktop 87 passed, mobile 82 passed and 5 skipped. The iPhone suite did not run for the branch; it runs in CI after a push |

**No migration is needed.** The new versions of the rules get their rows in `model_versions` when something is saved for the first time.

### Checklist for the independent review of `feat/rules-after-simulation`

1. **The criteria came first.** `research/rules-after-simulation-plan.md` is older than every change of a rule, and the margin of the label (`edfa18e`) is older than the runs on the new seeds. Is each entry under "Later changes" fair?
2. **Saved targets** (`range_at` in `analytics/progression.py`): the range of the last target saved before the session, else of the first one after it. Try: save on the day of the workout before and after logging it; two changes of the range without training; a workout entered later with an earlier date; deleting a workout.
3. **Heavy and light line** (`closest_range`, `placed`, `own_sets` in `planning/own_workout.py`): are 10% and "load and repetitions have to agree" reasonable? Try: three ranges, assistance, a gym without a device, a break, a lighter week, a plan whose range was changed.
4. **Nothing changes for one module or equal ranges.** The random comparison was 600 histories. The other side of this: with one module, a light workout outside the plan still moves the line.
5. **Above the range** (`_progress`, `_gives_more`, `above`): can a result above the range still give less than its top? The test cuts 3,000 random histories; sets of more than 15 beside a set below the range are left out there, because they have no estimate. Is that exception acceptable?
6. **The exceptions:** RIR of 1 or less in every set, discomfort, a gap, a break, a lighter week, the limited rise of the profiles Strength and Hypertrophy, assistance and added weight.
7. **`large_step`:** shown on All targets and on Next workout, not in a gap, not beside a lighter load. Is 10% a good limit?
8. **"Lower" instead of "declining":** no text of the program calls it a decline. The state in the API changed its name; does anything read the old one?
9. **The simulation:** are the numbers of the table defined as in the plan? "Before" ran without the referee. The people of the heavy and light plan are new, and most of the large drops before came from them.
10. **The missed aim** (standstills) is in the report, the decision and the changelog. Is the explanation by causes right?
11. **Documents:** METHODOLOGY, USER_GUIDE, ARCHITECTURE, DATA_DICTIONARY, own-plan.md, CHANGELOG, the four replays. The screenshots in `docs/images` still show the old targets of the demo and are renewed with the next release.

### Decisions for the user

- **Merge** the branch after its review, or without one.
- **A line in one module only** still follows a light workout done elsewhere. The request said that nothing changes there. Should the rule of point 2 hold for it too?
- **Standstills inside the range** (126 of the 186) are now the largest group. Nothing is planned for them.

**Review and merge, on 2026-12-28:** the independent review by this checklist and the decisions of the user are in the stage A of the next request, below.

## Review of the changed rules, release 0.6.0a7 · 2026-12-28

**Decisions of the user before it** (DECISIONS 111): the missed aim of 25% fewer standstills is accepted, because those that the change was about fell from 34 to 1, and the report says so without a new limit; the protection of a heavy and a light line stays limited to an exercise in two modules; standstills inside the range get no rule and are a topic for real workouts in the ROADMAP.

**Stage A · Independent review of `feat/rules-after-simulation`** by its checklist of 11 points, first without changing code, with examples worked out by hand: repetitions above the range (the largest possible step, small dumbbells and stacks with steps of 15–20%, low RIR, a gap, discomfort, a lighter week, body mass and assistance); two lines of one exercise (a changed plan, a plan switched off, a workout entered later, a line without a history of its own); saving targets before and after a workout and after a change of the profile; no word about a decline from the removed rule; whether each of the 6 changed targets of the user's data follows from the rule. Correct P1, P2 and clear P3 with tests. New screenshots, full verification, merge into `main`, push, delete the branch, CI with the iPhone, a new version and CHANGELOG, the local Polish guides.

### State of A

The review is done. Of the 11 points, two errors (P2) and some small ones (P3), all corrected on the branch:

| Finding | Correction |
| --- | --- |
| **P2** · A workout outside the plan, followed by a new range of its line, was judged by the new range: 80 kg × 6 on a line of 5–8 that becomes 8–12 gave 75 kg for a wrong reason. A regression of this branch | `cc0d243`: the ranges of that day decide, 70 kg as before the branch. Two tests, one with 60 random plans, which fail without the correction |
| **P2** · Goals showed "Stagnation:" with nothing after it for a lower estimate, and the page of a goal put the word before the fact | `6621c03`: "Last four weeks", with unit and browser tests |
| **P3** · Two checks of the simulation (C4, C3) looked for the state that is now called `lower`. They count odd results, not errors | `5aea2d5` |
| **P3** · The documents said that a low RIR always holds above the range. It holds the step, not a load that the estimate allows, as before the branch | Documents, and a test in `5aea2d5` |
| **P3** · Smaller corrections in METHODOLOGY, DECISIONS 108 to 110 and the report | `4065b9e` |

**Why the simulation missed the first error:** nobody in it has both a heavy and a light plan and a change of the plan, and the referee leaves out such lines right after a change ([report](../research/rules-after-simulation.md#the-independent-review)).

**The numbers of the report hold:** no artificial person reaches the corrected case. For 16 people, all 12 with a heavy and a light plan among them, 52,170 plan lines of the whole year are the same with the code before and after the correction. So the long run was not repeated.

**Full verification, VERIFIED on 2026-12-28** with the version 0.6.0a7: 1893 pytest in three parts beside each other, Ruff, `pip check`, `alembic upgrade head`, `check` and `downgrade base` on an empty database, ESLint, `tsc` and build, 292 Vitest, Playwright with Chrome: desktop 88 passed, mobile 83 passed and 5 skipped. New screenshots of the demo, looked at.

**Confirmed:** 9,000 random histories with the rules before and after differ only for results above the range and never with a lighter load; 40 random sequences of training, late entries, deletions, changes of range and profile, and saves never changed a target; all 6 changed targets of the user's data follow from the rule (temporary copy; loads only in `.ast-local/`).

**Merge, release and CI:** merged into `main` by fast-forward and pushed as `d79fea0` with the version 0.6.0a7, the branch `feat/rules-after-simulation` is deleted. CI run 53 succeeded in 6 min 28 s: `code`, three parts of pytest, desktop, mobile and `verify`, and the iPhone in 6 min 19 s. The temporary copy of the user's database is deleted; before that its 6 changed targets were the same with the final code. The local Polish guides agree with 0.6.0a7.

## Request, as it stood in the handoff · Review of the changed rules, then the repository as a portfolio (from 2026-12-28)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is not changed; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Decisions of the user before it** (DECISIONS 111): the missed aim of 25% fewer standstills is accepted, because those that the change was about fell from 34 to 1, and the report says so without a new limit; the protection of a heavy and a light line stays limited to an exercise in two modules; standstills inside the range get no rule and are a topic for real workouts in the ROADMAP.

**Stage A · Independent review of `feat/rules-after-simulation`** by its checklist of 11 points, first without changing code, with examples worked out by hand: repetitions above the range (the largest possible step, small dumbbells and stacks with steps of 15–20%, low RIR, a gap, discomfort, a lighter week, body mass and assistance); two lines of one exercise (a changed plan, a plan switched off, a workout entered later, a line without a history of its own); saving targets before and after a workout and after a change of the profile; no word about a decline from the removed rule; whether each of the 6 changed targets of the user's data follows from the rule. Correct P1, P2 and clear P3 with tests. New screenshots, full verification, merge into `main`, push, delete the branch, CI with the iPhone, a new version and CHANGELOG, the local Polish guides.

**Stage B · The repository as a portfolio,** branch `docs/portfolio` from the new `main`, **without merge and push**. The reader is a recruiter or a data engineer who has 2 minutes and does not know the project. First write down what they do not understand today, then correct it:

- README of about 700–900 words: what it is and for whom in two sentences, one good screenshot at the top, the technologies, a simple diagram of the architecture, 4–6 screenshots instead of the whole table, the demo in a few commands, the status of CI, links to the rest. The instructions for updates from old versions, the backups and the whole gallery go to `docs/`; nothing is lost and no link is broken.
- A section about the method, with real numbers of this repository: aim and limit set before a study, forecasts without a probability, the rejected careful start, the simulated year that changed the rules, and the rejected label "Declining". Also what did not work out. Say plainly that a simulation does not prove that the rules are good for a person.
- Honest limits: one user, artificial demo data, heuristics without a source.
- One sentence on how the project was made: the code was written with Claude Code; scope, decisions and methodology are the author's. No exaggeration either way.
- `docs/README.md` as a table of contents: what to read in 5, 15 and 60 minutes. The working documents (HANDOFF, archive) stay, but not in the foreground.
- Try the installation and the demo step by step in an empty folder, exactly by the README.
- Unused files and dependencies are only listed, nothing is removed. The history of git is not rewritten.
- No licence is added: options with a recommendation go to the user. Suggest a description and topics for GitHub, which the user enters.

**Report at the end:** findings, hashes, tests, CI, what changed in the README, the whole text of the new README, decisions for the user.

**Stage A is done** on 2026-12-28: two P2 and some P3 findings fixed, released as 0.6.0a7 on `main` (`d79fea0`), CI run 53 green with the iPhone ([archive](handoff-archive.md), "Review of the changed rules, release 0.6.0a7").

**After it, CI run 54** for `462ccd3`, a commit with documents only, failed in one browser test on the size of a phone: `goals.spec.ts`, "a lower estimate is a plain fact on every page". The test was new in stage A and wrong, not the program: every page has a reference date of its own, and the test could fill the field of the page before it. With the change of the page delayed by 400 ms the old test fails and the corrected one passes, on desktop and mobile. CI run 55 for the correction, `3e02e40`: all jobs succeeded, with the iPhone.

### State of B, on the local branch `docs/portfolio`

**What a reader with 2 minutes does not understand today,** written before any change:

1. The first paragraph is one block of nearly 250 words with the names of pages (Quick entry, Log set by set, Hybrid). It does not say what is special, or why the project exists.
2. Words of the project stand without an explanation: RIR, e1RM, module, comparison group, V0.6c, "explainable adaptive progression".
3. No technologies, no architecture, no tests and no state of CI. A data engineer has to open the code to see that the rules are pure functions.
4. **The strongest part is hidden:** limits set before a study, rejected features and the simulated year are in `research/` and DECISIONS, and the README does not mention them.
5. 24 screenshots in a table and 14 more of a phone. Nothing says which one matters.
6. Half of the text is for one person who upgrades an old database: six upgrade sections, backups, the task scheduler.
7. The demo comes after the setup of an own database and needs two terminals.
8. No limits are named: one user, artificial demo data, numbers without a source.
9. Nothing says who made it and how.
10. `docs/` has 15 documents without an index. HANDOFF and an archive of 3,600 lines look as important as ARCHITECTURE.

**Done,** not merged and not pushed:

- **README** of about 900 words, code and tables included, before 4,100. Two sentences, one picture, technologies, a diagram, the method with its numbers, limits, the demo in eight commands, four more pictures, how it was made.
- **Moved word for word,** checked line by line: [TOUR](TOUR.md) (features and all pictures), [SETUP](SETUP.md), [UPGRADE](UPGRADE.md), [BACKUP](BACKUP.md), [DATA_TRANSFER](DATA_TRANSFER.md). [docs/README.md](README.md) is the index for 5, 15 and 60 minutes.
- **Corrected before the end:** the first text said that every limit was committed before its study. That holds for the simulated year (`3e6ed7d`) and the changed rules (`9ff3881`). The limit of the first weight was set before the results and committed with them, and the one for forecasts was chosen on the demo. The README now says so.
- **Links:** every link in 48 documents is checked, none is broken. `start.ps1` names SETUP instead of the README in its messages.
- **Four new pictures** of the demo, cut for the README: `next-workout-top`, `goal-chart`, `strength-chart-only`, `notebook-import-top` (`npm run screenshots`).
- **Tried in an empty folder,** VERIFIED on 2026-12-28 from a clone of this branch: every command of the README (28 s up to the demo), five pages opened in Chrome without an error; then SETUP for an own database with `start.ps1 -Check`, `pip check` and `alembic check`. The address of the clone was the local repository, because the branch is not pushed, and the browser was opened by the test (`-NoBrowser`).
- **Checked:** 122 pytest that read documents or scripts, Ruff, ESLint, `tsc`, and the README with its diagram rendered locally.

**Unused, only listed.** Nothing was removed:

- `docs/images/train-mobile.png`: no document shows it; `npm run screenshots` takes it.
- `best_value` in `analytics/sessions.py`, `EquipmentOptionRead` in `notebook.py`, the texts `shortName` and `csvRequired` in `messages.ts`: no use found.
- About 80 `export` words in `frontend/src` for names that only their own file uses. Harmless.
- `scripts/backfill_personal_aliases.py` is only for databases from before 0.3.1.
- Dependencies: every one is used. `httpx` is not imported, but the test client of FastAPI needs it.

### Decisions for the user, from stage A

- **A very large step to the next load.** Where the next load is a third heavier or more (a stack with 5 kg steps up to 15 kg, dumbbells up to 3 kg), AST's own estimate says that the target cannot be reached once. It was so at the top of the range before, and now also above it. Hold there and aim for more repetitions?
- **A new plan with a heavy and a light line:** before the first session of each, both start from the last session of all, for example a light one. A `start` load in the plan counts only for an exercise without history.
- **A single maximum outside the plan** (95 kg × 1) counts as a session of the heavy line and holds its load once.

### Decisions for the user, from stage B

- **Merge and push** of `docs/portfolio`.
- **A licence.** Today there is none, so others may read the code and not use it. Recommended: MIT, short and known to every reader. Apache-2.0 adds a patent clause; AGPL-3.0 obliges whoever runs a changed version for others to publish it; no licence keeps everything open for later. A version that was published under MIT stays under MIT.
- **Description for GitHub:** "Strength-training log that works out the next workout and says why. Python, FastAPI, SQLite, React. Rules are pure functions, checked by tests and on a simulated year."
- **Topics:** `python`, `fastapi`, `sqlalchemy`, `sqlite`, `react`, `typescript`, `playwright`, `data-analysis`, `forecasting`, `simulation`, `strength-training`, `workout-tracker`.

## Request, as it stood in the handoff · README to the public, two small corrections of the rules, closing (from 2026-12-29)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is not changed; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Stage A · Publish the README of `docs/portfolio`.**

- MIT licence, owner Jakub Mirowski, year 2026: a file LICENSE and one sentence in the README. First check that nothing in the repository has another licence, and say so where it has.
- "How it was made" becomes: "The code was written with Claude Code, and the rules were worked out with Claude. The author set the scope, made the decisions and answers for them."
- Remove only these unused things: `train-mobile.png`, `best_value`, `EquipmentOptionRead`, `shortName`, `csvRequired`. The rest stays.
- Check the numbers of the README against the current `main`, and all links. Merge into `main`, push, delete the branch, CI.
- Clone the repository from GitHub into an empty folder and follow "Try it" step by step. Check that the diagram and the pictures are shown on GitHub. Then delete the folder.

**Stage B · Two small corrections of the rules,** branch `fix/first-loads` from the new `main`. Before the change write down what has to get better and what must not get worse.

1. **A very large next step:** when the next available load is a third heavier or more, and AST's own estimate says that the lower end of the range is out of reach, hold the load and add repetitions. The page says at how many repetitions the load will rise. There has to be an end: name the upper limit after which AST proposes the attempt anyway. Smaller steps work as today.
2. **A new plan with a heavy and a light line of the same exercise:** a line without a history of its own starts from the last session of the last 90 days that fits its range, and only when there is none from the last session. A break and discomfort work as before. An exercise in one module does not change.

A single maximum outside the plan stays as it is. New versions of the rules, METHODOLOGY, USER_GUIDE, tests, a comparison before and after on the demo, in a quick simulation and on a copy of the user's database. Then a review by a separate agent that knows nothing of the work and works the examples out itself. Correct P1, P2 and clear P3. If the review finds a P1, or results outside these two cases change, do not merge and describe it. Otherwise full verification, merge into `main`, push, delete the branch, CI with the iPhone, a new version number and CHANGELOG.

**Stage C · Closing.** HANDOFF, PROJECT_STATUS and ROADMAP: the planned work is finished, the further stages wait for data, and corrections will come from use. The local Polish guides agree with the program. Delete own temporary files and trial servers, stay on `main`.

**Report at the end:** hashes, tests, CI, the result of the trial from a clean clone, how many of the user's targets change, decisions for the user.

### State

**Stage A is done,** VERIFIED on 2026-12-29. Merged by fast-forward and pushed as `7f819ed`, the branch `docs/portfolio` is deleted, CI run 57 succeeded in every job, with the iPhone.

- **Licence:** MIT in [LICENSE](../LICENSE), one sentence in the README. Nothing in the repository has another licence: no code, drawing, data or font of others is copied into it ([SOURCES](SOURCES.md)). The packages that pip and npm install keep their own licences and are not part of the repository.
- **Removed, as asked:** `train-mobile.png` with its line in `npm run screenshots`, `best_value`, `EquipmentOptionRead`, `shortName`, `csvRequired`, and one import that was left without a use. The rest of the list stays.
- **Numbers of the README** agree with `main`: 1893 pytest, 292 Vitest, 88 browser tests for each of desktop and mobile and once more for the iPhone, 12 migrations, and the numbers of the five studies with their reports.
- **Links:** 691 links in 48 documents, none broken; the external addresses of the README answer.
- **Checked:** 1893 pytest, 292 Vitest, Ruff, ESLint, `tsc` and build.
- **Trial from a clean clone of GitHub** in an empty folder, by "Try it" and nothing else: every command succeeded, 46 s up to the demo; 11 pages opened in Chrome without an error. The one difference: `start.ps1` ran with `-NoBrowser`, and the test opened the pages. The folder is deleted.
- **On GitHub** the diagram of the README and all pictures are shown, 6 in the README and 38 in the tour, and the licence is recognized as MIT.

### Stage B, as it ended · 2026-12-29

**Finished on the local branch `fix/first-loads`, not merged and not pushed.** The user's condition was "if the review finds a P1, do not merge and describe it", and it found one. So there was no CI for it and no new version number.

- **Before the change** the criteria were written and committed (`research/first-loads.md` on the branch).
- **The review** by a separate agent that knew nothing of the work and worked about 50 examples out itself: one P1, four P2 and three P3 that remained, all corrected, each correction of the program with a test that fails without it.

| | Finding | Correction |
| --- | --- | --- |
| P1 | **A text outside the two cases changed.** After discomfort, 10 kg × 14 with a range of 8–10 was shown as "3 sets × 14 reps" and no longer as "3 sets × 8–10 reps". The target itself was the same | The repetitions stand in place of the range only while a step waits (`above_range` in the API) |
| P1, already corrected | In a gap one reason was missing on some targets that wait for nothing. The own comparison had found it too | Before the review ended |
| P2 | The second session of an exercise in a plan did not say at how many repetitions the load rises | It says so |
| P2 | An old discomfort held a line that began from that day, and the page named another day | Only the newest session counts, as before |
| P2 | Where nothing fits, a line began from the last session before the plan, as in v3, and not from the last one of all, as the user had asked | From the last one of all |
| P2 | Repetitions above the range that AST itself had asked for did not "fit", so a new plan could start lighter | Later sessions with the same load go on |
| P3 | A rounding error of one repetition in one of 24,000 cases, two wrong sentences in the documents, two gaps in the tests; another body mass can move the number by one | Corrected; the last one is described |

- **Outside the two cases nothing changes,** compared again after the corrections, also with the reviewer's own scripts: no target of the demo, none of a temporary copy of the user's database (1,019 targets of the past, 27 of today, 12 proposed workouts), and in random histories and plans no target without a next load a third heavier and no line with one range or with a session of its own.
- **The simulated year:** 96 new people, before and after. Sessions below the range 7.01% and 6.95%, circling 1.296 and 1.279 for 100 sessions, large drops 21 and 21. **One limit written before the change is broken to the letter:** 154 standstills instead of 151. 13 more are waits before a far step and counted apart, as planned. One of the 154 is such a wait that the count did not recognize. For the rest no cause in the rules was found, and the spread by chance is about seven. Six people with every check: no error.
- **Tests on the branch:** 1920 pytest, 296 Vitest, Playwright desktop (88) and mobile (83, and 5 that are only for a computer), Ruff, ESLint, `tsc`, build and 700 links. The copies of the database are deleted; the original was only read.

### Stage C, as it ended · 2026-12-29

HANDOFF, PROJECT_STATUS and ROADMAP say that the planned work is finished. The local Polish guides agree with `main`, and the passages for the two rules lie beside them for the day of the merge. Own temporary files and trial servers are gone.

## The user's decisions on `fix/first-loads`, merge and release 0.6.0a8 (from 2026-12-29)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is not changed; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage; when a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Decisions of the user on the last stage:**

1. A break counts from the last day with the exercise in the same comparison group, also from another line of the plan. Whoever did it recently in another range had no break. A lighter week and discomfort work as before.
2. The end of the wait at 20 repetitions stays.
3. Both choices of the agent stay: a load per side and added weight without a body mass do not wait, and a line can begin from a workout of the other module when it fits only this line.
4. Three older errors are corrected: a result in the range of the plan must not lower the load (80 kg × 10 in a plan with 8–12), the right text after nothing but zeros, the right day of a discomfort.
5. 154 standstills instead of 151 are accepted. Say plainly that the criterion is not met, without moving the limit.

**Stage A.** The changes on `fix/first-loads`, separate commits, a test for each that fails on the old code. Write down before the change which results are to change. Then compare before (`0de824d`) and after on the demo, on a copy of the user's database and in the quick simulation: apart from the cases written down nothing may change.

**Stage B.** A review of the whole branch by a separate agent that knows nothing of the work, the corrections after the earlier P1 included. It works out examples itself and checks the texts on the pages. Correct P1, P2 and clear P3. If it finds a P1, correct it and have a new agent review again. Merge only when the last review has no P1 and no open P2, and the results are identical apart from the cases written down. Then full verification, merge into `main`, push together with the two commits of documents on `main`, delete the branch, version 0.6.0a8, CHANGELOG, CI with the iPhone. Put the text of `.ast-local/rules-first-loads.pl.md` into the local Polish guides.

**Stage C.** Tidying up.

- AGENTS.md: add briefly the standing rules that the user repeats in every request, where they are missing: the working database changes only at an explicit request, after a checked copy and a trial; trials on the demo or a temporary copy that is deleted at the end; no private data or paths; the iPhone suite only in CI; a commit and HANDOFF.md after every stage, and before a limit the whole content of the rest; end on `main`; merge and push only with a permission written in the request. No repetitions, the file stays short.
- Delete from `%TEMP%` only the folders `ast-year-*` and `ast-speed-*` of 27 and 28 December, after checking that no process uses them and that they hold no copy of the user's database that is needed elsewhere.

**Report:** hashes, tests, CI, the result of the review, how many of the user's targets change, decisions for the user.

### State

- The expected changes and the criteria are written in `research/first-loads.md`, "The user's decisions, and three older errors", before the change.
- **Stage A is committed:** `b72fda6` (break), `bffd556` (first result, rounding), `6611258` (text after zeros), `bc6e5b6` (day of the discomfort), `970b91e` (documents, referee of the simulated year).
- **Review 1** of `970b91e` by an independent agent: 1 P1 (a lighter week hid a break of a plan with a heavy and a light line), 5 P2, 5 P3. Corrected in `84404b3` and the commit after it, each with a test that fails on `970b91e`. One P2 is not followed, because the user's decision 1 says that discomfort works as before; the documents now say what differs from v3. The added cases are points 5 to 10 in `research/first-loads.md`.
- **Review 2** of `a187ff4` by a new agent: no P1, 3 P2, 4 P3, about documents and one consequence of the rule for new lines that was not written down. Corrected.
- **The simulated year found what both reviews missed:** after about two months off, one light day ended the break of the heavy line too. Corrected: the longest time without the exercise since the last session of the line counts. Because the rules changed after review 2, a third agent reviewed `804ecac`: 1 P1 (a time off counted for ever), 4 P2 (three broken promises of the page before a very large step, one consequence not written down), 5 P3. Corrected in `c06bcfa`.
- **Review 4** of `c06bcfa` by a new agent: no P1, 4 P2, 6 P3. Two P2 are corrected (an estimate below the whole list of a device; a time off in a plan whose round has the exercise more than three times), one is an older limit that is now described and tested (two modules with the same exercises on a coarse stack), one is older and outside the four points (no target after two sessions of zeros): a decision for the user. The clear P3 are corrected.
- **Review 5** of `80909de` by a new agent: no P1, one P2 (a load lighter than the whole list of a device still jumped to the lightest one when the result was not at the top of the range), 3 P3. All corrected in `be871a6`, with point 12 of `research/first-loads.md` written before it. The same reviewer checked the corrections: **no open P1 or P2**, one P3 that is an older limit, described there and under the open decisions.
- **The comparisons are repeated** on `be871a6` and stand in `research/first-loads.md`. Nothing lies outside the points written down. 1971 pytest and Ruff passed.
- **Next:** the simulated year on `be871a6`, then the release 0.6.0a8 with the full verification, the merge, the push and CI. AGENTS.md (stage C) is done in `e63733f`.

### How it ended · 2026-12-29

- **The simulated year** on `be871a6`: the same numbers as before the last correction (6.29% below the range, 1.135 circling, 19 large drops), and no error in any check on 12 other people.
- **Full verification of 0.6.0a8, VERIFIED:** 1971 pytest in eight parts beside each other, Ruff, 297 Vitest, ESLint, `tsc`, build, `pip check`, Alembic up, `check` and down on an empty database, Playwright desktop 88 passed and mobile 83 passed with 5 skipped, the links of all documents, the screenshots of the demo.
- **Merge:** fast-forward into `main` and pushed with the two commits of documents that waited there, by the permission in the request. The run of CI is in HANDOFF.md.
- **Stage C:** AGENTS.md has the standing rules, the local Polish guides have the passages of the rules. The working database was only read (the same SHA-256 before and after), and its copies are deleted.

## Stage before it · cardio and plan templates (from 2026-12-30)

User request, without supervision, by the standing rules of AGENTS.md. Everything after stage A stays on `feat/cardio-and-templates`, without merge or push. The user's database is not changed. A commit after each stage, a check list for the review here.

**Stage A, tidying up. Done.** `7e949cf` is pushed. The 18 folders `ast-year-*` and the four worktrees of the interrupted session are deleted, after checking that no process used them, that the worktrees had no changes, and that every commit in their reflogs is on `main`.

**Stage B, two rare cases of the rules. Done**, `ast-progression-v6` (DECISIONS 117). VERIFIED: 1989 pytest in eight parts, 298 Vitest, lint, types, build, Ruff. Before and after (`7e949cf`): 24,000 random histories with 2,017 differences, all in the two cases; 1,067 past targets of a temporary copy of the user's database and 536 of the demo without a difference; the sample results of the demo differ only in the name of the rules. The two cases:
- The lightest load of an equipment list always counts as the next one when a lighter one is used: after 9 kg with a list from 10 kg on, 10 kg and not 15.
- After two sessions of nothing but zeros the target is one available step lighter, with a clear reason. When there is no lighter one, the page says so.

**Stage C, cardio. Done** (DECISIONS 118, [plan](plans/cardio.md), migration `0013_cardio`): entries with their pace, the page Cardio, the dashboard, the import from notes with questions for unclear lines, the full export and import. VERIFIED: 2092 pytest in eight parts (one test of the dashboard did not know the new fields; corrected and passed), 304 Vitest, lint, types, build, Ruff; Playwright for cardio and the notebook, desktop and mobile; 41 pictures of the demo.
- Cardio changes nothing else: 199 answers of a temporary copy of the user's database (1,067 targets, proposals, plan, muscle map, records, data conditions and more) before and after 67 added entries, and 190 of the demo before and after 88: no difference. Against `7e949cf` only the name of the rules differs. The strength part of the preview of the user's own notes is the same byte for byte.
- The three examples: `Basen 600m x25 min` is pool, 25 min, 600 m, 4:10 min/100 m; `Basen 200m 10 min` is pool, 10 min, 200 m, 5:00 min/100 m; `Bieżnia 1.2 km 5:20 min` is treadmill, 5 min 20 s, 1.2 km, 4:27 min/km. None of them asks anything.
- The user's database stays at `0012` and needs `0013_cardio` when the branch is merged, only at an explicit request.

**Stage D, templates of My plan. Done** (DECISIONS 119): five templates fill in the form and save nothing; one line of all names an exercise. VERIFIED: 10 new pytest (each template on the empty catalog in every profile, and on the demo: every line gets an exercise of its own, at most two hints), 312 Vitest, lint, types, all 24 Playwright cases of the own plan on desktop and mobile. The full suites run once more at the end.

**Final verification:** VERIFIED on 2026-12-30: 2102 pytest in eight parts, 312 Vitest, lint, types, build, Ruff; Alembic on an empty database up, check, down to `0012`, up, down to base, up. Playwright: the full run had 176 passed, 5 skipped and one failure, `catalog.spec.ts` on desktop: the new entry Cardio had pushed the navigation under the message "saved", which then covered the link Administration in a low window. The navigation is now closer together in windows up to 52rem high, the test checks that the message covers no link, and all 91 desktop cases passed after it; the rule does not apply to the mobile layout. The pictures of the demo are taken again. The SHA-256 of the user's database is the one of before the work. Not run: the simulated year with the new rules, and the iPhone suite.

### Check list for the review

Commits on the branch: `824c6c6` (rules), `b42bc27` (cardio), `b3472ad` (templates), and the last one with the navigation and this file.

1. **Rules:** 9 kg with a list from 10 kg gives 10 kg; a grid of an increment keeps its smallest step; assistance is mirrored. Two sessions of zeros give one step less with its reason, and a message at the lightest load. No other target changes against `7e949cf`.
2. **Migration `0013_cardio`** both ways on a copy at `0012`, and a backup of `0012` with its restore.
3. **Cardio never reaches the training:** nothing but `cardio.py`, `notebook.py`, `data_file.py` and the dashboard reads `cardio_entries`. Repeat the comparison on a copy.
4. **Owner scoping** of every endpoint of cardio, the import, the export and the dashboard; 404 for the entry of another owner.
5. **The import:** the strength entries of any notes are as before; `5:20 min` is a time; unclear lines ask; the same notes twice add nothing; a stored day gets only its cardio.
6. **A behaviour to judge:** an unclear cardio line now holds back the import until it is answered or unticked. Before, it was skipped with a warning.
7. **Export and import of all data** with cardio, and a file from before it.
8. **Templates:** nothing is saved before the button; unsaved entries are asked about; a saved plan stays; hints appear at once; the one named exercise takes a logged one first.
9. **Pages** Cardio, import preview and My plan with the keyboard, at a width of 320 px and with 200 % zoom.
10. **The iPhone suite** runs only in CI, so it has not seen these pages.

### Open decisions of this stage, for the user

- Merge, push and a release; then the migration of the working database.
- Pace of the treadmill in min/km, of the elliptical and other kinds in km/h; the longest entry by distance.
- The CSV of workouts has no cardio; the file with all data has it.
- A line for the obliques in a plan stays empty when AST has to choose, because they have no share in the proposals (DECISIONS 088). So no template has one.

## Review, merge and release of cardio and templates, then the working database (from 2026-12-30)

User request, without supervision. Permissions in the request: merge, push and release after a successful stage A; the migration of the working database in stage B after a green CI.

**Decisions of the user:** an unclear cardio line holds the import until it is answered or unticked (stays). The units stay; the longest entry is by distance, and by time when the entries of a kind have none. The CSV of workouts has no cardio, and the export page says so. The obliques keep no share without a plan, but a line for them in a plan gets an exercise like every other muscle. The templates stay.

**Stage A, review of `7e949cf..dabcf11` by the check list below, first without changing code.** Found:

| Weight | Finding |
| --- | --- |
| P2 | `12.5 km rower 30 min` is read as the date 12 May with a ride of 30 min. The same holds for `1.2 km 5:20 min` below `Bieżnia`. The entry can be stored on a wrong day without a question |
| P2 | `Bench 80x8, rower 10 min` becomes only cardio with a question, and the set is lost with the answer. On `main` it was an error of the strength line |
| P2 | A line with one more number, such as `Rower 10 min poziom 5`, asks, but the page has no way to confirm that 10 min is right |
| P3 | `20 x 25m` puts 25 m into the fields as if that were the whole distance |
| P3 | `1 h 5 min 30 s`, `25'30"` and `Bieg ~5 km` are clear and are asked about, refused or skipped |
| P3 | Part of a second typed in the preview gives an error of the server |
| P3 | **Settings › All your data in one file** does not name cardio; a sentence in the comment of `document.py` is broken |

VERIFIED without a finding: 379 answers of a temporary copy of the user's database (16 dates, also in gaps and breaks) before and after 83 cardio entries, and 392 of the demo, differ only in the cardio fields of the dashboard and of the data file; against `7e949cf` only the name of the rules differs too. 56,948 random strength texts keep every readable strength line, apart from names such as `Basen-BWx10 s`, which belong to the second P2. The same notes again add nothing, a stored day gets only its cardio and its workout stays the same. A data file from before cardio and one with it go into an empty database and in again. Weeks over the new year are right. Every template gives a full first workout on the empty database, the demo and the copy.

**Corrected** (DECISIONS 120), each with tests: `94396b8` (obliques in a plan, `ast-own-plan-v5`), `ab91f52` (reader), `a9dfd24` (pages, texts). No P1 was found, so no second reviewer was needed. The page with the export says that the CSV has no cardio.

**Full verification, VERIFIED on 2026-12-30 on the final code:** 2129 pytest in six parts, 312 Vitest, ESLint, `tsc`, build, Ruff check and format, `pip check`; Alembic on an empty database up, check, down to `0012`, up, down to base, up, check. Playwright desktop and mobile: 177 passed, 5 skipped. The simulated year with 12 people (1,754 workouts, 22,771 sets, the independent referee): 0 findings in all 22 checks for errors. The comparison and the five templates once more on the copies: the same result. The pages Cardio, the import preview, Training history and the templates have no sideways scrolling at 320 and 640 px (200 % zoom of 1280); a decimal comma in a number field is read; Escape brings the focus back. 43 pictures of the demo are taken again.

**Merge and release:** fast-forward into `main`, pushed as `f05b3b3` (0.6.0a9), the branch deleted. Run 60 of "Verify" succeeded in every job, with the iPhone.

**Stage B is done, VERIFIED on 2026-12-30:**

- **Before:** AST was stopped, and the file had the checksum of the start of the stage. No workout and no plan was added since the last migration.
- **Backup** with `scripts/backup_db.py` into the folder of the weekly task, without deleting an older one: integrity ok, all 31 tables and 1,677 rows the same.
- **Trial** on another copy: every row the same, new is only the empty table `cardio_entries`. 379 answers of 0.6.0a8 on the old copy and of 0.6.0a9 on the migrated one are the same apart from the name of the rules, the new cardio fields and the head of the data file. 16 of them are refusals of the period comparison, which was asked without its periods.
- **The working database** at `0013_cardio`: `alembic check` clean, integrity ok, 0 foreign key violations, rows and answers as in the trial. No cardio and no plan was added.
- **Second copy** on `C:` with `scripts/offsite_backup.py copy`, read back; `restore` into a temporary file: the same 32 tables and rows.
- **AST started with the shortcut** in 5.8 s: Dashboard, Cardio (empty), My plan with its five templates, Training history, Next workout and Settings open without an error and without a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.

## OpenPowerlifting study (2026-12-30)

**OpenPowerlifting study** (user request of 2026-12-30, without supervision), branch `research/openpowerlifting` from `main` at `76678ed`. Research only: no change of the program, no use of the user's database, **no merge and no push**. End on `main`.

**Aim:** see in real people how maximal strength changes over time and which simple forecasts work. The earlier studies of AST use artificial data and one log.

**Content of the stages, from the request:**

- **A · Data.** The set from the official page of OpenPowerlifting, with its licence and its wish for attribution. The file stays in `.ast-local/`, with date, version and SHA-256. Only code and aggregates go into the repository, no names and no single lifter; tests use an artificial sample. The libraries are a separate optional dependency group, not in the program.
- **B · Protocol, committed before any result is computed:**
  - who enters (one kind of equipment, full meets, minimal starts and gaps), with the number of people lost at each step;
  - question 1: the pace of change by experience, level, age and sex, within the same person;
  - question 2: a forecast of the next result at about 3, 6 and 12 months: no change, the person's last pace, the mean pace of similar people, a blend of both, one simple machine-learning model;
  - question 3: when the last pace is better than "no change", which concerns the goal rule of AST;
  - measures: error in percent, overestimates separately, coverage of 80% intervals, and the limit for "better" set beforehand;
  - split: training on earlier years, test on later years and other people. The test part is opened once, after the code is frozen.
- **C · Analysis** on the working part, then one run on the test. Uncertainty by person. Checks: leaks, shared names, body weight, failed attempts, weaker lifters who disappear, regression to the mean, other reasonable choices.
- **D · Report** `research/openpowerlifting.md` in English, at most 1,500 words, 4 to 6 charts, with what failed and the limits. It says plainly that these are competitors and single maximal attempts, so it tests no AST rule for sets of 8–10 and shows no causes. One command gives every number and chart again. A changed goal rule is only proposed. README: one row in the table of studies.
- **Then** a separate agent without knowledge of this work checks the protocol and leaks and computes the main numbers again from the data. Its findings are corrected; changes after the test was opened are stated openly.
- **In Polish, only in `.ast-local/`:** two pages for the user in simple words, with questions a recruiter may ask and short answers.
- **Final report to the user:** hashes, counts, main results, whether the limit was met, the agent's findings, computing time, decisions for the user.

**State:**

| Step | State |
| --- | --- |
| A · Download and licence | VERIFIED 2026-12-30: `openpowerlifting-latest.zip` from `openpowerlifting.gitlab.io/opl-csv`, downloaded 2026-12-30T10:48Z, version 2026-12-26, revision `a3d94123`, SHA-256 `b42cf1ce…88ce15`. Public domain; attribution is asked for, not required |
| B · Protocol | VERIFIED 2026-12-30: [openpowerlifting-protocol.md](../research/openpowerlifting-protocol.md), committed before any result. Until then only the structure of the file and the counts of people were computed (`research/opl_data.py`, `research/opl_origins.py`) |
| C · Working part | VERIFIED 2026-12-30 with `research\opl_study.py` (about 3 minutes): the leak checks pass; the last pace loses against "no change" at every horizon and in every group; the trees save 14–15% of the error, but are too high too often for the third condition. Changes before the test: end of the protocol |
| C · Test part | VERIFIED 2026-12-30: opened once at 11:09:10Z with the committed code `7cd39ae`; the untouched results are in `a17a89e`. No model met the limit: the trees save 15% of the error but are 4 to 6 points more often over 5% too high; the last pace is 10%, 32% and 60% worse than "no change" |
| D · Report | Written: [openpowerlifting.md](../research/openpowerlifting.md), six charts, one row in the README |
| Independent agent | VERIFIED 2026-12-30. With its own code from the archive the errors saved agree within 0.5 points and the test forecasts within 0.3%. No leak, no P1. Five P2, all in the report: the proposal "a fifth of the last pace" was the average gain in disguise and is taken back; the gate of the study is much weaker than AST's; the paces with all factors together were missing; two sentences said too much. 13 P3. Corrected, or listed in the protocol |
| Second run of the test | VERIFIED: code `d778514`, 113 s of computing. 6,935 numbers are those of the first opening, 34 of the pace between the last two results became `null`, new are the constant gain and the pace after a fall without changes over 25% |
| Polish text | Written: `.ast-local/OPENPOWERLIFTING.pl.md` |

**Checks, VERIFIED on 2026-12-30:** the 2129 tests of the program in three parts with the program's own `.venv` (the new test file is skipped there, without the libraries); 28 tests of the study in `.ast-local\research-venv`; Ruff check and format; `pip check`. The SHA-256 of the user's database is the one of the start. Not run: Vitest, Playwright and the iPhone suite, because no code of the program changed.

**Kept in `.ast-local/openpowerlifting`:** the archive with its date and headers, the cleaned parts, the log of the openings, the results of the first opening, the logs, and the scripts of the agent.

## Publication of the OpenPowerlifting study and the summary of a month (2026-12-30)

User request of 2026-12-30, without supervision. Permission: merge and push of stage A. Stage B stays on its branch, **no merge and no push**. The working database is not changed.

**Decided by the user:** the missed limit and the proposal that was taken back stay in the study as they are written. The rules for goals do not change.

**A · Publication of the OpenPowerlifting study: DONE.** Merged and pushed as `0d71407`, the branch is deleted. VERIFIED before the push: no data file, name, path or group under 50 people in any commit; 2129 pytest, 28 tests of the study, 312 Vitest, Ruff, `pip check`, ESLint and build. CI run 62 succeeded in every job, with the iPhone.

**B · Summary of a month: IMPLEMENTED, waiting for a review.** Branch `feat/month-summary` from the new `main`, not merged and not pushed, so there is no CI run for it. The plan is [month-summary.md](plans/month-summary.md).

- One page for a chosen month, the last finished one at first, with the previous and the next one. Opened from Dashboard and History. Printed on one A4 page.
- Content: workouts and weeks with a workout, sets and muscles, new records with the value before, exercises with the largest change of estimated strength, cardio, modules of a plan and a lighter week if there were any, how many sets have an RIR and how many workouts sleep, energy and soreness.
- The month before stands beside each value. A comparison only with data on both sides, with the number of workouts. An unfinished month is labelled so and does not look like a drop.
- Only facts: no judgement, advice, forecast or word about declining form. Measured and estimated apart. A change of an estimate smaller than the usual spread of the exercise is not shown as progress.
- The numbers come from the existing rules and must agree with their pages; a test compares them for every month of the demo. No new table; if a migration is needed, write down why and stop.
- Cases: empty month, only cardio, one workout, turn of the year, a workout entered later, two workouts on a day, an exercise in two comparison groups.
- September to December on a temporary copy of the user's database. The user's numbers only in the report to the user, never here.
- USER_GUIDE, the local Polish guides, screenshots of the demo, tests, full verification with Playwright, a checklist for the review here.
- Report: hashes, tests, CI, picture of the page and of the print from the demo, the user's December, decisions for the user.

**State of B, VERIFIED on 2026-12-30 unless said otherwise:**

- Code `6d3611a`, documents and pictures in the commit after it. No migration (`alembic check`: nothing new). DECISIONS 123 has the details that the agent chose.
- 2162 pytest (33 new, `tests/test_month_summary.py`), 324 Vitest (12 new), Ruff, ESLint, `tsc`, build, `pip check`. Playwright: 183 passed and 5 skipped. The 28 tests of the study were not repeated, since nothing in `research/` changed. The iPhone suite was not run, because it runs only in CI.
- Every month of the demo agrees with Training history, Period comparison, the pages of the exercises, Cardio, stagnation and Data for the next stages. The same comparison passed for September to December on a temporary copy of the user's database, which is deleted. The SHA-256 of the original is unchanged.
- Each month of the demo and an invented month with everything in it print on one page (Chrome).
- One fault found by the comparison and fixed: a change equal to the usual spread was listed because of rounding.
- Body measurements now load on demand, because the texts of the new page took the main file over 500 kB.

**Checklist for the review of B:**

- [ ] `month_summary.py`: every loader gets the owner; the endpoint is in `tests/test_owner_scoping.py`; nothing is written.
- [ ] `analytics/months.py`: the last day of a month is unfinished; 29 to 31 March beside February; January beside December; year 1.
- [ ] `usual_spread` in `stagnation.py`: `assess_stagnation` gives the same as before; the 84 days end with the month, not today.
- [ ] `same_recorded_inputs` and `beats_earlier` in `analytics/records.py`: **After this workout** is unchanged.
- [ ] Records: a value that a later month beat stays in its month; a workout entered later changes past months.
- [ ] An unfinished month: no difference, no table of estimates, "so far" in the title, the same days beside it.
- [ ] The texts in `messages.ts` under `month`: no judgement, advice, forecast or word about form.
- [ ] Print in another browser than Chrome (`zoom` in the print styles), and `printSize` with long names of equipment.
- [ ] The plan of now is shown for earlier months. Is the sentence on the page clear enough?
- [ ] After the merge: move this stage to the archive, a CI run with the iPhone suite, then the number of a release.

## Review of the summary of a month, and the trial Ask your data (2026-12-30)

User request of 2026-12-30 (evening), without supervision. Permissions: merge and push of the summary of a month in stage A; in stage B up to 15 GB of a free program and models into `.ast-local/`, without an installation in the system, background services or accounts. The working database is not changed.

**A · Review of the summary of a month.** Decided by the user: records stay the measured ones, the limits 10 and 5 stay, and the plan is shown only from the month in which it was made. Findings, all corrected with tests:

1. P2: Firefox printed an empty second page for every month, because the page has a name and `.app-shell` kept the height of the window.
2. P2 (with the user's decision): in the month in which a plan was made, the month before stood there with 0 workouts.
3. P3: a log that starts on the first day of a month was said to leave the month short.
4. P3: very long names of exercises and equipment printed on two pages.
5. P3: two pieces of equipment with one name in two gyms had the same key of a row.

Checked without a finding: owner of every loader, the calendar, the turn of the year, empty months, `usual_spread`, **After this workout**, a workout entered later, the texts, and body measurements that load later. A second count with plain SQL agrees for the six months of the demo and two after it. VERIFIED: 2163 pytest (one file skipped: the study of OpenPowerlifting, which has its own job), 324 Vitest, Playwright on desktop and mobile 187 passed and 5 skipped, Ruff, ESLint, `tsc`, build, `pip check`; each demo month and two full ones print on one page in Chrome, Edge and Firefox 162. Left as it is: with the keyboard, the choice of a month loses the focus after each step, as on every page that opens by an address.

**B · Trial of a conversation with the data**, branch `research/ask-your-data` from the new `main`. Not merged, not pushed. Questions in Polish and English, for example "jak idzie mi klatka od października?".

- Principle: a model only understands the question and turns it into one of the ready read-only queries of AST with parameters. The program writes the answer from its own numbers, with a link to the page. The model writes no number and has no SQL and no writing. When the question is unclear or AST does not know, the program says so and names what can be asked.
- Protocol before the trial: queries, measures, limit. **The user's limit, on the test questions:** at least 90% correct, at most 3% wrong answers given with certainty, at least 90% correct refusals, a median of at most 5 seconds on this computer.
- 60 working and 120 test questions, also with typing errors, colloquial, unclear, out of scope, and attempts to force advice or a change of data. A separate agent that does not see the code writes the test ones. They are opened once.
- Compare simple rules without a model with two or three small local models with an open licence, run by a portable program from `.ast-local/` (AMD RX 6700 XT 12 GB: try Vulkan, else the processor). Write down versions, licences and checksums.
- Result in `research/ask-your-data.md` with examples of mistakes. If the rules meet the limit, they are chosen instead of a model. If nothing meets it, the limit does not change and no page is built.

**C · Only when the limit is met.** Branch `feat/ask-your-data`: a page Ask with a field, examples and a visible description of how AST understood the question, which can be corrected. With a model the function is off by default, works only on this computer, and the rest of AST does not depend on it. Tests, USER_GUIDE, local Polish guides, pictures of the demo, full verification. No merge and no push.

**At the end:** stop the processes of the models. Remove the models that were not chosen, or all when the limit is not met. Report: findings, hashes, tests, CI, table of results, 10 questions with answers on the demo, disk space, decisions for the user.

**Outcome of A, VERIFIED:** merged and pushed as `141b1df`, branch `feat/month-summary` deleted, CI run 63 succeeded in all nine jobs with the iPhone suite.

**Outcome of B, VERIFIED:** protocol `b65b7d9`, frozen code `f650090`, test opened once and results `bea99d2`. No candidate met the limit: rules 98 of 120 right and 8 wrong answers, Qwen 104 and 5, Gemma 105 and 4, Bielik 91 and 4. Result and mistakes in [ask-your-data.md](../research/ask-your-data.md).

Tests of B, VERIFIED: 2200 pytest (37 new; the file of the OpenPowerlifting study skipped, as above), Ruff. The rules gave the same 120 outcomes and answers again on a newly made demo. The frontend did not change, so its tests were not repeated. No CI run, because the branch is not pushed.

**C was not started,** because the limit was not met. The processes of the models are stopped and the three models deleted. The portable llama.cpp (109 MB with its archive and logs) stays in `.ast-local/ask-your-data/`.

## The trial Ask your data on main, and the release 0.6.0a10 (2026-12-30)

User request of 2026-12-30 (night), without supervision. Permissions: merge and push of stages A and B, and the removal of `.ast-local/ask-your-data` and nothing else there. The working database is not changed. No new features; larger remarks are written here and in the report.

**A · The trial Ask your data goes to `main` as a record.** User decision: no page Ask and no second trial is planned; ROADMAP only says what one would need (new test questions, the same limit).

- Checked: no model, log, own data, question about own training or path of this computer in any of the four commits; versions, licences and checksums stand in the report. AST loads nothing of it and gets no dependency.
- The rules gave the same 120 outcomes and answers again on a newly made demo. Found: with `core.autocrlf` Git gave the questions other line endings on Windows, so their published checksum did not agree. `.gitattributes` keeps them; the committed files were right.
- One row in the table of the README, and its numbers of tests. Then verification, merge, push, branch deleted, CI with the iPhone, and the folder removed.

**B · Release 0.6.0a10,** branch `release/0.6.0a10` from the new `main`.

- One known fault: after a change of the month with the keyboard the focus stays on the button that was used, and goes to its neighbour when there is no further month. A test in Playwright.
- A fresh installation: a clean clone in a temporary folder, only by README and SETUP, the demo, the main pages. Corrections of the guides. The folder is removed.
- Version, CHANGELOG, UPGRADE (no migration), PROJECT_STATUS, ROADMAP and HANDOFF: no stage marked as going on, and what waits for how much data.
- AST on a temporary copy of the user's database: the summary of December and Next workout. The copy is removed.
- Full verification, merge, push, branch deleted, CI with the iPhone. End on a clean `main`.

**Outcome of A, VERIFIED:** fast-forward to `be4f1d3` and pushed, branch `research/ask-your-data` deleted, 2200 pytest, 324 Vitest, Ruff, ESLint, build and `pip check` before the merge. Playwright ran in CI only, because no program code had changed. CI run 64 succeeded in every job with the iPhone. `.ast-local/ask-your-data` (109 MB: llama.cpp with its archive, three logs and the checksums) is removed.

**Outcome of B, VERIFIED:**

- **Focus:** the months are one page now, so a step keeps the button and the choice; at the first and the last month the button beside takes over. The new test fails without the change.
- **A fresh installation** from GitHub: the commands of the README and of SETUP worked, with Python 3.13 and Node.js 24 that were there already. All 20 pages opened with the demo and with an empty log, without an error in the console. Missing in the guides: Git and how to get the code, how to start the demo again, and that some messages of the first start are harmless. All three are written now. The folder is removed.
- **A copy of the user's database:** all 20 pages opened, workouts and sets of November and December agree with plain SQL, Next workout gives a full proposal. The copy is removed, and the checksum of the working database is the same before and after.
- **Tests:** 2200 pytest in six parts (the file of the OpenPowerlifting study is skipped, as it has its own job), 324 Vitest, Playwright 97 passed on desktop and 92 passed with 5 skipped on mobile, Ruff, ESLint, `tsc`, build, `pip check`. No migration and no change of a model, so Alembic was checked only in the fresh installation, without a difference.
- **Two browser runs before that failed.** Their `--output` was a folder of its own in `frontend/`, not inside `test-results`, which is the only one that Vite does not watch, and the server of the tests stopped. The first of them also ran beside pytest at 100% load. With `test-results/desktop` and `test-results/mobile` and nothing else running, everything passed. SETUP says it now.
- CI of the release: the run for the newest commit on `main`, named "Verify".

## Development tools: ESLint 10 and npm audit (2027-01-02)

Stage A of the user request of 2027-01-02, branch `chore/dev-tools`. The request is in HANDOFF with stage B.

- `npm audit` named three faults (one high, two moderate) in `js-yaml`, `minimatch` and `@isaacs/nonrecursive-glob-match`, all below ESLint and `typescript-eslint`. None is part of AST. Now it names none.
- ESLint 9.39 to 10.17, `@eslint/js` 10, `eslint-plugin-react-hooks` 5 to 7, `eslint-plugin-react-refresh` 0.5, `typescript-eslint` 8.79, `globals` 17. In the lock file only development packages changed. ESLint 10 needs Node.js 22.13, so the manifest and the guides say 22.13 instead of 22.12.
- The configuration is the same and no rule is off. The recommended sets are larger now and named seven places, all corrected: the cause of a connection error is kept with it (`api.ts`), a ref in the properties of the plan form is called `unsavedRef`, its Enter key gets the event directly, and a helper of a test is no longer called `use`.
- **Two browser tests depended on the calendar,** not on the update: they typed `01.02` without a year, which is a day in the future every January. They type `01.01` now. They would have failed on `main` too.
- Left: TypeScript 7, Vite 8, Vitest 5, `lucide-react` 1 (HANDOFF, open issues).

**VERIFIED:** 2200 pytest in three parts (the file of the OpenPowerlifting study is skipped here, CI has a job for it), Ruff, ESLint, `tsc`, build, 324 Vitest. Playwright: 95 desktop and 90 mobile passed with 5 skipped, and the two tests with the calendar failed on both; after their correction both files passed on both, 18 passed and 2 skipped.

## Online demo (2027-01-02)

**Development tools and the online demo** (user request of 2027-01-02, without supervision). Permissions: merge and push of A and B, publication of the demo on GitHub Pages of this repository, removal of `docs/v0.5-plan-draft` on GitHub and here. The user's database is neither changed nor read. No release; the version follows after another request.

**A · Development tools,** branch `chore/dev-tools`. ESLint 9 to 10 with its plugins, `npm audit`. No change of what AST does, and no rule switched off. Done, see the [archive](handoff-archive.md).

**B · Online demo,** branch `feat/online-demo` from the new `main`. First a short plan in `docs/plans/online-demo.md`.

- Somebody follows a link in the README and sees the real pages of AST with artificial data: no server, accounts, cookies, visitor counts or requests to other sites.
- The same frontend, built in a demo mode. Instead of the API it reads answers saved during the build: a script starts the backend on a new demo database and saves what the pages really ask for, so a new page gets into the demo by itself. "Today" is a fixed day of the data.
- The demo has a plan that is on, goals, cardio, the summary of a month and a proposal. Exercises, months, modules and the usual filters can be switched. Saving and what was not prepared give a calm message with a link to the installation, never an empty page or a pretended save.
- A small bar: the data is artificial, a link to the repository, three places worth a look.
- The ordinary build has neither code nor data of the demo; a test checks it.
- Works under the address of the repository, after a reload, on a phone and a PC, with the keyboard. Report the size and the time of the first opening.
- CI: built and tested at every push, published only from `main` after a green "Verify", with the smallest permissions. The test goes through all pages: no errors, no requests elsewhere, some numbers compared with the backend on the same database.
- Before the publication the saved files are checked: only synthetic data, no paths or names of this computer.
- README: "Try the demo" above the first picture, also in TOUR and `docs/README.md`. Limits: the demo saves nothing.
- Then full verification, merge, push, branch deleted, CI with the iPhone, and the published page opened in a browser. If the settings of the repository stop the publication, describe what to click and go around nothing.

**State of B:** built and verified here ([plan](plans/online-demo.md), DECISIONS 126). 2206 pytest in three parts, 332 Vitest, Ruff, ESLint, `tsc`, both builds. Playwright: 97 desktop, 92 mobile passed and 5 skipped. The demo: 350 pages and 1859 answers in 1386 files, recorded in about a minute; 17 tests on desktop and mobile passed. First opening: 197 KB in 8 files. Still to do: merge, push, CI with the iPhone and the publication, then the published page in a browser, and this section to the archive.

**Outcome of B, VERIFIED:**

- `eef9392` merged by fast-forward and pushed, branch `feat/online-demo` deleted. **CI run 67 failed in the job `demo`, so nothing was published:** on the iPhone of the tests (390 px) the bar had three lines instead of two. Its words are shorter since `52fa3d0`, and the test tries 320 to 412 px in every browser. CI run 68 succeeded in every job, with the iPhone, and published the demo.
- **The published page:** 13 tests passed on desktop and mobile in Chrome; the 5 that need the backend or the local files were skipped. Requests only to `jamurica.github.io`, no error in the console, no cookie and nothing in the storage of the browser.
- **First opening from the internet:** 200 KB in 8 files. The proposal was visible after 0.3 to 0.4 seconds, 0.9 seconds the very first time (a fast line, five new browsers each). All files together have about 11 MB and are loaded only with their page.
- **The published files** against those of this computer: the same 1859 requests; 95 answers differ in the time zone of `created_at`. Neither have a path, a user or a computer name, and every note says that the data is synthetic.
- **A test that passed for the wrong reason** was found before the merge: it read a field that does not exist and compared "0 kg", which is a part of "100 kg". The numbers are now matched as a whole and must be above a sensible limit.
- The user's database was neither read nor changed.

## Preview of a plan over 8 weeks (2027-01-02)

**Preview of a plan over 8 weeks** ([plan](plans/plan-preview.md), DECISIONS 127), on the branch `feat/plan-preview` from `main` (`6f17f99`), since 2027-01-02. Permissions: work on this branch, no merge and no push. **Built and checked; it waits for the review.**

What is there: `POST /plans/preview` (`plan_preview.py`, `planning/preview.py`), the panel in My plan (`plan-preview.tsx`, `plan-preview-format.ts`), print, the online demo, guides and screenshots. No migration.

**Shared code that changed,** each part without a change of any result:

- `next_workout.py`: `Planner.with_workouts`, the shared reads, and `offer`, which leaves the substitutes out of a preview.
- `own_plan_progress.py`: `follow_plan` takes workouts that followed a proposal (`ChosenLine`).
- Only faster: `planning/own_workout.py` (a target worked out once), `planning/regions.py`, `planning/substitutes.py`, `analytics/progression.py` (`_working_load`, `build_sessions`), `observation_store.py` (one key object for each group).

**VERIFIED on 2027-01-02:** 2256 pytest in six parts with 6 skipped (the limit of the time test was lowered after that and the test run again), Ruff, `pip check`, `alembic check` on an empty database, ESLint, `tsc`, build, 341 Vitest. Playwright in four parts: 98 desktop and 93 mobile passed, 5 skipped. The online demo: 350 pages, 1913 answers, 19 tests passed and 2 skipped. After these Playwright runs only the print style changed; the demo, the screenshots and a PDF of the plan of the demo (two pages) were made again. No page is wider than the screen at 320, 360 and 412 px.

- **Time,** four workouts a week, alone on this computer: the plan of the demo 0.7 s, a template on the demo about 1.2 s, an artificial history of 444 workouts 1.95 to 2.06 s. While other programs kept the processor busy, the same took up to twice as long.
- **A temporary copy of the user's database** with the template Full body, 3 workouts: all nine choices changed no row; each scenario with three workouts a week equals the same workouts saved one by one; at most 1.24 s. The copies are deleted and the SHA-256 of the original is unchanged.

**Checklist for the review:**

1. `tests/plan_replay.py` works out the sets and days without the code of the preview. Does it accept and save what the owner would?
2. `same_exercises`: without a known load only exercise, sets and range are compared, since the owner enters some number there. Is that enough?
3. Nothing is stored: `new_revision` and the transient `TrainingPlan` in `preview_plan` never reach the session. The whole database is compared before and after.
4. Another owner: a foreign `plan_id` gives 404, and no foreign history gets in.
5. The five places that are only faster: the same results also for a session with several loads?
6. `offer=False`: the exercise is still the same when the gym lacks the planned one, after discomfort and after a swap.
7. The words of the page: one sentence above the tables, no date, no estimated strength, nothing about future progress. `tests/plan-preview.test.ts` looks for such words.
8. A narrow phone, the keyboard (focus to the heading and back to the button), and the print of a plan with many modules.
9. The iPhone runs only in CI, so only after a push.

**What the rules do there, for the user** (no rule was changed):

- With repetitions missing every third time, a line with a range of three repetitions (4–6, 3–5) rises once and not again within the 8 weeks of the demo: the misses come on the way to the top of the range or right at it, and each sets the aim back.
- A week off lowers no load of the demo. It only moves the rises by a week.
- One exercise with the same range in two modules rises sooner, because both share one history.
- An exercise with body weight alone stays at the top of its range without a next step.

**Open decisions for the user:** the details of the assumption (2 repetitions and RIR 0 for a miss, week 5 off, the days of a week), and the time with a history of several years, about 2.0 s for 444 workouts.

**Outcome of the review, 2027-01-02** (another session; permission to merge and push in the request). **VERIFIED:**

- **Next workout is unchanged.** Every answer of `main` (`6f17f99`) and of the branch was compared byte by byte: 56 pairs of files, over 21,000 answers. The demo and a temporary copy of the user's database, each without a plan, with four example plans and with the five templates: every gym, module, size and plan choice on six days, and 14 workouts saved one after the other with swaps, missing repetitions, gaps, discomfort, a lighter week and several loads in a session. Then 12 simulated people over 52 weeks, and four of them over 16 weeks with the additional checks. **No difference.** Three long jobs had hit a limit of 400 seconds and were run again without it. The copy and its results are deleted; the SHA-256 of the original is the same before and after.
- **45 loads worked out by hand** from METHODOLOGY in 12 cases, `tests/test_plan_preview_by_hand.py`: 2.5 and 5 kg steps, uneven loads of a device, assistance, a module after a heavy one, the week off, missing repetitions, one exercise in two modules, two exercises of one muscle, body weight and a first load.
- **P2, corrected:** with a waiting saved proposal of an earlier day, the preview counted its days from that day. Its second workout could lie in the past, so a gap was missed and a rise shown that Next workout would not give. Now that proposal is trained today (`plan_preview.py`; a test that failed before).
- **P3, corrected:** the page did not say that a miss is trained to RIR 0, nor that a range of repetitions stands for its lower end; "done after workout 5" read like a forecast and is "would be done"; "Same load in every workout" was not true with a lighter week at the start.
- **Checklist:** 1 and 2, the replay works out sets and days by itself, and the cases by hand cover what it cannot see. 3, no session keeps the plan. 4, another owner gets 404. 5, the comparison has sessions with several loads. 6, swaps and discomfort are in the comparison too. 7 and 8, read again on the page. 9, by CI.
- **User decisions:** the assumptions stay and stand on the page; about 2 s with a history of several years is enough; no rule of a load changes. The rare rise with a narrow range is noted in ROADMAP beside the standstills.
- **Checks:** 2269 pytest in six parts with 6 skipped, 342 Vitest, Ruff, `pip check`, `alembic check` on an empty database, ESLint, `tsc`, build. Playwright in four parts: 98 desktop and 91 mobile passed, 5 skipped. Two mobile tests, each the first of its server, ran into their time limit while another test suite kept the processor busy; repeated alone they passed in 5.9 and 4.4 seconds. The online demo: 350 pages, 1913 answers, 19 tests passed and 2 skipped.

## Calendar of a year (2027-01-02)

**B · Calendar of a year,** branch `feat/year-calendar` from the new `main` ([plan](plans/year-calendar.md), DECISIONS 128). In History a view of a year: one cell for each day, in weeks from Monday.

- It tells a strength workout, cardio and both apart, also without colour. The strength of the colour is only the number of counted sets, with a legend.
- A cell leads to its day; with the mouse, the keyboard and on a phone its date, sets and cardio can be read. Steps between the years with data.
- Below only facts: workouts, weeks with a workout, sets, cardio entries. No run of days, no rewards, no reproach for a pause. A lighter week is marked.
- The numbers agree with Month summary and History, with a test for each month of the demo. A leap year, the turn of a year, two workouts in a day, an empty year. No migration. It is in the online demo too.

**Outcome, VERIFIED on 2027-01-02:**

- `GET /analytics/year` (`year_calendar.py`), the view **Year** in History (`year-view.tsx`, `year-format.ts`), an address for each day, and the cardio of a chosen day in the month calendar. No migration.
- **Numbers:** each month of the demo equals Month summary, and each day of the year equals the list of workouts and of cardio. A leap year, a year of 54 weeks, the turn of a year, two workouts in a day, an empty year, an empty log, another owner.
- **Found on the picture of the phone and corrected:** the line with the tapped day stood above the calendar, out of sight for most of a year. It stays at the top now.
- **Found by the crawler of the demo and corrected:** the calendar of a month ahead led to a year that has not begun.
- The main file of the pages had grown past 500 kB, so the exercise library and the administration are loaded on demand: 487 kB.
- **Checks:** 2289 pytest in six parts with 6 skipped, 350 Vitest, Ruff, `pip check`, ESLint, `tsc`, build. Playwright in four parts: 100 desktop and 95 mobile passed, 7 skipped. In the first run two tests of the owner scoping named the new endpoint, as they should; after they knew it, their part ran again. The online demo: 372 pages, 1934 answers, 21 tests passed and 2 skipped.
- CI run 70 for stage A (`13d748e`): every job succeeded, with the iPhone, and the demo was published.

## Phone menu and the year of an import (2027-01-02)

**C · Two corrections,** branch `fix/phone-menu-and-import-year`.

- On a narrow screen the menu is one button with the name of the present page, so the content is there at once. It works from the keyboard and with a screen reader and closes after a page is chosen. The PC does not change.
- Import notebook at the start of a year: when a date without a year is after today and would not be in the year before, a message offers that year with one button. AST never changes the year by itself.

**Outcome, VERIFIED on 2027-01-02:**

- `main-navigation.tsx` and `navigation-format.ts`, DECISIONS 129. Below 56rem the pages stand behind one button with the name of the present page; the style decides, so the PC shows them as before. Tests with touch, with the keyboard, at 320, 360, 412 and 600 px.
- `suggested_year` in the answer of `POST /notebook/preview`: the text is read once more with the year before, only when a date is after today. Tests: an explicit year, February 29, a date after today in both years, cardio alone, a date that was corrected.
- **A fault found by the tests and corrected:** the open menu closed at the first touch of the page, the page moved up under the finger, and the tap missed its button. It closes after the click now, with a test of its own.
- The dashed frame of a lighter week is dark on the lighter greens of the calendar, where the light one could hardly be seen.
- Every picture of the documentation was made again, because the top of each page on a phone changed.
- **Checks:** 2299 pytest in six parts with 6 skipped, 352 Vitest, Ruff, `pip check`, ESLint, `tsc`, build. Playwright in four parts: 103 desktop and 98 mobile passed, 9 skipped. The online demo: 372 pages, 1934 answers, 21 tests passed and 2 skipped.
- CI of stage B (`0c7d06e`): run 71, every job succeeded, with the iPhone, and the demo was published.

## Release 0.6.0a11 (2027-01-02)

**Year calendar, phone menu, import year, release 0.6.0a11** (user request of 2027-01-02, without supervision). Permissions: merge and push of every stage when the checks pass and no P1 or P2 is open; delete the merged branches. **The user's database is not changed.** The review and the merge of the preview of a plan were stage A ([archive](handoff-archive.md), "Preview of a plan over 8 weeks").

**B · Calendar of a year:** done, on `main` ([archive](handoff-archive.md), "Calendar of a year").

**C · Two corrections:** done, on `main` ([archive](handoff-archive.md), "Phone menu and the year of an import").

**D · Release 0.6.0a11:** the online demo, the preview of a plan, the calendar and the menu on the phone. Version, CHANGELOG, UPGRADE, README, TOUR, USER_GUIDE, the local Polish guides in `.ast-local/`, PROJECT_STATUS, ROADMAP and this file without a stage that goes on. Full verification, CI with the iPhone, a look at the published demo. End on a clean `main`.

The report for the user: the findings of the review, hashes, tests, CI, the address of the demo, a picture of the calendar, what to do after the update, and decisions.

**Outcome, VERIFIED on 2027-01-02:** version, CHANGELOG, UPGRADE, README, TOUR, USER_GUIDE, PROJECT_STATUS, ROADMAP, the local Polish guides, DECISIONS 130. Checks: 2299 pytest in six parts with 6 skipped, 352 Vitest, Ruff, `pip check`, Alembic up, `check` and down on an empty database, ESLint, `tsc`, build, `npm audit` without findings, every relative link of the documentation. Playwright in four parts: 103 desktop and 98 mobile passed, 9 skipped. The online demo: 372 pages, 1934 answers, 21 tests passed and 2 skipped. CI run 72 for stage C (`b661829`): every job succeeded, with the iPhone. The SHA-256 of the user's database is the same as before the first stage.

**After the push, VERIFIED on 2027-01-02:** CI run 73 for the release (`d0647c3`): every job succeeded, with the iPhone. The published demo is the one built here, and 17 of its tests passed on it in Chrome on desktop and mobile; 5 need the backend or the local files and were skipped. The worktrees, the temporary databases and the results of the comparison are deleted.
