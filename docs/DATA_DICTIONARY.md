# Data dictionary

## V0.1 schema

Identifiers are UUIDs represented by strings in the API and relational store. Date values use ISO calendar dates. Instant values are UTC. Absent observations are null. Mass and loads use kg, future circumferences use cm and sleep uses hours.

| Entity | Key fields and relationships |
| --- | --- |
| users | Local owner with stable id and creation time. The first migration initializes the local owner. |
| exercises | Canonical name, category, pattern, primary and secondary muscle labels, equipment type, mechanics, execution, loading convention, description, source and lifecycle state. A merged exercise retains its id and points to its surviving exercise. |
| exercise_aliases | Exercise foreign key, spelling, normalized key, canonical flag. The normalized key is globally unique across searchable canonical names and aliases. |
| exercise_requests | Provisional exercise FK, submitted name, state, surviving exercise FK when resolved and timestamps. |
| gyms | Local owner, displayed name and normalized key. Equipment can belong to a gym. |
| equipment | Local owner, optional gym FK, label, manufacturer, model, equipment type, ratio, available kg values, increment in kg, execution and loading convention. |
| workouts | Local owner, title, performed date, status, notes, revision and timestamps. |
| workout_exercises | Workout, exercise and optional equipment FKs, ordered position, original label, recorded loading convention and execution, notes. Exercise reference can change on an explicit merge. |
| workout_sets | Workout exercise FK, ordered position, set type, attempt status, weight entered, repetitions, RIR, muscular failure and notes. |
| readiness_logs | One row per workout when recorded, sleep hours, energy, mood, soreness and discomfort. |

`mechanical_ratio` is the displayed load divided by the nominal handle load when known. V0.1 stores it as equipment metadata and retains the original weight in each set. `loading_convention` describes what a recorded weight means. `execution` records bilateral, unilateral or unknown. History retains both fields when equipment metadata changes.

RIR is an independent optional estimate of repetitions in reserve. Zero expresses an observed estimate of zero. Unknown RIR and muscular failure are independently nullable. Set `status` describes whether the set was planned, completed or failed, and `set_type` describes its role. Drafts and planned sets do not count as completed training. Opposite directions of progress in assisted and added-load movements require separate future analytics.

## Planned schema extensions

| Entity | Relationship and responsibility |
| --- | --- |
| user_profiles | One profile per user, locale, units, timezone, training profile and preferences |
| body_measurements | User FK, date, kg and named measurements in cm, optional provenance |
| muscles, exercise_muscles | Stable muscle identities and versioned exercise assignment weights, with uniqueness by exercise, muscle and model version |
| training_plans, training_plan_items | User-owned plan and ordered exercise, equipment and target parameters |
| goals | User, exercise and equipment FKs, target kg and reps, date, frequency and priority |
| recommendations, recommendation_outcomes, model_versions | Immutable input and output snapshots, explicit algorithm version, accept/modify/reject decision and linked observed result |
| audit_events | Add when edits require retained before/after provenance beyond the maintained fields |

Migrate incrementally with Alembic. Muscle labels are descriptive V0.1 metadata. Introduce canonical muscle IDs and a versioned assignment table with V0.2, preserving provenance and local edits. For PostgreSQL, rehearse migration and export/import with private copies, verify referential constraints, UTC instants, revision handling, normalized name uniqueness and record counts, then switch the URL. Scope reads and mutations to an authenticated owner before exposing the service.
