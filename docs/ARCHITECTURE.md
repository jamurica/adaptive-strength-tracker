# Architecture

## Runtime boundaries

Adaptive Strength Tracker is a modular monolith with a React/TypeScript browser client and one Python/FastAPI server. Vite proxies same-origin requests under `/api/v1` to the loopback API. Pydantic validates request and response boundaries, SQLAlchemy manages database sessions and Alembic owns the schema. SQLite is the local store. PostgreSQL migration requires a verified driver, migration run and data transfer before it becomes supported.

The application separates configuration and database wiring, catalog administration, the muscle vocabulary (`muscles.py`), equipment, workouts, body measurements (`body.py`), dashboard queries, strength analytics and data transfer. Strength analytics is split in two. `analytics/` is a pure calculation package with no web or database dependency (DECISIONS 022). `strength.py` is the read-only router that loads observations, calls `analytics` and serializes the result. The browser uses one typed client for resource calls and localizes copy through the English message module. V0.1 uses native HTML/CSS for a small activity chart and keyboard-friendly forms. Future analytics consume logged observations through the backend so a PWA client can reuse the API.

## API contract

All paths below are under `/api/v1`. Identifiers are UUID strings. Optional values are nullable unless marked otherwise. Object validation rejects unsupported fields. Dates represent the user's local training calendar and use ISO `YYYY-MM-DD`. Instants use ISO 8601 UTC. Server errors use FastAPI's `detail` string or validation-error array. The server uses 404 for missing resources, 409 for conflicting identities or stale writes, 422 for invalid payloads and retryable 503 for SQLite write contention. Health reports process liveness.

| Method and path | Request | Response |
| --- | --- | --- |
| GET /health | | `{status: "ok"}` |
| GET /exercises | Optional `q` and `limit` | `Exercise[]` with exact and fuzzy suggestions when searching |
| POST /exercises | `ExerciseInput` | 201 `Exercise` |
| POST /exercise-requests | `{name}` | 201 provisional `Exercise`, or 409 for an exact match |
| GET /exercise-requests | Optional `status` | `ExerciseRequest[]`, pending by default |
| POST /exercise-requests/{id}/approve | `ExerciseInput` | Approved `Exercise` |
| POST /exercises/{id}/aliases | `{name}` | Updated `Exercise` |
| DELETE /exercises/{id}/aliases/{alias_id} | | Updated `Exercise` |
| POST /exercises/{source_id}/merge | `{target_id}` | Target `Exercise` |
| PUT /exercises/{id}/muscles | `ExerciseMusclesUpdate` | Updated `Exercise` |
| GET /muscles | | `Muscle[]` vocabulary in display order |
| GET /equipment | | `Equipment[]` |
| POST /equipment | `EquipmentInput` | 201 `Equipment` |
| PUT /equipment/{id} | `EquipmentInput` | Updated `Equipment` |
| GET /workouts | | `WorkoutSummary[]`, newest training day first |
| POST /workouts | `WorkoutInput` | 201 `Workout` |
| GET /workouts/{id} | | `Workout` |
| PUT /workouts/{id} | `WorkoutInput` plus required `revision` | Updated `Workout` |
| DELETE /workouts/{id} | | 204 |
| POST /workouts/{id}/copy | `{performed_on}` | 201 new draft `Workout` |
| GET /dashboard | Optional `as_of` date | `Dashboard` |
| GET /body-measurements | | `BodyMeasurement[]`, newest date first |
| POST /body-measurements | `BodyMeasurementInput` | 201 `BodyMeasurement`, or 409 when the date already has one |
| GET /body-measurements/{id} | | `BodyMeasurement` |
| PUT /body-measurements/{id} | `BodyMeasurementInput` | Updated `BodyMeasurement`, or 409 for another row's date |
| DELETE /body-measurements/{id} | | 204 |
| GET /exercises/{id}/records | Optional `as_of` date (default today) and `window`: `all`, `30`, `90` or `365` | `RecordsResponse`, or 404 for an unknown or merged exercise |
| GET /exercises/{id}/strength | Same as records | `StrengthResponse` |
| GET /transfer/workouts.csv | | AST CSV v2 attachment |
| POST /transfer/workouts.csv | UTF-8 `text/csv` body, AST CSV v1 or v2 | `{created, skipped}` workout counts |
| GET /transfer/body-measurements.csv | | AST body CSV v1 attachment |
| POST /transfer/body-measurements.csv | UTF-8 `text/csv` body, AST body CSV v1 | `{created, skipped}` measurement counts, or 409 when a date already has a different measurement |

