# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** V0.4 (0.4.0a1, goal forecasting) is on `main` and `origin/main`, reviewed and fixed (DECISIONS 059–067). The user accepted its 11 pending decisions on 2026-12-24.
- **Next release:** V0.5a, the next workout proposal, on `feat/v0.5a-next-workout` (local only, not pushed). The plan with the user's decisions is [plans/V0.5.md](plans/V0.5.md) (DECISIONS 068). Version 0.5.0a1 is implemented and reviewed (stage A); see "Active stage".
- **CI:** "Verify" run 21 for `5907e0c` on `main` succeeded (2026-12-24).
- **Working database** `.ast-local/ast.sqlite3`: at `0005_v04`, no goals (observed 2026-12-24). Migrate it only at the user's request, after a backup; V0.5a needs `0006_v05a` and one run of `python -m ast_app.seed`.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the draft; not merged).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage · V0.5a review, fixes and release (2026-12-24)

The user asked for an independent review of `main..feat/v0.5a-next-workout`, the fixes, and the release. Commit and update this file after each stage.

| Stage | Content | State |
| --- | --- | --- |
| A | Read-only review of the whole branch, and the whole flow on a copy of the user's database | Done, findings below |
| B | Fix every P1, P2 and P3 that changes no accepted rule, with tests. Remarks that need a decision about the method: "decision pending user review", not built. Build the five decisions below. Full verification with the whole Playwright and the new tests with `--repeat-each=3`. Repeat the 4 workouts on a copy of the user's database and check that they still satisfy the skeleton | Open |
| C | Only when the whole verification passed and no P1 or P2 is open. (1) Fast-forward `main`, push `main`, delete the branch, check CI; without a green CI stop before 2. (2) Working database: `backup_db.py` to the user's backup folder with `--keep 8` and its integrity check, then `alembic upgrade head` and `python -m ast_app.seed`; check integrity, foreign keys and that the numbers of workouts and sets are the same; save no proposal in it. (3) `start.ps1 -Check`; delete the copies of the user's database from the scratchpad | Open |
| Report | Findings and fixes, the 4 workouts, test results, hashes and CI, state of the working database, decisions for the user | Open |

### The user's decisions to build in stage B (2026-12-24)

1. With a gym, the same preference for the history as without one; exercises outside the history mainly as substitutes.
2. One navigation entry with two tabs for Next workout and Next session. Old addresses keep working. Update USER_GUIDE and the screenshots.
3. Workouts of 4 or fewer exercises may have no abdominal work: no change in the code, record the decision.
4. Dumbbell Standing Calf Raise becomes a basic exercise.
5. The timing test of the forecasts must not fail because the computer is busy (for example a relative measure or processor time), but must still find a large slowdown.

### Stage A: findings

Checked by reading the code and by running it: 1–8 exercises without a history and with discomfort everywhere, 400 random histories at 4–7 exercises with the independent checker (0 broken limits), merges, swaps, outcomes and dates through the API. On a copy of the user's database: migration up, down and up again (every existing table identical, integrity and foreign keys ok), then proposal, swap, accept, logged workout, outcome and the next proposal (as designed). The working database was only read; its SHA-256 did not change. Owner scoping, `ast-progression-v2` next to v1 targets, and the texts (no medical claim) gave no finding.

No P1.

