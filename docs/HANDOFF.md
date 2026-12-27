# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-28

- **Release:** 0.6.0a6 on `main` ([CHANGELOG](../CHANGELOG.md)): [a lighter week by hand](plans/lighter-week.md) (DECISIONS 105 and 106) with migration `0012_lighter_weeks`, and windows that start in their first field.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Next:** the review of stage C of the active request below, on the local branch `research/year-simulation`. The other stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" run 50 for `f124031`, the release 0.6.0a6: **both jobs succeeded**, `verify` in 20 min 41 s and `iphone` in 7 min 5 s. Run 49 for `a58bb0e`, the merged lighter week, succeeded too (21 min 32 s and 5 min 40 s), and so did run 48 for `6907511`, the release 0.6.0a5 (20 min 7 s and 5 min 41 s). The limit of `verify` is 25 minutes, and pytest takes 12 of them; its time varies by some minutes from run to run. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`). The commits after `f124031` change only documents and are not pushed.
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

## Active request · The lighter week on `main`, the working database, a simulated year (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage. When a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Stages A and B are done** on 2026-12-27: the lighter week is on `main`, released as 0.6.0a6 with a green CI, and the working database is at 0012. Tasks and results are in the [archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012".

**Stage C · A simulated year of use,** branch `research/year-simulation` from the new `main`. The aim is to find errors and odd behaviour, not to prove that the rules are good for a person; the report says so. First write down what counts as an error, only then run:

- many artificial people for 52 weeks, 2 to 4 workouts a week, with a hidden true strength, fatigue and a random error. The person does what AST proposes, sometimes something else. A fixed seed, a repeatable result;
- situations: a pause of 1, 3 and 8 weeks, an illness, a weaker month, a change of plan and profile, lighter weeks, swaps, no RIR, a mistyped load and its correction, workouts entered later, two gyms, the turn of the year and the change of the clock;
- check: sudden jumps and drops of loads, a standstill while strength grows, loads that cannot be done several times in a row, the order of the modules, muscles left out for weeks, contradictory messages, server errors, export and import after a year;
- the speed of the pages and the size of the database at about 200 workouts and after 5 years;
- walk through some weeks at the end of such a year in the browser and look at the pages that are full by then.

Fix errors that disagree with the described rules, with tests. When an odd result agrees with a rule, do not change the rule: describe an example, how often it happens and a proposal. Results in `research/`, a fast version of the simulation among the tests. No merge and no push; a checklist for the review in this file.

**State of C, VERIFIED on 2026-12-28,** on the local branch `research/year-simulation`, not merged and not pushed. The criteria were committed before the first run (`6e571b0`, [plan](../research/year-simulation-plan.md)); results, examples and proposals are in the [report](../research/year-simulation.md).

- **No error of the program was found,** so no code of it has changed: the branch adds `research/`, one test file and documents. 48 people did 7,398 workouts, and 103,181 targets worked out a second time are all the same, as are 2,683 loads of own plans in a further run.
- **Nine odd results agree with the rules.** The four that matter most: many more repetitions than asked keep the same load (L12); one light session of an exercise, for example in another module of a plan, brings its heavy target down for months (L7); **Save targets** changes the targets after a change of the range (T3, also seen in the browser on the demo); "declining" is shown mostly without a fall of strength (C4).
- **Speed and size:** every answer within 0.64 s after a year and 1.65 s after five; 6 and 10 MB.
- **Browser** (Chrome): 20 full pages, wide and as on a phone, and six weeks of training at the end of a year, without a problem. In an earlier run the tab crashed once, while eight simulations used the whole processor; not seen again.
- **Checks:** 1843 pytest in 69 files, and Ruff over `backend`, `scripts`, `tests` and `research`. Vitest, ESLint, the build and Playwright were not repeated, because nothing that they test differs from `main`.

**Checklist for the review of C:**

1. **The criteria came first.** `6e571b0` is older than the first run. Compare "Later changes" of the plan with the checks: no limit is wider, but 21 results of the first run of 48 people changed their kind from error to odd or to a mistake of the check. D3 with T3 is a matter of opinion: is it an error?
2. **The light session (finding 2):** does it follow from DECISIONS 094, as the report says, or does it break "each line reads the sessions of its own module" in [own-plan.md](plans/own-plan.md)?
3. **The referee is independent.** `year_referee.py` imports nothing from `ast_app`. Read it against METHODOLOGY, "V0.3 adaptive progression". It does not judge a target whose range has just changed, and the loads of a plan only where it is certain which sessions a line reads (`check_plan_load`).
4. **What the checks leave out:** `described_rules`, `UNKNOWN`, and `continue` in `check_targets`, `after_lighter_week`, `saved_targets` and `look_back`. Is something hidden there?
5. **The people:** `Body` and `make_person`. Do they do what the plan says, and does nothing of the hidden strength reach AST?
6. **Repeatable:** the same seed gives the same result (a test, and `--people 2 --weeks 12` twice).
7. **The clock:** `simulated_clock` replaces the date in every module of AST that asks for today. Is one left out?
8. **The tests** take 17 s on an idle computer. `verify` in CI already takes 20 to 22 of its 25 minutes.
9. **The databases are temporary,** and the scripts never open `.ast-local`.

**Decisions for the user:** which proposals of the report become rules (each needs a new version of the rules), first findings 1 to 4; whether the limit of `verify` in CI rises or its tests are split.

**Report at the end:** each stage apart, hashes, tests, CI, the state of the working database and its copies, the errors found by weight, proposals for changed rules with examples, decisions for the user.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a6 (2026-12-27). They are not tested by CI and can become stale with the next change of a page.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. Review of `research/year-simulation` by its checklist above and the decisions of the user on the proposals. Then merge the branch, or keep only what is wanted of it.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