`ExerciseInput` contains `canonical_name`, `category`, `movement_pattern`, `equipment_type`, `mechanics`, `execution`, `loading_convention`, optional `description` and `muscles: MuscleAssignmentInput[]`. The two taxonomy strings are user-editable. `mechanics` is `compound`, `isolation` or `unknown`. `MuscleAssignmentInput` is `{muscle, role, weight}`: a vocabulary slug, `primary` or `secondary`, and an optional weight in (0, 1] that defaults to 1.0 or 0.5 by role. Each muscle appears at most once per exercise. An unknown slug returns 422. `Exercise` adds `id`, `aliases: {id, name}[]`, `status: active | pending`, `source`, `muscles: {muscle, name, group, role, weight}[]` (primary first, then by position) and `unmapped_muscle_labels: {label, role, reason}[]`, where `reason` is `ambiguous`, `unrecognized` or `duplicate`. A merged exercise is excluded from search. `ExerciseRequest` has `id`, `exercise_id`, `original_name`, `status: pending | approved | merged`, `resolved_exercise_id`, `created_at` and `resolved_at`.

`ExerciseMusclesUpdate` replaces all assignments with `muscles[]`. Optional `unmapped_muscle_labels: {label, role}[]` lists the stored unmapped labels to keep. Omit it to keep all of them, or send an empty list after review. Labels not already stored return 422, so free text cannot re-enter the catalog. Assignments are updated in place, so a role or weight change keeps the row's identity. `Muscle` is `{slug, name, group, view}`, with `view` set to `front`, `back` or `both`.

`EquipmentInput` contains `name`, `gym_name`, `manufacturer`, `model`, `equipment_type`, `mechanical_ratio`, `load_increment_kg`, `available_loads_kg[]`, `loading_convention` and `execution`. `Equipment` adds `id` and `gym_id`. Gym, manufacturer, model, ratio and increment are optional. Equipment types are `barbell`, `dumbbell`, `kettlebell`, `machine`, `cable`, `bodyweight`, `band`, `other` and `unknown`. Loading conventions are `total`, `per_hand`, `per_side`, `bodyweight`, `added`, `assistance` and `unknown`. Execution is `bilateral`, `unilateral` or `unknown`.

`WorkoutInput` contains `title`, `performed_on`, `status: draft | completed`, optional `notes` and `readiness`, and ordered `exercises[]`. Readiness holds optional `sleep_hours`, `energy`, `mood`, `soreness` and `discomfort`. Exercise entries contain optional `id` on update, `exercise_id`, optional `equipment_id` and `original_name`, `loading_convention`, `execution`, optional `notes`, optional `discomfort` (integer 0–5, null when not recorded) and ordered `sets[]`. Set entries contain optional `id` on update, `set_type`, `status`, optional `weight_kg`, `repetitions`, optional `rir`, optional `muscular_failure` and optional `notes`.

The six set types are `warm_up`, `working`, `back_off`, `drop`, `amrap` and `failed_attempt`. Set status is `planned`, `completed` or `failed`. Completed sets require at least one repetition. Failed sets can retain completed repetitions before the failed attempt. Planned repetitions are targets. Completed and failed sets for explicit external load conventions require a weight. Bodyweight entries use null weight. Unknown conventions accept null or a nonnegative raw load. RIR is an optional number from 0 to 10 in steps of 0.5. Strict validation rejects strings, booleans and other fractions, exactly as the database check does: twice the value must be a whole number, with no rounding tolerance, so 2.0000000001 is refused with 422. Sleep is 0–24 hours. Energy, mood and soreness use 1–5, and discomfort uses 0–5.

