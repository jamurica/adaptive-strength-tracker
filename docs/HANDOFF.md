# Project handoff

The current state only. Finished stages, with their commands, findings and results, are in [handoff-archive.md](handoff-archive.md). Rules for this file: [AGENTS.md](../AGENTS.md).

## Current state · 2026-12-29

- **Release:** 0.6.0a7 on `main` ([CHANGELOG](../CHANGELOG.md)): the rules corrected after a simulated year (DECISIONS 107 to 112), without a migration.
- **Course (user decision, 2026-12-25, DECISIONS 078):** AST is an application for the PC. The rest of V0.6c, V0.6d and V0.6e are postponed by the user, not removed. **Log set by set** is an option. Hosted mode, checkpoint 1 of V0.6c, is on `main` and switched off: it cannot be started without a sign-in (DECISIONS 075).
- **Licence:** MIT since 2026-12-29 (user decision).
- **The planned work is finished** (2026-12-29). The branch `fix/first-loads` is being finished with the user's decisions (below). The further stages wait for data, each with a condition that can be counted ([ROADMAP](ROADMAP.md#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. Until then corrections come from use.
- **Backup on the user's computer:** a second copy goes every day at 20:30 to another physical disk of the same PC (`.env`, scheduled task "AST copy in a second place"; [archive](handoff-archive.md), "Second copy on the user's computer"). It does not protect against theft, fire or malware. The weekly task is unchanged and keeps its copies on the disk of the database.
- **CI:** "Verify" has six jobs beside each other since 2026-12-28: `code`, `python` in three parts, `browser` for desktop and mobile; `verify` is their common result, and `iphone` stands alone. Limits of 10 and 15 minutes. Run 53 for `d79fea0`, the release 0.6.0a7, and run 55 for `3e02e40` succeeded, with the iPhone, in a little over 6 minutes each. Run 57 for `7f819ed`, the README for new readers, succeeded in every job. A failed browser test is named in the public annotations of its job (`/repos/…/check-runs/<job id>/annotations`).
- **Working database** `.ast-local/ast.sqlite3`: at `0012_lighter_weeks` since 2026-12-27, with the 121 exercises of 0.6.0a5, profile Hybrid (the default, no choice stored), no goals, no saved proposal, no plan and no lighter week. A copy from before the migration and a second copy from after it are checked ([archive](handoff-archive.md), "The lighter week on `main`, release 0.6.0a6 and the working database at 0012"). Change it only at the user's request, after a backup.
- **Branches:** `fix/first-loads` is local only. `main` is ahead of `origin/main` (`7f819ed`) by commits that change only documents; they wait for the user's word to push. On origin are `main` and `docs/v0.5-plan-draft` (`5ea1863`, the old draft; not merged). `docs/v0.6-plan-draft` is merged and deleted (2026-12-24).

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

## Active stage · The user's decisions on `fix/first-loads`, merge and release 0.6.0a8 (from 2026-12-29)

User request, without supervision. English only in the repository, no private data or paths in it. The working database is not changed; trials use the demo or a temporary copy, deleted at the end. The iPhone suite runs only in CI. A commit and this file after every stage; when a limit comes near, write the whole content of the remaining stages here and stop. End on `main`.

**Decisions of the user on the last stage:**

1. A break counts from the last day with the exercise in the same comparison group, also from another line of the plan. Whoever did it recently in another range had no break. A lighter week and discomfort work as before.
2. The end of the wait at 20 repetitions stays.
3. Both choices of the agent stay: a load per side and added weight without a body mass do not wait, and a line can begin from a workout of the other module when it fits only this line.
4. Three older errors are corrected: a result in the range of the plan must not lower the load (80 kg × 10 in a plan with 8–12), the right text after nothing but zeros, the right day of a discomfort.
5. 154 standstills instead of 151 are accepted. Say plainly that the criterion is not met, without moving the limit.

**Stage A.** The changes on `fix/first-loads`, separate commits, a test for each that fails on the old code. Write down before the change which results are to change. Then compare before (`0de824d`) and after on the demo, on a copy of the user's database and in the quick simulation: apart from the cases written down nothing may change.

