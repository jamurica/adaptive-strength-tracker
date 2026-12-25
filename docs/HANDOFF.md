# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-25

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** stages B and C below, then V0.5b and the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 33 for `905968f` on `main` (stage A): `iphone` succeeded in 3 min 32 s, `verify` **failed** in the browser tests. One test of the gym used the bench press shared by all tests. In CI both devices run after each other on one database, so the entries of the first device without equipment stopped the suggestion on the second one, as the rule says. The program was right. The local run had one database for each device and could not show it. The test has exercises of its own now, and the local run is the same as in CI (`--project=desktop --project=mobile` in one run). The fix is on the branch of stage B.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active stage

**User request, 2026-12-25, unattended: three stages.** Decisions of the user after the last stage:

- the question about equipment stays when at least two devices were used at the gym, and it blocks finishing a workout and the import; a draft can always be saved;
- the gym is not stored with a workout; the gym as the title of a workout without a name stays;
- old sets without equipment are not filled in, neither by hand nor by a script;
- of the proposals C to G, D, E and F are implemented; C and G are postponed.

**Rules for all stages:** the user's database is not changed and not migrated; trials run on demo data or on a temporary copy that is deleted at the end. No private data and no private paths in the repository. The iPhone suite runs in CI only. A commit and this file after each stage.

**Stage A: done.** Seven findings (four P2, three P3), all fixed, on `main` as `905968f` ([archive](handoff-archive.md), "Additions on the PC: rows of sets and a gym"). Left for the user: a draft opened again shows the gym of its equipment, and then the question counts as if the gym had been chosen.

**Stage B: proposals D, E and F** on a branch from `main`. D: clear names for entering a finished workout and for the mode set by set, the same everywhere. E: the proposal on Next workout is visible at once in a window 768 pixels high. F: a script that makes a desktop shortcut to `start.ps1` with the icon of AST; run it on the user's computer and check it. USER_GUIDE, demo screenshots, full verification, merge to `main`, push, CI.

**Stage C: completions**, branch `feat/pc-completions` from the new `main`. First a short plan in `docs/plans/`, then implementation without waiting, a commit after each point: (1) a Settings page: repetition ranges, limits of the muscle map, the window for matching the body mass, the usual number of exercises and sets; defaults and environment variables work as before. (2) Names remembered from notes: a list, a change of the exercise, deleting. (3) Full export and import: beside the CSV also goals, repetition ranges, remembered names, saved targets and proposals; a test finds a new table that is missing in the export. (4) Obliques in the vocabulary, on the map and in the catalog's exercises; results of other muscles do not change without a description in the report. Migrations in both directions, owner scoping, tests, USER_GUIDE. No merge and no push; a checklist for the review here.

When the limit comes near: write the full text of the remaining stages here and stop. The report: findings, hashes, tests, CI, the trials on the copy (without private data in the repository), decisions for the user.

### Stage C: completions (branch `feat/pc-completions`, local, not merged and not pushed)

Plan: [plans/PC-completions.md](plans/PC-completions.md). One commit for each point.

- **Point 1, Settings: done** (DECISIONS 084). Migration `0007_settings`, `user_settings.py`, GET and PUT `/settings`, the page `#/settings`, tests on both sides. Checks on 2026-12-25: 1180 pytest, 207 Vitest, Ruff, ESLint, TypeScript; Playwright for settings, Next workout, the map and progression on both devices.
- **Point 2, remembered names; point 3, everything in one file; point 4, obliques:** not started.

### Stage B: names, the proposal at once, a shortcut (branch `feat/pc-names-proposal-shortcut`)

DECISIONS 083; measurements in [ux-audit.md](ux-audit.md#proposals-d-e-and-f-implemented). No migration, no new dependency, no change of the API.

- **D:** **Enter workout** for the form, **Log set by set** for the screen, in the navigation, on every page, in the guides and the tests.
- **E:** at 1366 × 768 the proposal starts at 312 pixels instead of 483, and at a gym without a list of equipment at 315 instead of 805. Two exercises with reasons and substitutes are in the window.
- **F:** `scripts/create_shortcut.ps1`, `scripts/ast.ico`, `tests/test_create_shortcut.py`; `start.ps1` opens AST that runs already. **Run on the user's computer:** the shortcut is on the desktop with the icon. Started by a double click it answered after 16 s; another click opened the running AST and ended after 5 s. The trial used an empty temporary database, which is deleted; the user's database was not opened, and its hash is unchanged.
- **Checks, all run on 2026-12-25:** 1151 pytest, 201 Vitest, Ruff, ESLint and TypeScript without findings. Whole Playwright in one run on one database, as in CI: 119 passed, 5 skipped, 0 failed (6.9 min). The same run before the fix of the gym test: 1 failed, 118 passed. axe without a violation on Next workout at 1366, 1920, 1024 and 390 pixels. 25 README screenshots from demo data are new.
- **Git:** `f925364` (the test of the gym), `3c16196` (D, E and F) and the commit of these documents, fast-forward to `main` and pushed. The branch is deleted. The result of CI follows with the next commit.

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

1. Read the CI run of the newest commit on `main`, both jobs, and record it above. After a failure: find the cause first, then fix it on a branch.
2. Stage C, point 2 on `feat/pc-completions`, as in the plan. No merge and no push.
3. At the end switch the working copy back to `main`: the user's database is at `0006_v05a`, and `start.ps1` refuses to start code with a newer migration.
