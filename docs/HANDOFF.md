# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a4 on `main` ([CHANGELOG](../CHANGELOG.md)): stage 1 of the [own training plan](plans/own-plan.md) (DECISIONS 093, 094), readiness in the notes, and the count of the data for the next stages (DECISIONS 092). Migration `0010_own_plans` since 0.6.0a3.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the review of the active stage below. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 46 for `17a113e`, the last commit on `main`: **both jobs succeeded**, `verify` in 16 min 2 s and `iphone` in 5 min 27 s. Run 45 for `76ca8b6`, the last change of code, passed too (161 browser tests, 5 skipped; 79 on the iPhone, 4 skipped). The limit of `verify` is 25 minutes. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). `feat/larger-catalog` is not pushed, so CI and the iPhone suite have not seen it.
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

## Active request · Review and merge of the larger catalog, the working database, a lighter week (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`. When a limit comes near, write the whole content of the remaining stages here and stop.

**Decided by the user:**

- The muscles and default ranges of the new exercises are accepted, unless the review finds an error.
- **Variety:** an own exercise rests only when there is another own or basic one for the same region. An exercise from the rest of the catalog that the user never did does not replace an own one; it stays a substitute. The exception is a region for which nothing (own or basic) is available in the chosen gym.

**A · Independent review of `feat/larger-catalog`** by the checklist of 15 points below, first without a change of the code: muscles, way of counting the load, equipment, Polish names, no duplicates, the same import of the user's notes and remembered names, a safe addition to an existing database, also twice in a row and with an own exercise of the same name. **Also with fresh eyes the code of stage 2 of the own plan on `main`** (targets and hints, `fc3cde3`), because its reviewer was its author: does a target influence loads, the pace, hints, hiding or the export? Then the variety decision: a new version of the rules, METHODOLOGY, tests, and a comparison of the proposals before and after on the demo and on a copy of the working database. Fix P1, P2 and clear P3 with tests. Full verification, merge to `main`, push, delete the merged branch, CI with the iPhone. Then a new version number and CHANGELOG since 0.6.0a4.

| Finding of the review of A | State |
| --- | --- |
| A1 · P2: an own exercise written without the letter `ł` was not recognized by the update. The catalog got a second one, and the import then gave the new one | FIXED |
| A2 · P2: in an own plan, a line with only a muscle took a catalog exercise that was never done, when the own one stood in another module. Against the variety decision | FIXED |
| A3 · P2 (`main`): a target or a date added to a plan withdrew an accepted workout, although nothing in it changes | FIXED |
| A4 · P3: a Polish name that was not added, because the user has it for another exercise, was not listed | FIXED |
| A6 · P3 (`main`), found by a browser test under load: what is typed into the form of a plan right after saving was lost, until the list of plans was read again | FIXED |
| A5 · P3: "Bodyweight Calf Raise" was a name of the raise on one leg; mostly it means both legs | FIXED |

**A is VERIFIED locally on 2026-12-27.** 1729 pytest in eight parts, 282 Vitest, Playwright on desktop and mobile in six parts: 165 passed, 5 skipped. In the first run two browser tests failed under load: one showed A6, the other clicked before the page had read its list again (the test waits now). Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0010 and to the base, and up; the update of an empty catalog twice. 584 and 280 past proposals have the same exercises, loads, sets and substitutes with `ast-plan-v3` and `v4`; in 105 simulated workouts on a copy of the working database an exercise that was never done came 6 times before and never after. No match of 4261 and 4502 written names was lost.

Without a finding, by own probes: 80 proposals each on the demo and on a copy of the working database with the same exercises, sets and loads as on `main`; 4502 written names without a lost match or a changed order; the notes with the same preview; a merged own exercise, a second update, an error in the middle, a data file between the catalogs. Of the targets: 14 random plans with targets, dates and hidden hints added in the middle of the history or at its end give the same loads, order, progress, goals, stagnation, hints and CSV as without them.