| # | P | Finding | Where |
| --- | --- | --- | --- |
| R1 | P2 | With a gym, substitutes can need equipment that the gym does not have, for example a cable exercise where only barbells, dumbbells and body weight are listed. The swap is accepted | `candidates.py`, `substitutes.py` |
| R2 | P2 | "Reject" without a ticked exercise proposes the identical workout, while the dialog, the notice and USER_GUIDE promise another one. Only ticked exercises get the penalty (DECISIONS 070), so the texts are wrong, not the rule | `messages.ts`, USER_GUIDE 13 |
| R3 | P2 | "Turn of the …, the longest among arms and shoulders" is false for the second place (every workout of 6 or more) and when a region was passed over | `messages.ts` |
| R4 | P3 | Usual sets above 8 fit no limit: with a median of 9 sets the proposal has 1 exercise of 4, or none | `regions.py` (`typical_size`) |
| R5 | P3 | After a merge, a substitute keeps the merged ID and swapping it in gives 409; merging two exercises of one proposal lists the target twice | `catalog.py` |
| R6 | P3 | A swapped-in exercise from the rest of the catalog is later "gone (not available)", although it is available | `proposal.py` (`compare_proposals`) |
| R7 | P3 | With a gym, "You have not logged this exercise yet" also for an exercise logged on a device of another gym | `proposal.py` (`_load_reason`) |
| R8 | P3 | A swap keeps the old notes of the workout, for example the number of exercises without a substitute | `next_workout.py` (`swap_item`) |
| R9 | P3 | The note about a passed-over turn is hidden when any place is empty, also an unrelated one | `proposal.py` (`_notes`) |
| R10 | P3 | `as_of` in the first four weeks of year 1 gives a 500 | `next_workout.py` |
| R11 | P3 | The basis reads only counted sets, so a later edit of a failed set, a failure mark or discomfort on a warm-up does not renew a saved proposal, although the targets and the hold read them | `proposal.py` (`_history_hash`) |
| R12 | P3 | "At its share" is said also far above the share. After a refused save or decision the page keeps the outdated proposal | `messages.ts`, `next-workout.tsx` |

**Decision pending user review:** a forgotten workout that is entered later, but dated between the last known workout and the proposal, becomes the outcome of that proposal (DECISIONS 070: the first new workout on or after the last known one). Alternative: count only workouts dated on or after the day the proposal was saved, or its date when earlier. A workout done a day before the proposed date of an older proposal would then no longer count.

## Implementation stage under review · V0.5a, revised rules, then migration, API and interface (2026-12-24)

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
| 2.3 | Next workout page with all of 2.2 and a print view | Done, checkpoint 3 |
| 2.4 | The difference between Next workout (what to train) and Next session (targets per exercise) explained in the interface and in USER_GUIDE. If two pages confuse, propose a merge here, do not build it | Done; the proposal is under "Open decisions" |
| 2.5 | Vitest and Playwright on desktop and mobile; demo screenshots, viewed | Done, checkpoint 3 |
| 2.6 | Documentation and version 0.5.0a1 | Done, checkpoint 4 |
| 3 | Full verification: whole Playwright, new tests with `--repeat-each=3` | Done, results below |
| 4 | Delete the local branch `docs/v0.4-plan-draft` | Done (`1385f67` was an ancestor of `main`) |
| 5 | Final report with the 4 workouts, test results, decisions for the user, and a review checklist in this file | Done |

### Results

- **Stage 1:** demo replay 59 proposals, 0 broken limits, 0% gap to the optimum; ±20% on a value changes 9% of the proposals. Four workouts on a copy of the user's database: every place filled, 0 broken limits, direct work biceps 2, triceps 1, shoulders 1. The working database is unchanged (same SHA-256).
- **Checkpoint 2:** `ast_app/next_workout.py` with 9 owner-scoped endpoints, `planning/outcomes.py`, `swap_exercise` (DECISIONS 070). 939 pytest in five parallel groups, all but the timing test under "Open issues" passed in the last run; Ruff check and format. (The message of `7de4fb4` and its version of this file said that test passed alone. It did not.)

- **Checkpoints 3 and 4, full verification (2026-12-24), VERIFIED:**
  - 939 pytest: 938 in five parallel groups and the timing test alone. Ruff check and format, `pip check`.
  - Alembic upgrade, check, downgrade to `0005_v04` and upgrade on a scratch database; seed 57, then 0.
  - ESLint, `tsc`, 99 Vitest, build.
  - Whole Playwright in two parallel halves: 39 passed, 1 skipped (hovering on a phone, as before). `next-workout.spec.ts` with `--repeat-each=3`: 12 passed. After a last change of copy, `next-workout` and `progression` again: 8 passed.
  - 32 screenshots from the demo taken again, because the navigation has a new entry; those of Next workout, Next session and the dashboard were viewed.
  - A fresh copy of the user's database: upgrade, seed, a saved proposal, integrity and foreign keys. The API gives the same exercises, sets and loads as workout 1 of the private report. The copies are deleted and the working database has the same SHA-256.
  - Found by viewing the pages: the text said that the targets of both pages are the same, but the number of sets can differ (plan 3.7). The texts now say so. The gym rule under "Open decisions" was found the same way.

