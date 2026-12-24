# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** V0.4 (0.4.0a1, goal forecasting) is on `main` and `origin/main`, reviewed and fixed (DECISIONS 059–067). The user accepted its 11 pending decisions on 2026-12-24.
- **Next release:** V0.5a, the next workout proposal, on `feat/v0.5a-next-workout` (local only, not pushed). The plan with the user's decisions is [plans/V0.5.md](plans/V0.5.md) (DECISIONS 068). Checkpoint 1 is done and waits for the user; see "Active stage".
- **CI:** "Verify" run 21 for `5907e0c` on `main` succeeded (2026-12-24).
- **Working database** `.ast-local/ast.sqlite3`: at `0005_v04`, no goals (observed 2026-12-24). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the draft; not merged).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch of the same name still exists.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage · V0.5a checkpoint 1, pure rules and replay (2026-12-24)

User request: rules with tests, a replay on the demo, and four proposed workouts on a copy of the user's database, with the result only in `.ast-local/`. No API or interface, no merge and no push of the branch. Then stop for the user's acceptance.

- **Built:** `backend/ast_app/planning/` (pure), `research/planning_replay.py`, `tests/test_planning.py`, `tests/test_planning_replay.py`. No migration, no new dependency, no change in existing product code.
- **Checks run:**
  - 885 pytest passed in parallel groups (823 before, 62 new); Ruff check and format; `pip check`; Alembic upgrade, check, downgrade and upgrade on a scratch database.
  - Demo replay, twice with byte-identical reports: 59 proposals, 0 broken limits, 0% gap to the optimum. On 300 random synthetic histories the largest gap was 1.4%.
  - ±20% on each of 22 values: 13% of the proposals and 3% of the items change. The weight of the calves is the most sensitive.
  - Four consecutive workouts on the copy: 0 broken limits. The report is `.ast-local/next-workouts.md`. The copy was made with `scripts/backup_db.py` and deleted afterwards; the working database was not changed.
- **Found and fixed on the way:** the weekly frequency came from the median gap and was twice too high for training on consecutive days. It now uses the mean gap, capped at 7 days.
- **Not run:** the frontend suites, because no frontend file changed.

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

- **V0.5a checkpoint 1, for the user's acceptance** (values in [plans/V0.5.md](plans/V0.5.md), section 3):
  - the region weights: 1.0 for eleven regions, 0.25 for forearms, traps and neck, lower back and adductors;
  - `falloff` 2, the bonuses 0.10, 0.10 and 0.05, and 2 region credits per set in the weekly target;
  - a basic exercise without history is proposed only when the history has no compound exercise with the same main region; otherwise it is only a substitute;
  - the conventional deadlift is not on the basic list, only proposed from the history or as a substitute;
  - hip flexors give no credit to the quadriceps in the planner, unlike on the muscle map;
  - the only calf exercise of the starter catalog has no substitute. Either accept the note "no substitute" or add a calf exercise to the catalog.

- **Two notes from the V0.4 final control, for the user:**
  - the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording;
  - the path of the backup folder appears in backup commands since V0.3.1.
- **V0.6, from the multi-user audit** (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

Wait for the user's answer on the four proposed workouts and the region weights. After acceptance: record it in DECISIONS, move the rules to METHODOLOGY, then checkpoint 2 of the plan (migration `0006_v05a`, API, owner scoping).
