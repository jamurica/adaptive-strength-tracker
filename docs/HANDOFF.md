# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-26

- **Release:** 0.6.0a3 on `main` ([CHANGELOG](../CHANGELOG.md)): convenience on the PC, rows of sets and a gym for the workout, clear names and a desktop shortcut, Settings, remembered names, all data in one file, the obliques and the training profiles (DECISIONS 079–091). Migrations `0007_settings`, `0008_obliques` and `0009_profiles` since 0.6.0a2.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **On `main` after the release, not yet in a version:** readiness in the notes, the count of the data for the next stages at the end of Settings, and the number of working sets without RIR after an import (DECISIONS 092; [archive](handoff-archive.md), "Readiness in the notes and the count of the data"). No migration. CHANGELOG "Unreleased".
- **Waits for a review:** stage 1 of the [own training plan](plans/own-plan.md) on `feat/own-plan`, complete and not pushed (DECISIONS 093; see "Active stage").
- **Next:** the other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)). The user confirmed the conditions on 2026-12-26. **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 40 for `38eddb0` on `main`: **both jobs succeeded**, `verify` in 14 min 5 s (141 browser tests passed, 5 skipped) and `iphone` in 5 min 4 s (69 passed, 4 skipped). Runs 38 and 39 failed on the iPhone and led to that fix ([archive](handoff-archive.md)). A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). Only documents changed after `38eddb0`.
- **Working database** `.ast-local/ast.sqlite3`: at `0009_profiles` with 60 catalog exercises since 2026-12-26, profile Hybrid (the default, no choice stored), no goals and no saved proposal. A backup from before the migration and a second copy from after it are checked. Migrate it only at the user's request, after a backup.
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

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `feat/own-plan` (2026-12-26). The parts about the own plan do not apply to `main` before the merge. They are not tested by CI and can become stale with the next change of a page.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. An independent review of `feat/own-plan` with the checklist above. Fix the findings on the branch.
2. Merge and push only at the user's request; then read both jobs of "Verify", with the iPhone suite.
3. Migrate the working database to `0010_own_plans` only at the user's request, after a backup.
4. Stage 2 of the plan after about a month of use. The study of the careful start is repeated when 10 new exercises with free weights have a history.