**B · The working database, only after a successful A and a green CI.** Make sure that AST is stopped; if it runs, do not close it by force and skip B. Make a copy, check it, and add the exercises on another copy first. If records, goals, the map, history and remembered names did not change, add them to the working database. Workouts or a plan that the user added meanwhile are no difference. Make a second copy on `C:` and check its restore; start AST with the shortcut, check it and close it. At any difference leave the database as it is or restore the copy, and describe it in the report.

**C · A lighter week by hand,** branch `feat/lighter-week` from the new `main`. A short plan in `docs/plans/`, then implement without waiting:

- The user switches it on, from a chosen day for 7 days, and can end it early or undo it. AST never suggests when to do it and does not judge fatigue.
- During it Next workout, with and without a plan, gives fewer sets and lighter loads for the same exercises. Propose default values, describe them as a heuristic, and let them be changed in Settings.
- These workouts are no decline: they do not lower later loads, do not count as stagnation or a missed target, and do not spoil the pace. After the week the progression returns to the state before it. Records, map and volume show the truth.
- The modules of the plan go on in their order; the print and the dashboard say that it is a lighter week.
- Count such weeks in "Data for the next stages"; export, import, copies, migration in both directions.
- Cases for tests: a workout entered later, changed dates, a heavier workout in spite of the lighter week, two such weeks in a row, a long break right after it. Without a lighter week the results are identical to `main`.
- Tests, USER_GUIDE, METHODOLOGY, the local Polish guides, screenshots of the demo, full verification. No merge and no push, no migration of the working database; a checklist for the review in this file.

**Report at the end:** each stage apart, findings, hashes, tests, CI, the state of the working database and its copies, decisions for the user.

## Active stage · A larger catalog, on `feat/larger-catalog` (2026-12-27)

A (review and merge of stage 2 of the own plan) and B (the working database at 0011) are done and in the [archive](handoff-archive.md), "Active stage · Review and merge of stage 2". This is C. English only in the repository, no private data or paths in it; the demo or a temporary copy only.

**The request:** branch `feat/larger-catalog` from the new `main`, from 60 to about 120 exercises. The number is not the aim: a good choice is, and substitutes when equipment is taken.

- Begin with a table of gaps: muscles and kinds of equipment without two sensible substitutes.
- Popular exercises of ordinary gyms, nothing exotic, no second name of one that is there.
- Each with muscles, equipment, the way its load is counted, a default range and names in English and Polish. Muscles by the present rules, doubtful ones in the report. Own descriptions; no databases, texts or pictures of others.
- The user's notes, remembered names and all examples so far must give the same import. A new name must not take over a match of an old one.
- Show on the demo and on a copy of the working database what changed in proposals and substitutes. Records, goals, map and history must not change. New exercises without history go mainly to the substitutes and do not push out the user's own.
- A way to add the new exercises to an existing database without touching the user's own exercises and changes.
- Search and lists stay comfortable and fast with 120 entries.
- Tests, USER_GUIDE, the local Polish guides, full verification. No merge and no push, nothing is added to the working database. A checklist for the review in this file.

**Report at the end:** findings, hashes, tests, CI, the state of the working database, the new exercises by muscle, doubtful assignments, decisions for the user.

**State: VERIFIED locally, waits for an independent review. Not pushed, not merged, nothing added to the working database.** The gaps, the 61 exercises, the doubtful assignments, the comparison and the open questions are in [plans/larger-catalog.md](plans/larger-catalog.md); DECISIONS 101 and 102.

| Commit | Content |
| --- | --- |
| `198c733` | Catalog, matching, update, ranges and rule versions, order of equal substitutes, lines for forearms and lower back |
| `9ba7e52` | Filters, search, shorter cards, own exercises first in the lists |
| `3d218eb` | An exercise of the first catalog stays before a later one in a search |
| `df07365` and the commit after it | Documents, screenshots, replays |

