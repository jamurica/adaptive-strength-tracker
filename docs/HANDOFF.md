# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-25

- **Release:** 0.6.0a2 on `main`: the workout screen (V0.6a) and the backup in a second place (V0.6b), both after an independent review ([plans/V0.6.md](plans/V0.6.md), sections 14 and 16; DECISIONS 074, 076, 077). No migration since 0.5.0a1.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Train** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the review and the merge of stage C below, then V0.5b and the stages that wait for data ([ROADMAP.md](ROADMAP.md)).
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 34 for `77a168d` on `main` (stage B): **both jobs succeeded**, `verify` in 8 min 59 s and `iphone` in 4 min 7 s. Run 33 for stage A had failed in one browser test that depended on the entries of other tests; the program was right, and the test has exercises of its own now ([archive](handoff-archive.md), "Names, the proposal at once, a shortcut").
- **Working database** `.ast-local/ast.sqlite3`: at `0006_v05a` with 57 catalog exercises, no goals and no saved proposal (2026-12-24, after a checked backup). Migrate it only at the user's request, after a backup. `feat/pc-completions` needs `0008_obliques`.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

## Active stage

**User request, 2026-12-25, unattended: three stages.** Decisions of the user after the last stage:

- the question about equipment stays when at least two devices were used at the gym, and it blocks finishing a workout and the import; a draft can always be saved;
- the gym is not stored with a workout; the gym as the title of a workout without a name stays;
- old sets without equipment are not filled in, neither by hand nor by a script;
- of the proposals C to G, D, E and F are implemented; C and G are postponed.

**Rules for all stages:** the user's database is not changed and not migrated; trials run on demo data or on a temporary copy that is deleted at the end. No private data and no private paths in the repository. The iPhone suite runs in CI only. A commit and this file after each stage.

**Stage A: done.** Seven findings (four P2, three P3), all fixed, on `main` as `905968f` ([archive](handoff-archive.md), "Additions on the PC: rows of sets and a gym"). Left for the user: a draft opened again shows the gym of its equipment, and then the question counts as if the gym had been chosen.

**Stage B: done.** D, E and F are on `main` as `77a168d` ([archive](handoff-archive.md), "Names, the proposal at once, a shortcut"). The shortcut stays on the user's desktop.

**Stage C: completions**, branch `feat/pc-completions` from the new `main`. First a short plan in `docs/plans/`, then implementation without waiting, a commit after each point: (1) a Settings page: repetition ranges, limits of the muscle map, the window for matching the body mass, the usual number of exercises and sets; defaults and environment variables work as before. (2) Names remembered from notes: a list, a change of the exercise, deleting. (3) Full export and import: beside the CSV also goals, repetition ranges, remembered names, saved targets and proposals; a test finds a new table that is missing in the export. (4) Obliques in the vocabulary, on the map and in the catalog's exercises; results of other muscles do not change without a description in the report. Migrations in both directions, owner scoping, tests, USER_GUIDE. No merge and no push; a checklist for the review here.

When the limit comes near: write the full text of the remaining stages here and stop. The report: findings, hashes, tests, CI, the trials on the copy (without private data in the repository), decisions for the user.

### Stage C: completions (branch `feat/pc-completions`, local, not merged and not pushed)

Plan: [plans/PC-completions.md](plans/PC-completions.md). One commit for each point.

