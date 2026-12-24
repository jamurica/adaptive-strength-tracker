# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** 0.6.0a1 on `main`: V0.6a, the workout screen ([plans/V0.6.md](plans/V0.6.md), section 14; DECISIONS 073, 074, 076), after an independent review. No migration since 0.5.0a1.
- **Next:** the network part of V0.6c (`feat/v0.6c-hosted-mode`), then V0.6b, the backup in a second place. V0.5b follows V0.6.
- **CI:** "Verify" run 25 for `b325f88` (0.5.0a2 and the V0.6 plan) on `main` succeeded (2026-12-24).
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
| A | Independent review of V0.6a, first without changes in the code. In particular: lost or doubled sets (reload, closed tab, two tabs, no connection, sending again, full or cleared browser storage), version conflicts, editing the same workout in the full form, a change of the day during a workout, agreement with the proposal and its outcome, conventions (bodyweight, assistance, dumbbells). Findings go here first; then fix P1, P2 and unambiguous P3 with tests. The user's decisions: (1) the RIR button "4+" becomes "4", higher values by halves up to 10; (2) on a narrow screen the main button of the dashboard is **Log set by set**, on a wide one nothing changes; (3) leaving out exercises without a set, note or rating when finishing is accepted; (4) the iPhone is the main phone: WebKit tests stay in the suite and in CI if the CI time stays reasonable, Android stays in the tests, one web application for both and no native versions. Full verification. If it passes with no open P1 or P2: merge into `main`, push, delete the branch, check CI | Done, merged into `main` and pushed. CI: see below |
| B | The same for `feat/v0.6c-hosted-mode` after moving it onto the new `main`. In particular: can AST really not be exposed without a sign-in, headers, host name, client address behind a proxy, size limits, no API documentation and no error details, local mode unchanged. Merge on the same conditions | Moved onto `main`, reviewed; findings below. Fixes next |
| C | V0.6b · Backup in a second place, `feat/v0.6b-offsite-backup` from `main`. Add the exact plan to V0.6.md and build without waiting, only what needs no account: a copy to any chosen folder (another disk or a folder synchronized with a cloud) as the simplest variant, and S3-compatible storage as the second, tested locally against a stand-in; one command that restores the newest copy to a new file and checks integrity, foreign keys, schema version, row counts and the age of the newest entry; deleting copies older than 30 days but never the only good one; a clear error when a copy fails; no keys and no private paths in the repository; step-by-step instructions for the user. The user's scheduled task is not changed: prepare commands to paste. Full verification, no merge and no push | Not started |

### Stage A: done

The findings (R1 to R14, all fixed), the results and the review checklist are in the [archive](handoff-archive.md), "V0.6a · Workout screen: built, reviewed and fixed". Choices: DECISIONS 074 and 076.

**Known limits of V0.6a:** a reload without a connection cannot load the page before V0.6c (the sets stay); the screen is reachable only on the PC; clearing the site data of a closed browser deletes a workout that was not sent; muscular failure and notes on single sets are entered in the full form. WebKit on Windows is not Safari on a phone; the trial on real phones is in V0.6c.

### V0.6c, checkpoint 1: independent review, findings (2026-12-24, before any fix)

Hosted mode itself cannot be started without a sign-in: no setting, variable or command leads around the refusal. The weak place is local mode, which has no sign-in by design. Findings marked "confirmed" were shown on the unchanged code with synthetic data.

| # | Level | Finding |
| --- | --- | --- |
| H1 | P2 | **Local AST can still be exposed by hand.** `python -m ast_app.serve` refuses a network address, but `uvicorn --host 0.0.0.0`, Vite with `--host` or a tunnel do not use it. The only guard is the host name, which the client chooses: another computer that sends `Host: localhost` reads and changes everything (confirmed: 200) |
| H2 | P2 | **No limit on the size of a request.** The body is read into memory before the sign-in is asked, so anybody could fill the memory of a small server (confirmed: 30 MB is read, then 401). The limit of the CSV import is checked only after reading |
| H3 | P2 | **Training data in the log of the server.** A database error names the values of its statement, such as notes (confirmed). The access log holds identities of records and the text of searches |
| H4 | P2 | **The database in the folder of the page.** With `AST_STATIC_DIR` pointing at a folder that also holds the database, hosted mode starts and serves the file to everybody (confirmed: it starts). The source folder `frontend/` also passes as a built page |
| H5 | P3 | A websocket request passes the checks for host name, origin and headers. AST has no websocket, so nothing leaks, but the refusal is an error in the log |
| H6 | P3 | No test says that headers of a proxy (`X-Forwarded-For`, `X-Forwarded-Host`, `Forwarded`) change nothing |

**Checked and in order:** the settings and their refusals; the security headers, also on refusals and errors; the host name, with a port, a trailing dot and several names; changes from another or a missing origin; every endpoint but the health check asks for the sign-in, also the new `GET /log`; no API documentation, no cause of an error in an answer; an address with a last slash does not redirect to HTTP; caching. **The client address behind a proxy** is not used for anything yet, so nothing can be forged; reading it belongs to the limits on requests, with the sign-in.

### V0.6c, checkpoint 1 · Hosted mode: results before the review

Built from `main` (`b325f88`), without the workout screen. What it does and refuses: [plans/V0.6.md](plans/V0.6.md), section 15. Agent's choices: DECISIONS 075. **Hosted mode cannot be started yet**, because AST has no sign-in and every configuration without one is refused. No version change, no migration, no deployment.

VERIFIED on 2026-12-24, on the final code:

| Check | Result |
| --- | --- |
| pytest, in 4 parallel groups | 1041 passed, 68 of them new (`tests/test_hosted_mode.py`) |
| Ruff check and format, `pip check` | clean |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| ESLint, `tsc`, build, Vitest | clean, 102 passed |
| Playwright without `hosted`: desktop, mobile | 22 passed; 21 passed and 1 skipped |
| `hosted.spec.ts` with `--repeat-each=3`: 15 pages of the built page under the real content policy, foreign and inline scripts blocked | 6 passed (desktop only; the mobile project skips it) |
| Local mode with `start.ps1 -Check` on a scratch database | passed, both servers answered and stopped |
| 13 deliberate faults (starts without a sign-in, a change without an origin, an open catalog, any host, errors without headers and others) | each fails at least one test |

**To review:** the table of settings and the list of refusals in section 15; the first two paragraphs of DECISIONS 075. Try `$env:AST_MODE = 'hosted'` and `.\.venv\Scripts\python.exe -m ast_app.serve` in a separate terminal: it lists what is missing and stops.

**Next checkpoints of V0.6c**, not started: sign-in, sessions and the first administrator; limits on requests, sizes and time; the container; Fly.io after its prices and free plan are read again (fallback Mikrus with the same container); the PWA; the trial on real phones with synthetic data; then the move of the user's data.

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
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

Stage B: move `feat/v0.6c-hosted-mode` onto the new `main` (both texts stay in CHANGELOG, DECISIONS, HANDOFF, PROJECT_STATUS and V0.6.md), write the findings of the review here before any fix, then fix and verify.
