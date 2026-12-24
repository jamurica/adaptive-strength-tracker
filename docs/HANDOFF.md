# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** V0.4 (0.4.0a1, goal forecasting) is on `main` and `origin/main`, reviewed and fixed (DECISIONS 059–067). The user accepted its 11 pending decisions on 2026-12-24.
- **Next release:** V0.5a, the next workout proposal, on `feat/v0.5a-next-workout` (local only, not pushed). The plan with the user's decisions is [plans/V0.5.md](plans/V0.5.md) (DECISIONS 068). Checkpoint 1 is done; the user accepted its weights and asked for changes to the workouts; see "Active stage".
- **CI:** "Verify" run 21 for `5907e0c` on `main` succeeded (2026-12-24).
- **Working database** `.ast-local/ast.sqlite3`: at `0005_v04`, no goals (observed 2026-12-24). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the draft; not merged).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage · V0.5a, revised rules, then migration, API and interface (2026-12-24)

User request: accept the region weights, change the rules (workout skeleton, variety, abdominals range, calf exercise), then build migration `0006_v05a`, the API and the interface, with version 0.5.0a1. No merge and no push. Stop only if the skeleton or the repeat limit cannot be met.

- **Stage 1, rules:** done, VERIFIED. Skeleton, turns, variety, `ast-progression-v2`, one calf exercise (DECISIONS 069, plan section 3.5).
  - 907 pytest in five parallel groups, Ruff check and format.
  - Demo replay: 59 proposals, 0 broken limits, 0% gap to the optimum. Sensitivity: 9% of the proposals change.
  - Four workouts on a copy of the user's database: every place filled, 0 broken limits, direct work biceps 2, triceps 1, shoulders 1. Report `.ast-local/next-workouts.md`; the working database is unchanged (same SHA-256).
  - The local branch `docs/v0.4-plan-draft` (`1385f67`, an ancestor of `main`) is deleted at the user's request.
- **Stage 2, migration, API and interface:** not started.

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

- **Timing test:** `test_the_forecast_answers_within_a_second_on_10000_sets` took 0.65–0.75 s against its limit of 1 s and failed once on a busy machine. If it flakes again, profile `walk_forward` (the per-origin `e1rm_state`) before changing the limit.
- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Remembered notebook names** cannot be listed or removed in the interface, and personal aliases, saved targets, repetition ranges and goals are not in the CSV export (ROADMAP, "Out of scope").
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation) are not tested and can become stale.

## Open decisions

- **V0.5a rules, consequences to confirm** (DECISIONS 069):
  - a workout of 4 or fewer exercises never contains direct abdominal work, because the free place is dropped first;
  - Dumbbell Standing Calf Raise is not on the list of basic exercises, so an owner without calf history is offered it only as a substitute.
- **Two notes from the V0.4 final control, for the user:**
  - the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording;
  - the path of the backup folder appears in backup commands since V0.3.1.
- **V0.6, from the multi-user audit** (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

Stage 2 of V0.5a (plan sections 4–6): migration `0006_v05a` with models, then the owner-scoped API with tests, then the Next workout page.
