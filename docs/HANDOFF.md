# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-25

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the audit of convenience on the PC, then the additions chosen from it, V0.5b and the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 29 for `76e448d` (stage C) on `main` succeeded, both jobs (`verify` in 8 min 39 s, `iphone` in 3 min 22 s beside it). Run 28 for `f26d2c6` (V0.6b) succeeded too.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active stage

**Change of course, third unattended session (user request, 2026-12-25).** AST stays an application for the PC: before a workout the user looks up what to do, after it they enter the results. Phone, server, sign-in and accounts are postponed, not removed. Rules: English in the repository, no private data and no private paths, no accounts and no paid services, no work on the sign-in. Commit and update this file after each stage. When the limit is near, write the full content of the remaining stages here and stop. Final report: findings, hashes, tests, CI, state of the backup, decisions.

| Stage | Content | State |
| --- | --- | --- |
| A | Independent review of V0.6b. In particular: a damaged or incomplete copy, no space, a folder that is not available, deleting old copies (never the only good one), a restore that never overwrites an existing database, no keys and no data in logs. Fix P1, P2 and unambiguous P3 with tests. If the full verification passes: merge into `main`, push, delete the merged branch, check CI | Done, merged into `main` and pushed |
| B | Only after a successful stage A: switch the second copy on for the user, on another local disk than the database, because they have no cloud disk. Check with `Get-Partition` and `Get-Disk` that the two disks are different and report it (if they are one disk, still switch it on and say clearly that it does not protect against a disk failure). Folder `AST-Backups` in the user's profile, created, and `AST_BACKUP_FOLDER` added to `.env` without a change of other entries. Run `copy`, then `restore` to a temporary file, compare the numbers of rows with the user's database, delete the temporary file. Add a new scheduled task, every day at 20:30, started later when missed; run it once and check the result 0. The present weekly task is not changed | Done. Results in the archive, "Second copy on the user's computer" |
| C | Documentation on `main`: the rest of V0.6c, V0.6d and V0.6e as "postponed by the user" in ROADMAP, PROJECT_SPEC, PROJECT_STATUS, DECISIONS and V0.6.md. New order: an audit of convenience on the PC, additions on the PC, V0.5b, then the stages that wait for data. README and USER_GUIDE describe the main flow: the proposal before the workout, the notebook import or quick entry after it. **Train** stays as an option, hosted mode on `main` stays switched off. Verification, commit, push, CI | Done, results below |

### Stage A: done

The findings (B1 to B7, no P1; all fixed) and the results are in the [archive](handoff-archive.md), "V0.6b · Backup in a second place". Choices: DECISIONS 077.

**Known limits:** the copy is read back through Windows, which may answer from its memory and not from the disk. Copies are not encrypted. Real storage compatible with S3 was not tried, because it needs an account.

### Stage C: the new course in the documentation (2026-12-25)

Changed: ROADMAP (new order, section "Postponed by the user"), PROJECT_SPEC, PROJECT_STATUS, DECISIONS 078, ARCHITECTURE, both plans, README ("How it is used") and USER_GUIDE ("The usual way: before and after a workout"). No application code changed.

No test covered the usual way from one end to the other, so `tests/test_planning_api.py` has a new one: an accepted proposal, pasted notes, the outcome of the proposal, and a new proposal that takes the workout into account.

| Check | Result (VERIFIED 2026-12-25) |
| --- | --- |
| pytest, five groups at the same time | 1138 passed |
| Ruff, `pip check`, ESLint, type check and build, Vitest | clean; 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0) | clean |
| Playwright, desktop and mobile | 42 passed; 39 passed and 3 skipped |
| Playwright, iPhone in WebKit | 40 passed and 2 skipped, on the fourth attempt, see below |
| Links in the documents | 284, none broken |

**The iPhone suite depends on a free processor.** Three earlier runs each lost 1 to 4 tests, mostly other ones each time, all by a time limit. Other work on the PC kept the processor at 92 % then. The same suite passed in 2.7 minutes instead of 5 to 8 when the load had fallen below 55 %. The application code is the one of `f26d2c6`, which passed here and in CI. The tooltip test of the muscle map needs the pointer to cross a gap in 300 ms; it passed 16 of 16 repetitions. No test was changed.

**Consequences of `ast-plan-v2` for the user to know:** a workout of 4 or fewer exercises has no calf raise unless another place is empty, as with abdominals. A workout dated before the day a proposal was saved is never compared with it.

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
- **Remembered notebook names** cannot be listed or removed in the interface, and personal aliases, saved targets, repetition ranges and goals are not in the CSV export (ROADMAP, "Out of scope").
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation) are not tested and can become stale.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

At the user's request: the audit of convenience on the PC. Walk through the usual way with synthetic data, from the proposal before a workout to the notebook import and quick entry after it. List what costs time, clicks or attention, with a level and a proposal for each point. No code before the user chooses.
