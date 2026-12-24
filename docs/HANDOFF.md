# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** 0.5.0a2 on `main`: V0.5a (the next workout) with rules `ast-plan-v2`, the user's three decisions (DECISIONS 068–072). The plan is [plans/V0.5.md](plans/V0.5.md). No migration since 0.5.0a1.
- **Next release:** V0.6, before V0.5b. The plan is accepted ([plans/V0.6.md](plans/V0.6.md), DECISIONS 073). First stage: V0.6a, the workout screen.
- **CI:** "Verify" run 25 for `b325f88` (0.5.0a2 and the V0.6 plan) on `main` succeeded (2026-12-24).
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage

**V0.6, unattended session (user request, 2026-12-24).** Rules of the session: English in the repository, no private data, the working database is not changed, no accounts and no paid services. Commit and update this file after each checkpoint. When the limit is near, write the full content of the remaining stages here and stop.

| Stage | Content | State |
| --- | --- | --- |
| A | The ten decisions accepted as recommended, with two additions: (1) the prices and rules of Fly.io's free plan are checked again before V0.6c, the fallback is Mikrus with the same container; (2) V0.6a is tested in the emulation of an iPhone and an Android phone, and the trial on real phones moves to V0.6c, on synthetic data, before the user's data moves. The draft becomes `docs/plans/V0.6.md`; PROJECT_SPEC, ROADMAP and DECISIONS follow. Merge the documentation alone into `main`, push, delete the draft branch, check CI | Done, `b325f88`, CI run 25 success |
| B | V0.6a · Workout screen on `feat/v0.6a-workout-screen` from `main`. First add the exact plan to V0.6.md, then build without waiting, by section 9. In particular: start from the accepted proposal, the last workout or an empty one; a set exists only after **Save set** and a skipped RIR stays empty; entries survive a reload, a closed tab and no connection; sending again duplicates nothing; with two conflicting versions the application asks and does not overwrite; the screen always says where the workout is saved; the present form, quick entry and notebook import work as before. Tests, also an interrupted connection, a closed tab, two tabs and a double send; Playwright in the sizes of an iPhone and an Android phone with `--repeat-each=3`; viewed screenshots; USER_GUIDE; version 0.6.0a1. Full verification. No merge and no push; a review checklist in this file | In progress. Checkpoint 1 (API, logic, storage, sending) done: 40 new Vitest, 8 new pytest. Checkpoint 2 (pages) done: Vitest 156 passed, `train.spec.ts` 12 passed on `mobile` and on `iphone`, screens viewed at 375 and 412 pixels and on a desktop. Left: checkpoint 3 (guide, other documents, version, full verification with three repeats, review checklist) |
| C | If the limit allows: checkpoint 1 of V0.6c on `feat/v0.6c-hosted-mode` from `main`: hosted mode as a setting, one server for the page and the API, security headers, and a refusal to start with an unsafe configuration. No sign-in, no deployment and no changes in local mode. No merge and no push | Not started |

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

The first stage in the table above that is not done.
