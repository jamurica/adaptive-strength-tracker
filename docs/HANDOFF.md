# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-24

- **Release:** 0.5.0a2 on `main`: V0.5a (the next workout) with rules `ast-plan-v2`, the user's three decisions (DECISIONS 068–072). The plan is [plans/V0.5.md](plans/V0.5.md). No migration since 0.5.0a1.
- **Next release:** V0.6, before V0.5b. The plan is accepted ([plans/V0.6.md](plans/V0.6.md), DECISIONS 073). V0.6a, the workout screen, is built as 0.6.0a1 on `feat/v0.6a-workout-screen` and waits for the user's review.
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
| A | Independent review of V0.6a, first without changes in the code. In particular: lost or doubled sets (reload, closed tab, two tabs, no connection, sending again, full or cleared browser storage), version conflicts, editing the same workout in the full form, a change of the day during a workout, agreement with the proposal and its outcome, conventions (bodyweight, assistance, dumbbells). Findings go here first; then fix P1, P2 and unambiguous P3 with tests. The user's decisions: (1) the RIR button "4+" becomes "4", higher values by halves up to 10; (2) on a narrow screen the main button of the dashboard is **Log set by set**, on a wide one nothing changes; (3) leaving out exercises without a set, note or rating when finishing is accepted; (4) the iPhone is the main phone: WebKit tests stay in the suite and in CI if the CI time stays reasonable, Android stays in the tests, one web application for both and no native versions. Full verification. If it passes with no open P1 or P2: merge into `main`, push, delete the branch, check CI | In progress: review done, fixes next |
| B | The same for `feat/v0.6c-hosted-mode` after moving it onto the new `main`. In particular: can AST really not be exposed without a sign-in, headers, host name, client address behind a proxy, size limits, no API documentation and no error details, local mode unchanged. Merge on the same conditions | Not started |
| C | V0.6b · Backup in a second place, `feat/v0.6b-offsite-backup` from `main`. Add the exact plan to V0.6.md and build without waiting, only what needs no account: a copy to any chosen folder (another disk or a folder synchronized with a cloud) as the simplest variant, and S3-compatible storage as the second, tested locally against a stand-in; one command that restores the newest copy to a new file and checks integrity, foreign keys, schema version, row counts and the age of the newest entry; deleting copies older than 30 days but never the only good one; a clear error when a copy fails; no keys and no private paths in the repository; step-by-step instructions for the user. The user's scheduled task is not changed: prepare commands to paste. Full verification, no merge and no push | Not started |

### V0.6a: independent review, findings (2026-12-24, before any fix)

Read: all changed code, its tests and the rules it depends on. P1 loses or falsifies data in ordinary use, P2 in a plausible situation, P3 is small.

| # | Level | Finding |
| --- | --- | --- |
| R1 | P1 | **A workout can go to the wrong database.** Browser storage belongs to the address, and the demo database of the README runs at the same address as the user's own. Catalog identities are the same in both. An unsent demo workout is stored in the user's database at the next start (confirmed with two temporary databases: 201), and an unsent real one goes to the demo and then leaves the device |
| R2 | P2 | **Storage cleared while a tab is open.** The page still holds the workout, but it drops it and shows "Workout not found"; unsent sets are gone |
| R3 | P2 | **The day of an opened workout.** The date is set at the start. A workout opened on Monday without a set and trained on Wednesday is recorded on Monday, also for the outcome of the proposal |
| R4 | P2 | **Convention after a change of equipment.** Choosing a device with "per side" and then none, or one with an unknown convention, keeps "per side". The full form goes back to the convention of the exercise. The load would be read as twice as much or half |
| R5 | P2 | **The workout fills the storage itself.** Every attempt without an answer keeps a full copy of the workout. An hour without a connection, with notes typed, can use up the few megabytes a browser gives |
| R6 | P2 | **A frozen tab stops the others.** Sending waits for a lock without a limit. A tab that the phone froze during a request keeps it, and another tab says "Sending…" for as long as that lasts |
| R7 | P3 | The answer to the first request is lost and the only set is removed: the device says "Nothing recorded yet" and the draft with the set stays on the server |
| R8 | P3 | **Discard** while the first request is under way can leave the draft on the server |
| R9 | P3 | An entry made during a request that is then refused is not tried until the next change |
| R10 | P3 | "Keep the version of the server" shows the version from the moment of the question, not a newer one |
| R11 | P3 | **Train** offers **Continue** for a workout that was finished or deleted a moment ago in the full form or the history |
| R12 | P3 | The bottom line gives a time without a date, also for a workout of an earlier day |
| R13 | P3 | Two versions that differ in the convention, the execution or a muscular failure are marked "Different" with the same text on both sides; a different order of exercises is not mentioned |
| R14 | P3 | When the browser stores nothing, closing the page loses unsent sets without a question |

