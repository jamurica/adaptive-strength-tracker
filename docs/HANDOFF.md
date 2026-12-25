# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-25

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the user's review of `feat/entry-rows-and-gym` (proposals A and B of the [audit](ux-audit.md)), then V0.5b and the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 29 for `76e448d` (stage C) on `main` succeeded, both jobs (`verify` in 8 min 39 s, `iphone` in 3 min 22 s beside it). Run 28 for `f26d2c6` (V0.6b) succeeded too.
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active stage

**Stage B: proposals A and B of the [audit](ux-audit.md#proposals-not-implemented)** (user request, 2026-12-25), branch `feat/entry-rows-and-gym` from `21dd09d`, plan: [PC-entry-rows-and-gym.md](plans/PC-entry-rows-and-gym.md), DECISIONS 081.

The task: Proposals A and B of [ux-audit.md](ux-audit.md#proposals-not-implemented), a short plan in `docs/plans/` first. A: one set in one row of the form, all fields available, rarer ones may be folded but a filled one is visible, full keyboard use. B: the gym is chosen once for a workout, with equipment suggested from the history at that gym; the suggestion is visible and easy to change, and an ambiguous one is asked about, not guessed. The import and quick entry work the same way. The rules of comparison groups and old entries do not change; if sets in the history have no equipment, only describe how to add it safely. Compare time and clicks with the audit. Full verification, viewed screenshots, USER_GUIDE, a commit after A and after B, no merge and no push, a checklist for the review here. Proposals C to G are not implemented. The iPhone suite runs in CI only.

**Part A, one row for each set: done, VERIFIED 2026-12-25.** Three sets take 192 pixels instead of 762 at 1366 × 768, one exercise 805 instead of 1,441. New: `set-rows.tsx`, `set-rows.spec.ts` (2 tests). ESLint, `tsc`, build: clean. Vitest: 190 passed. Playwright on desktop and mobile, eight parts at the same time: 105 passed, 5 skipped. axe-core on the form at 1366 and 390 pixels: no violation. Screenshots viewed at 1366, 1000 and 390 pixels. No change of the backend.

**A test of stage A was wrong:** "one click accepts and prints…" (`next-workout.spec.ts`) expected that no saved proposal was waiting, but tests before it leave theirs behind. It passed alone and fails in a whole run. The expectation is removed; the program was right.

**Part B, a gym for the whole workout: next.**

## Environment

- Use the commands in README.md from a normal Windows PowerShell at the repository root. Backend checks use `.\.venv\Scripts\python.exe`.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs`. The ignored `.tools/` directory is not a requirement.
- Check the load of the processor before the iPhone suite; above about 90 % its time limits are exceeded.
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

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

Part B of the plan above, then the user's review of `feat/entry-rows-and-gym`. No merge and no push before it.
