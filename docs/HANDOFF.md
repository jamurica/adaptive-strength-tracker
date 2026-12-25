# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-25

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the user's review of `feat/entry-rows-and-gym` (proposals A and B of the [audit](ux-audit.md)), then V0.5b and the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 32 for `e2d5107` on `main` succeeded, both jobs (`verify` in 9 min 42 s, `iphone` in 3 min 52 s beside it). Run 31 for `21dd09d` (the reviewed audit) was stopped by the limit of 15 minutes for `verify`: installing Chromium took 6 minutes instead of 16 seconds. No step had failed, and its `iphone` job succeeded.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active stage

**User request, 2026-12-25, unattended: three stages.** Decisions of the user after the last stage:

- the question about equipment stays when at least two devices were used at the gym, and it blocks finishing a workout and the import; a draft can always be saved;
- the gym is not stored with a workout; the gym as the title of a workout without a name stays;
- old sets without equipment are not filled in, neither by hand nor by a script;
- of the proposals C to G, D, E and F are implemented; C and G are postponed.

**Rules for all stages:** the user's database is not changed and not migrated; trials run on demo data or on a temporary copy that is deleted at the end. No private data and no private paths in the repository. The iPhone suite runs in CI only. A commit and this file after each stage.

**Stage A (active): independent review of `feat/entry-rows-and-gym`** with the checklist below, without changes of the code first; then P1, P2 and unambiguous P3 are fixed with tests, full verification, merge to `main`, push, the merged branch deleted, CI checked with the iPhone. Nearly the whole history of the user has no equipment, so on a copy of the database: without a gym nothing asks or blocks, and records, targets and proposals stay in the same groups; equipment chosen for an exercise whose history has none says clearly before saving that a separate group starts, with the number of earlier entries; a suggestion never moves an exercise to a new group by itself.

**Stage B: proposals D, E and F** on a branch from `main`. D: clear names for entering a finished workout and for the mode set by set, the same everywhere. E: the proposal on Next workout is visible at once in a window 768 pixels high. F: a script that makes a desktop shortcut to `start.ps1` with the icon of AST; run it on the user's computer and check it. USER_GUIDE, demo screenshots, full verification, merge to `main`, push, CI.

**Stage C: completions**, branch `feat/pc-completions` from the new `main`. First a short plan in `docs/plans/`, then implementation without waiting, a commit after each point: (1) a Settings page: repetition ranges, limits of the muscle map, the window for matching the body mass, the usual number of exercises and sets; defaults and environment variables work as before. (2) Names remembered from notes: a list, a change of the exercise, deleting. (3) Full export and import: beside the CSV also goals, repetition ranges, remembered names, saved targets and proposals; a test finds a new table that is missing in the export. (4) Obliques in the vocabulary, on the map and in the catalog's exercises; results of other muscles do not change without a description in the report. Migrations in both directions, owner scoping, tests, USER_GUIDE. No merge and no push; a checklist for the review here.

When the limit comes near: write the full text of the remaining stages here and stop. The report: findings, hashes, tests, CI, the trials on the copy (without private data in the repository), decisions for the user.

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

The user reviews `feat/entry-rows-and-gym` with the checklist above. After that, at the user's request: merge to `main`, push, delete the branch, check the CI (also the iPhone job) and move the section above to the archive.
