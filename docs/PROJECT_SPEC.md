# Project specification

Adaptive Strength Tracker (AST) is a local strength-training journal and a portfolio project for reproducible training analytics. Its eventual core is an explainable, adaptive recommendation engine with recorded inputs, algorithm versions and outcomes. The roadmap gates implementation and verification by release.

**Main use** (user decision, 2026-12-25, DECISIONS 078): an application for the PC. Before a workout the user looks up the proposal, and after it enters the results with the notebook import or quick entry. The workout screen is an option. A phone, a server, sign-in and accounts are postponed by the user, not removed.

## V0.1 · Workout Tracker

- Start, save, reopen, finalize, edit, delete and copy a workout. Record a local training date, name, notes and optional sleep, energy, mood, soreness and discomfort. History provides a chronological list and calendar navigation. The dashboard summarizes recorded workouts and sets.
- Search the local exercise library by canonical name or alias and see fuzzy suggestions for misspellings. A user can explicitly choose a suggestion or add a provisional name. The catalog describes exercise category, movement, muscles, equipment, mechanics, execution, load convention and provenance.
- Administration can approve provisional exercises with corrected metadata, add or delete aliases and merge explicitly selected duplicates. A merge moves workout references and preserves the submitted name and set observations. The starter catalog can be seeded repeatedly without intentionally overwriting local edits.
- Register equipment independently of exercises. A record can identify a gym, manufacturer, model, equipment type, loading convention, bilateral or unilateral execution, known mechanical ratio and available loads or increments. Use the actual entered weight and its recorded convention for history. Derived effective load, when introduced, is a separate quantity.
- A workout has ordered exercises and each exercise has ordered sets. Log kg, repetitions, nullable RIR, set type, attempt status, independent muscular failure flag and notes. Support warm-up, working, back-off, drop, AMRAP and failed-attempt types. Preserve completed repetitions before a failed attempt. Use null external load for bodyweight-only exercises and explicit added-load and assistance conventions.
- Export and import a versioned UTF-8 CSV using stable IDs. Include drafts and recorded metadata, skip existing workout IDs and roll back invalid imports. One JSON file holds all data of one owner (DECISIONS 086). The schema and API are described in [ARCHITECTURE.md](ARCHITECTURE.md).

## Product modules and future behavior

| Module | Scope |
| --- | --- |
| Dashboard | Recorded activity in V0.1 and later separated measured and estimated signals |
| Workout Tracker | Fast entry, draft and finalized sessions, exercise and equipment selection, copy and optional readiness |
| Training History | Chronological and calendar views, edits, deletion, CSV and later comparisons |
| Exercise Library | Search, aliases, metadata, provenance and explicit review of provisional matches |
| Equipment Management | Machine and gym identities, load convention, increments, nominal ratio and execution |
| Personal Records | Weight, single, raw e1RM, RIR-adjusted e1RM, rep, rep-max, set volume, workout-exercise volume and relative strength records |
| Strength Analytics | Raw and adjusted set estimates, best historical and current estimates, short and long trends, stagnation and period comparisons |
| Muscle Map | Licensed or original front/back SVG, muscle selection, selected metric, color legend and contributing exercises |
| Recovery Analytics | Configurable heuristic fatigue, readiness, multiple-signal deload rules and pain-related progression holds |
| Training Plans | Fixed user-authored plans and later adaptive selection within constraints |
| Adaptive Progression | Explainable load, rep, set and RIR targets, warm-ups, acceptance and outcomes |
| Goal Forecasting | Exercise, equipment, load, reps, deadline, frequency and priority with scenarios and update after training |
| Training Plan Optimization | Multi-objective selection with equipment, volume, fatigue, preference, time and continuity constraints |
| Administration | Approvals, alias maintenance, explicit merges and future permission control |
| User Profile and Settings | Units, locale, goals, body mass and circumference measures, and profile preferences |

### Analytics and recommendations

Group records, estimates and recommendations by exercise, equipment and meaningful execution or loading variant. Track PR dates, previous improvement, ties and all-time or 30/90/365-day record windows. Recompute from observations after edits and deletes. Compare estimated strength separately from measured performance and omit warm-ups and failed attempts where the metric requires successful training. Record actual singles without asserting they were maximum efforts.

Start strength estimation with Epley, Brzycki and a deterministic ensemble, with Lombardi optional. Keep raw and RIR-adjusted estimates separate. Discount high-repetition and high-RIR observations and represent sparse history explicitly. Candidate research includes robust session aggregation, EWMA, regularized individual load–rep models, variability and performance-weighted ensembles.

Muscle reporting uses separately defined direct sets, weighted sets, volume, estimated stimulus, target attainment, balance and estimated fatigue. Views cover current workout, weekly volume, balance, fatigue and long-term performance. Document source and license for each SVG and numerical assignment. Treat estimated fatigue as a descriptive heuristic. Use several signals for deload suggestions. A pain report holds automatic progression for the affected exercise and shows a cautious message.

