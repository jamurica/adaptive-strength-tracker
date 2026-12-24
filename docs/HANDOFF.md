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

The user resumed the stage on 2026-12-24 after an interrupted session. No merge and no push. Commit and update this file after each checkpoint. Stop only if the skeleton or the repeat limit cannot be met.

### Requirements and state

State found when the work was resumed: stage 1 committed in `2e626f2`; the backend of stage 2 written, tested and not committed; the interface not started.

| # | Requirement | State |
| --- | --- | --- |
| 1.1 | Skeleton in the configuration. With 5: 1 legs or glutes, 1 chest, 1 back, 1 direct for biceps, triceps or shoulders (the one trained the longest ago), 1 by the largest need. From 6 a second place for arms or shoulders; with 4 or fewer, drop places from the end. At most 2 for legs and glutes. An impossible place goes to the largest need, with the reason | Done, `2e626f2` |
| 1.2 | The same exercise in at most 2 of 3 consecutive workouts when an alternative exists; the user's own exercises preferred | Done, `2e626f2` |
| 1.3 | Captain's Chair Leg Raise and Hanging Knee Raise 12–20 as `ast-progression-v2`; saved v1 targets stay readable | Done, `2e626f2` |
| 1.4 | Dumbbell Standing Calf Raise in the catalog (per hand, calves) | Done, `2e626f2` |
| 1.5 | Optimum and tests under the new limits; demo replay, sensitivity, 4 workouts on a copy of the user's database (`.ast-local/next-workouts.md`) | Done, `2e626f2` |
| 2.1 | Migration `0006_v05a` | Done, checkpoint 2 |
| 2.2 | API: optional gym, exercises and sets, reasons, substitutes, accept, change, reject, save, outcome; owner scoping with tests | Done, checkpoint 2 |
| 2.3 | Next workout page with all of 2.2 and a print view | Not started |
| 2.4 | The difference between Next workout (what to train) and Next session (targets per exercise) explained in the interface and in USER_GUIDE. If two pages confuse, propose a merge here, do not build it | Not started |
| 2.5 | Vitest and Playwright on desktop and mobile; demo screenshots, viewed | Not started |
| 2.6 | Documentation and version 0.5.0a1 | Not started |
| 3 | Full verification: whole Playwright, new tests with `--repeat-each=3` | Not started |
| 4 | Delete the local branch `docs/v0.4-plan-draft` | Done (`1385f67` was an ancestor of `main`) |
| 5 | Final report with the 4 workouts, test results, decisions for the user, and a review checklist in this file | Not started |

### Results

- **Stage 1:** demo replay 59 proposals, 0 broken limits, 0% gap to the optimum; ±20% on a value changes 9% of the proposals. Four workouts on a copy of the user's database: every place filled, 0 broken limits, direct work biceps 2, triceps 1, shoulders 1. The working database is unchanged (same SHA-256).
- **Checkpoint 2:** `ast_app/next_workout.py` with 9 owner-scoped endpoints, `planning/outcomes.py`, `swap_exercise` (DECISIONS 070). 939 pytest in five parallel groups, all but the timing test under "Open issues" passed in the last run; Ruff check and format. (The message of `7de4fb4` and its version of this file said that test passed alone. It did not.)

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

- **Timing test:** `test_the_forecast_answers_within_a_second_on_10000_sets` took 0.65–0.75 s against its limit of 1 s and fails while another program loads the processor. On 2026-12-24, with a game running, it took 1.04–1.28 s alone and failed four times. The same test on the code of `main`, run alternately under that load, took 0.92 and 1.01 s, against 0.95 and 1.15 s on the branch, and the branch changes nothing in the code it measures, so there is no sign of a regression. Repeat it on an idle machine. If it flakes again, profile `walk_forward` (the per-origin `e1rm_state`) before changing the limit.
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

Build the Next workout page (plan section 5) with Vitest and Playwright, then checkpoint 4.
