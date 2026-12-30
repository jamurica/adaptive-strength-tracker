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

User request of 2026-12-30 (night), without supervision. Permissions: merge and push of stages A and B, and the removal of `.ast-local/ask-your-data` and nothing else there. The working database is not changed. No new features; larger remarks are written here and in the report.

**A · The trial Ask your data goes to `main` as a record.** User decision: no page Ask and no second trial is planned; ROADMAP only says what one would need (new test questions, the same limit).

- Checked: no model, log, own data, question about own training or path of this computer in any of the four commits; versions, licences and checksums stand in the report. AST loads nothing of it and gets no dependency.
- The rules gave the same 120 outcomes and answers again on a newly made demo. Found: with `core.autocrlf` Git gave the questions other line endings on Windows, so their published checksum did not agree. `.gitattributes` keeps them; the committed files were right.
- One row in the table of the README, and its numbers of tests. Then verification, merge, push, branch deleted, CI with the iPhone, and the folder removed.

**B · Release 0.6.0a10,** branch `release/0.6.0a10` from the new `main`.

- One known fault: after a change of the month with the keyboard the focus stays on the button that was used, and goes to its neighbour when there is no further month. A test in Playwright.
- A fresh installation: a clean clone in a temporary folder, only by README and SETUP, the demo, the main pages. Corrections of the guides. The folder is removed.
- Version, CHANGELOG, UPGRADE (no migration), PROJECT_STATUS, ROADMAP and HANDOFF: no stage marked as going on, and what waits for how much data.
- AST on a temporary copy of the user's database: the summary of December and Next workout. The copy is removed.
- Full verification, merge, push, branch deleted, CI with the iPhone. End on a clean `main`.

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

1. The active stage: A, then B.
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