- **Point 1, Settings: done** (DECISIONS 084). Migration `0007_settings`, `user_settings.py`, GET and PUT `/settings`, the page `#/settings`, tests on both sides. Checks on 2026-12-25: 1180 pytest, 207 Vitest, Ruff, ESLint, TypeScript; Playwright for settings, Next workout, the map and progression on both devices.
- **Point 2, remembered names: done** (DECISIONS 085). `remembered_names.py` with GET, PUT and DELETE `/notebook/names`, the list on Settings and a link from the import. No migration. 1188 pytest, 208 Vitest; Playwright for settings and the import on both devices.
- **Point 3, everything in one file: done** (DECISIONS 086). `data_file.py`, "AST data" v1, export, preview and import on Settings. No migration. 1241 pytest (53 new), 210 Vitest, Ruff, ESLint, TypeScript; Playwright for settings on both devices. On demo data (451 KiB) the import takes about 1.2 s. On a temporary copy of the user's database: exported (282 KiB), imported into an empty database with the catalog, exported again with the same rows; all 122 API responses are the same, and a second import adds nothing.
- **Point 4, obliques: done** (DECISIONS 087). Migration `0008_obliques`, the region on the map, two leg raises and three new exercises in the catalog, no share in the proposals.
  - **Comparison before and after**, 256 responses each on demo data and on a temporary copy of the user's database (volume, map, overview, targets and proposals for 16 weeks, sizes, gyms, records, goals): the only differences are the rows of the obliques, the two exercises and the version of the map. After the seed with the three new exercises nothing else changes either. The hash of `ast-plan-v2` is the same, and `research/planning_replay.py` gives the committed report again.
  - **The copy of the user's database** goes up from `0006_v05a` and down again with the same rows in every table.

**Checks of the whole branch, 2026-12-25:** 1252 pytest in seven groups, 210 Vitest, Ruff, ESLint, TypeScript, build, `pip check`; Alembic on a scratch database up, `check`, down to `0006_v05a` and to base, up; seed 60, then 0. Playwright as in CI, one run and one database for both devices: 129 passed, 5 skipped. The run before it had found that a new settings test depended on a proposal another test had accepted; the program was right, and the test no longer depends on it. axe-core on Settings, its three dialogs, the map and Next workout at 1366 and 390 pixels: no violation, nothing to scroll sideways, no error in the console. Six deliberate faults in point 4 were all found. The images of README and USER_GUIDE are new, from demo data. The iPhone suite has not run on this branch. The temporary copies of the user's database are deleted, and the original was only read.

**Checklist for the review of `feat/pc-completions`:**

1. **Settings:** an empty field follows `.env` or the default, as on `main`; a value of one owner never reaches another; the limits of the map are set together or not at all.
2. **Settings:** the body-mass age reaches every page that uses body mass (records, strength, targets, proposals, goals, dashboard, workout result), and no page still reads `Settings` directly.
3. **Size:** a choice on **Next workout** goes first, then the own default, then the medians; a waiting proposal keeps its size.
4. **Remembered names:** a change or removal touches no saved workout; a merged exercise stands for its target; the pasted text survives the visit to the list.
5. **File, export:** every table and column with personal data is in the file or named with a reason; no other owner's row and no user ID.
6. **File, import:** nothing here is changed or deleted; matching by name never joins two different exercises; stored documents point to the right exercises and equipment; a broken file stores nothing; the preview and the import agree.
7. **File, limits:** a file of 20 MiB, a damaged or foreign JSON, a file from a newer version, and the rules versions in it (shared by all owners later, V0.6c–d).
8. **Obliques:** the migration on a database with edited, renamed and merged exercises; the downgrade; whether the assignments in the catalog are right.
9. **Obliques:** proposals do not change, also when the history has an exercise only for the obliques.
10. **Migrations** `0007_settings` and `0008_obliques` on a copy, before the user's database is migrated.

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
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation) are not tested and can become stale.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **Obliques in the proposals** (DECISIONS 087): a share would let AST propose exercises for them, but takes from every other region and needs `ast-plan-v3`. Now they have none.
- **A draft opened again** shows the gym of its equipment, and the question about several devices then counts as if the gym had been chosen (stage A).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. The user, or an independent reviewer, reviews `feat/pc-completions` with the checklist above. It is local: not merged and not pushed.
2. After that, at the user's request: fixes, merge to `main`, push, CI with the iPhone job. Then a backup, the migration of the user's database (`0007_settings`, `0008_obliques`) and `python -m ast_app.seed` for the three new exercises.
3. Until then the working copy stays on `main`: `start.ps1` and the shortcut refuse to start code with a newer migration than the database. To try the branch, use demo data ([README](../README.md#try-the-demo-data)).
