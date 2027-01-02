# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2027-01-02

- **Release:** 0.6.0a10 on `main` ([CHANGELOG](../CHANGELOG.md)): the summary of a month and the record of two studies (DECISIONS 122 to 125), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). No stage is going on. The further ones wait for data, each with a condition that can be counted ([short list](PROJECT_STATUS.md#what-waits-for-data), [reasons](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has these jobs beside each other: `code`, `python` in three parts, `research` for the tests of the OpenPowerlifting study (since 2026-12-30), `browser` for desktop and mobile, and `demo` for the online demo (since 2027-01-02); `verify` is their common result, `iphone` stands alone, and `publish` puts the demo online from `main` after all of them. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, and run 58 for `06d6829`, the release 0.6.0a8, succeeded in every job, with the iPhone, and so did run 60 for `f05b3b3`, the release 0.6.0a9, and run 62 for `0d71407`, the OpenPowerlifting study with its own job, run 63 for `141b1df` and run 64 for `be4f1d3`, the trial Ask your data. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0013_cardio` since 2026-12-30, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan, no lighter week and no cardio. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "Review, merge and release of cardio and templates, then the working database"). Change it only at the user's request, after a backup.
- **Branches:** the released work and the [OpenPowerlifting study](../research/openpowerlifting.md) are on `main`. `docs/v0.5-plan-draft` (`5ea1863`, the old draft, never merged) was deleted on GitHub and here on 2027-01-02 at the user's request. The [trial Ask your data](../research/ask-your-data.md) is on `main` as a record; there is no such page and no second trial is planned (DECISIONS 124).

## Environment

- Use the commands in [SETUP.md](SETUP.md) from a normal Windows PowerShell at the repository root. Backend checks use `.\.venv\Scripts\python.exe`.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs`. The ignored `.tools/` directory is not a requirement.
- Check the load of the processor before the iPhone suite; above about 90 % its time limits are exceeded.
- Playwright runs with the installed Chrome: `$env:AST_E2E_BROWSER_CHANNEL='chrome'`.
- Vitest fails with "Cannot read properties of undefined (reading 'config')" when the working directory has a lower-case drive letter (`g:\`), as Git Bash can give. PowerShell uses `G:\` and passes.
- npm 11 warns that the `esbuild` install script is not covered by `allowScripts`. Builds and tests pass.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may warn that it cannot write `.pytest_cache`. Neither affects results.
- `gh` is not installed. CI results are read through the public GitHub API (`/repos/…/actions/runs?head_sha=…`), which allows 60 requests an hour without a sign-in. The page of the run on github.com has no such limit and says the same. The workflow "Verify" runs on pushes to `main` and on pull requests.
- Private results and copies of the user's database stay in `.ast-local/` or in the session's scratchpad. Scratchpad copies are deleted at the end of the stage that made them.

## Active stage

**Preview of a plan over 8 weeks** ([plan](plans/plan-preview.md), DECISIONS 127), on the branch `feat/plan-preview` from `main` (`6f17f99`), since 2027-01-02. Permissions: work on this branch, no merge and no push. The user's database is not changed; one template is tried on a temporary copy.

1. Planner with workouts in memory, `POST /plans/preview`, tests: done, no migration. The whole suite in six parts at once: 2,253 passed, 6 skipped and 2 failed (a count of endpoints and a wrong key in a new test), both corrected and run again. Demo plan with four workouts a week: about 1.2 s; with an artificial history of 444 workouts about 2.5 s, above the limit of 2 s.
2. Panel in My plan, print, online demo: going on.
3. USER_GUIDE, local Polish guides, screenshots, full verification, copy of the user's database, checklist for the review: open.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `main` with the summary of a month (2026-12-30). They are not tested by CI and can become stale with the next change of a page.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.
- **The online demo is published at every push to `main`,** after all jobs of "Verify" (DECISIONS 126). A new page or list gets into it by itself; a new POST that only computes must be named in `computingPaths` ([ARCHITECTURE](ARCHITECTURE.md#online-demo)). Without the iPhone here, check narrow screens in Chrome at 320 to 412 px before a push.
- **Newer major versions that were left** (2027-01-02): TypeScript 7, because `typescript-eslint` takes versions below 6.1 only; Vite 8 with its React plugin 6, Vitest 5 and `lucide-react` 1, because each is a change of its own and none has a known fault. `npm audit` names nothing.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. The release with the online demo, when the user asks for it.
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
