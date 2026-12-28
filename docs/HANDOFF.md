# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-28

- **Release:** 0.6.0a7 on `main` ([CHANGELOG](../CHANGELOG.md)): the rules corrected after a simulated year (DECISIONS 107 to 112), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **Next:** the active request below. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 54 for `462ccd3` failed in one new test, which was wrong and is corrected in `3e02e40` (below). A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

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

## Active request · README to the public, two small corrections of the rules, closing (from 2026-12-29)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is not changed; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Stage A · Publish the README of `docs/portfolio`.**

- MIT licence, owner Jakub Mirowski, year 2026: a file LICENSE and one sentence in the README. First check that nothing in the repository has another licence, and say so where it has.
- "How it was made" becomes: "The code was written with Claude Code, and the rules were worked out with Claude. The author set the scope, made the decisions and answers for them."
- Remove only these unused things: `train-mobile.png`, `best_value`, `EquipmentOptionRead`, `shortName`, `csvRequired`. The rest stays.
- Check the numbers of the README against the current `main`, and all links. Merge into `main`, push, delete the branch, CI.
- Clone the repository from GitHub into an empty folder and follow "Try it" step by step. Check that the diagram and the pictures are shown on GitHub. Then delete the folder.

**Stage B · Two small corrections of the rules,** branch `fix/first-loads` from the new `main`. Before the change write down what has to get better and what must not get worse.

1. **A very large next step:** when the next available load is a third heavier or more, and AST's own estimate says that the lower end of the range is out of reach, hold the load and add repetitions. The page says at how many repetitions the load will rise. There has to be an end: name the upper limit after which AST proposes the attempt anyway. Smaller steps work as today.
2. **A new plan with a heavy and a light line of the same exercise:** a line without a history of its own starts from the last session of the last 90 days that fits its range, and only when there is none from the last session. A break and discomfort work as before. An exercise in one module does not change.

A single maximum outside the plan stays as it is. New versions of the rules, METHODOLOGY, USER_GUIDE, tests, a comparison before and after on the demo, in a quick simulation and on a copy of the user's database. Then a review by a separate agent that knows nothing of the work and works the examples out itself. Correct P1, P2 and clear P3. If the review finds a P1, or results outside these two cases change, do not merge and describe it. Otherwise full verification, merge into `main`, push, delete the branch, CI with the iPhone, a new version number and CHANGELOG.

**Stage C · Closing.** HANDOFF, PROJECT_STATUS and ROADMAP: the planned work is finished, the further stages wait for data, and corrections will come from use. The local Polish guides agree with the program. Delete own temporary files and trial servers, stay on `main`.

**Report at the end:** hashes, tests, CI, the result of the trial from a clean clone, how many of the user's targets change, decisions for the user.

### State

**Stage A is done,** VERIFIED on 2026-12-29. Merged by fast-forward and pushed as `7f819ed`, the branch `docs/portfolio` is deleted, CI run 57 succeeded in every job, with the iPhone.

- **Licence:** MIT in [LICENSE](../LICENSE), one sentence in the README. Nothing in the repository has another licence: no code, drawing, data or font of others is copied into it ([SOURCES](SOURCES.md)). The packages that pip and npm install keep their own licences and are not part of the repository.
- **Removed, as asked:** `train-mobile.png` with its line in `npm run screenshots`, `best_value`, `EquipmentOptionRead`, `shortName`, `csvRequired`, and one import that was left without a use. The rest of the list stays.
- **Numbers of the README** agree with `main`: 1893 pytest, 292 Vitest, 88 browser tests for each of desktop and mobile and once more for the iPhone, 12 migrations, and the numbers of the five studies with their reports.
- **Links:** 691 links in 48 documents, none broken; the external addresses of the README answer.
- **Checked:** 1893 pytest, 292 Vitest, Ruff, ESLint, `tsc` and build.
- **Trial from a clean clone of GitHub** in an empty folder, by "Try it" and nothing else: every command succeeded, 46 s up to the demo; 11 pages opened in Chrome without an error. The one difference: `start.ps1` ran with `-NoBrowser`, and the test opened the pages. The folder is deleted.
- **On GitHub** the diagram of the README and all pictures are shown, 6 in the README and 38 in the tour, and the licence is recognized as MIT.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a7 (2026-12-28). They are not tested by CI and can become stale with the next change of a page. After the merge of `docs/portfolio` three links of the user guide and one of the notation to sections of the README have to go to SETUP, UPGRADE, BACKUP and USER_GUIDE.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Stage B of the active request on `fix/first-loads`, then stage C.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
