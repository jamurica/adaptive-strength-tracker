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

## Active request · Review and merge of the larger catalog, the working database, a lighter week (from 2026-12-27)

User request, without supervision. English only in the repository, no private data or paths in it. The working database changes only in stage B; everything else uses the demo or a temporary copy, deleted at the end. A commit and this file after every stage. The iPhone suite runs only in CI. End on `main`. When a limit comes near, write the whole content of the remaining stages here and stop.

**Decided by the user:**

- The muscles and default ranges of the new exercises are accepted, unless the review finds an error.
- **Variety:** an own exercise rests only when there is another own or basic one for the same region. An exercise from the rest of the catalog that the user never did does not replace an own one; it stays a substitute. The exception is a region for which nothing (own or basic) is available in the chosen gym.

**A is done** on 2026-12-27: `main` at `3e9bdb4` and release 0.6.0a5 (`6907511`) after it, both with a green CI. Findings and checks are in the [archive](handoff-archive.md), "Review and merge of the larger catalog".

**B is done** on 2026-12-27, after the green CI of the release: the working database has the new exercises, and nothing else in it changed. See the archive, "The working database with the larger catalog".

**C is implemented, reviewed and verified** on the local branch `feat/lighter-week` (design, results, checklist and findings in the [archive](handoff-archive.md), "A lighter week by hand"). It is **not merged and not pushed**, because the user asked for neither. CI and the iPhone suite have not seen the branch.

**Review of C on 2026-12-27**, by a later session than the one that wrote it: one error and one wrong sentence, both fixed in `4e90c2b`. The rules without a plan, the answers without a lighter week, the migration, the data file and the pages had no finding.

**Open points of C, none of them blocks the merge:**

- **A plan with many more sets than usual.** With 5 sets in the plan and 3 so far, the lighter workout has 3 sets, which is the usual number. When the plan also asks for a heavier range, its load is above the last ordinary one, so it counts as a heavier workout. After the week the load goes on from it instead of being worked out again. In 25 of 400 random plans of this kind with the exercise in two modules, and in none of 400 with it in one; for example 102.5 kg instead of 115 kg: careful, and never below the last ordinary load. Not changed, because the rule would have to know the plan.
- **A heavier but failed workout in the week** can hold its load for one session longer than on ordinary days, because a load falls only after two weaker ordinary sessions (as decided in 105).

**Report at the end:** each stage apart, findings, hashes, tests, CI, the state of the working database and its copies, decisions for the user.

## Open issues

- **Two folders in `%TEMP%`**, `ast-e2e-wnew_o1v` and `ast-e2e-wx1d5648`, deny access. Removing them needs an administrator. They are harmless.
- **`start.ps1`** was not tried with Windows Terminal as the console host.
- **The first field of a dialog has no focus** (`main`, P3, found in the review of C): `autoFocus` has no effect in `Dialog` of `frontend/src/ui.tsx`, because React asks for the focus before `showModal()`. The keyboard starts at **Close**, one Tab before the field.
- **Muscle assignments are not versioned** (DECISIONS 035): an edit changes past analytics.
- **Local Polish guides** in `.ast-local/` (user guide, notebook notation, plan text) agree with 0.6.0a5 (2026-12-27). They are not tested by CI and can become stale with the next change of a page.

## Open decisions

- **From the V0.4 final control, for the user:** the example "105 kg × 1 against sets of 6–8" in DECISIONS 063, METHODOLOGY and the V0.4 plan is the user's own wording. The path of the backup folder is replaced by `<backup folder>` since 2026-12-25; it stays in the older public commits.
- **V0.6, from the multi-user audit**, with accepted proposals in section 5 of the plan, postponed with V0.6c–d (archive, "Multi-user readiness audit"): same-owner references in the database (gap 3), the 409 for imported foreign identities (gap 6), a shared or private catalog and roles (gap 7), requesters and creators (gap 8), the body-mass window in a profile (gap 9).
- **V1.0:** compare a change of the Epley convention at one repetition on the user's data (DECISIONS 029).

## Next executable step

1. At the user's request: fast-forward `main` to `feat/lighter-week`, push, and wait for CI with the iPhone suite. Only then, also at the user's request and after a backup, migration 0012 on the working database; until then AST on this computer has to run from `main`, because the code of the branch needs the new table.
2. The study of the careful start is repeated when 10 new exercises with free weights have a history.