**Checks, VERIFIED on 2026-12-27 with the code of `df07365`** (all run again by a second session after an interruption):

- 1723 pytest in five parts, 282 Vitest, Playwright on desktop and mobile in six parts: 163 passed, 5 skipped; Ruff check and format, ESLint, `tsc`, build, `pip check`.
- Alembic `check`; the demo down to 0010 and up again with every row as before; an empty database down to the base and up. There is no migration in this stage.
- Old code and catalog against the new ones, on the demo and on a temporary copy of the user's database: 60 of 60 proposals with the same exercises and loads on both; 255 of 267 and 225 of 237 answers the same, the others as listed in the plan. Records, goals, map and history are identical.
- The user's notes give the same preview, and every remembered name the same result. Of the logged names none lost its exercise or the order of its suggestions; 21 that had no suggestion now have one.
- Data files in both directions between the two catalogs, also with a workout on a new exercise.
- 458 links and anchors in the documents. No text of the working database in the changes, except general words for muscles and exercises.
- The working database has 60 exercises and the same checksum as after stage B.

**Found and fixed on the way:** a wrist curl in the library changed which past workout counted for a plan line "forearms" (now a fixed rule); of equally similar substitutes both could need the same equipment; "lateral raise" and Enter gave a new exercise instead of the dumbbell one; "łydki" found names that only sound alike; matching a name took four times as long (now twice, 2 ms).

### Checklist for the independent review

The branch is `main..feat/larger-catalog`. The reviewer should not be the author. Use the demo or a temporary copy, never the working database.

1. **Exercises.** Is each one common, and no second name of another? Muscles against the exercises that were there; the ten doubtful ones in the plan. Way of counting the load and one or two sides.
2. **Names.** Correct and usual Polish names. No name that people use for another exercise.
3. **Import.** Notes with old names, misspellings and remembered names on `main` and on the branch: the same exercise, the same first three suggestions. Try names that a new exercise could take ("dip", "shrug", "lunge", "pompki").
4. **Own plan as text.** A plan written before reads the same. "biceps", "przedramiona" and "dół pleców" are still muscles.
5. **Update.** A database with own exercises, renamed and merged ones, deleted aliases and names that collide: only additions, a clear list of what was left out, nothing at the second run, and all or nothing after an error.
6. **Without the update.** The new code on a database with 60 exercises: only version names differ.
7. **Proposals.** With and without a gym, all profiles, a short and a long history: the exercises and loads of `main`. A new exercise only where the rules of before had no own or basic one.
8. **Substitutes.** Sensible for a taken rack or machine? Look at the tie rule in `planning/substitutes.py` where an own exercise becomes the third.
9. **Counted workouts of a plan** with lines for forearms, lower back and other muscles: the same as on `main`.
10. **Records, goals, muscle map, history, exports** identical before and after the update. A data file of 0.6.0a4 and one from the branch can be imported into the other catalog.
11. **Ranges and versions.** Old exercises keep theirs in every profile. A proposal and targets saved under the earlier rules open and get their outcome.
12. **Search.** Any order, with and without Polish letters, words for muscles, similar letters. The first result for old names is the old one. Offline too.
13. **Owner scoping (DECISIONS 039).** `logged` in `GET /exercises` shows nothing of somebody else, and is not in the slim copy on the device.
14. **Pages.** Filters with the keyboard only, 320–390 px without sideways scrolling, the forms of goals and plans with 121 entries. The iPhone suite in CI after a push.
15. **Provenance and privacy.** Own descriptions, no copied text; no load, date or name from private notes in documents, tests, screenshots or commits.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `feat/larger-catalog` (2026-12-27); on `main` only the parts about the library and the new exercises are ahead. They are not tested by CI and can become stale with the next change of a page.


## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. An independent review of `feat/larger-catalog` by the checklist above, then a merge, and the update of the working database (`python -m ast_app.seed` after a backup) if the user wants it. A release only at the user's request.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
