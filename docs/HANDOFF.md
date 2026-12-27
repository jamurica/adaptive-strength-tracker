# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-27

- **Release:** 0.6.0a5 on `main` ([CHANGELOG](../CHANGELOG.md)): stage 2 of the [own training plan](plans/own-plan.md) (DECISIONS 095 to 100), the [larger catalog](plans/larger-catalog.md) and the variety decision (DECISIONS 101 to 103). Migration `0011_plan_targets_and_hints` since 0.6.0a4, and `python -m ast_app.seed` for the new exercises.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the merge of the lighter week, stage C of the active request below. Its review is done. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 48 for `6907511`, the release 0.6.0a5: **both jobs succeeded**, `verify` in 20 min 7 s and `iphone` in 5 min 41 s. Run 47 for `3e9bdb4`, the merged catalog, passed too (16 min 23 s and 5 min 4 s). The limit of `verify` is 25 minutes; its time varies by some minutes from run to run. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). The commits after `6907511` change only documents and are not pushed.
- **Working database** `.ast-local/ast.sqlite3`: at `0011_plan_targets_and_hints` since 2026-12-27, with the 121 exercises of 0.6.0a5 since the same day ([archive](handoff-archive.md), "The working database with the larger catalog"), profile Hybrid (the default, no choice stored), no goals, no saved proposal and no plan. A copy from before the exercises and a second copy from after them are checked. Change it only at the user's request, after a backup.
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

## Active request · The lighter week on `main`, the working database, a simulated year (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Stage A · Bring in the lighter week.** The review is done, so check only its fixes (`4e90c2b`) and that without a lighter week the results are identical to `main`. Also:

- the case that was left open, a more careful load after the week (for example 102.5 kg instead of 115 kg): find the cause. If it can be removed simply and without an effect on other results, fix it with a test; otherwise leave it, describe it in METHODOLOGY and show the reason on the page;
- dialogs: the keyboard starts in the first field and not at **Close**; in dialogs without fields, at the safe action.

Full verification, merge into `main`, push, delete the merged branch, CI with the iPhone suite. Confirm the CI result of the release 0.6.0a5 in this file as well. Then a new version number and the CHANGELOG.

**Stage B · The working database, only after stage A is done and its CI is green.**

- Make sure that AST is stopped. If it runs, do not stop it by force; skip stage B.
- Make a copy, check it, and try migration 0012 on a separate copy.
- When everything agrees, migrate the working database and compare the results before and after. The user may have added workouts or a plan meanwhile; that is no disagreement. Do not switch a lighter week on.
- Make the second copy on C: and check that it can be restored; start AST with its shortcut, check it and close it.
- At any disagreement leave the database unchanged or restore the copy, and describe it in the report.

**Stage C · A simulated year of use,** branch `research/year-simulation` from the new `main`. The aim is to find errors and odd behaviour, not to prove that the rules are good for a person; the report says so. First write down what counts as an error, only then run:

- many artificial people for 52 weeks, 2 to 4 workouts a week, with a hidden true strength, fatigue and a random error. The person does what AST proposes, sometimes something else. A fixed seed, a repeatable result;
- situations: a pause of 1, 3 and 8 weeks, an illness, a weaker month, a change of plan and profile, lighter weeks, swaps, no RIR, a mistyped load and its correction, workouts entered later, two gyms, the turn of the year and the change of the clock;
- check: sudden jumps and drops of loads, a standstill while strength grows, loads that cannot be done several times in a row, the order of the modules, muscles left out for weeks, contradictory messages, server errors, export and import after a year;
- the speed of the pages and the size of the database at about 200 workouts and after 5 years;
- walk through some weeks at the end of such a year in the browser and look at the pages that are full by then.

Fix errors that disagree with the described rules, with tests. When an odd result agrees with a rule, do not change the rule: describe an example, how often it happens and a proposal. Results in `research/`, a fast version of the simulation among the tests. No merge and no push; a checklist for the review in this file.

**Report at the end:** each stage apart, hashes, tests, CI, the state of the working database and its copies, the errors found by weight, proposals for changed rules with examples, decisions for the user.

**State of A, VERIFIED on 2026-12-27:**

- **The fixes of the review** (`4e90c2b`): read again, no finding.
- **Without a lighter week as on `main`:** one demo database with a plan, goals, saved targets and proposals, made by the code of `main` and read by both: 327 answers. The only differences are the new empty fields, the two shares, the count for the next stages and the empty table of the data file. After four weeks that were switched on and undone the answers are the same again.
- **The more careful load after the week: found and fixed.** After sets far above the range the ordinary load is worked out again and rises, for example from 100 to 125 kg. Its 90% (112.5 kg) is still above the last load, and with the usual number of sets the workout was read as a heavier one in spite of the week. It happens with one module as well: in 34 of 300 random plans, and in 79 of 300 with the exercise in two modules. A lighter target above the last load now has fewer sets than usual, or with one usual set the last load, so its other results stay as they were. 0 of 1167 and 0 of 720 after it; three more tests. The only targets that still differ are those where the days without the exercise make a gap, as described.
- **Dialogs:** the keyboard starts in the first field, without a field at the button that changes nothing, and in the page to photograph at Close. Checked in nine dialogs by the browser tests.
- 1839 pytest, 291 Vitest, Playwright on desktop and mobile in six parts: 169 passed, 5 skipped. Ruff, ESLint, `tsc`, build, `pip check`; Alembic up, `check`, down to 0011 and to the base, and up; the seed twice.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a5 (2026-12-27). They are not tested by CI and can become stale with the next change of a page.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. At the user's request: fast-forward `main` to `feat/lighter-week`, push, and wait for CI with the iPhone suite. Only then, also at the user's request and after a backup, migration 0012 on the working database; until then AST on this computer has to run from `main`, because the code of the branch needs the new table.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
