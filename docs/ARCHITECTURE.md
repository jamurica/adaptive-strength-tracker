# Architecture

## Runtime boundaries

Adaptive Strength Tracker is a modular monolith with a React/TypeScript browser client and one Python/FastAPI server. Vite proxies same-origin requests under `/api/v1` to the loopback API. Pydantic validates request and response boundaries, SQLAlchemy manages database sessions and Alembic owns the schema. SQLite is the local V0.1 store. PostgreSQL migration requires a verified driver, migration run and data transfer before it becomes supported.

The application separates configuration and database wiring, catalog administration, equipment, workouts, dashboard queries and data transfer. The browser uses one typed client for resource calls and localizes copy through the English message module. V0.1 uses native HTML/CSS for a small activity chart and keyboard-friendly forms. Future analytics consume logged observations through the backend so a PWA client can reuse the API.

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
| GET /transfer/workouts.csv | | AST CSV v1 attachment |
| POST /transfer/workouts.csv | UTF-8 `text/csv` body | `{created, skipped}` workout counts |

`ExerciseInput` contains `canonical_name`, `category`, `movement_pattern`, `primary_muscles[]`, `secondary_muscles[]`, `equipment_type`, `mechanics`, `execution`, `loading_convention` and optional `description`. The two taxonomy strings are user-editable. Muscle arrays contain English names. `mechanics` is `compound`, `isolation` or `unknown`. `Exercise` adds `id`, `aliases: {id, name}[]`, `status: active | pending` and `source`. A merged exercise is excluded from search. `ExerciseRequest` has `id`, `exercise_id`, `original_name`, `status: pending | approved | merged`, `resolved_exercise_id`, `created_at` and `resolved_at`.

`EquipmentInput` contains `name`, `gym_name`, `manufacturer`, `model`, `equipment_type`, `mechanical_ratio`, `load_increment_kg`, `available_loads_kg[]`, `loading_convention` and `execution`. `Equipment` adds `id` and `gym_id`. Gym, manufacturer, model, ratio and increment are optional. Equipment types are `barbell`, `dumbbell`, `kettlebell`, `machine`, `cable`, `bodyweight`, `band`, `other` and `unknown`. Loading conventions are `total`, `per_hand`, `per_side`, `bodyweight`, `added`, `assistance` and `unknown`. Execution is `bilateral`, `unilateral` or `unknown`.

`WorkoutInput` contains `title`, `performed_on`, `status: draft | completed`, optional `notes` and `readiness`, and ordered `exercises[]`. Readiness holds optional `sleep_hours`, `energy`, `mood`, `soreness` and `discomfort`. Exercise entries contain optional `id` on update, `exercise_id`, optional `equipment_id` and `original_name`, `loading_convention`, `execution`, optional `notes` and ordered `sets[]`. Set entries contain optional `id` on update, `set_type`, `status`, optional `weight_kg`, `repetitions`, optional `rir`, optional `muscular_failure` and optional `notes`.

The six set types are `warm_up`, `working`, `back_off`, `drop`, `amrap` and `failed_attempt`. Set status is `planned`, `completed` or `failed`. Completed sets require at least one repetition. Failed sets can retain completed repetitions before the failed attempt. Planned repetitions are targets. Completed and failed sets for explicit external load conventions require a weight. Bodyweight entries use null weight. Unknown conventions accept null or a nonnegative raw load. RIR is an optional integer from 0 to 10. Sleep is 0–24 hours. Energy, mood and soreness use 1–5, and discomfort uses 0–5.

`Workout` adds server-issued identifiers, `revision`, `created_at` and `updated_at`. Each exercise entry additionally has `exercise_name` and `equipment_name`. `WorkoutSummary` has `id`, `title`, `performed_on`, `status`, `exercise_count` and `set_count`. A completed workout requires at least one attempted set. The nested write is atomic. Copy uses new identities, resets set status to planned, clears muscular failure and resets readiness.

`Dashboard` contains `completed_workouts`, `draft_workouts`, `logged_sets`, `recent_workouts: WorkoutSummary[]` and `weekly_activity: {week_start, workouts}[]`. Logged sets count attempted sets in completed workouts. Weekly activity covers eight Monday-start weeks including the `as_of` date.

## Write consistency and access

- Composite workout changes, catalog merges, seed and CSV imports each use a transaction. Foreign keys are enforced on SQLite connections. The workout revision prevents a stale edit from replacing a newer session.
- Canonical names and aliases share a normalized registry. Search suggestions do not change identities. A deliberate merge moves log references and leaves the original display name and recorded set data intact.
- Loopback binding, allowed host validation and same-origin browser use constrain the initial single-person deployment. The local user owns workouts and equipment. Public access requires authenticated and authorized routes, user isolation and a deployment review.

## CSV v1

The ordered header is defined in the transfer module. UTF-8 with optional BOM is accepted. Workout rows contain workout fields and readiness, exercise rows carry historical names and equipment references, and set rows contain set observations. The ordered hierarchy can represent drafts with zero exercises and exercises with zero sets. Existing workout IDs are skipped on import. Invalid rows abort the whole import. Export protects spreadsheet formula-like text and import reverses the escape. See README.md for transfer usage.