**Stage B.** A review of the whole branch by a separate agent that knows nothing of the work, the corrections after the earlier P1 included. It works out examples itself and checks the texts on the pages. Correct P1, P2 and clear P3. If it finds a P1, correct it and have a new agent review again. Merge only when the last review has no P1 and no open P2, and the results are identical apart from the cases written down. Then full verification, merge into `main`, push together with the two commits of documents on `main`, delete the branch, version 0.6.0a8, CHANGELOG, CI with the iPhone. Put the text of `.ast-local/rules-first-loads.pl.md` into the local Polish guides.

**Stage C.** Tidying up.

- AGENTS.md: add briefly the standing rules that the user repeats in every request, where they are missing: the working database changes only at an explicit request, after a checked copy and a trial; trials on the demo or a temporary copy that is deleted at the end; no private data or paths; the iPhone suite only in CI; a commit and HANDOFF.md after every stage, and before a limit the whole content of the rest; end on `main`; merge and push only with a permission written in the request. No repetitions, the file stays short.
- Delete from `%TEMP%` only the folders `ast-year-*` and `ast-speed-*` of 27 and 28 December, after checking that no process uses them and that they hold no copy of the user's database that is needed elsewhere.

**Report:** hashes, tests, CI, the result of the review, how many of the user's targets change, decisions for the user.

### State

- The expected changes and the criteria are written in `research/first-loads.md`, "The user's decisions, and three older errors", before the change.
- **Stage A is committed:** `b72fda6` (break), `bffd556` (first result, rounding), `6611258` (text after zeros), `bc6e5b6` (day of the discomfort), `970b91e` (documents, referee of the simulated year).
- **Review 1** of `970b91e` by an independent agent: 1 P1 (a lighter week hid a break of a plan with a heavy and a light line), 5 P2, 5 P3. Corrected in `84404b3` and the commit after it, each with a test that fails on `970b91e`. One P2 is not followed, because the user's decision 1 says that discomfort works as before; the documents now say what differs from v3. The added cases are points 5 to 10 in `research/first-loads.md`.
- **Review 2** of `a187ff4` by a new agent: no P1, 3 P2, 4 P3, about documents and one consequence of the rule for new lines that was not written down. Corrected.
- **The simulated year found what both reviews missed:** after about two months off, one light day ended the break of the heavy line too. Corrected: the longest time without the exercise since the last session of the line counts. Because the rules changed after review 2, a third agent reviewed `804ecac`: 1 P1 (a time off counted for ever), 4 P2 (three broken promises of the page before a very large step, one consequence not written down), 5 P3. Corrected in `c06bcfa`.
- **Review 4** of `c06bcfa` by a new agent: no P1, 4 P2, 6 P3. Two P2 are corrected (an estimate below the whole list of a device; a time off in a plan whose round has the exercise more than three times), one is an older limit that is now described and tested (two modules with the same exercises on a coarse stack), one is older and outside the four points (no target after two sessions of zeros): a decision for the user. The clear P3 are corrected.
- **Review 5** of `80909de` by a new agent: no P1, one P2 (a load lighter than the whole list of a device still jumped to the lightest one when the result was not at the top of the range), 3 P3. All corrected in `be871a6`, with point 12 of `research/first-loads.md` written before it. The same reviewer checked the corrections: **no open P1 or P2**, one P3 that is an older limit, described there and under the open decisions.
- **The comparisons are repeated** on `be871a6` and stand in `research/first-loads.md`. Nothing lies outside the points written down. 1971 pytest and Ruff passed.
- **Next:** the simulated year on `be871a6`, then the release 0.6.0a8 with the full verification, the merge, the push and CI. AGENTS.md (stage C) is done in `e63733f`.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with `main` (2026-12-29), their links too. They are not tested by CI and can become stale with the next change of a page. `rules-first-loads.pl.md` beside them has the two passages for the rules of `fix/first-loads`; they belong into the user guide after a merge.
- **The version number** stands in `docs/TOUR.md` instead of the README since `docs/portfolio`; a release changes it there.

## Open decisions

- **The lightest load of a list** (review 5 of the first loads): with a list from 10 kg on and a used load of 9 kg the next load is 15 kg, because 10 kg is less than one smallest step away. Should the lightest load of a list always count as the next one? Very rare, older than 0.6.0a8.
- **After two sessions of nothing but zeros there is no target** (review 4). Should AST propose a lighter load there?
- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. The active stage above.
2. AST is used. Faults found in use are corrected, and a further stage starts when its data is there ([ROADMAP](ROADMAP.md#what-waits-for-data)).
3. The study of the careful start is repeated when 10 new exercises with free weights have a history.
