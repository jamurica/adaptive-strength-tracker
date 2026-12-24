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

**V0.6, second unattended session (user request, 2026-12-24).** Rules: English in the repository, no private data, the working database is not changed, no accounts and no paid services. Commit and update this file after each stage. When the limit is near, write the full content of the remaining stages here and stop. Final report to the user: review findings, hashes, tests, CI, decisions.

| Stage | Content | State |
| --- | --- | --- |
| A | Independent review of V0.6a, first without changes in the code. In particular: lost or doubled sets (reload, closed tab, two tabs, no connection, sending again, full or cleared browser storage), version conflicts, editing the same workout in the full form, a change of the day during a workout, agreement with the proposal and its outcome, conventions (bodyweight, assistance, dumbbells). Findings go here first; then fix P1, P2 and unambiguous P3 with tests. The user's decisions: (1) the RIR button "4+" becomes "4", higher values by halves up to 10; (2) on a narrow screen the main button of the dashboard is **Log set by set**, on a wide one nothing changes; (3) leaving out exercises without a set, note or rating when finishing is accepted; (4) the iPhone is the main phone: WebKit tests stay in the suite and in CI if the CI time stays reasonable, Android stays in the tests, one web application for both and no native versions. Full verification. If it passes with no open P1 or P2: merge into `main`, push, delete the branch, check CI | Done, merged into `main` and pushed |
| B | The same for `feat/v0.6c-hosted-mode` after moving it onto the new `main`. In particular: can AST really not be exposed without a sign-in, headers, host name, client address behind a proxy, size limits, no API documentation and no error details, local mode unchanged. Merge on the same conditions | Done, merged into `main` and pushed |
| C | V0.6b · Backup in a second place, `feat/v0.6b-offsite-backup` from `main`. Add the exact plan to V0.6.md and build without waiting, only what needs no account: a copy to any chosen folder (another disk or a folder synchronized with a cloud) as the simplest variant, and S3-compatible storage as the second, tested locally against a stand-in; one command that restores the newest copy to a new file and checks integrity, foreign keys, schema version, row counts and the age of the newest entry; deleting copies older than 30 days but never the only good one; a clear error when a copy fails; no keys and no private paths in the repository; step-by-step instructions for the user. The user's scheduled task is not changed: prepare commands to paste. Full verification, no merge and no push | Done on `feat/v0.6b-offsite-backup`, not merged, not pushed. Results below |

### Stage A: done

The findings (R1 to R14, all fixed), the results and the review checklist are in the [archive](handoff-archive.md), "V0.6a · Workout screen: built, reviewed and fixed". Choices: DECISIONS 074 and 076.

**Known limits of V0.6a:** a reload without a connection cannot load the page before V0.6c (the sets stay); the screen is reachable only on the PC; clearing the site data of a closed browser deletes a workout that was not sent; muscular failure and notes on single sets are entered in the full form. WebKit on Windows is not Safari on a phone; the trial on real phones is in V0.6c.

### Stage B: done

The findings (H1 to H6, no P1; all fixed) and the results are in the [archive](handoff-archive.md), "V0.6c, checkpoint 1 · Hosted mode". Choices: DECISIONS 075. **Hosted mode cannot be started yet**, because AST has no sign-in.

**Known limits:** a tunnel that passes raw connections on and adds no header looks like a program on this computer, so do not run one to a local AST. The trace of an unexpected error can hold a value of a request.

**Next checkpoints of V0.6c**, not started: sign-in, sessions and the first administrator; limits on requests, sizes and time; the container; Fly.io after its prices and free plan are read again (fallback Mikrus with the same container); the PWA; the trial on real phones with synthetic data; then the move of the user's data.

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
