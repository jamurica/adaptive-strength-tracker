# Project handoff

## Current release

Version 0.1.0. Phase 0 and V0.1 were verified on 2026-12-04. The frontend and backend are integrated. The application stores local data in SQLite and the temporary verification servers have stopped.

## Recovery and completed tasks

The interrupted checkout contained runtime scaffolding, API and data contracts, partial backend and React features and test scaffolds. The initial migration referenced an undefined type. Seed, app entry, editor, catalog, administration, project references and integration remained incomplete. The orchestrator preserved a source-only ZIP at `.ast-local/resume-20261204-185923.zip`. The three agents resumed their existing tasks with disjoint file ownership.

| Role | Changed files and contribution | Result |
| --- | --- | --- |
| O · Orchestrator | `backend/ast_app/{main,config,database,transfer}.py`, Alembic environment, manifests, CI and project documentation. Connected routers and fixed CSV validation, nonfinite JSON responses and retryable SQLite lock contention. | Integrated and verified |
| A · Backend | Models, schemas, catalog, workouts, equipment, seed and `backend/migrations/versions/0001_v01_create_tracker_schema.py`. Authored `data/exercises/starter.json` with 30 records. Reviewed edit revision and input validation. | Integrated and verified |
| C · Frontend | `frontend/src/` and `frontend/tests/`. Completed dashboard, editor, history, equipment, catalog, administration and responsive navigation. Fixed date handling, sleep precision, keyboard skip and small-screen navigation. | Integrated and verified |
| D · QA | `tests/`, `frontend/e2e/` and Playwright config. Added independent persistence, catalog, CSV and browser coverage. Confirmed validation regressions and full flows on desktop and mobile widths. | Integrated and verified |

## Last known verification

| Check | Observed result |
| --- | --- |
| Python 3.13.4 and Node.js 24.23.0 with npm 11.21.3 | Installed and used locally. pip dependency check passed. |
| SQLite and Alembic | Fresh upgrade to `0001_v01`, seed of 30 exercises then zero on repeat, clean foreign-key check and no model/schema drift. Backend agent also ran downgrade, re-upgrade and offline SQL on a disposable DB. |
| pytest and Ruff | 23 tests passed, including edits, copy, restart persistence, draft/finalization, alias/merge, loading conventions, 422 validation and CSV rollback/deduplication. Ruff lint and format checks passed. |
| Frontend | ESLint, TypeScript and Vite production build passed. Four Vitest tests passed. |
| Playwright | Four tests passed in 15.2 seconds using Chrome 158 desktop and Pixel 7 emulation with isolated migrated and seeded SQLite data. Covered session logging, reload, finish, edit, copy, delete, CSV download/upload and deduplication, provisional approval, alias resolution and historical name preservation. |
| README smoke | Started both services on 127.0.0.1:8000 and 127.0.0.1:5173. Verified dashboard, mobile set inputs, overflow and keyboard skip. |

## Environment and limits

- On this checkout use `.venv/Scripts/python.exe`. The Microsoft Store alias is inaccessible in the managed shell. The portable Node.js directory is `.tools/node-v24.23.0-win-x64`. Prepend that directory to PATH in each PowerShell terminal.
- A fresh pytest `--basetemp` path under `.ast-local` avoids a Windows sandbox temp-directory access error. Use `AST_E2E_BROWSER_CHANNEL=chrome` for installed Chrome. Playwright needed scoped execution outside the sandbox for Windows process-tree teardown. The normal project test command is unchanged.
- The Starlette TestClient currently emits one deprecation warning for HTTPX. No known critical V0.1 issue remains. The hosted GitHub Actions job awaits a normal repository event.
- V0.1 provides a single local owner and loopback access. CSV accepts the AST v1 format up to 20 MiB. A SQLite backup preserves standalone catalog and equipment metadata as well as workouts. Mobile browser tests used device emulation.
- Future choices include the V0.2 estimator eligibility and comparison policy, selection of representative licensed empirical data, and authenticated deployment design. See DECISIONS.md, METHODOLOGY.md and ROADMAP.md.

## Git and resume

The sole worktree is on `main` at `fe5a436feb9e676e191bd7f937003757679025de`, tracking `origin/main`. Source and documents are local uncommitted changes. Runtime files, verification databases and exports are ignored. No project `.codex` directory exists.

1. Read AGENTS.md and PROJECT_STATUS.md, inspect `git status --short --branch`, and follow the README startup steps. Replay the verification commands if the working tree or environment changed.
2. The suggested V0.1 commit message is `feat: deliver verified workout tracker v0.1`.
3. After explicit authorization for V0.2, define the comparable observation contract and add the pure Personal Record and Strength Estimation modules with the 80 kg × 9, 95 kg × 8 and 100 kg × 1 synthetic regression. Cover missing RIR, incompatible equipment and revision or deletion behavior before adding analytics API/UI. See METHODOLOGY.md.