`Workout` adds server-issued identifiers, `revision`, `created_at` and `updated_at`. Each exercise entry additionally has `exercise_name` and `equipment_name`. `WorkoutSummary` has `id`, `title`, `performed_on`, `status`, `exercise_count`, `set_count` and `discomfort: {exercise_name, discomfort}[]`, which lists only the exercises with a recorded value, in workout order, under the name recorded in the workout. A completed workout requires at least one attempted set. The nested write is atomic. Copy uses new identities, resets set status to planned, clears muscular failure and resets readiness and exercise discomfort.

`BodyMeasurementInput` contains `measured_on`, optional `body_mass_kg` in (0, 500], optional circumferences `neck_cm`, `chest_cm`, `waist_cm`, `hips_cm`, `arm_cm`, `thigh_cm` and `calf_cm` in (0, 300], and optional `notes`. At least one mass or circumference is required. `BodyMeasurement` adds `id`, `created_at` and `updated_at`. The body-mass matching policy for analytics is in [DATA_DICTIONARY.md](DATA_DICTIONARY.md). Its maximum age is `AST_BODY_MASS_MAX_AGE_DAYS`, 30 by default.

The records and strength endpoints are read-only and computed on each request (DECISIONS 013). They read completed workouts dated on or before `as_of`, plus body measurements with a body mass. Rules and formulas are in [METHODOLOGY.md](METHODOLOGY.md).
- **Shared header:** both responses start with `exercise_id`, `exercise_name`, `as_of`, `window`, `window_start` (null for `all`) and `model`, which holds `version`, `formulas`, `ensemble`, the two effective-rep limits and `body_mass_max_age_days`.
- **`groups[]`:** one entry per comparison key. Each `group` has `exercise_id`, `equipment_id`, `equipment_name`, `loading_convention`, `execution` and `load_basis`, which is `recorded` or `effective` (computed from body mass).
- **`RecordsResponse`:** each group has `records[]` and `excluded: {reason, sets}[]`. `warm_up`, `failed_attempt`, `not_completed` and `unknown_convention` exclude a set from every record. `no_body_mass`, `non_positive_load`, `above_estimation_range`, `adjusted_above_estimation_range` and `missing_rir` are per-set notes for a counted set that lacks some results. Each count equals the number of sets carrying that note in the strength response. One set can carry several notes.
- **A record** has:
  - `metric` and `kind`, which is `measured` or `estimated`
  - `unit`, which is `kg`, `reps` or `ratio`
  - `at_weight_kg` (Rep PR) or `at_repetitions` (Rep-Max PR)
  - `value` and `performed_on`
  - `previous: {value, performed_on, body_mass_kg}` and `improvement`
  - `improvement_from_body_mass_only`: true when an effective-load record improved on the previous result with the same recorded inputs, so only body mass changed (METHODOLOGY, DECISIONS 030)
  - `holders[]`, one per tie. Each holder lists `workout_id`, `performed_on`, `set_ids`, `value`, `recorded_weight_kg`, `repetitions`, `body_mass_kg` and, for estimated records, `estimate`.
- **`StrengthResponse`:** each group has `sets[]`, newest training date first. Each set has `workout_id`, `set_id`, `performed_on`, `recorded_weight_kg`, `load_kg`, `body_mass_kg`, `repetitions`, `rir`, `raw` and `rir_adjusted` estimates (null when unavailable) and `notes[]`, which use the exclusion reasons.
- **An estimate** has `load_kg`, `effective_repetitions`, `epley_kg`, `brzycki_kg`, `ensemble_kg`, `model_divergence_kg` and `confidence` (`normal` or `low`).
- **Rounding:** kg values are rounded to 0.01 and ratios to 0.001 when the response is serialized. `improvement` is the rounded value minus the rounded previous value.

`Dashboard` contains `completed_workouts`, `draft_workouts`, `logged_sets`, `recent_workouts: WorkoutSummary[]` and `weekly_activity: {week_start, workouts}[]`. Logged sets count attempted sets in completed workouts. Weekly activity covers eight Monday-start weeks including the `as_of` date.