Fixed-plan progression starts with double progression and conservative autoregulation. Consider comparable history, current estimate, goal, rep range, available loads, previous session, trend and eventual fatigue. Support more load, more reps, hold, lower load, lower volume, recalibration and insufficient data. Later, allow intra-workout suggestions. Adaptive plans select from available exercises with preference, readiness, volume, balance, time and plan continuity constraints. Users can accept, modify or reject every recommendation. Store the input snapshot, version, date, explanation, decision and outcome.

Goal forecasts assess measurability, starting point, required change and observed pace. Show plausible scenarios, scheduling and evidence gaps. Compare naive, moving-average, regression and smoothing baselines before state-space or Monte Carlo models. Use chronological validation before reporting uncertainty. Training profiles include Strength, Hypertrophy, Hybrid (default), Maintenance, Fat Loss Support and Return to Training. Profile inputs can change progression ranges, frequency, volume and objective terms. Body composition and injury risk require evidence beyond workout logs.

### Multiple users (V0.6)

**Postponed by the user** (2026-12-25, DECISIONS 078): sign-in, accounts and everything below that needs them, in V0.6c, V0.6d and V0.6e. The owner rule for personal data applies now, as before.

- **Requirement:** AST supports separate user profiles. Each user sees and changes only their own data. That covers workouts with their exercises, sets and readiness, body measurements, equipment, gyms, records and every analytics result, dashboard figure, CSV export and import derived from them. Requests for another user's record behave as if it did not exist. Sign-in and sessions arrive in V0.6c. Until then, every table with user data carries `user_id`, and every query on personal data is limited to the owner (DECISIONS 039).
- **Decided for V0.6** (user decisions, 2026-12-24, DECISIONS 073; details in [plans/V0.6.md](plans/V0.6.md)):
  - **Catalog:** one shared catalog that only the administrator edits, plus private exercises that work at once for their owner and can be suggested for sharing. Another person's private exercise behaves as if it did not exist.
  - **Administrative queue:** a suggestion shows the administrator the exercise, never training data. The administrator adds it, links it to an existing exercise or declines it with a reason, and the requester sees the answer.
  - **Roles:** user and administrator. People join only by invitation. The first administrator is created by a command on the server. An administrator cannot open anybody's training data.
  - **Sign-in:** passkeys, with a one-time link from the administrator after a lost device.
  - **Leaving:** a person can export everything and delete the account. Backups lose the deleted data within 30 days.
- **Where the data lives:** after the move the hosted database is the real one. AST on the PC keeps working without signing in, on a downloaded copy, the demo or its own database.

### Workout screen (V0.6a)

- An option beside the main use: a screen at the size of a phone that logs one set at a time. For now it runs only on the PC. A workout starts from an accepted proposal, the last workout or an empty one.
- A set exists only after it is saved by the person. A skipped RIR stays empty.
- Entries of a started workout survive a reload, a closed tab and a lost connection, and are sent when the connection returns. Sending again creates nothing twice. When the workout was changed elsewhere, AST shows both versions and asks.
- The screen always says where the workout is saved.

## Nonfunctional requirements

- Modular monolith, typed REST/OpenAPI, Alembic migrations and referential integrity. Retain raw observations, provenance, nulls and stable identities. Keep business logic reusable by analytics and a later PWA. Use SQLite locally and maintain a PostgreSQL migration path.
- Local one-person operation until the postponed V0.6c, with personal data already owner-scoped (see "Multiple users (V0.6)"). Keep secrets, databases and exports private. Require authenticated and authorized access before public availability. Use no paid dependency or mandatory service.
- English code, documentation and initial UI with centralized copy for localization. Responsive keyboard-accessible entry with meaningful labels, visible focus, contrast and readable activity feedback. Dashboard figures must derive from saved records.
- Keep versioned experiments reproducible and synthetic data clearly labeled. See [METHODOLOGY.md](METHODOLOGY.md) and [research](../research/README.md).
- Use pytest, frontend checks, Playwright and local CI-compatible commands. Maintain status, handoff and architectural decisions after each logical stage.

## Verification scenarios

V0.1 covers migration, restart persistence, draft and completed sessions, failed attempts, missing and invalid RIR, absence of history, explicit bodyweight and assistance, machine ratios, equipment selection, fuzzy search, duplicate merge, history edit and deletion, malformed CSV rollback, repeat import and responsive device-width logging. Later releases cover progression, stagnation, one-off and sustained performance decline, equipment changes, return after a break, unbalanced plans, unrealistic goals, record recalculation and model stability.

## Scope boundaries

Wearables, a rest timer and video technique analysis are outside the project. So is offline operation, with one deliberate exception: a workout that has been started on the workout screen continues without a connection (DECISIONS 073). PWA installation is postponed with V0.6c (DECISIONS 078). A later optional LLM interface may explain results from the analytics engine. Core operation is deterministic and independent of an AI service.
