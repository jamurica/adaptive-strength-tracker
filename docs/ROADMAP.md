# Roadmap

| Release | Deliverables and dependencies | Exit evidence |
| --- | --- | --- |
| Phase 0 | Repo/runtime audit, shared docs and contracts, Python and Node scaffolds, SQLite and Alembic, test setup | Reproducible installation, initial migration and documented handoff |
| V0.1 · Workout Tracker | Catalog, administration, alias and review queue, equipment, draft and completed training, history, editing, copy, CSV, dashboard | Real SQLite lifecycle across restart, input validation, safe merges and CSV round trips, passing desktop and mobile-width E2E |
| V0.1.1 · Data model corrections | Exercise discomfort, muscle vocabulary and Exercise–Muscle matrix with migrated V0.1 labels, body measurements with a matching policy, RIR in 0.5 steps, AST CSV v2 | Migration upgrade/downgrade/upgrade on V0.1 data, unmapped labels reported, v1 and v2 import tested |
| V0.2a · Personal records and strength estimation | Pure analytics package, comparability key, Epley/Brzycki raw and RIR-adjusted e1RM with a versioned model config, bodyweight effective load via body measurements, records with windows, ties and improvements, body-mass-only improvements marked, read-only API, a per-exercise Records table and a separate body-measurement CSV. No charts. Depends on V0.1.1. | Required 80×9 / 95×8 / 100×1 regression, missing and half-step RIR, convention and equipment separation, edit/delete recomputation, bodyweight with and without measurement, assisted machine, failed max attempt |
| V0.2b · Training analytics views | Strength over time per comparison group (session bests, Recharts), weekly direct and weighted sets per muscle with volume load per comparison group, descriptive comparison of two periods, dashboard indicators; rules `ast-training-v2` after the review (DECISIONS 040). Optional cache only if measurements show the need. | Separate measured and estimated displays in three channels besides color, documented heuristics, text summaries and data tables, failed sets with repetitions in volume only, bests compared only with at least 2 sessions per period |
| V0.2c · Muscle map | Original SVG figure, front and back, with 15 body regions colored by weighted sets per week from the V0.2b counts, for the last 7 days, the current week or the last 28 days. Configurable levels, split by RIR, contributing exercises; rules `ast-muscle-map-v1` (DECISIONS 042–045) | Every vocabulary muscle in one region, level boundaries tested, keyboard access, a table with the same numbers, color not the only channel, heuristic described as volume only |
| V0.3 · Adaptive Progression | Delivered as Mode A, without a training plan: a next-session target per comparison group trained recently (load, repetitions, sets, target RIR, warm-ups for heavy barbell lifts) by double progression with a minimum load step, holds on discomfort, effort and single weaker sessions, cuts on sustained decline, recalibration from the e1RM after a range change or far outside the range, and gaps and breaks relative to the group's own rhythm (rules `ast-progression-v1`, DECISIONS 047–052). Explanations as reason codes, a printable Next session page, saved targets with computed and manual outcomes, personal repetition ranges and a walk-forward replay on demo data. | Deterministic scenario tests, bounded available-load selection and traceable acceptance, modification or rejection |
| V0.3.1 · Quick entry, notebook import and convenience | One pure notebook-notation parser with reported ambiguities and a user guide whose every example is a test (DECISIONS 054–055). Quick entry of one exercise's sets in the workout editor with a preview. A notebook import of pasted workouts from Training history: dates with a context year, gyms, supersets, drop sets, skipped lines, names matched to the catalog and confirmed, owner-scoped personal aliases (migration `0004_v031`, DECISIONS 056), equipment and convention chosen in the preview, duplicates, and one transaction (DECISIONS 057). A one-command start script, and personal repetition ranges set in the working database through the API. | Parser, guide, API and migration tests, owner scoping with two owners, a rollback on a failed write, Vitest, and Playwright for both features on desktop and mobile |
| After V0.3 · User guide | `docs/USER_GUIDE.md` in English, task-oriented, covering the first run (installation, database, starter catalog), entering workouts and importing them from CSV, backups (the backup script, the weekly task and restoring a copy), analytics (records, strength chart, muscle volume, muscle map and period comparison) and the V0.3 recommendations, with the exercise library and body measurements where these tasks need them. Screenshots are taken from the synthetic demo data (`npm run screenshots`). A Polish version is kept outside the repository. Depends on V0.3, so that it covers recommendations. | Every documented step checked against the running application, screenshots only from demo data, links and image paths valid |
| V0.4 · Goal Forecasting | Delivered as 0.4.0a1 with rules `ast-forecast-v1` (DECISIONS 059–065): goals of one comparison group (load for repetitions, repetitions at a load) reached only by logged sets, with the best measured result beside the level; measurability with reasons and a live check; a no-change and a trend forecast, the trend shown only where an evidence gate per horizon passes on the owner's walk-forward history, with past forecast error; a note and its range when the target is outside the current repetition range; stagnation with a noise limit, also in Next session; a descriptive schedule and plan effectiveness; saved forecasts (migration `0005_v04`). No probability is shown. | Walk-forward equality with the research replay, leakage tests, stagnation and measurability scenarios, owner scoping with two owners, migration round trip, a 10,000-set performance check, Vitest copy scan, and Playwright on desktop and mobile |
| V0.5a · Next workout | Delivered as 0.5.0a1, with rules `ast-plan-v2` since 0.5.0a2 (DECISIONS 068–072): a proposal of the next workout from the recent history with a skeleton, variety, reasons and substitutes, stable between sessions; decisions, print and the outcome after the workout (migration `0006_v05a`) ([plan](plans/V0.5.md)) | Documented sensitivity, plausible stability across sessions and verified constraint satisfaction |
| V0.6a · Workout screen | Released as 0.6.0a1 after an independent review (DECISIONS 074, 076). Logging set by set on a phone-sized screen, from an accepted proposal, the last workout or an empty one. Entries survive a reload, a closed tab and a lost connection. The full form, quick entry and the notebook import stay | Interrupted connection, closed tab, two tabs and a set sent twice, in the emulation of an iPhone and an Android phone |
| V0.6b · Backup in a second place | An automatic copy of the database outside the home, and one command that restores and checks it | Released as 0.6.0a2 after an independent review (DECISIONS 077). A restore into a new file that passes every check |
| Hosted mode, checkpoint 1 of V0.6c | On `main` as a setting that is switched off and cannot be started, because AST has no sign-in (DECISIONS 075). Local mode answers this computer only | Refusals tested; local use unchanged |
| PC · Audit of convenience | Done and reviewed on 2026-12-25: both scenarios walked through and timed, 31 findings fixed, larger changes described ([ux-audit.md](ux-audit.md), DECISIONS 079 and 080) | None |
| PC · Additions and completions | Released in 0.6.0a3. Implemented and reviewed on 2026-12-25 ([plan](plans/PC-entry-rows-and-gym.md), DECISIONS 081 and 082): one row for each set, and a gym for the whole workout with equipment suggested from the history there. Proposals D, E and F of the [audit](ux-audit.md#proposals-d-e-and-f-implemented) followed on the same day (DECISIONS 083): clear names, the proposal at once, a desktop shortcut. The [completions](plans/PC-completions.md) followed: a settings page, remembered names, a full export and the obliques, reviewed on 2026-12-26 (DECISIONS 084–088). Proposals C and G are postponed | None |
| V0.5b · Training profiles | Released in 0.6.0a3 after an independent review on 2026-12-26 ([plan](plans/V0.5.md), section 9, DECISIONS 089, 090): Hybrid, Strength, Hypertrophy and Maintenance as versioned parameter sets, with muscle map thresholds that depend on the profile, own values first and a preview before a change (migration `0009_profiles`) | The same, per profile ([report](../research/profile-replay.md)), and Hybrid with the results from before |
| Own training plan, stage 1 | Released in 0.6.0a4. Implemented on 2026-12-26 and independently reviewed on 2026-12-27 ([plan](plans/own-plan.md), DECISIONS 093, 094): modules in the owner's order, a form and text, the next module with loads by the known rules, Busy, swaps once or in the plan, the sheet, and what a workout counted as (migration `0010_own_plans`) | Without a plan every answer of the API as before; A, B, C set up in under 3 minutes; both examples from the text to the second workout of every module; no comparison group split by a plan |
| Own training plan, stage 2 | Released in 0.6.0a5 after an independent review on 2026-12-27 ([plan](plans/own-plan.md), DECISIONS 095 to 100): steps to a target load, whether the pace is enough (without faster progression), at most three hints for the plan, also before it is saved (migration `0011_plan_targets_and_hints`) | Without a target and hints a plan works as before, and without a plan every answer of the API is as before, except on days with two workouts (DECISIONS 096); checked on the demo and on the existing history. Open until it is used: whether the limit of 60% and three hints are right, and whether the pace helps |
| Larger exercise catalog | Released in 0.6.0a5 after an independent review on 2026-12-27 ([plan](plans/larger-catalog.md), DECISIONS 101 to 103): 121 exercises with English and Polish names, chosen for substitutes on other equipment, an update that only adds, and a library that is easy to search | Notes, remembered names, records, goals, map and history the same as before on the demo and on a copy of the user's database |
| A lighter week by hand | Released in 0.6.0a6 after an independent review on 2026-12-27 ([plan](plans/lighter-week.md), DECISIONS 105): the user switches it on for up to 7 days. Next workout then has fewer sets and lighter loads, and those workouts are no decline for the progression. AST never suggests one (migration `0012_lighter_weeks`) | Without a lighter week every answer as before; after one the targets from before it |
| Rules corrected after a simulated year | Released in 0.6.0a7 after an independent review on 2026-12-28 ([simulation](../research/year-simulation.md), [before and after](../research/rules-after-simulation.md), DECISIONS 107 to 111): saving keeps every target, a heavy and a light line stay apart, many repetitions raise the load, and no label "declining" | Limits written before the change: none for "not worse" broken, one aim missed (standstills fell by 17% and not by 25%) |
| Two corrections of the first loads | Finished and independently reviewed on 2026-12-29 on the branch `fix/first-loads`, **not merged:** it waits for a decision of the user ([handoff](HANDOFF.md)). A next load that is a third heavier or more waits until the estimate allows it, at the latest until 20 repetitions, and each line of a new plan begins from the last session that fits it | Criteria written before the change; no target outside the two cases changes, on the demo and on a copy of the user's database |
| V0.5, deferred until there is data | Recent load, readiness and deload suggestions (DECISIONS 068). Each starts when [its data is there](#what-waits-for-data) | The suggestions replayed on the user's own history, without medical claims |
| V1.0 · Personalized Training System | Regularized personal models, model comparison (including the Epley n = 1 convention kept in `ast-strength-v1`, DECISIONS 029), advanced analytics and separate optional LLM integration | Walk-forward validation against simpler baselines and documented applicability and failure modes |

## What waits for data

These stages need records that do not exist yet. Code cannot replace them: on synthetic data every rule looks good. Each stage has a condition that can be counted, and none starts before it, unless the user decides otherwise (DECISIONS 091). The numbers are rules of thumb of this project, not results of studies.

Only completed workouts count, no drafts and no demo data. A **workout with RIR** is one in which at least 80% of the completed working sets have an RIR. Its weeks are the calendar weeks with at least one such workout, so a break does not count (DECISIONS 092). **Settings** shows the counts of the first two stages, of the accepted proposals and of the lighter weeks and breaks under **Data for the next stages**. A [lighter week](METHODOLOGY.md#a-lighter-week-by-hand) counts when it is over and has a workout.

| Stage | Starts with | Why this much |
| --- | --- | --- |
| **Recent load** (V0.5) | **24 workouts with RIR, over at least 8 weeks** | The last 7 days are compared with the 28 before. Eight weeks leave about four weeks of comparisons to look at. Without RIR the effort of a week is unknown |
| **Readiness** (V0.5) | **30 workouts with sleep, energy and soreness entered**, 20 of them also with RIR, with at least 10 below and 10 above the own median of energy | A single entry is read against the own median. Whether it says anything about the workout can be seen only with good and bad days |
| **Deload suggestion** (V0.5) | Both conditions above, **20 saved targets with an outcome** and **2 lighter weeks or breaks of at least 7 days** | A suggestion needs two signals that agree (plan V0.5, decision 9). Performance is read from the outcomes of targets, and the lighter weeks show what follows them |
| **Values of the proposal and of the profiles**, checked against use | **20 accepted proposals, each compared with its workout**, with one profile | About eight weeks of training. It shows which places of the skeleton are regularly swapped or left out |
| **Trend forecast for repetition goals** | One active goal of this type, and the evidence that load goals need: **20 replayed forecasts from 3 groups with 3 each, on 10 dates** | The same gate as in V0.4 (METHODOLOGY, "V0.4 goal forecasting") |
| **Personal models** (V1.0) | **100 workouts over at least 12 months, 60 of them with RIR**, and 5 comparison groups with 20 sessions each | The last quarter is kept apart for the test. A model has to beat the simple forecasts there |
| **The careful start of an exercise without history**, studied again (DECISIONS 093) | **10 new exercises with free weights**, each with a first session after 2026-12-26 and a similar exercise trained before it | The rule was found on the same data that it passed on. New first sessions are the only fair test |
| **Standstills inside the range** (DECISIONS 111): does the load of an exercise stay too long while its repetitions never reach the top? | **5 standstills in the own workouts:** one load for at least 8 sessions and 8 weeks, outside breaks and lighter weeks, with RIR in the working sets | In the [simulation](../research/rules-after-simulation.md) they are the largest group, but when its people end a set is made up. In real workouts RIR tells a load that is too light from a real plateau. No rule is planned before that |
| **The Epley convention at one repetition** (V1.0, DECISIONS 029) | **10 singles at RIR 0 or 1**, in 2 exercises, each with a set of 3–8 repetitions with RIR of the same group in the 14 days before | It compares an estimate with a lift that was measured |

**What to record for it:** RIR in every working set (`r2` or `(!)` in the [notebook notation](NOTEBOOK_NOTATION.md)); sleep, energy and soreness as [one line in the notes](NOTEBOOK_NOTATION.md#sleep-energy-and-soreness) or under **Readiness and notes** of the workout form; the proposal accepted and the targets saved before the workout.

The first stage whose condition is met comes first. A stage begins with a count of its data in its plan.

## Postponed by the user

On 2026-12-25 the user decided that AST stays an application for the PC (DECISIONS 078). These stages are postponed, not removed. They have no place in the order above and start only at the user's request. Their design stays in the [plan](plans/V0.6.md).

| Stage | Deliverables | Exit evidence |
| --- | --- | --- |
| Rest of V0.6c · AST on your phone | Sign-in for one account, sessions, limits on requests, the container, the PWA, the user's data moved. The prices and free plan of Fly.io are read again first; the fallback is Mikrus with the same container | Restore test and measured cost on the host, the trial on a real iPhone and a real Android phone with synthetic data before the user's data moves, the checklist of the plan, an independent review |
| V0.6d · Invited people | Separate profiles with an owner-scoped API (DECISIONS 039), invitations, roles, private exercises, personal settings, export of everything, deletion of an account | Two owners on every endpoint, deletion together with a restore of an older copy |
| V0.6e · Shared catalog queue | Suggesting a private exercise for the shared catalog, the administrator's queue and the answer | The queue shows no training data |

## Out of scope after V0.5a

- More than one workout ahead, weekly plans and automatic changes of a plan.
- ~~Proposals and equipment types of gyms in the export~~ (done on 2026-12-25 with a file of its own, DECISIONS 086).
- The region balance of the proposal on the muscle map. The page has a table and links to the map.

## Out of scope after V0.4

- Any probability, likelihood or odds of reaching a goal, and wording that implies one.
- ~~Goals in export and import (D14)~~ (done on 2026-12-25 with a file of its own, DECISIONS 086).
- A trend forecast for repetition goals: the walk-forward and its gate cover only the e1RM series (`trend_not_validated`).
- State-space, Monte Carlo, Bayesian, hierarchical or regularized personal models, and parameters tuned per user (V1.0).
- Goals across several comparison groups, and automatic plan changes from a goal or from stagnation.

## Out of scope after V0.3.1

- ~~Managing remembered notebook names (personal aliases) in the interface~~ (done on 2026-12-25, DECISIONS 085), ~~and in export and import~~ (DECISIONS 086).
- Supersets as a field of the data model. They are the order of exercises plus a note.
- Automatic conversion between loading conventions or by mechanical ratio during an import.
- Importing photos or scans of a notebook. The import reads typed or pasted text.

## Out of scope after V0.3

- Mode B: targets within a training plan, and automatic exercise selection or substitution. Selection and substitutes came with V0.5a. The [own training plan](plans/own-plan.md) is decided (DECISIONS 093): stage 1 is released in 0.6.0a4, stage 2 in 0.6.0a5 (DECISIONS 095 to 100).
- Updates between sets during a session (the targets are reviewed before training, DECISIONS 011).
- A fatigue model and deloads (V0.5, deferred until there is data), and ~~training profiles (V0.5b)~~ (implemented on 2026-12-26, DECISIONS 089).
- Any LLM integration (V1.0, optional).
- ~~Saved targets and repetition ranges in export and import~~ (done on 2026-12-25 with a file of its own, DECISIONS 086).
- Default repetition ranges for more exercises: bench press, back squat and deadlift default to 5–8 and every other exercise to 8–10 (DECISIONS 053). A personal range covers the rest.

## Out of scope after V0.2c

- A "hard sets" mode of the muscle map that counts only sets with RIR ≤ 4. It needs its own rule for sets without a recorded RIR, which must not be dropped silently or read as 0 (DECISIONS 044).
- ~~Map thresholds that depend on the training profile (V0.5b)~~ (implemented on 2026-12-26, DECISIONS 089), ~~and map settings in the interface~~ (done on 2026-12-25, DECISIONS 084).
- ~~Obliques in the muscle vocabulary: a migration and a review of the catalog's assignments~~ (done on 2026-12-25, DECISIONS 087). They have no share in the proposals (user decision, 2026-12-26, DECISIONS 088).
- A current-strength estimate and trends (session medians, quality-weighted summaries, EWMA): they need a comparison on chronological data first (METHODOLOGY "Deferred").
- Estimated stimulus, muscle balance and fatigue (V0.5). Recommendations followed in V0.3.
- Versioned muscle assignments (DECISIONS 035), until an edit to history proves to be a problem.
- A full free-exercise-db import (license and image provenance review first, see [SOURCES.md](SOURCES.md)), phone and LAN access and authentication. The current release stays loopback-only.

## Next step

**The planned work is finished** (2026-12-29). Every further stage waits for its data ([What waits for data](#what-waits-for-data)); **Settings › Data for the next stages** shows how much is missing. AST is used meanwhile, and corrections come from that use. The lighter week by hand is no deload suggestion, which still waits for its data.

One finished branch with two corrected rules waits for a decision of the user ([handoff](HANDOFF.md)).

The remaining proposals C and G of the [audit](ux-audit.md#proposals-not-implemented) and the rest of V0.6 are [postponed by the user](#postponed-by-the-user) and start at the user's request. How earlier releases came about is in [handoff-archive.md](handoff-archive.md) and [CHANGELOG.md](../CHANGELOG.md).
