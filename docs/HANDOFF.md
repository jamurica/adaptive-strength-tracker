# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a4 on `main` ([CHANGELOG](../CHANGELOG.md)): stage 1 of the [own training plan](plans/own-plan.md) (DECISIONS 093, 094), readiness in the notes, and the count of the data for the next stages (DECISIONS 092). Migration `0010_own_plans` since 0.6.0a3.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the active stage below. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 45 for `76ca8b6` on `main`: **both jobs succeeded**, `verify` in 18 min 5 s (161 browser tests passed, 5 skipped) and `iphone` in 5 min 10 s (79 passed, 4 skipped). The limit of `verify` is 25 minutes. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). Only documents changed after `76ca8b6`.
- **Working database** `.ast-local/ast.sqlite3`: at `0011_plan_targets_and_hints` since 2026-12-27, with 60 catalog exercises, profile Hybrid (the default, no choice stored), no goals, no saved proposal and no plan. A backup from before the migration and a second copy from after it are checked. Migrate it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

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

## Active stage · Review and merge of stage 2, the working database, a larger catalog (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`.

**Decided by the user (DECISIONS 100):** a result from before the plan does a step, with its date in sight; when the progression is clearly lower now, the page says so and never suggests that the target is reached today. The limit of 60% stays, named as a heuristic. Forearms, traps, lower back and adductors stay without hints. A hidden hint comes back only after a change of the plan that is about this hint, for example the number of sets for its muscle.

**A · Independent review of `feat/own-plan-targets`** by the [checklist of 16 points](handoff-archive.md) ("Own training plan, stage 2"), first without a change of the code. Then the decisions above, P1, P2 and clear P3 with tests, full verification, merge to `main`, push, delete the branch, read both CI jobs.

| Finding of the review | State |
| --- | --- |
| R1 · P2: in the Hypertrophy profile the traps got a hint, because the limit was a weight and not the four regions | FIXED |
| R2 · P2: every change of a plan showed all hidden hints again, also a new target load and "Change in the plan" | FIXED |
| R3 · P2: after a break a target counted as done without a word about the present load, the start of the steps had no date, and Next workout said "done" | FIXED |
| R4 · P3: on the target date itself the page said that it had passed | FIXED |
| R5 · P3: **Show again** in a form that is not saved changed the saved plan at once | FIXED |
| R6 · P3: earlier commits of the branch still had a sentence about the user's history, which the last one removed. The branch was not pushed, so it is gone from every commit; `1f6e152` is `302151d` now, with the same files | FIXED |
| R7 · P2: 0 kg as a target or a first load of an exercise with a normal load could be saved, and then the steps of the whole plan failed (HTTP 500) | FIXED |
| R8 · P2: a target with a date failed in the same way for an exercise without history whose load is written in another way than in the library, for example a pull-up with assistance | FIXED |
| R9 · P3: hiding a hint, showing them again and closing a preview lost the place of the keyboard; the last one in every dialog | FIXED |

Without a finding, by own probes: 96 random plans in all four profiles have the same hints before and after saving; "Save as goal" gives the paces of an ordinary goal for total loads, per hand, added weight and assistance; dates in both notations, wrong dates and a second date; a copy of a database at `0010_own_plans` is stored, read back and restored by the present code; 399 steps in 0.03 s.

**A, VERIFIED locally on 2026-12-27.** 1698 pytest in six parts, 275 Vitest, Playwright on desktop and mobile in six parts: 161 passed, 5 skipped; Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0010 and to the base, and up again. The 270 answers of `main` and of the branch on one demo database with two plans: only `target_by`, `hidden_hints`, `/targets` and `/hints` differ. The own-plan pages at 320, 360 and 390 px without sideways scrolling, also after a break and on the target date. No text of the working database is in the changes or commits, except two muscle names.

**B · The working database, only after a successful A and a green CI.** Make sure that AST is stopped; if it runs, do not close it by force and skip B. Make a copy, check it and try the migration on another copy. If everything agrees, migrate the working database and compare the results before and after; workouts or a plan that the user added meanwhile are no difference. Make a second copy on `C:` and check its restore; start AST with the shortcut, check it and close it. At any difference leave the database as it is or restore the copy, and say so in the report.

**A is done:** `feat/own-plan-targets` is merged into `main` (`fc3cde3`, `76ca8b6`), pushed and deleted. Run 45 of "Verify" passed in both jobs.

**B is done, VERIFIED on 2026-12-27:**

- AST was stopped: no listener on its ports and no process of it. No workout and no plan was added since the last migration.
- **Backup** in the folder of the weekly task: integrity ok, 0 foreign key violations, all 30 tables the same as in the database.
- **Trial** on another copy: all 1204 rows the same; new are only the empty columns `target_by` and `hidden_hints`. 237 answers of the code of `76ed5c9` on the old copy and of `76ca8b6` on the migrated one are identical.
- **Migration** to `0011_plan_targets_and_hints`: integrity ok, 0 foreign key violations, `alembic check` clean, every row as in the backup, all 237 answers as before except the time of the export.
- **Second copy** on `C:`, stored and read back; restored into a temporary file it has the same 30 tables and rows.
- **AST started with the shortcut** in 3.7 s: dashboard, My plan (an empty form), Next workout and Settings open without an error message and without a request that writes. Closed with Ctrl+C in its window; nothing is left running, and the file has the same checksum as before the start.

**C · A larger catalog,** branch `feat/larger-catalog` from the new `main`, from 60 to about 120 exercises. The number is not the aim: a good choice is, and substitutes when equipment is taken.

- Begin with a table of gaps: muscles and kinds of equipment without two sensible substitutes.
- Popular exercises of ordinary gyms, nothing exotic, no second name of one that is there.
- Each with muscles, equipment, the way its load is counted, a default range and names in English and Polish. Muscles by the present rules, doubtful ones in the report. Own descriptions; no databases, texts or pictures of others.
- The user's notes, remembered names and all examples so far must give the same import. A new name must not take over a match of an old one.
- Show on the demo and on a copy of the working database what changed in proposals and substitutes. Records, goals, map and history must not change. New exercises without history go mainly to the substitutes and do not push out the user's own.
- A way to add the new exercises to an existing database without touching the user's own exercises and changes.
- Search and lists stay comfortable and fast with 120 entries.
- Tests, USER_GUIDE, the local Polish guides, full verification. No merge and no push, nothing is added to the working database. A checklist for the review in this file.

**Report at the end:** findings, hashes, tests, CI, the state of the working database, the new exercises by muscle, doubtful assignments, decisions for the user.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `main` (2026-12-27). They are not tested by CI and can become stale with the next change of a page.


## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. C of the active stage, on `feat/larger-catalog`. A release only at the user's request.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
