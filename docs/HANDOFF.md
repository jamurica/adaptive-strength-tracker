# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-30

- **Release:** 0.6.0a8 on `main` ([CHANGELOG](../CHANGELOG.md)): the first loads and very large steps (DECISIONS 113 to 116), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). The further stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, and run 58 for `06d6829`, the release 0.6.0a8, succeeded in every job, with the iPhone. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
- **Branches:** `main` = `origin/main` = `7e949cf`, pushed on 2026-12-30 with the permission in the request. The work goes on in the local branch `feat/cardio-and-templates`, which is **neither merged nor pushed** without a new permission. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged).

## Environment

- Use the commands in [SETUP.md](SETUP.md) from a normal Windows PowerShell at the repository root. Backend checks use `.\.venv\Scripts\python.exe`.
- Node.js 24.24.0 with npm 11.21.3 is installed normally in `C:\Program Files\nodejs`. The ignored `.tools/` directory is not a requirement.
- Check the load of the processor before the iPhone suite; above about 90 % its time limits are exceeded.
- Playwright runs with the installed Chrome: `$env:AST_E2E_BROWSER_CHANNEL='chrome'`.
- Vitest fails with "Cannot read properties of undefined (reading 'config')" when the working directory has a lower-case drive letter (`g:\`), as Git Bash can give. PowerShell uses `G:\` and passes.
- npm 11 warns that the `esbuild` install script is not covered by `allowScripts`. Builds and tests pass.
- The Starlette TestClient emits one HTTPX deprecation warning. pytest may warn that it cannot write `.pytest_cache`. Neither affects results.
- `gh` is not installed. CI results are read through the public GitHub API (`/repos/…/actions/runs?head_sha=…`). The workflow "Verify" runs on pushes to `main` and on pull requests.
- Private results and copies of the user's database stay in `.ast-local/` or in the session's scratchpad. Scratchpad copies are deleted at the end of the stage that made them.

## Active stage · review, merge and release of cardio and templates, then the working database (from 2026-12-30)

User request, without supervision. Permissions in the request: merge, push and release after a successful stage A; the migration of the working database in stage B after a green CI.

**Decisions of the user:** an unclear cardio line holds the import until it is answered or unticked (stays). The units stay; the longest entry is by distance, and by time when the entries of a kind have none. The CSV of workouts has no cardio, and the export page says so. The obliques keep no share without a plan, but a line for them in a plan gets an exercise like every other muscle. The templates stay.

**Stage A, review of `7e949cf..dabcf11` by the check list below, first without changing code.** Found:

| Weight | Finding |
| --- | --- |
| P2 | `12.5 km rower 30 min` is read as the date 12 May with a ride of 30 min. The same holds for `1.2 km 5:20 min` below `Bieżnia`. The entry can be stored on a wrong day without a question |
| P2 | `Bench 80x8, rower 10 min` becomes only cardio with a question, and the set is lost with the answer. On `main` it was an error of the strength line |
| P2 | A line with one more number, such as `Rower 10 min poziom 5`, asks, but the page has no way to confirm that 10 min is right |
| P3 | `20 x 25m` puts 25 m into the fields as if that were the whole distance |
| P3 | `1 h 5 min 30 s`, `25'30"` and `Bieg ~5 km` are clear and are asked about, refused or skipped |
| P3 | Part of a second typed in the preview gives an error of the server |
| P3 | **Settings › All your data in one file** does not name cardio; a sentence in the comment of `document.py` is broken |

VERIFIED without a finding: 379 answers of a temporary copy of the user's database (16 dates, also in gaps and breaks) before and after 83 cardio entries, and 392 of the demo, differ only in the cardio fields of the dashboard and of the data file; against `7e949cf` only the name of the rules differs too. 56,948 random strength texts keep every readable strength line, apart from names such as `Basen-BWx10 s`, which belong to the second P2. The same notes again add nothing, a stored day gets only its cardio and its workout stays the same. A data file from before cardio and one with it go into an empty database and in again. Weeks over the new year are right. Every template gives a full first workout on the empty database, the demo and the copy.

**Next:** the corrections with tests, the decision on the obliques, the full verification, merge, release 0.6.0a9, CI. Then stage B: a copy, a trial migration, the working database, a second copy on C: with a tried restore, a start with the shortcut. AST must not be closed by force; when it runs, stage B is left out.

## Stage before it · cardio and plan templates (from 2026-12-30)

User request, without supervision, by the standing rules of AGENTS.md. Everything after stage A stays on `feat/cardio-and-templates`, without merge or push. The user's database is not changed. A commit after each stage, a check list for the review here.

**Stage A, tidying up. Done.** `7e949cf` is pushed. The 18 folders `ast-year-*` and the four worktrees of the interrupted session are deleted, after checking that no process used them, that the worktrees had no changes, and that every commit in their reflogs is on `main`.

**Stage B, two rare cases of the rules. Done**, `ast-progression-v6` (DECISIONS 117). VERIFIED: 1989 pytest in eight parts, 298 Vitest, lint, types, build, Ruff. Before and after (`7e949cf`): 24,000 random histories with 2,017 differences, all in the two cases; 1,067 past targets of a temporary copy of the user's database and 536 of the demo without a difference; the sample results of the demo differ only in the name of the rules. The two cases:
- The lightest load of an equipment list always counts as the next one when a lighter one is used: after 9 kg with a list from 10 kg on, 10 kg and not 15.
- After two sessions of nothing but zeros the target is one available step lighter, with a clear reason. When there is no lighter one, the page says so.

**Stage C, cardio. Done** (DECISIONS 118, [plan](plans/cardio.md), migration `0013_cardio`): entries with their pace, the page Cardio, the dashboard, the import from notes with questions for unclear lines, the full export and import. VERIFIED: 2092 pytest in eight parts (one test of the dashboard did not know the new fields; corrected and passed), 304 Vitest, lint, types, build, Ruff; Playwright for cardio and the notebook, desktop and mobile; 41 pictures of the demo.
- Cardio changes nothing else: 199 answers of a temporary copy of the user's database (1,067 targets, proposals, plan, muscle map, records, data conditions and more) before and after 67 added entries, and 190 of the demo before and after 88: no difference. Against `7e949cf` only the name of the rules differs. The strength part of the preview of the user's own notes is the same byte for byte.
- The three examples: `Basen 600m x25 min` is pool, 25 min, 600 m, 4:10 min/100 m; `Basen 200m 10 min` is pool, 10 min, 200 m, 5:00 min/100 m; `Bieżnia 1.2 km 5:20 min` is treadmill, 5 min 20 s, 1.2 km, 4:27 min/km. None of them asks anything.
- The user's database stays at `0012` and needs `0013_cardio` when the branch is merged, only at an explicit request.

**Stage D, templates of My plan. Done** (DECISIONS 119): five templates fill in the form and save nothing; one line of all names an exercise. VERIFIED: 10 new pytest (each template on the empty catalog in every profile, and on the demo: every line gets an exercise of its own, at most two hints), 312 Vitest, lint, types, all 24 Playwright cases of the own plan on desktop and mobile. The full suites run once more at the end.

**Final verification:** VERIFIED on 2026-12-30: 2102 pytest in eight parts, 312 Vitest, lint, types, build, Ruff; Alembic on an empty database up, check, down to `0012`, up, down to base, up. Playwright: the full run had 176 passed, 5 skipped and one failure, `catalog.spec.ts` on desktop: the new entry Cardio had pushed the navigation under the message "saved", which then covered the link Administration in a low window. The navigation is now closer together in windows up to 52rem high, the test checks that the message covers no link, and all 91 desktop cases passed after it; the rule does not apply to the mobile layout. The pictures of the demo are taken again. The SHA-256 of the user's database is the one of before the work. Not run: the simulated year with the new rules, and the iPhone suite.

### Check list for the review

Commits on the branch: `824c6c6` (rules), `b42bc27` (cardio), `b3472ad` (templates), and the last one with the navigation and this file.

1. **Rules:** 9 kg with a list from 10 kg gives 10 kg; a grid of an increment keeps its smallest step; assistance is mirrored. Two sessions of zeros give one step less with its reason, and a message at the lightest load. No other target changes against `7e949cf`.
2. **Migration `0013_cardio`** both ways on a copy at `0012`, and a backup of `0012` with its restore.
3. **Cardio never reaches the training:** nothing but `cardio.py`, `notebook.py`, `data_file.py` and the dashboard reads `cardio_entries`. Repeat the comparison on a copy.
4. **Owner scoping** of every endpoint of cardio, the import, the export and the dashboard; 404 for the entry of another owner.
5. **The import:** the strength entries of any notes are as before; `5:20 min` is a time; unclear lines ask; the same notes twice add nothing; a stored day gets only its cardio.
6. **A behaviour to judge:** an unclear cardio line now holds back the import until it is answered or unticked. Before, it was skipped with a warning.
7. **Export and import of all data** with cardio, and a file from before it.
8. **Templates:** nothing is saved before the button; unsaved entries are asked about; a saved plan stays; hints appear at once; the one named exercise takes a logged one first.
9. **Pages** Cardio, import preview and My plan with the keyboard, at a width of 320 px and with 200 % zoom.
10. **The iPhone suite** runs only in CI, so it has not seen these pages.

### Open decisions of this stage, for the user

- Merge, push and a release; then the migration of the working database.
- Pace of the treadmill in min/km, of the elliptical and other kinds in km/h; the longest entry by distance.
- The CSV of workouts has no cardio; the file with all data has it.
- A line for the obliques in a plan stays empty when AST has to choose, because they have no share in the proposals (DECISIONS 088). So no template has one.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with this branch (2026-12-30) and say what 0.6.0a8 does not have yet. They are not tested by CI and can become stale with the next change of a page.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. The branch `feat/cardio-and-templates` waits for the review and for the user's permission to merge.
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
