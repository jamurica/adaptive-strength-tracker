# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-30

- **Release:** 0.6.0a8 on `main` ([CHANGELOG](../CHANGELOG.md)): the first loads and very large steps (DECISIONS 113 to 116), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). The further stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, and run 58 for `06d6829`, the release 0.6.0a8, succeeded in every job, with the iPhone. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
- **Branches:** `main` = `origin/main` = `7e949cf`, pushed on 2026-12-30 with the permission in the request. The work goes on in the local branch `feat/cardio-and-templates`, which is **neither merged nor pushed** without a new permission. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged).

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

## Active stage · cardio and plan templates (from 2026-12-30)

User request, without supervision, by the standing rules of AGENTS.md. Everything after stage A stays on `feat/cardio-and-templates`, without merge or push. The user's database is not changed. A commit after each stage, a check list for the review here.

**Stage A, tidying up. Done.** `7e949cf` is pushed. The 18 folders `ast-year-*` and the four worktrees of the interrupted session are deleted, after checking that no process used them, that the worktrees had no changes, and that every commit in their reflogs is on `main`.

**Stage B, two rare cases of the rules.** Its own commit, tests, a new version of the rules. Outside the two cases no result may change.
- The lightest load of an equipment list always counts as the next one when a lighter one is used: after 9 kg with a list from 10 kg on, 10 kg and not 15.
- After two sessions of nothing but zeros the target is one available step lighter, with a clear reason. When there is no lighter one, the page says so.

**Stage C, cardio.** First a short plan in `docs/plans/`.
- An entry: date, kind (pool, run, treadmill, bike, elliptical, other), time, distance, note. Time or distance is enough. AST works out the pace: min/100 m in the pool, min/km for a run, km/h on a bike.
- A day with only cardio is valid, and cardio can be on the day of a strength workout.
- The import reads lines that it skips today, such as "Basen 600m x25 min", "Basen 200m 10 min" and "Bieżnia 1.2 km 5:20 min", in Polish and English. The preview shows the time, distance and pace that were read. "5:20 min" is the whole time; a pace only with "/km" or "/100m". What cannot be read without doubt is asked. The strength entries of the same notes do not change at all.
- Importing the same notes again doubles no cardio, and for days that are already in the database it can add only the cardio without touching the strength workout.
- A page Cardio: list, weekly time and distance in a chart, the longest and the fastest entry of each kind. The dashboard shows them in the activity.
- Cardio has no effect on loads, proposals, breaks, the plan, the muscle map, strength records and the data conditions. Prove it by comparing the results before and after adding cardio.
- A migration in both directions, the full export and import, copies, owner scoping.

**Stage D, ready plans to start from.**
- On My plan five simple templates that fill the form and save nothing: full body 2x (A, B), full body 3x (A, B, C), upper/lower 4x, push/pull/legs 3x, a short workout of 30 to 40 minutes.
- Mostly muscles, exact exercises only where they are needed. The user's exercises go first by the present rules. An own layout and own texts, no copy of a known programme.
- Before choosing, the modules, the number of sets and whom it is for are visible. Each is described as a heuristic, and the present hints for a plan work on it at once.
- A template never replaces an unsaved form or an existing plan without asking.

**At the end:** USER_GUIDE, the notation, the local Polish guides, screenshots of the demo, the full verification with Playwright. Report: hashes, tests, screenshots, how the three cardio examples are read, how many of the user's targets change, decisions for the user.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a8 (2026-12-29), their links too. They are not tested by CI and can become stale with the next change of a page.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **The lightest load of a list** (review 5 of the first loads): with a list from 10 kg on and a used load of 9 kg the next load is 15 kg, because 10 kg is less than one smallest step away. Should the lightest load of a list always count as the next one? Very rare, older than 0.6.0a8.
- **After two sessions of nothing but zeros there is no target** (review 4). Should AST propose a lighter load there?
- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
