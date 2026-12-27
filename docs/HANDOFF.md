# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a4 on `main` ([CHANGELOG](../CHANGELOG.md)): stage 1 of the [own training plan](plans/own-plan.md) (DECISIONS 093, 094), readiness in the notes, and the count of the data for the next stages (DECISIONS 092). Migration `0010_own_plans` since 0.6.0a3.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the independent review of stage 2 of the own training plan, which is finished on `feat/own-plan-targets` (`main..feat/own-plan-targets`, not pushed). The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 43 for `8ab2307` (0.6.0a4) on `main`: **both jobs succeeded**, `verify` in 13 min 21 s (155 browser tests passed, 5 skipped) and `iphone` in 4 min 34 s (76 passed, 4 skipped). Run 42 for `400e9ad` needed 15 min 39 s, so the limit of `verify` is 25 minutes now. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). Only documents changed after `8ab2307`.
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

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `feat/own-plan-targets` (2026-12-27), so they are ahead of `main` until it is merged. They are not tested by CI and can become stale with the next change of a page.


## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. An independent review of `feat/own-plan-targets` by the checklist above. Then, each only at the user's request: merge and push, CI with the iPhone suite, migration of the working database to 0011 after a backup, a release.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
