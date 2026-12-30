# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-30

- **Release:** 0.6.0a9 on `main` ([CHANGELOG](../CHANGELOG.md)): cardio, templates for a plan, the obliques in a plan and two rare cases of the rules (DECISIONS 117 to 121), with the migration `0013_cardio`.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). The further stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, and run 58 for `06d6829`, the release 0.6.0a8, succeeded in every job, with the iPhone, and so did run 60 for `f05b3b3`, the release 0.6.0a9. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0013_cardio` since 2026-12-30, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan, no lighter week and no cardio. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "Review, merge and release of cardio and templates, then the working database"). Change it only at the user's request, after a backup.
- **Branches:** the released work is on `main`; the study below is on the local branch `research/openpowerlifting`. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged).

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

## Active stage

**OpenPowerlifting study** (user request of 2026-12-30, without supervision), branch `research/openpowerlifting` from `main` at `76678ed`. Research only: no change of the program, no use of the user's database, **no merge and no push**. End on `main`.

**Aim:** see in real people how maximal strength changes over time and which simple forecasts work. The earlier studies of AST use artificial data and one log.

**Content of the stages, from the request:**

- **A · Data.** The set from the official page of OpenPowerlifting, with its licence and its wish for attribution. The file stays in `.ast-local/`, with date, version and SHA-256. Only code and aggregates go into the repository, no names and no single lifter; tests use an artificial sample. The libraries are a separate optional dependency group, not in the program.
- **B · Protocol, committed before any result is computed:**
  - who enters (one kind of equipment, full meets, minimal starts and gaps), with the number of people lost at each step;
  - question 1: the pace of change by experience, level, age and sex, within the same person;
  - question 2: a forecast of the next result at about 3, 6 and 12 months: no change, the person's last pace, the mean pace of similar people, a blend of both, one simple machine-learning model;
  - question 3: when the last pace is better than "no change", which concerns the goal rule of AST;
  - measures: error in percent, overestimates separately, coverage of 80% intervals, and the limit for "better" set beforehand;
  - split: training on earlier years, test on later years and other people. The test part is opened once, after the code is frozen.
- **C · Analysis** on the working part, then one run on the test. Uncertainty by person. Checks: leaks, shared names, body weight, failed attempts, weaker lifters who disappear, regression to the mean, other reasonable choices.
- **D · Report** `research/openpowerlifting.md` in English, at most 1,500 words, 4 to 6 charts, with what failed and the limits. It says plainly that these are competitors and single maximal attempts, so it tests no AST rule for sets of 8–10 and shows no causes. One command gives every number and chart again. A changed goal rule is only proposed. README: one row in the table of studies.
- **Then** a separate agent without knowledge of this work checks the protocol and leaks and computes the main numbers again from the data. Its findings are corrected; changes after the test was opened are stated openly.
- **In Polish, only in `.ast-local/`:** two pages for the user in simple words, with questions a recruiter may ask and short answers.
- **Final report to the user:** hashes, counts, main results, whether the limit was met, the agent's findings, computing time, decisions for the user.

**State:**

| Step | State |
| --- | --- |
| A · Download and licence | VERIFIED 2026-12-30: `openpowerlifting-latest.zip` from `openpowerlifting.gitlab.io/opl-csv`, downloaded 2026-12-30T10:48Z, version 2026-12-26, revision `a3d94123`, SHA-256 `b42cf1ce…88ce15`. Public domain; attribution is asked for, not required |
| B · Protocol | VERIFIED 2026-12-30: [openpowerlifting-protocol.md](../research/openpowerlifting-protocol.md), committed before any result. Until then only the structure of the file and the counts of people were computed (`research/opl_data.py`, `research/opl_origins.py`) |
| C · Working part | VERIFIED 2026-12-30 with `research\opl_study.py` (about 3 minutes): the leak checks pass; the last pace loses against "no change" at every horizon and in every group; the trees save 14–15% of the error, but are too high too often for the third condition. Changes before the test: end of the protocol |
| C · Test part | VERIFIED 2026-12-30: opened once at 11:09:10Z with the committed code `7cd39ae`; the untouched results are in `a17a89e`. No model met the limit: the trees save 15% of the error but are 4 to 6 points more often over 5% too high; the last pace is 10%, 32% and 60% worse than "no change" |
| D · Report | Written: [openpowerlifting.md](../research/openpowerlifting.md), six charts, one row in the README |
| Independent agent | NEXT: it computes the main numbers from the archive with its own code, then reads the code, the protocol and the report. Known before it: `results.json` holds `Infinity` and `NaN` for the pace between the last two results, to be written as `null` |
| Polish text | OPEN: `.ast-local/OPENPOWERLIFTING.pl.md` |

**Next step:** the findings of the agent, the Polish text, then the full checks and `git switch main`. Environment of the study: `.ast-local\research-venv` (`pip install --group research`, for the tests also `pip install -e ".[dev]"`), so the `.venv` of the program stays as it is. SHA-256 of the user's database at the start: `74764737…7a6d49`; it must be the same at the end.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a9 (2026-12-30). They are not tested by CI and can become stale with the next change of a page.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
