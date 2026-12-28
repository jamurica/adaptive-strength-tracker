# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-28

- **Release:** 0.6.0a6 on `main` ([CHANGELOG](../CHANGELOG.md)): [a lighter week by hand](plans/lighter-week.md) (DECISIONS 105 and 106) with migration `0012_lighter_weeks`, and windows that start in their first field.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the active request below. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 50 for `f124031`, the release 0.6.0a6, was the last one with a single job of 20 min 41 s. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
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

## Active request · CI in parts, the simulated year on `main`, changed rules (from 2026-12-28)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is neither changed nor migrated; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every point. When a limit comes near, write the whole content of the remaining points here and stop. End on `main`.

**Stage A · Order, and the simulation on `main`.** Push `402f74b`. Split the job `verify` into parallel parts, each clearly below its limit, without removing or weakening a test. Independent review of `research/year-simulation` by its checklist, above all of the 21 "errors" that stopped being errors: is every reason right? One that is an error after all is corrected with a test in stage B. Then merge into `main`, push, delete the branch, CI with the iPhone.

**Stage B · Changed rules,** branch `feat/rules-after-simulation` from the new `main`, a commit of its own for each and a new version of the rules where it is needed. Before every change, write down how to tell that it helped and what must not get worse. The decisions of the user:

1. **Saved targets after a change of the range** (proposal 3): correct it. **Save targets** alone must not change a target on the page.
2. **The same exercise in two modules of a plan with different ranges** (proposal 2): correct it in both directions. A light workout of another module does not take the heavy line back, and a heavy one does not push the light line up. A real decline in the same module and a break work as before. With the exercise in one module, or with equal ranges, nothing changes.
3. **Repetitions far above the range** (proposal 1): do it. Today 12 kg × 10 raises the load and 12 kg × 13 keeps it. A result above the range gives at least what the top of the range would give, with the same exceptions: low RIR, discomfort, a break, a lighter week. At a large step between dumbbells the page says that there can be fewer repetitions at first. Check whether the load then goes up and down every few workouts.
4. **"Declining"** (proposal 4): a label that is usually wrong cannot stay. Replace it at once by a neutral fact, for example "estimate 4.3% lower than four weeks ago", without a word about a decline. Apart from that, try the comparison of the best results of two periods of 4 weeks in the simulation. Fix the limit before the run and use other seeds than for the design. The label comes back only if the limit is passed; also check how many real declines it misses.

After the changes repeat the whole simulation on new seeds, with a table before and after: standstills, workouts below the range, large drops, circling of the load, strength after a year. A change that breaks more than it mends is taken back, with the reason. On a copy of the user's database show how many targets and proposals change and why; the loads only in the report to the user and in `.ast-local/`, not in the repository.

METHODOLOGY, USER_GUIDE, the local Polish guides, tests, full verification with Playwright. Stage B without merge and push; a checklist for the independent review in this file. **Report at the end:** hashes, tests, CI, the table before and after, the effect on the user's targets, whether a migration is needed, decisions for the user.

**State of A: done.** `402f74b` pushed, CI run 51 succeeded. CI split into `code`, `python` in three parts, `browser` for desktop and for mobile, `verify` as their result, and `iphone` (`tests/parts.py`). 1853 pytest passed in three parts. The review is done: 17 of the 21 reasons are right, the four targets after a lighter week (D3) are an error, corrected by decision 1. Merged and pushed as `cdf1e5e`, branch deleted. CI run 52 succeeded in 5 min 42 s, with the iPhone (5 min 28 s, its longest job).

**State of B** on the local branch `feat/rules-after-simulation`, not merged and not pushed. Criteria before every change: [rules-after-simulation-plan.md](../research/rules-after-simulation-plan.md).

