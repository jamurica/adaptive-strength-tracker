# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-26

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the active request below, then the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 35 for `e4f0ff2` on `main` (stage A): **both jobs succeeded**, `verify` in 11 min 47 s and `iphone` in 4 min 17 s.
- **Working database** `.ast-local/ast.sqlite3`: at `0008_obliques` with 60 catalog exercises since 2026-12-26, no goals and no saved proposal. A backup from before the migration and a second copy from after it are checked. Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active request

**User request, 2026-12-26, unattended: stages A, B and C, in this order.** Decisions of the user after the last stage:

- **obliques** stay without a share in the proposals;
- **a draft opened again** shows the gym of its equipment and may suggest from it, but the question about equipment stops finishing only when the user chose the gym in this opening of the form.

**Rules for all stages:** repository in English, no private data and no private paths. The user's database changes only in stage B; everything else runs on demo data or on a temporary copy that is deleted at the end. The iPhone suite runs in CI only. A commit and this file after each stage. When the limit comes near: write the full text of the remaining stages here and stop.

**Stage A: independent review of `feat/pc-completions`** with the checklist below, first without changing code. In particular:

- export and import: nothing is lost, doubled or overwritten; a damaged, foreign or older file is refused as a whole with a clear message; an import into a database that is not empty;
- Settings: the defaults give the same results as before, wrong values are refused, and it is clear what wins: the setting, the environment variable or the default;
- remembered names: a change or removal does not change saved workouts;
- the migrations in both directions, the obliques, and backups with their restore.

Also build the decision about the draft. Fix P1, P2 and clear P3 with tests. Full verification, merge to `main`, push, delete the merged branch, check CI with the iPhone job.

**Stage B: the user's database**, only after a successful stage A and a green CI:

- make sure AST is stopped; if it runs, do not close it by force, skip stage B;
- make a backup, check it, and try the migration on a separate copy;
- if the row counts, records, goals and proposals agree, migrate the user's database and add the three new catalog exercises; check the integrity and compare the results before and after;
- make a second copy in the new version on the other disk (the `.env` target) and check its restore into a temporary file;
- start AST with the shortcut, check the dashboard and close it.

At any disagreement leave the database unchanged or put the backup back, and describe it in the report.

**Stage C: V0.5b · Training profiles**, branch `feat/v0.5b-profiles` from the new `main`. Read [plans/V0.5.md](plans/V0.5.md). First add the exact plan, then implement without waiting, a commit after each checkpoint:

- profiles Hybrid (default), Strength, Hypertrophy and Maintenance as versioned parameter sets: region weights, default repetition ranges and number of sets, limits of the muscle map;
- Hybrid gives exactly the results of today (a regression test: proposals, targets, map);
- precedence: the user's settings and ranges, then the profile, then the defaults. Settings shows where each value comes from;
- a change of the profile changes no saved proposal and no saved target. Before saving, show what will change;
- the values are described as heuristics, with sources in SOURCES where they exist;
- migration in both directions, owner scoping, replay and sensitivity for each profile, also on a temporary copy of the user's database, tests, demo screenshots, USER_GUIDE.

Full verification with the whole Playwright suite. No merge and no push, the user's database is not migrated; a checklist for the review here.

**At the end** go back to `main`, so that the shortcut works with the user's database. The report: findings, hashes, tests, CI, the state of the user's database and its copies, an example workout of each profile on demo data, decisions for the user.

### Progress

- **Stage A: done.** The review found no P1, 6 P2 and 5 P3; all are fixed with tests except one P3 (the source of each value on Settings), which belongs to stage C. On `main` and pushed. [Archive](handoff-archive.md), "Review of the completions"; DECISIONS 088.
- **Stage B: done.** The user's database is at `0008_obliques` with the three new exercises. [Archive](handoff-archive.md), "The user's database at `0008_obliques`". This commit is on the local `main` only.
- **Stage C: in progress**, on `feat/v0.5b-profiles` from `fc12e5d`. Plan: [plans/V0.5.md](plans/V0.5.md), section 9.
  - Checkpoint 1, the plan: done, `d2e1dc0`.
  - Checkpoints 2 and 3, rules, migration `0009_profiles`, data file and API: done in one commit. VERIFIED: 1,312 pytest cases (two of them corrected and run again); Ruff; the 63 stored results of Hybrid, which the code of `fc12e5d` writes again byte for byte; every response of `fc12e5d` and of the branch on the same databases (demo 234, temporary copy of the user's database 258): only added fields differ.
  - Checkpoint 4, Settings, Next workout and Next session: done. VERIFIED: 217 Vitest cases, ESLint, tsc; `settings.spec.ts` and `next-workout.spec.ts` on desktop and mobile, 26 passed; axe-core and sideways scrolling on seven states of the three pages at 1366 and 390 px, no violation.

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

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation) are not tested and can become stale.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Stage C as written above: checkpoints 2 to 6 of section 9.7 in [plans/V0.5.md](plans/V0.5.md).
2. At the end go back to `main`: the shortcut and `start.ps1` refuse to start code with a newer migration than the database.
