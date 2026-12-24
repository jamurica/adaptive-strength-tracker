# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** V0.5a (0.5.0a1, the next workout) is on `main` and `origin/main`, reviewed and fixed (DECISIONS 068–071). The plan is [plans/V0.5.md](plans/V0.5.md).
- **Next release:** V0.5b, the training profiles ([plans/V0.5.md](plans/V0.5.md)). Not started; begin only at the user's request.
- **CI:** "Verify" run 22 for `7bdc159` on `main` succeeded (2026-12-24).
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the draft; not merged).
- **Housekeeping, 2026-12-24 (user request):**
  - `docs/v0.4-plan-draft` deleted on origin. Its tip `1385f67` is an ancestor of `main`. The local branch was deleted later the same day.
  - The local branch `backup/v0.4-before-scrub` and `refs/original/` deleted. The branch differed from its rewritten twin `5b14660` only in the 7 lines removed on purpose.
  - The finished stages moved to handoff-archive.md. A script checked that the archive body equals the old file line for line; the only later addition is the note that the 11 decisions are accepted.

## Active stage

None. V0.5a is released on `main`; its record is in the archive ("V0.5a review, fixes and release").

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

- **V0.5a, decision pending user review** (not built):
  1. **Late entry.** A forgotten workout that is entered later, but dated between the last known workout and the proposal, becomes the outcome of that proposal (DECISIONS 070: the first new workout on or after the last known one). Alternative: count only workouts dated on or after the day the proposal was saved, or its date when earlier. A workout done a day before the proposed date of an older proposal would then no longer count.
  2. **Calves in the place for legs.** A calf raise alone can fill "legs or glutes". Since the dumbbell calf raise is basic, this also happens to an owner who logs a leg press and Romanian deadlifts but no calf work: calves have the largest need, so the calf raise takes the place. In random histories it is the only leg exercise in 15 instead of 8 cases with 3 exercises, and in 7 instead of 5 with 5. The user's own 4 workouts are not affected. Option: the place needs quadriceps, hamstrings or glutes, and calves compete for the free place.
  3. **Rejection without an alternative.** A rejected exercise can be proposed again at once: in 60 random histories 15% of the rejected ones without a gym and 22% at a gym with barbells, dumbbells and body weight, nearly always because no other exercise is eligible for the region (2% when one is). Then only its substitutes help. Option: a rejection opens the basic exercises and then the catalog, as the variety rule does.
- **Two notes from the V0.4 final control, for the user:**
  - the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording;
  - the path of the backup folder appears in backup commands since V0.3.1.
- **V0.6, from the multi-user audit** (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

The user decides the three points of V0.5a under "Open decisions". Then V0.5b, at the user's request.
