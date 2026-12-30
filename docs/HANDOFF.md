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
- **Branches:** the released work and the [OpenPowerlifting study](../research/openpowerlifting.md) are on `main`. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). The summary of a month is on `main` since 2026-12-30 and is not in a release: its number comes after the next stage of the user.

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

User request of 2026-12-30 (evening), without supervision. Permissions: merge and push of the summary of a month in stage A; in stage B up to 15 GB of a free program and models into `.ast-local/`, without an installation in the system, background services or accounts. The working database is not changed.

**A · Review of the summary of a month.** Decided by the user: records stay the measured ones, the limits 10 and 5 stay, and the plan is shown only from the month in which it was made. Findings, all corrected with tests:

1. P2: Firefox printed an empty second page for every month, because the page has a name and `.app-shell` kept the height of the window.
2. P2 (with the user's decision): in the month in which a plan was made, the month before stood there with 0 workouts.
3. P3: a log that starts on the first day of a month was said to leave the month short.
4. P3: very long names of exercises and equipment printed on two pages.
5. P3: two pieces of equipment with one name in two gyms had the same key of a row.

Checked without a finding: owner of every loader, the calendar, the turn of the year, empty months, `usual_spread`, **After this workout**, a workout entered later, the texts, and body measurements that load later. A second count with plain SQL agrees for the six months of the demo and two after it. VERIFIED: 2163 pytest (one file skipped: the study of OpenPowerlifting, which has its own job), 324 Vitest, Playwright on desktop and mobile 187 passed and 5 skipped, Ruff, ESLint, `tsc`, build, `pip check`; each demo month and two full ones print on one page in Chrome, Edge and Firefox 162. Left as it is: with the keyboard, the choice of a month loses the focus after each step, as on every page that opens by an address.

**B · Trial of a conversation with the data**, branch `research/ask-your-data` from the new `main`. Not merged, not pushed. Questions in Polish and English, for example "jak idzie mi klatka od października?".

- Principle: a model only understands the question and turns it into one of the ready read-only queries of AST with parameters. The program writes the answer from its own numbers, with a link to the page. The model writes no number and has no SQL and no writing. When the question is unclear or AST does not know, the program says so and names what can be asked.
- Protocol before the trial: queries, measures, limit. **The user's limit, on the test questions:** at least 90% correct, at most 3% wrong answers given with certainty, at least 90% correct refusals, a median of at most 5 seconds on this computer.
- 60 working and 120 test questions, also with typing errors, colloquial, unclear, out of scope, and attempts to force advice or a change of data. A separate agent that does not see the code writes the test ones. They are opened once.
- Compare simple rules without a model with two or three small local models with an open licence, run by a portable program from `.ast-local/` (AMD RX 6700 XT 12 GB: try Vulkan, else the processor). Write down versions, licences and checksums.
- Result in `research/ask-your-data.md` with examples of mistakes. If the rules meet the limit, they are chosen instead of a model. If nothing meets it, the limit does not change and no page is built.

**C · Only when the limit is met.** Branch `feat/ask-your-data`: a page Ask with a field, examples and a visible description of how AST understood the question, which can be corrected. With a model the function is off by default, works only on this computer, and the rest of AST does not depend on it. Tests, USER_GUIDE, local Polish guides, pictures of the demo, full verification. No merge and no push.

**At the end:** stop the processes of the models. Remove the models that were not chosen, or all when the limit is not met. Report: findings, hashes, tests, CI, table of results, 10 questions with answers on the demo, disk space, decisions for the user.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `main` with the summary of a month (2026-12-30). They are not tested by CI and can become stale with the next change of a page.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Stage B, then C when the limit is met.
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