### Review checklist

| Area | Check | Where |
| --- | --- | --- |
| Rules | Skeleton for 1–7 exercises, turns, reasons for an empty place | `planning/config.py`, `planning/selection.py`, `tests/test_planning.py` |
| Rules | At most 2 in 3 workouts; own exercises before basic ones before the catalog | `planning/candidates.py` (`_repeated`, `_vary`) and the simulation test |
| Rules | v1 targets stay readable and evaluated under `ast-progression-v2` | `tests/test_progression_api.py` |
| Migration | Upgrade changes no row; downgrade restores 0005 and logs what it drops | `0006_v05a`, `tests/test_migration_0006.py` |
| Ownership | Every query limited to the owner; foreign proposal, item and gym give the same 404 as an unknown one | `next_workout.py`, `tests/test_owner_scoping.py` |
| API | A GET writes nothing; saving stores exactly what was shown; a decided or trained proposal is closed | `tests/test_planning_api.py` |
| API | Reuse and regeneration, also after an edit of an old workout or of the gym's equipment | `reasons_to_replace`, DECISIONS 070 |
| Outcome | First later workout; listed substitute before same region; nothing stored | `planning/outcomes.py` |
| Interface | Accept, swap and back, reject with exercises to avoid, print; keyboard and narrow screen | `next-workout.tsx`, `e2e/next-workout.spec.ts` |
| Copy | No load invented; the balance is not called a recommended volume; the two pages explain each other | `messages.planning`, USER_GUIDE section 13 |
| Privacy | No private data in the repository; only synthetic history | diff against `main` |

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

- **Timing test:** `test_the_forecast_answers_within_a_second_on_10000_sets` took 0.65–0.75 s against its limit of 1 s and fails while another program loads the processor. On 2026-12-24, with a game running, it took 1.04–1.28 s alone and failed four times. The same test on the code of `main`, run alternately under that load, took 0.92 and 1.01 s, against 0.95 and 1.15 s on the branch, and the branch changes nothing in the code it measures, so there is no sign of a regression. Run alone after the game was closed, it passed. If it flakes again, profile `walk_forward` (the per-origin `e1rm_state`) before changing the limit.
- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Remembered notebook names** cannot be listed or removed in the interface, and personal aliases, saved targets, repetition ranges and goals are not in the CSV export (ROADMAP, "Out of scope").
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation) are not tested and can become stale.

## Open decisions

- **Two pages or one.** Next workout and Next session have nearly the same name and mostly the same targets, so they can be confused although both pages explain the difference. Proposal, not built: one navigation entry "Next workout" with two tabs, "Proposed workout" and "All targets" (today's Next session). Old links keep working, the API and the data do not change. A smaller alternative is to rename Next session to "Exercise targets".
- **With a gym, exercises you never logged compete with your own.** Without a gym, a basic exercise is proposed only where the history has no compound one (plan 3.4). With a gym, every exercise for its equipment may be chosen; the demo with a gym proposes push-ups to somebody who bench presses. Recommendation: apply the rule without a gym here too, so new exercises stay substitutes. It changes `ast-plan-v1` only for proposals with a gym; the four workouts and the demo replay use none.
- **V0.5a rules, consequences to confirm** (DECISIONS 069):
  - a workout of 4 or fewer exercises never contains direct abdominal work, because the free place is dropped first;
  - Dumbbell Standing Calf Raise is not on the list of basic exercises, so an owner without calf history is offered it only as a substitute.
- **Two notes from the V0.4 final control, for the user:**
  - the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording;
  - the path of the backup folder appears in backup commands since V0.3.1.
- **V0.6, from the multi-user audit** (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

Stage B: fix R1–R12 with tests and build the user's five decisions, then the full verification.
