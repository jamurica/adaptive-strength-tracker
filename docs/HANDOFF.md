# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-29

- **Release:** 0.6.0a7 on `main` ([CHANGELOG](../CHANGELOG.md)): the rules corrected after a simulated year (DECISIONS 107 to 112), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). One finished branch waits for a decision of the user (below). The further stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, succeeded in every job. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
- **Branches:** `fix/first-loads` is local only. `main` is ahead of `origin/main` (`7f819ed`) by commits that change only documents; they wait for the user's word to push. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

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

## Waiting for the user · the branch `fix/first-loads`

Two corrected rules, `ast-progression-v5` and `ast-own-plan-v4`, are finished, reviewed and corrected on the **local** branch `fix/first-loads`. It is **not merged and not pushed:** the review found a P1, and the user's condition for that case was "do not merge, describe it". The P1 is corrected ([archive](handoff-archive.md), "Stage B, as it ended"). `main` has the rules of 0.6.0a7.

**Decisions for the user:**

1. **Merge it?** Then: `git switch main`, `git merge --ff-only fix/first-loads`, the version 0.6.0a8 (`backend/ast_app/__init__.py`, `pyproject.toml`, `frontend/package.json` and its lock file, TOUR, USER_GUIDE, UPGRADE, PROJECT_STATUS, ROADMAP, a line in DECISIONS, "Unreleased" in the CHANGELOG), the local Polish guides, push, CI with the iPhone, and delete the branch. No migration. Besides the P1 one limit that was written before the change is broken to the letter: 154 standstills in the simulated year instead of 151 (`research/first-loads.md` on the branch). It looks like chance.
2. **What is a break for a line that begins from an earlier day?** On the branch it counts from that day: after a light day 40 days ago the light line starts about 10% lighter, although the exercise was heavy every week. The other reading of "a break works as before" counts from the last day with the exercise, and the line would go on with its old load. The first is more careful, and it is how a line with sessions of its own works.
3. **The end at 20 repetitions,** and the price of the first rule: the load rises later than before.
4. **What never waits:** a load per side and added weight without a body mass, because nobody knows how much heavier the next one is.
5. **A workout of the other module** may begin a line when its repetitions fit only this line.

**Found on the way, older than the branch and not changed:**

- A load that is worked out again can lose one step to a rounding error: a single 80 kg × 10 in a plan with 8–12 gives 77.5 kg and not 80 kg. The same happens with 40, 87.5 and 95 kg.
- After a session with 0 repetitions in every set the page says "Too many repetitions for an estimate".
- The page of an own plan can name the wrong day for a discomfort: it takes the last workout with the exercise and not the one of the line.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `main` (2026-12-29), their links too. They are not tested by CI and can become stale with the next change of a page. `rules-first-loads.pl.md` beside them has the two passages for the rules of `fix/first-loads`; they belong into the user guide after a merge.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. The user decides about `fix/first-loads` (above).
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
