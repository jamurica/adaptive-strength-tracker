# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-26

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the review of V0.5b below, then the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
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

- **Stage A: in progress**, the review without changes in the code.

## Active stage: V0.5b · Training profiles, waits for an independent review

Branch `feat/v0.5b-profiles` from `fc12e5d`. Plan: [plans/V0.5.md](plans/V0.5.md), section 9. Rules: DECISIONS 089. The request with stages A, B and C is in the [archive](handoff-archive.md), "Request of 2026-12-26"; A and B are finished and have their own sections there. **No merge, no push and no migration of the working database** before the user asks for it.

| Checkpoint | Commit |
| --- | --- |
| 1 · Plan | `d2e1dc0` |
| 2, 3 · Rules, migration `0009_profiles`, data file, API | `9451803` |
| 4 · Settings, Next workout, Next session | `96581cd` |
| 5 · Replay and sensitivity | `c1d33b3`, `eda4b79` |
| 6 · Documents and screenshots, then the closing checks | `f1ddc12`, `48c5f35` and the last commit of the branch |

**VERIFIED on 2026-12-26:**

- **Hybrid as before.** 63 stored results (proposals, targets, map; 9 dates, 3 sizes), which the code of `fc12e5d` writes again byte for byte. Every API response of `fc12e5d` and of the branch on the same databases (demo 234, temporary copy of the user's database 258): only added fields differ.
- **Backend:** 1321 pytest in five groups at the same time; Ruff check and format; `pip check`; Alembic on a scratch database `upgrade head`, `check`, `downgrade 0008_obliques`, `upgrade head`, `downgrade base`, `upgrade head`; seed 60, then 0.
- **Frontend:** 217 Vitest, ESLint, `tsc`, build. Playwright on desktop and mobile, all 142 cases of the 18 files: 137 passed, 5 skipped, once in five parts with a database each and once in one run as in CI. The iPhone suite was not run; it belongs to CI.
- **Pages:** axe-core on seven states of Settings, Next workout and Next session at 1366 and 390 px: no violation, nothing to scroll sideways, no error in the console.
- **Replay on the demo** ([report](../research/profile-replay.md)): 59 proposals per profile, no broken limit, all equal to the optimum. Values changed by 20% change 8% of the proposals of Hybrid, 3% of Strength, 9% of Hypertrophy and 6% of Maintenance. It ran on a temporary copy of the user's database too, without a broken limit.
- **Found in the closing checks:** a test of the data file from the stage before (`position=1` for the first set) failed about once in 33 runs, on `main` too. The program was right: the changed set could be the only one of its exercise, and then the file was not damaged. The test now always makes two sets share a place. Two cases for an unknown profile in a file were added.

### Checklist for the review

First without changing code.

1. **Hybrid.** `PROFILES[hybrid]` holds nothing; `ast-plan-v2` and `ast-progression-v2` keep the configuration hashes `279b8b5c4489…` and `3f8633a38650…`. Compare `main` and the branch yourself on a copy with values in `.env`, own values and own ranges, not only on the demo. `tests/data/hybrid_results.json` must come from the old code: run `tests/hybrid_results.py` with the code of `fc12e5d`.
2. **Order of the values** (plan 9.2) for each row: a choice for one workout, own, profile, `.env`, default. Both limits of the map come from one place, never one from each. Clear an own value while a profile is active.
3. **The source on Settings** is the true one for each value and range, also with `.env` and with an own value equal to that of the profile.
4. **The lists of exercises** in `planning/profiles.py` against the catalog: is each exercise in the right group; what do own, merged and inactive exercises get?
5. **The preview** is what comes after **Use …**: ranges, next workout, levels of the map, counts. It stores nothing, also when it fails. Look at an empty database and at one with no workout in the last 28 days.
6. **Saved results.** Change the profile with a waiting proposal, an accepted one, saved targets and goals: no stored row changes. Then a new workout, another gym, `profile=current`, a swap and an acceptance under the old profile, and the way back to Hybrid.
7. **Loads after a changed range:** worked out again only when the last session lies outside the new range (the rule of V0.3). Do the texts say the same?
8. **Migration** `0009_profiles` both ways on a copy with settings, and backups of `0008_obliques` with their restore.
9. **Data file:** with a profile, without the column, with an unknown profile in the settings or in a proposal, into an empty database and into one with another profile.
10. **Owner scoping** of `PUT /settings/profile`, `GET /settings/profiles/{name}/preview` and `GET /progression/rep-ranges/in-use`.
11. **Values and sources:** does SOURCES support what the plan, METHODOLOGY and the page say, and is each value called a heuristic? No profile may be called better than another.
12. **Pages** on desktop and mobile with the keyboard: choosing, preview, **Use**, **Keep**, focus afterwards, a failed request in between. Texts in `messages.ts`, USER_GUIDE section 19.
13. **Replay:** run `research/profile_replay.py` again; the report must not change except for the line with the commit. Its checker does not use the code of the planner.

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

- **V0.5b, for the user** (built as described, easy to change before the merge):
  - the values of the profiles are heuristics: 4 sets for Strength and for Hypertrophy, 2 for Maintenance, the ranges and the limits of the map (plan, section 9.1);
  - a proposal that waits for its workout stays on **Next workout** after a change of the profile, with a note and a button for a new one;
  - the profile goes before `.env`, because `.env` stands for the default of the installation;
  - the press behind the neck gets no heavy range in Strength, as a matter of caution without a source;
  - a data file from before V0.5b, without a profile, is still accepted. Files of other versions are refused as before.
- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. The independent review of `feat/v0.5b-profiles` with the checklist above, first without changing code. Then, at the user's request, merge and push together with `fc12e5d`, and check CI with the iPhone job.
2. Only at the user's request: back up the working database, try `0009_profiles` on a copy, then migrate. Until then the shortcut needs `main`: `start.ps1` refuses to start code with a newer migration than the database.
3. After that the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