| Point | State |
| --- | --- |
| 1 · Saved targets | Done, `969ede9`, `ast-progression-v4`, DECISIONS 107 |
| 2 · Heavy and light line | Done, `82e12df`, `ast-own-plan-v3`, DECISIONS 108 |
| 3 · Above the range | Done, `1449bca`, `ast-progression-v4`, DECISIONS 109. Kept: no limit for "not worse" was broken |
| 4 · "Declining" | The neutral fact is done, `9034e0e`, `ast-forecast-v2`, DECISIONS 110. The other rule for the label is true in 14% of its weeks, the limit was 70%, so the label stays away |
| Simulation before and after | Done, `f8c53f2`: seeds 20270111 and 20270122, 48 people each, 52 weeks ([report](../research/rules-after-simulation.md)). Standstills 186 → 155 (17%; the aim of 25% is missed), sessions below the range 4.5% → 5.1%, large drops 71 → 14, circling 1.26 → 1.07 per 100 sessions, strength the same by design. All 19 checks for errors silent |
| Copy of the user's database | Done 2026-12-28 on a temporary copy, deleted. 6 of 23 targets of that day change, all by point 3 and none downwards; over 37 dates 286 of 639 (195 heavier loads, 91 with more repetitions at the same load). The choice of exercises does not change. The loads are in `.ast-local/rules-after-simulation-effect.md` |
| Full verification | VERIFIED 2026-12-28 on the branch: 1888 pytest in three parts beside each other (4 min 21 s), Ruff, `pip check`, `alembic upgrade head` on an empty database and `alembic check`, ESLint, `tsc` and build, 292 Vitest, Playwright with Chrome: desktop 87 passed, mobile 82 passed and 5 skipped. The iPhone suite did not run for the branch; it runs in CI after a push |

**No migration is needed.** The new versions of the rules get their rows in `model_versions` when something is saved for the first time.

### Checklist for the independent review of `feat/rules-after-simulation`

1. **The criteria came first.** `research/rules-after-simulation-plan.md` is older than every change of a rule, and the margin of the label (`edfa18e`) is older than the runs on the new seeds. Is each entry under "Later changes" fair?
2. **Saved targets** (`range_at` in `analytics/progression.py`): the range of the last target saved before the session, else of the first one after it. Try: save on the day of the workout before and after logging it; two changes of the range without training; a workout entered later with an earlier date; deleting a workout.
3. **Heavy and light line** (`closest_range`, `placed`, `own_sets` in `planning/own_workout.py`): are 10% and "load and repetitions have to agree" reasonable? Try: three ranges, assistance, a gym without a device, a break, a lighter week, a plan whose range was changed.
4. **Nothing changes for one module or equal ranges.** The random comparison was 600 histories. The other side of this: with one module, a light workout outside the plan still moves the line.
5. **Above the range** (`_progress`, `_gives_more`, `above`): can a result above the range still give less than its top? The test cuts 3,000 random histories; sets of more than 15 beside a set below the range are left out there, because they have no estimate. Is that exception acceptable?
6. **The exceptions:** RIR of 1 or less in every set, discomfort, a gap, a break, a lighter week, the limited rise of the profiles Strength and Hypertrophy, assistance and added weight.
7. **`large_step`:** shown on All targets and on Next workout, not in a gap, not beside a lighter load. Is 10% a good limit?
8. **"Lower" instead of "declining":** no text of the program calls it a decline. The state in the API changed its name; does anything read the old one?
9. **The simulation:** are the numbers of the table defined as in the plan? "Before" ran without the referee. The people of the heavy and light plan are new, and most of the large drops before came from them.
10. **The missed aim** (standstills) is in the report, the decision and the changelog. Is the explanation by causes right?
11. **Documents:** METHODOLOGY, USER_GUIDE, ARCHITECTURE, DATA_DICTIONARY, own-plan.md, CHANGELOG, the four replays. The screenshots in `docs/images` still show the old targets of the demo and are renewed with the next release.

### Decisions for the user

- **Merge** the branch after its review, or without one.
- **A line in one module only** still follows a light workout done elsewhere. The request said that nothing changes there. Should the rule of point 2 hold for it too?
- **Standstills inside the range** (126 of the 186) are now the largest group. Nothing is planned for them.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a6; the user guide also has the changed rules of `feat/rules-after-simulation` (2026-12-28). They are not tested by CI and can become stale with the next change of a page.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Independent review of `feat/rules-after-simulation` by the checklist above. Then, at the user's word, merge, push and CI with the iPhone.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
