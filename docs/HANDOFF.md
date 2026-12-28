# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-28

- **Release:** 0.6.0a7 on `main` ([CHANGELOG](../CHANGELOG.md)): the rules corrected after a simulated year (DECISIONS 107 to 112), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the active request below. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 54 for `462ccd3` failed in one new test, which was wrong and is corrected in `3e02e40` (below). A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
- **Branches on origin:** `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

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

## Active request · Review of the changed rules, then the repository as a portfolio (from 2026-12-28)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is not changed; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Decisions of the user before it** (DECISIONS 111): the missed aim of 25% fewer standstills is accepted, because those that the change was about fell from 34 to 1, and the report says so without a new limit; the protection of a heavy and a light line stays limited to an exercise in two modules; standstills inside the range get no rule and are a topic for real workouts in the ROADMAP.

**Stage A · Independent review of `feat/rules-after-simulation`** by its checklist of 11 points, first without changing code, with examples worked out by hand: repetitions above the range (the largest possible step, small dumbbells and stacks with steps of 15–20%, low RIR, a gap, discomfort, a lighter week, body mass and assistance); two lines of one exercise (a changed plan, a plan switched off, a workout entered later, a line without a history of its own); saving targets before and after a workout and after a change of the profile; no word about a decline from the removed rule; whether each of the 6 changed targets of the user's data follows from the rule. Correct P1, P2 and clear P3 with tests. New screenshots, full verification, merge into `main`, push, delete the branch, CI with the iPhone, a new version and CHANGELOG, the local Polish guides.

**Stage B · The repository as a portfolio,** branch `docs/portfolio` from the new `main`, **without merge and push**. The reader is a recruiter or a data engineer who has 2 minutes and does not know the project. First write down what they do not understand today, then correct it:

- README of about 700–900 words: what it is and for whom in two sentences, one good screenshot at the top, the technologies, a simple diagram of the architecture, 4–6 screenshots instead of the whole table, the demo in a few commands, the status of CI, links to the rest. The instructions for updates from old versions, the backups and the whole gallery go to `docs/`; nothing is lost and no link is broken.
- A section about the method, with real numbers of this repository: aim and limit set before a study, forecasts without a probability, the rejected careful start, the simulated year that changed the rules, and the rejected label "Declining". Also what did not work out. Say plainly that a simulation does not prove that the rules are good for a person.
- Honest limits: one user, artificial demo data, heuristics without a source.
- One sentence on how the project was made: the code was written with Claude Code; scope, decisions and methodology are the author's. No exaggeration either way.
- `docs/README.md` as a table of contents: what to read in 5, 15 and 60 minutes. The working documents (HANDOFF, archive) stay, but not in the foreground.
- Try the installation and the demo step by step in an empty folder, exactly by the README.
- Unused files and dependencies are only listed, nothing is removed. The history of git is not rewritten.
- No licence is added: options with a recommendation go to the user. Suggest a description and topics for GitHub, which the user enters.

**Report at the end:** findings, hashes, tests, CI, what changed in the README, the whole text of the new README, decisions for the user.

**Stage A is done** on 2026-12-28: two P2 and some P3 findings fixed, released as 0.6.0a7 on `main` (`d79fea0`), CI run 53 green with the iPhone ([archive](handoff-archive.md), "Review of the changed rules, release 0.6.0a7").

**After it, CI run 54** for `462ccd3`, a commit with documents only, failed in one browser test on the size of a phone: `goals.spec.ts`, "a lower estimate is a plain fact on every page". The test was new in stage A and wrong, not the program: every page has a reference date of its own, and the test could fill the field of the page before it. With the change of the page delayed by 400 ms the old test fails and the corrected one passes, on desktop and mobile. CI run 55 for the correction, `3e02e40`: all jobs succeeded, with the iPhone.

### State of B, on the local branch `docs/portfolio`

**What a reader with 2 minutes does not understand today,** written before any change:

1. The first paragraph is one block of nearly 250 words with the names of pages (Quick entry, Log set by set, Hybrid). It does not say what is special, or why the project exists.
2. Words of the project stand without an explanation: RIR, e1RM, module, comparison group, V0.6c, "explainable adaptive progression".
3. No technologies, no architecture, no tests and no state of CI. A data engineer has to open the code to see that the rules are pure functions.
4. **The strongest part is hidden:** limits set before a study, rejected features and the simulated year are in `research/` and DECISIONS, and the README does not mention them.
5. 24 screenshots in a table and 14 more of a phone. Nothing says which one matters.
6. Half of the text is for one person who upgrades an old database: six upgrade sections, backups, the task scheduler.
7. The demo comes after the setup of an own database and needs two terminals.
8. No limits are named: one user, artificial demo data, numbers without a source.
9. Nothing says who made it and how.
10. `docs/` has 15 documents without an index. HANDOFF and an archive of 3,600 lines look as important as ARCHITECTURE.

**Done,** not merged and not pushed:

- **README** of about 900 words, code and tables included, before 4,100. Two sentences, one picture, technologies, a diagram, the method with its numbers, limits, the demo in eight commands, four more pictures, how it was made.
- **Moved word for word,** checked line by line: [TOUR](TOUR.md) (features and all pictures), [SETUP](SETUP.md), [UPGRADE](UPGRADE.md), [BACKUP](BACKUP.md), [DATA_TRANSFER](DATA_TRANSFER.md). [docs/README.md](README.md) is the index for 5, 15 and 60 minutes.
- **Corrected before the end:** the first text said that every limit was committed before its study. That holds for the simulated year (`3e6ed7d`) and the changed rules (`9ff3881`). The limit of the first weight was set before the results and committed with them, and the one for forecasts was chosen on the demo. The README now says so.
- **Links:** every link in 48 documents is checked, none is broken. `start.ps1` names SETUP instead of the README in its messages.
- **Four new pictures** of the demo, cut for the README: `next-workout-top`, `goal-chart`, `strength-chart-only`, `notebook-import-top` (`npm run screenshots`).
- **Tried in an empty folder,** VERIFIED on 2026-12-28 from a clone of this branch: every command of the README (28 s up to the demo), five pages opened in Chrome without an error; then SETUP for an own database with `start.ps1 -Check`, `pip check` and `alembic check`. The address of the clone was the local repository, because the branch is not pushed, and the browser was opened by the test (`-NoBrowser`).
- **Checked:** 122 pytest that read documents or scripts, Ruff, ESLint, `tsc`, and the README with its diagram rendered locally.

**Unused, only listed.** Nothing was removed:

- `docs/images/train-mobile.png`: no document shows it; `npm run screenshots` takes it.
- `best_value` in `analytics/sessions.py`, `EquipmentOptionRead` in `notebook.py`, the texts `shortName` and `csvRequired` in `messages.ts`: no use found.
- About 80 `export` words in `frontend/src` for names that only their own file uses. Harmless.
- `scripts/backfill_personal_aliases.py` is only for databases from before 0.3.1.
- Dependencies: every one is used. `httpx` is not imported, but the test client of FastAPI needs it.

### Decisions for the user, from stage A

- **A very large step to the next load.** Where the next load is a third heavier or more (a stack with 5 kg steps up to 15 kg, dumbbells up to 3 kg), AST's own estimate says that the target cannot be reached once. It was so at the top of the range before, and now also above it. Hold there and aim for more repetitions?
- **A new plan with a heavy and a light line:** before the first session of each, both start from the last session of all, for example a light one. A `start` load in the plan counts only for an exercise without history.
- **A single maximum outside the plan** (95 kg × 1) counts as a session of the heavy line and holds its load once.

### Decisions for the user, from stage B

- **Merge and push** of `docs/portfolio`.
- **A licence.** Today there is none, so others may read the code and not use it. Recommended: MIT, short and known to every reader. Apache-2.0 adds a patent clause; AGPL-3.0 obliges whoever runs a changed version for others to publish it; no licence keeps everything open for later. A version that was published under MIT stays under MIT.
- **Description for GitHub:** "Strength-training log that works out the next workout and says why. Python, FastAPI, SQLite, React. Rules are pure functions, tested against limits set in advance and on a simulated year."
- **Topics:** `python`, `fastapi`, `sqlalchemy`, `sqlite`, `react`, `typescript`, `playwright`, `data-analysis`, `forecasting`, `simulation`, `strength-training`, `workout-tracker`.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a7 (2026-12-28). They are not tested by CI and can become stale with the next change of a page. After the merge of `docs/portfolio` three links of the user guide and one of the notation to sections of the README have to go to SETUP, UPGRADE, BACKUP and USER_GUIDE.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. At the user's word: merge `docs/portfolio` into `main` by fast-forward, push, CI. Then the links of the local Polish guides and, if chosen, the licence.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
