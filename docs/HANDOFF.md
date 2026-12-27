# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a4 on `main` ([CHANGELOG](../CHANGELOG.md)): stage 1 of the [own training plan](plans/own-plan.md) (DECISIONS 093, 094), readiness in the notes, and the count of the data for the next stages (DECISIONS 092). Migration `0010_own_plans` since 0.6.0a3.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** stage 2 of the own training plan, at once: the user decided on 2026-12-27 not to wait for a month of use (DECISIONS 095). The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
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

## Active stage

None. The review, the merge, the migration of the working database and release 0.6.0a4 are finished ([archive](handoff-archive.md), "Review, merge and release of the own plan").

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a4 (2026-12-27). They are not tested by CI and can become stale with the next change of a page.
- **Two workouts on one day after a proposal that AST chose** (not from a plan): which of them is compared with the proposal is decided by chance, as before the plans. Found in the review of 2026-12-27; the fix for modules was not extended, so that results without a plan stay the same.

## Open decisions

- **From the review of the own plan, for the user:**
  - A line with a muscle counts an exercise that another module names only beside something else of its own module (DECISIONS 094). This limit was worked out in the review.
  - Two workouts on one day after a proposal that AST chose itself: give them the same order by time of entry as modules have? It would change results without a plan (see "Open issues").
- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Stage 2 of the [own training plan](plans/own-plan.md), section 9, at the user's request: steps to a target load, whether the pace is enough, hints for the plan. First the count of the data that is there and the checks, then the code, on a branch of its own.
2. `target` is stored already and changes nothing yet; the page and the guide say so. Both sentences change with stage 2.
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
