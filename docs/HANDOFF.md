# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** 0.5.0a2 on `main`: V0.5a (the next workout) with rules `ast-plan-v2`, the user's three decisions (DECISIONS 068–072). The plan is [plans/V0.5.md](plans/V0.5.md). No migration since 0.5.0a1.
- **Next release:** V0.5b, the training profiles ([plans/V0.5.md](plans/V0.5.md)). Not started; begin only at the user's request.
- **CI:** "Verify" run 22 for `7bdc159` on `main` succeeded (2026-12-24). The run for 0.5.0a2 starts with the push of this file; its result is recorded in the handoff on `docs/v0.6-plan-draft`.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the draft; not merged).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage

**V0.5a decisions, `fix/v0.5a-decisions` from `e11c0d9` (user request, 2026-12-24, unattended).** Commit and update this file after each stage.

| Stage | Content | State |
| --- | --- | --- |
| A | Build the user's three decisions listed under "Open decisions": (1) the place "legs or glutes" needs quadriceps, hamstrings or glutes, and calves compete only for a free place; (2) a rejected exercise without an alternative in the history opens the basic exercises, then the rest of the catalog, with the gym's equipment respected; (3) only a workout dated on or after the day a proposal was saved can be its outcome, with tests of a late entry and of an older proposal. The configuration changes, so new rules `ast-plan-v2` and version 0.5.0a2. Demo replay, documentation, full verification with the whole Playwright. Then fast-forward `main`, push, delete the branch, check CI. No merge if a migration were needed | Done, `835a03a` and the commit with this file. Results below |
| B | Bring the private Polish user guide in `.ast-local/` up to the current USER_GUIDE.md. No commit | Not started |
| C | V0.6 draft without implementation on `docs/v0.6-plan-draft` (`docs/plans/V0.6-draft.md`), V0.5b moved after V0.6 in the roadmap. Push the branch, no merge | Not started |

The working database is not opened for writing in any stage.

### Stage A: results (2026-12-24), VERIFIED

- **Built:** `ast-plan-v2` with a new configuration hash, version 0.5.0a2, DECISIONS 072 with the exact semantics. The day of saving comes from the existing `created_at`, so no migration is needed. Rejections are now part of the inputs of the rules (`prepare(rejections=…)`).
- **Checks:** 973 pytest in eight parallel groups; Ruff check and format; `pip check`; Alembic upgrade, check, downgrade to `0005_v04` and upgrade on a scratch database; seed 57, then 0; ESLint, `tsc`, 102 Vitest, build; whole Playwright in four parallel groups 43 passed, 1 skipped (hovering on a phone, as before); `next-workout`, `progression` and `goals` with `--repeat-each=3` 48 passed.
- **The tests find the old behaviour:** five copies of the code, each with one old or wrong rule (place for legs, no alternatives after a rejection, no day of saving, no last known workout, alternatives without equipment), fail 17, 8, 4, 1 and 9 tests.
- **Measured** on 60 random synthetic histories: a rejected exercise returns at once in 2% of the cases (15% before), and in 5% at a gym with free weights (22% before).
- **Demo replay** generated again: 59 proposals, 0 broken limits, 0% gap. Three screenshots of Next workout taken again and viewed.
- **A private copy of the user's database:** the next four workouts are the same under v1 and v2, 0 broken limits. The copy is deleted; the working database has the same SHA-256 as before.
- **Consequence for the user to know:** a workout of 4 or fewer exercises has no calf raise unless another place is empty, as with abdominals.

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
- **V0.6, from the multi-user audit** (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

Stages B and C above. Then the user decides the points of the V0.6 draft on `docs/v0.6-plan-draft`.
