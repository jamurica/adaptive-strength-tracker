# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-25

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the user's review of the audit of convenience ([ux-audit.md](ux-audit.md), on `fix/ux-audit`), the additions chosen from it, V0.5b and the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 29 for `76e448d` (stage C) on `main` succeeded, both jobs (`verify` in 8 min 39 s, `iphone` in 3 min 22 s beside it). Run 28 for `f26d2c6` (V0.6b) succeeded too.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active stage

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

## Environment

- Use the commands in README.md from a normal Windows PowerShell at the repository root. Backend checks use `.\.venv\Scripts\python.exe`.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs`. The ignored `.tools/` directory is not a requirement.
- Check the load of the processor before the iPhone suite; above about 90 % its time limits are exceeded.
- Playwright runs with the installed Chrome: `$env:AST_E2E_BROWSER_CHANNEL='chrome'`.
- Vitest fails with "Cannot read properties of undefined (reading 'config')" when the working directory has a lower-case drive letter (`g:\`), as Git Bash can give. PowerShell uses `G:\` and passes.
- npm 11 warns that the `esbuild` install script is not covered by `allowScripts`. Builds and tests pass.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may warn that it cannot write `.pytest_cache`. Neither affects results.
- `gh` is not installed. CI results are read through the public GitHub API (`/repos/…/actions/runs?head_sha=…`). The workflow "Verify" runs on pushes to `main` and on pull requests.
- Private results and copies of the user's database stay in `.ast-local/` or in the session's scratchpad. Scratchpad copies are deleted at the end of the stage that made them.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Remembered notebook names** cannot be listed or removed in the interface, and personal aliases, saved targets, repetition ranges and goals are not in the CSV export (ROADMAP, "Out of scope").
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation) are not tested and can become stale.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

The user reviews `fix/ux-audit` and chooses from the proposals A to G in [ux-audit.md](ux-audit.md#proposals-not-implemented). After that, at the user's request: merge to `main` and push, check the CI, and move the section above to the archive.
