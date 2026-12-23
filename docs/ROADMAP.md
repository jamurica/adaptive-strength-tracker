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
| V0.4 · Goal Forecasting | Goal definition, measurability, naive and trend forecasts, stagnation, effectiveness and adaptive schedule | Walk-forward baseline comparisons, evidence gates and useful output with sparse or inconsistent data |
| V0.5 · Intelligent Training Planning | Estimated fatigue, readiness, deload, exercise substitution, adaptive plan optimization and profiles, with muscle map thresholds that depend on the training profile | Documented sensitivity, plausible stability across sessions and verified constraint satisfaction |
| V0.6 · Application Polish and PWA | Installable online PWA, security, separate user profiles with authentication, an owner-scoped API in which each user sees only their own data (DECISIONS 039), administration, backups, deployment and broader E2E. Open decisions to settle first: a shared or private exercise catalog, the administrative queue for provisional exercises, and roles (PROJECT_SPEC "Multiple users (V0.6)"). | Auth/ownership tests with at least two users on every personal-data endpoint, analytics, dashboard and CSV export and import; restore tests, deployment review and cross-device verification |
| V1.0 · Personalized Training System | Regularized personal models, model comparison (including the Epley n = 1 convention kept in `ast-strength-v1`, DECISIONS 029), advanced analytics and separate optional LLM integration | Walk-forward validation against simpler baselines and documented applicability and failure modes |

## Out of scope after V0.3.1

- Managing remembered notebook names (personal aliases) in the interface, and personal aliases in CSV export and import.
- Supersets as a field of the data model. They are the order of exercises plus a note.
- Automatic conversion between loading conventions or by mechanical ratio during an import.
- Importing photos or scans of a notebook. The import reads typed or pasted text.

## Out of scope after V0.3

- Mode B: targets within a training plan, and automatic exercise selection or substitution.
- Updates between sets during a session (the targets are reviewed before training, DECISIONS 011).
- A fatigue model and deloads (V0.5), and training profiles.
- Any LLM integration (V1.0, optional).
- Saved targets and repetition ranges in CSV export and import.
- Default repetition ranges for more exercises: bench press, back squat and deadlift default to 5–8 and every other exercise to 8–10 (DECISIONS 053). A personal range covers the rest.

## Out of scope after V0.2c

- A "hard sets" mode of the muscle map that counts only sets with RIR ≤ 4. It needs its own rule for sets without a recorded RIR, which must not be dropped silently or read as 0 (DECISIONS 044).
- Map thresholds that depend on the training profile (V0.5), and map settings in the interface (V0.6, with profiles).
- Obliques in the muscle vocabulary: a migration and a review of the catalog's assignments.
- A current-strength estimate and trends (session medians, quality-weighted summaries, EWMA): they need a comparison on chronological data first (METHODOLOGY "Deferred").
- Estimated stimulus, muscle balance and fatigue (V0.5). Recommendations followed in V0.3.
- Versioned muscle assignments (DECISIONS 035), until an edit to history proves to be a problem.
- A full free-exercise-db import (license and image provenance review first, see [SOURCES.md](SOURCES.md)), phone and LAN access and authentication. The current release stays loopback-only.

## Next step

V0.3 (0.3.0a1) and V0.3.1 (0.3.1a1) are merged. The V0.4 plan, [plans/V0.4.md](plans/V0.4.md), holds the user's decisions D1–D17 and the research of checkpoint 1 ([research/forecast-replay.md](../research/forecast-replay.md)). Its proposal for `ast-forecast-v1` (section 14) awaits the user's acceptance before any V0.4 product code (see [PROJECT_STATUS.md](PROJECT_STATUS.md) and [HANDOFF.md](HANDOFF.md)).
