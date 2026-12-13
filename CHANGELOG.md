# Changelog

## 0.1.1 · Data model corrections · 2026-12-13

- Added migration `0002_v011` with a working downgrade. It was tested by upgrade, downgrade and upgrade on a database holding V0.1 data. SQLite migrations now run with foreign-key enforcement off and finish with `PRAGMA foreign_key_check`, because batch table rebuilds cascade-deleted child rows when enforcement was on.
- Added a 21-entry muscle vocabulary (`GET /api/v1/muscles`) and exercise–muscle assignments with a primary or secondary role and a heuristic weight (default 1.0 and 0.5). V0.1 muscle labels were migrated. Labels that could not be mapped unambiguously are kept on the exercise, reported in the migration log and listed by `python -m ast_app.muscles`. Added `PUT /exercises/{id}/muscles` and a muscle picker and review controls in Administration. The library shows muscles with their weights.
- Added an optional per-exercise discomfort rating (0–5, null when not recorded) to the workout editor and history. A copy resets it.
- RIR accepts 0–10 in steps of 0.5 in the API, the database and the editor. A missing RIR stays distinct from 0.
- Added body measurements (date, body mass in kg, seven optional circumferences in cm) with CRUD routes under `/api/v1/body-measurements`, a Body measurements page and a documented matching policy (`AST_BODY_MASS_MAX_AGE_DAYS`, default 30).
- CSV export now writes AST CSV v2 (exercise discomfort, half-step RIR). Import accepts v1 and v2.
- Removed an uncommitted V0.2 analytics draft from an earlier session after archiving it locally (see DECISIONS 014).
- Fixes from the independent review:
  - RIR validation is exact: 2.0000000001 now returns 422 instead of 409.
  - CSV numeric cells must use ASCII notation.
  - Migrations refuse a database with foreign-key violations they did not cause.
  - The downgrade keeps the V0.1 column order of `exercises`.
  - A repeated unmapped label can be dismissed one copy at a time.
  - History discomfort notes use the recorded exercise name.

## 0.1.0 · Workout Tracker · 2026-12-04

- Added the React and FastAPI local tracker, SQLite schema, Alembic migration and authored starter catalog.
- Added canonical and fuzzy search, provisional exercises, review, alias maintenance and explicit merges.
- Added equipment registration, draft and completed workout logging, calendar history, edits and copies.
- Added recorded-activity dashboard and transactional AST CSV v1 import and export.
- Added Python, frontend and browser checks, CI workflow and project continuity documentation.