**Checked and in order:** a reload, a closed tab, two tabs with the same button, a double tap, a lost answer, a late first request after a second one (the revision and the identities refuse it), a conflict in both directions, a deleted workout, a set of the full form without an identity, midnight during a workout (it keeps the day of its start), assistance (**+** is more assistance), bodyweight without a load, dumbbells per hand with the ladder of the rules, a swapped or substituted exercise in the outcome.

**Not fixed, harmless:** an exercise merged in the catalog between a lost answer and its repetition gives one needless question about two versions.

### V0.6a · Workout screen (0.6.0a1): results

Commits on `feat/v0.6a-workout-screen`: `f2f449b` exact plan (V0.6.md, section 14), `66b35f8` API, logic, storage and sending, `59ea4e5` pages, then the release commit of checkpoint 3. No migration. Agent's choices: DECISIONS 074.

VERIFIED on 2026-12-24, each command run on the final code:

| Check | Result |
| --- | --- |
| pytest, in 3 parallel groups | 981 passed |
| Ruff check and format, `pip check` | clean |
| Alembic on a scratch database: upgrade, check, seed (57, then 0), downgrade to base, upgrade | clean |
| ESLint, `tsc`, build | clean |
| Vitest | 156 passed |
| Playwright without `train`: desktop, mobile | 22 passed; 21 passed and 1 skipped |
| `train.spec.ts` with `--repeat-each=3`: `iphone`, `mobile`, `desktop` | 39 passed each |
| Workout form, next workout, quick entry and notebook import with `--repeat-each=3`, desktop and mobile | 24 passed each |
| `train.spec.ts` in WebKit (Safari's engine, on Windows), three repeats | 39 passed. The engine was downloaded to a temporary folder and removed; it is not in CI |
| 13 deliberate faults (number of the set not checked, lost answers forgotten, conflict overwritten, RIR 0 for a skipped one and others) | each fails at least one unit test |
| Relative links in the documents | 262, none broken |
| Screens viewed at 375 and 412 pixels and on a desktop: start page, sets, correction, substitutes, finish, conflict, no connection | fixed what was found, see below |

Found and fixed while testing: with some contents the page was wider than the phone; a tab that missed a change of another tab refused the press but kept showing the old number; "Start empty" moved while the cards above it loaded, so a quick tap could miss it; an older message took space on the workout screen.

### V0.6a: review checklist

To look at the pages without touching your data, use the demo database (README, "Try the demo data"), and the device view of the browser (F12, then the phone icon) with "iPhone 14" or "Pixel 7".

- [ ] **Three starts.** Accept a proposal on Next workout and select **Start this workout**; on **Train**, repeat the last workout; start an empty one. Are the target, the last result and the filled-in values what you expect?
- [ ] **A set exists only after Save set.** Open a workout, change numbers, leave. History shows nothing. Save one set: a draft appears.
- [ ] **RIR.** Save a set without choosing it: the full form shows an empty field. Is **4+** as "4", corrected with ±½, right for you?
- [ ] **Interrupted connection.** In the browser's tools set the network to "Offline", save two sets, read the bottom line, go online: the line changes to "Saved on the server".
- [ ] **Closed tab.** Save a set and close the tab at once. **Train** offers **Continue** with the set.
- [ ] **Two versions.** Offline, save a set; in another browser change the same draft in the full form; go online. Both versions are shown, and nothing changes until you choose.
- [ ] **Finish.** Skip one exercise on purpose. Is leaving it out, with its name shown, right?
- [ ] **Full form, quick entry, notebook import** work as before.
- [ ] **In the hand.** Are the buttons and numbers large enough? The real phone follows in V0.6c.

Known limits: a reload without a connection cannot load the page before V0.6c (the sets stay); the screen is reachable only on the PC; clearing the site data of the browser deletes a workout that was not sent; muscular failure and notes on single sets are entered in the full form.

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
- **V0.6a, choices to confirm in the review** (DECISIONS 074): "4+" records 4; **Start workout** still opens the full form; an exercise without a set, note or discomfort is left out when finishing; the first saved set creates the draft in the history.
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

The user reviews V0.6a with the checklist above. Then, at the user's request: merge into `main`, push and check CI, and after it `feat/v0.6c-hosted-mode`. The code of both branches merges without a conflict (checked with `git merge-tree`); CHANGELOG, DECISIONS, HANDOFF, PROJECT_STATUS and V0.6.md get text from both sides at the same place, and both texts stay. After the merge, add `#/train` to the pages of `hosted.spec.ts`. Next in the plan: the sign-in of V0.6c, or V0.6b, the backup in a second place.
