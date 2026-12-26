# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-26

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the active request below, then the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 35 for `e4f0ff2` on `main` (stage A): **both jobs succeeded**, `verify` in 11 min 47 s and `iphone` in 4 min 17 s.
- **Working database** `.ast-local/ast.sqlite3`: at `0008_obliques` with 60 catalog exercises since 2026-12-26, no goals and no saved proposal. A backup from before the migration and a second copy from after it are checked. Migrate it only at the user's request, after a backup.
- **Local only:** `main` is one commit ahead of `origin/main` (`fc12e5d`, documents of the migration of the working database), and `feat/v0.5b-profiles` stands on it. Neither is pushed.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active request

**User request, 2026-12-26 (second one of the day), unattended: stages A, B and C, in this order.** Decisions of the user after the last stage:

- the values of the profiles are accepted as heuristics; **Hybrid** stays the default and is the profile the user trains with;
- a waiting proposal stays after a change of the profile, with a note and a button for a new one;
- order: the user's settings, the profile, `.env`, the defaults;
- the press behind the neck stays without a heavy range; it is written down as a choice of caution, without a source;
- data files from before V0.5b, without a profile, are accepted and get Hybrid.

**Rules for all stages:** repository in English, no private data and no private paths. The user's database changes only in stage B; everything else runs on demo data or on a temporary copy that is deleted at the end. The iPhone suite runs in CI only. A commit and this file after each stage. When the limit comes near: write the full text of the remaining stages here and stop.

**Stage A: independent review of `feat/v0.5b-profiles`** with the checklist below, first without changing code. In particular:

- Hybrid gives the same results as `main` on the demo and on a copy of the user's database;
- the order of the values, and whether Settings shows the true source of each one;
- a change of the profile there and back loses nothing: ranges, goals, proposals, the comparison with the workout;
- a changed repetition range gives no sudden jump of the load, above all in Strength;
- export, import and restore of a backup with a profile and without one, the migration in both directions.

Fix P1, P2 and clear P3 with tests. Also correct the number 141 to 131 in the documents. Full verification, merge to `main` together with the local commit `fc12e5d`, push, delete the merged branch, check CI with the iPhone job.

**Stage B: the user's database**, only after a successful stage A and a green CI:

- make sure AST is stopped; if it runs, do not close it by force, skip stage B;
- make a backup, check it, and try the migration on a separate copy;
- if everything agrees, migrate the user's database to `0009_profiles`, profile Hybrid; compare the results before and after. Workouts added since the last migration are not a disagreement;
- make a second copy on `C:` in the new version and check its restore into a temporary file;
- start AST with the shortcut, check the dashboard and close it.

At any disagreement leave the database unchanged or put the backup back, and describe it in the report.

**Stage C: closing the version**, no new features:

- a new version number and a CHANGELOG that covers everything since 0.6.0a2;
- README, USER_GUIDE, ROADMAP, PROJECT_STATUS and this file agree with the program; screenshots from the demo;
- update the local Polish guides in `.ast-local/` (`USER_GUIDE.pl.md`, `NOTEBOOK_NOTATION.pl.md`): the current names of the buttons, the desktop shortcut, Settings, profiles, export. They stay out of the repository;
- ROADMAP says what waits for data and the concrete condition for each start, such as a number of workouts with RIR.

Verification, commit, push, CI.

**At the end** go back to `main`. The report: findings, hashes, tests, CI, the state of the user's database and its copies, decisions for the user.

### Progress

- **Stage A: review and fixes done**, 1 P2 and 2 P3, no P1 ([archive](handoff-archive.md), "Review of the training profiles"; DECISIONS 090). Merge, push and CI: next.
- **Stage B:** not started.
- **Stage C:** not started.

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

- **V0.5b, a load after the return to Hybrid.** Hybrid keeps the rule of V0.3, so after sets of many repetitions in Hypertrophy the first load in Hybrid can rise by more than 5% (100 kg × 10 gives 107.5 kg for 5–8). A limit there would change the results of Hybrid and needs `ast-progression-v3`.
- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Stage A: merge `feat/v0.5b-profiles` into `main`, push, delete the branch, check CI with the iPhone job.
2. Stage B, then stage C, as written above. Until stage B is done the shortcut does not start: `start.ps1` refuses a database with an older migration than the code.