## Write consistency and access

- Composite workout changes, catalog merges, muscle assignment updates, body measurement writes, seed and CSV imports each use a transaction. Foreign keys are enforced on application SQLite connections.
- Alembic runs SQLite migrations with foreign-key enforcement off. With enforcement on, SQLite's batch table rebuild (copy, drop, rename) cascades deletes to child rows: a rehearsal of migration 0002 lost every workout set this way. `migrations/env.py` opens its connection with `make_engine(settings, enforce_foreign_keys=False)`, runs the migration in one transaction and then runs `PRAGMA foreign_key_check`. Any violation raises and rolls the migration back. The same check runs before migrating: a database that already holds violations is refused with its own message, so they are not mistaken for migration damage. Migration 0002 also refuses to run with enforcement on, or in offline SQL mode, and compares row counts in every pre-existing table before and after. The workout revision prevents a stale edit from replacing a newer session.
- Canonical names and aliases share a normalized registry. Search suggestions do not change identities. A deliberate merge moves log references and leaves the original display name and recorded set data intact.
- Loopback binding, allowed host validation and same-origin browser use constrain the initial single-person deployment. The local user owns workouts and equipment. Public access requires authenticated and authorized routes, user isolation and a deployment review.

## AST CSV v1 and v2

The ordered headers are defined in the transfer module (`CSV_HEADERS`). UTF-8 with optional BOM is accepted. Workout rows contain workout fields and readiness, exercise rows carry historical names and equipment references, and set rows contain set observations. The ordered hierarchy can represent drafts with zero exercises and exercises with zero sets. Existing workout IDs are skipped on import. Invalid rows abort the whole import. Export protects spreadsheet formula-like text and import reverses the escape. See README.md for transfer usage.

Export writes v2. Import detects the version from the exact header row, and every row must repeat that version in its `version` column.

- v1 (V0.1) has no exercise discomfort, and its RIR must be a whole number. Imported v1 entries get a null exercise discomfort.
- v2 adds `exercise_discomfort` on exercise rows, directly after `equipment_execution`. RIR is written as `2` for whole values and `2.5` for half steps.

## AST body CSV v1

Body measurements transfer in their own file (DECISIONS 031), not in AST CSV v2. The header is `version, measurement_id, measured_on, body_mass_kg, neck_cm, chest_cm, waist_cm, hips_cm, arm_cm, thigh_cm, calf_cm, notes` (`BODY_CSV_FIELDS` in the transfer module), and every row has version `1`. Export writes one row per measurement, oldest date first. Import applies the same rules as the workout CSV: UTF-8 with optional BOM, ASCII numeric cells, spreadsheet escapes reversed, validation by `BodyMeasurementInput`, at most 20 MiB and one transaction. Known measurement IDs are skipped. A repeated ID or date within the file returns 422 with its line. A different measurement on a date that already has one returns 409 with its line, and nothing is imported.

## Migrations

| Revision | Content |
| --- | --- |
| `0001_v01` | V0.1 schema and the local owner |
| `0002_v011` | Muscle vocabulary and `exercise_muscles`, migration of V0.1 JSON muscle labels, `exercises.unmapped_muscle_labels`, `workout_exercises.discomfort`, RIR as a real number in 0.5 steps, `body_measurements` |

Downgrading 0002 refuses to run while any set has a half-step RIR, because V0.1 cannot store it, and changes nothing in that case. Otherwise it logs how many exercise discomfort values, body measurements and non-default muscle weights it drops, then restores the V0.1 JSON muscle columns from `source_label` (or the vocabulary name for later assignments) and the V0.1 column order of `exercises`. Exercises whose muscles were not edited after the upgrade get their labels back in the original order. After an edit, assignments are renumbered, so restored labels can come back in a different order, and unmapped labels dismissed during review are not restored. `tests/test_migration_0002.py` checks upgrade, downgrade and upgrade again on a database with V0.1 data, including values, constraints and column order.
