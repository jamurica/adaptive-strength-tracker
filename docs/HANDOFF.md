# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** 0.6.0a1 on `main`: V0.6a, the workout screen ([plans/V0.6.md](plans/V0.6.md), section 14; DECISIONS 073, 074, 076), after an independent review. No migration since 0.5.0a1.
- **On `main` too:** checkpoint 1 of V0.6c, hosted mode as a setting that cannot be started without a sign-in (section 15, DECISIONS 075).
- **Waiting for review:** V0.6b, the backup in a second place, 0.6.0a2 on `feat/v0.6b-offsite-backup` (local only). No migration.
- **Next:** the sign-in of V0.6c. V0.5b follows V0.6.
- **CI:** "Verify" run 26 for `640745c` (V0.6a) on `main` succeeded: `verify` in 6 min 18 s and `iphone` in 3 min 18 s, side by side, as long as before WebKit. Run 27 for `f6676d6` (hosted mode, checkpoint 1) succeeded too, both jobs.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage

**Change of course, third unattended session (user request, 2026-12-25).** AST stays an application for the PC: before a workout the user looks up what to do, after it they enter the results. Phone, server, sign-in and accounts are postponed, not removed. Rules: English in the repository, no private data and no private paths, no accounts and no paid services, no work on the sign-in. Commit and update this file after each stage. When the limit is near, write the full content of the remaining stages here and stop. Final report: findings, hashes, tests, CI, state of the backup, decisions.

| Stage | Content | State |
| --- | --- | --- |
| A | Independent review of V0.6b. In particular: a damaged or incomplete copy, no space, a folder that is not available, deleting old copies (never the only good one), a restore that never overwrites an existing database, no keys and no data in logs. Fix P1, P2 and unambiguous P3 with tests. If the full verification passes: merge into `main`, push, delete the merged branch, check CI | Findings below, fixes next |
| B | Only after a successful stage A: switch the second copy on for the user, on another local disk than the database, because they have no cloud disk. Check with `Get-Partition` and `Get-Disk` that the two disks are different and report it (if they are one disk, still switch it on and say clearly that it does not protect against a disk failure). Folder `AST-Backups` in the user's profile, created, and `AST_BACKUP_FOLDER` added to `.env` without a change of other entries. Run `copy`, then `restore` to a temporary file, compare the numbers of rows with the user's database, delete the temporary file. Add a new scheduled task, every day at 20:30, started later when missed; run it once and check the result 0. The present weekly task is not changed | Not started |
| C | Documentation on `main`: the rest of V0.6c, V0.6d and V0.6e as "postponed by the user" in ROADMAP, PROJECT_SPEC, PROJECT_STATUS, DECISIONS and V0.6.md. New order: an audit of convenience on the PC, additions on the PC, V0.5b, then the stages that wait for data. README and USER_GUIDE describe the main flow: the proposal before the workout, the notebook import or quick entry after it. **Train** stays as an option, hosted mode on `main` stays switched off. Verification, commit, push, CI | Not started |

### V0.6b: independent review, findings (2026-12-25, before any fix)

Each finding was shown on the unchanged script by a test with synthetic data. No P1: nothing found loses the working database or the only good copy.

| # | Level | Finding |
| --- | --- | --- |
| B1 | P2 | **A copy of another database becomes the newest one.** With the demo running in the same terminal (`AST_DATABASE_URL`) or with `--database`, `copy` stores the demo among the real copies, and the next `restore` returns the demo. With as many workouts as the real log it also lets the real old copies be deleted. The guard only compares numbers |
| B2 | P2 | **Half a file after a restore without space.** When the disk is full in the middle, the cut file keeps the name of a database |
| B3 | P2 | **A restore next to leftovers of another database.** A file `…-journal` or `…-wal` with the name of the new file would be applied to it by SQLite and damage it |
| B4 | P2 | **The scheduled task can fail in silence.** An unexpected error, an answer of the storage that breaks off, or a date that cannot be read ends without a message, and `pythonw.exe` shows nothing. The raw text of such an error could hold a value of the database or a header of a request |
| B5 | P3 | A damaged working database or a full temporary folder is reported without saying which file it is about, and without "THE BACKUP FAILED" |
| B6 | P3 | When a bad copy cannot be removed, the reason of the failure is lost. When old copies cannot be deleted, the message does not say that the new one is good |
| B7 | P3 | "No space" is shown as a system error, and the `.partial` file of an interrupted copy (power cut) stays forever |

**Checked and in order:** a damaged, cut or empty copy is refused by the check and its file removed; a missing folder is an error and is not created; copies are deleted only after the new one was read back and checked, only by the script's own names, and not with a wrong clock or far fewer workouts; a restore refuses an existing file and the working database; no message holds the secret; a changed name in the list of the storage cannot leave the folder of the copies.

### Stage C · V0.6b, a backup in a second place (0.6.0a2): results

Built from `main` (`f6676d6`). Plan: [V0.6.md](plans/V0.6.md), section 16. Agent's choices: DECISIONS 077. The steps for the user: [USER_GUIDE.md](USER_GUIDE.md#keep-a-copy-in-a-second-place). The user's scheduled task, `.env` and database were not touched, and no account was opened.

VERIFIED on 2026-12-24, on the final code:

| Check | Result |
| --- | --- |
| pytest, 5 parallel groups | 1118 passed, 51 of them in `tests/test_offsite_backup.py` |
| Ruff check and format, `pip check`, ESLint, `tsc`, build, Vitest | clean, 175 passed |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| Playwright, whole suite | desktop 42 passed; mobile 39 passed and 3 skipped; iPhone in WebKit 40 passed and 2 skipped |
| Signatures against the two examples that Amazon publishes | equal |
| The commands on the demo database: `copy` to a folder and to the stand-in, `list`, `restore`, a wrong secret, a missing folder | as described, exit codes 0 and 1 |
| The command of the scheduled task with `pythonw.exe`, without `--window` | exit code 0 |
| The objects of the scheduled task built in memory, not registered | accepted by PowerShell |
| 21 deliberate faults in copies | each fails a test |

**Not checked:** real storage (Cloudflare R2, Backblaze B2), because it needs an account; a folder that a cloud program synchronizes; the window of `--window` on the screen; a registered task.

**To review:** set a folder in `.env`, run `copy` and `restore` (guide, section 17), then paste the commands of the task.

**Consequences of `ast-plan-v2` for the user to know:** a workout of 4 or fewer exercises has no calf raise unless another place is empty, as with abdominals. A workout dated before the day a proposal was saved is never compared with it.

## Environment

- Use the commands in README.md from a normal Windows PowerShell at the repository root. Backend checks use `.\.venv\Scripts\python.exe`.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs`. The ignored `.tools/` directory is not a requirement.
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

- **Two notes from the V0.4 final control, for the user:**
  - the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording;
  - the path of the backup folder appears in backup commands since V0.3.1.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, built in V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V0.6b, for the user** (DECISIONS 077): which second place (a folder is enough to start); every week or every day (the commands have both); copies without encryption, so the company that keeps them can read them.
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

The user reviews V0.6b. Then, at the user's request: fast-forward it into `main`, push, delete the branch and check CI. After that: the sign-in of V0.6c. It needs no account at a host; the prices and the free plan of Fly.io are read again before anything that does.
