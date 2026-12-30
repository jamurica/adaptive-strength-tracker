# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-30

- **Release:** 0.6.0a9 on `main` ([CHANGELOG](../CHANGELOG.md)): cardio, templates for a plan, the obliques in a plan and two rare cases of the rules (DECISIONS 117 to 121), with the migration `0013_cardio`.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). The further stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has seven jobs beside each other: `code`, `python` in three parts, `research` for the tests of the OpenPowerlifting study (since 2026-12-30), `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, and run 58 for `06d6829`, the release 0.6.0a8, succeeded in every job, with the iPhone, and so did run 60 for `f05b3b3`, the release 0.6.0a9, and run 62 for `0d71407`, the OpenPowerlifting study with its own job. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0013_cardio` since 2026-12-30, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan, no lighter week and no cardio. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "Review, merge and release of cardio and templates, then the working database"). Change it only at the user's request, after a backup.
- **Branches:** the released work and the [OpenPowerlifting study](../research/openpowerlifting.md) are on `main`. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `feat/month-summary` is only on this computer and waits for a review.

## Environment

- Use the commands in [SETUP.md](SETUP.md) from a normal Windows PowerShell at the repository root. Backend checks use `.\.venv\Scripts\python.exe`.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs`. The ignored `.tools/` directory is not a requirement.
- Check the load of the processor before the iPhone suite; above about 90 % its time limits are exceeded.
- Playwright runs with the installed Chrome: `$env:AST_E2E_BROWSER_CHANNEL='chrome'`.
- Vitest fails with "Cannot read properties of undefined (reading 'config')" when the working directory has a lower-case drive letter (`g:\`), as Git Bash can give. PowerShell uses `G:\` and passes.
- npm 11 warns that the `esbuild` install script is not covered by `allowScripts`. Builds and tests pass.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may warn that it cannot write `.pytest_cache`. Neither affects results.
- `gh` is not installed. CI results are read through the public GitHub API (`/repos/…/actions/runs?head_sha=…`). The workflow "Verify" runs on pushes to `main` and on pull requests.
- Private results and copies of the user's database stay in `.ast-local/` or in the session's scratchpad. Scratchpad copies are deleted at the end of the stage that made them.

## Active stage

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

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a9 and with `feat/month-summary` (2026-12-30). They are not tested by CI and can become stale with the next change of a page.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Review `feat/month-summary` with the checklist above. Merge and push need the user's permission.
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
