# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a5 on `main` ([CHANGELOG](../CHANGELOG.md)): stage 2 of the [own training plan](plans/own-plan.md) (DECISIONS 095 to 100), the [larger catalog](plans/larger-catalog.md) and the variety decision (DECISIONS 101 to 103). Migration `0011_plan_targets_and_hints` since 0.6.0a4, and `python -m ast_app.seed` for the new exercises.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the review and merge of the lighter week, stage C of the active request below. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 48 for `6907511`, the release 0.6.0a5: **both jobs succeeded**, `verify` in 20 min 7 s and `iphone` in 5 min 41 s. Run 47 for `3e9bdb4`, the merged catalog, passed too (16 min 23 s and 5 min 4 s). The limit of `verify` is 25 minutes; its time varies by some minutes from run to run. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). The commits after `6907511` change only documents and are not pushed.
- **Working database** `.ast-local/ast.sqlite3`: at `0011_plan_targets_and_hints` since 2026-12-27, with the 121 exercises of 0.6.0a5 since the same day ([archive](handoff-archive.md), "The working database with the larger catalog"), profile Hybrid (the default, no choice stored), no goals, no saved proposal and no plan. A copy from before the exercises and a second copy from after them are checked. Change it only at the user's request, after a backup.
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

## Active request · Review and merge of the larger catalog, the working database, a lighter week (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`. When a limit comes near, write the whole content of the remaining stages here and stop.

**Decided by the user:**

- The muscles and default ranges of the new exercises are accepted, unless the review finds an error.
- **Variety:** an own exercise rests only when there is another own or basic one for the same region. An exercise from the rest of the catalog that the user never did does not replace an own one; it stays a substitute. The exception is a region for which nothing (own or basic) is available in the chosen gym.

**A is done** on 2026-12-27: `main` at `3e9bdb4` and release 0.6.0a5 (`6907511`) after it, both with a green CI. Findings and checks are in the [archive](handoff-archive.md), "Review and merge of the larger catalog".

**B is done** on 2026-12-27, after the green CI of the release: the working database has the new exercises, and nothing else in it changed. See the archive, "The working database with the larger catalog".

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

**Report at the end:** each stage apart, findings, hashes, tests, CI, the state of the working database and its copies, decisions for the user.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a5 (2026-12-27). They are not tested by CI and can become stale with the next change of a page.


## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. An independent review of `feat/lighter-week` with the checklist in HANDOFF.md of that branch, then the merge and a push at the user's request. The working database needs migration 0012 only after that.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
