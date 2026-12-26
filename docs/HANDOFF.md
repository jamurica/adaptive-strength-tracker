# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a3 on `main` ([CHANGELOG](../CHANGELOG.md)): convenience on the PC, rows of sets and a gym for the workout, clear names and a desktop shortcut, Settings, remembered names, all data in one file, the obliques and the training profiles (DECISIONS 079–091). Migrations `0007_settings`, `0008_obliques` and `0009_profiles` since 0.6.0a2.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **On `main` after the release, not yet in a version:** readiness in the notes, the count of the data for the next stages at the end of Settings, and the number of working sets without RIR after an import (DECISIONS 092; [archive](handoff-archive.md), "Readiness in the notes and the count of the data"). No migration. CHANGELOG "Unreleased".
- **In work:** stage 1 of the [own training plan](plans/own-plan.md) is reviewed, fixed and on `main` (DECISIONS 093, 094). The release follows (see "Active stage").
- **Next:** the other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)). The user confirmed the conditions on 2026-12-26. **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 42 for `400e9ad` on `main`: both jobs succeeded (see "Active stage"). A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0010_own_plans` since 2026-12-27, with 60 catalog exercises, profile Hybrid (the default, no choice stored), no goals, no saved proposal and no plan. A backup from before the migration and a second copy from after it are checked. Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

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

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `feat/own-plan` (2026-12-26). The parts about the own plan do not apply to `main` before the merge. They are not tested by CI and can become stale with the next change of a page.
- **Two workouts on one day after a proposal that AST chose** (not from a plan): which of them is compared with the proposal is decided by chance, as before the plans. Found in the review of 2026-12-27; the fix for modules was not extended, so that results without a plan stay the same.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

The next point of the active stage that is not marked as done.
