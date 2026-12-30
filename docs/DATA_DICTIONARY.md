# Data dictionary

## Schema at revision 0013_cardio

Identifiers are UUIDs represented by strings in the API and relational store. Date values use ISO calendar dates. Instant values are UTC. Absent observations are null. Mass and loads use kg, circumferences use cm and sleep uses hours.

| Entity | Key fields and relationships |
| --- | --- |
| users | Local owner with stable id and creation time. The first migration initializes the local owner. |
| exercises | Canonical name, category, pattern, equipment type, mechanics, execution, loading convention, description, source and lifecycle state. The source is `AST starter catalog v2` for a starter exercise that has the names of version 2, `AST starter catalog v1` before the update (it decides that the Polish names are added once, DECISIONS 101), and `User supplied` for the others. `unmapped_muscle_labels` keeps V0.1 muscle labels that migration 0002 could not map. A merged exercise retains its id and points to its surviving exercise. |
| exercise_aliases | Exercise foreign key, spelling, normalized key, canonical flag. The normalized key is globally unique across searchable canonical names and aliases. |
| user_exercise_aliases | Personal names for exercises (V0.3.1, DECISIONS 056). Owner FK, exercise FK, the spelling the owner confirmed in a notebook import, its normalized key (unique per owner) and timestamps. Matching gives them precedence over the shared catalog for their owner only. A catalog merge moves them to the surviving exercise. |
| exercise_requests | Provisional exercise FK, submitted name, state, surviving exercise FK when resolved and timestamps. |
| muscles | Controlled vocabulary. Stable `slug`, display `name`, `muscle_group`, `view` (front, back or both; a test checks the muscle map's regions against it) and display `position`. |
| exercise_muscles | Exercise FK (cascade on delete) and muscle FK as the composite key, `role` (primary or secondary), `weight` in (0, 1], `position` within the role and optional `source_label`. |
| gyms | Local owner, displayed name and normalized key. Equipment can belong to a gym. |
| equipment | Local owner, optional gym FK, label, manufacturer, model, equipment type, ratio, available kg values, increment in kg, execution and loading convention. |
| workouts | Local owner, title, performed date, status, notes, revision and timestamps. |
| workout_exercises | Workout, exercise and optional equipment FKs, ordered position, original label, recorded loading convention and execution, notes and optional `discomfort` (0–5). Exercise reference can change on an explicit merge. |
| workout_sets | Workout exercise FK, ordered position, set type, attempt status, weight entered, repetitions, RIR (0–10 in steps of 0.5), muscular failure and notes. |
| readiness_logs | One row per workout when recorded, sleep hours, energy, mood, soreness and discomfort. |
| body_measurements | Local owner FK, `measured_on` date (one row per owner and date), optional `body_mass_kg` in (0, 500], optional circumferences in (0, 300] cm (`neck_cm`, `chest_cm`, `waist_cm`, `hips_cm`, `arm_cm`, `thigh_cm`, `calf_cm`), notes and timestamps. At least one value is required. |
| model_versions | Shared reference data, no owner (DECISIONS 052). One row per rules version: unique `version` (`ast-progression-v1`, `ast-progression-v2`, `ast-progression-v3`, `ast-progression-v4`, `ast-progression-v5`, `ast-progression-v6`, `ast-forecast-v1`, `ast-forecast-v2`, `ast-plan-v1`, `ast-plan-v2`, `ast-plan-v3`, `ast-plan-v4`, `ast-own-plan-v1`, `ast-own-plan-v2`, `ast-own-plan-v3`, `ast-own-plan-v4`, `ast-own-plan-v5`, and the progression and plan rules with the version of a profile, such as `ast-plan-v4-strength-v2`), `kind` (`progression`, `forecast` from 0005 or `planning` from 0006), `config` (the full configuration as JSON, decimals as strings), `config_hash` (SHA-256 of the sorted compact JSON) and creation time. Created on first save; a different hash under a stored version is refused. |
| progression_rep_ranges | Owner FK, exercise FK, `rep_min` and `rep_max` (1 ≤ min < max ≤ 20), timestamps. One row per owner and exercise. |
| user_settings | The owner's own settings (DECISIONS 084). Owner FK as the primary key; `muscle_map_moderate_from` and `muscle_map_high_above` (both or none), `body_mass_max_age_days` (0–365), `default_exercises` (1–10), `default_sets` (1–6), `training_profile` (`hybrid`, `strength`, `hypertrophy` or `maintenance`, DECISIONS 089), and `lighter_load_percent` (50–95) and `lighter_sets_percent` (30–80), what a lighter week keeps of the ordinary load and sets (DECISIONS 105), all nullable; timestamps. Null means not set: the training profile applies, then the environment variable, then the default. Without a chosen profile it is `AST_TRAINING_PROFILE`, else Hybrid. |
| lighter_weeks | A lighter week that the owner switched on (DECISIONS 105). Owner FK, `starts_on` and `ends_on`, both of them lighter days, 1 to 7 together; `created_at`. The first day is unique per owner, and the application refuses weeks that share a day. A workout belongs to a week by its date alone. |
| cardio_entries | Swimming, running, cycling and the like (DECISIONS 118). Owner FK; `performed_on`; `kind` (`pool`, `run`, `treadmill`, `bike`, `elliptical`, `other`); `duration_s` (1–86,400) and `distance_m` (1–1,000,000), at least one of them; `notes`; `original_text`, the line of the notebook, null when typed; `created_at`, `updated_at`. The pace is worked out on request. Several entries on one day are allowed. Nothing of the strength side reads this table |
| recommendations | A saved next-session target. Owner FK, `model_version_id`, the comparison key (`exercise_id`, nullable `equipment_id`, `loading_convention`, `execution`), `generated_on` (the reference date), `status` (`open`, `evaluated`, `superseded`), `action`, the target (`load_kg`, null for bodyweight; `rep_min`, `rep_max`, `rep_range_source`, `target_reps`, `sets` ≥ 1, `target_rir` in 0.5 steps, `warm_ups` JSON), `explanation` (reason codes with parameters, JSON), `inputs` (the snapshot of everything the rules read, JSON, never changed) and creation time. Only groups with a target are saved. |
| recommendation_outcomes | One row per saved target (FK cascade): owner FK, `workout_id` of the next session (set null when the workout is deleted), `performed_on`, `computed_decision` and `result` (both null while no next session exists), `manual_decision`, `actual` (load, sets, repetitions, RIR and discomfort as JSON) and `evaluated_at`. Responses evaluate outcomes live; this row keeps the last stored evaluation. |
| goals | A training goal of one comparison group (V0.4, DECISIONS 059). Owner FK, exercise FK (moved to the survivor by a catalog merge), nullable equipment FK, `loading_convention`, `execution`, `goal_type` (`load_for_reps` or `reps_at_load`), `target_load_kg` (≥ 0, in the group's recorded convention: total, per hand, per side, added or assistance kg; null for bodyweight), `target_repetitions` (1–100), nullable `deadline`, `priority` (1 high, 2 medium, 3 low), nullable `planned_sessions_per_week` (1–14), `status` (`active` or `abandoned`), notes, `revision` (≥ 1) and timestamps. "Reached" and "expired" are computed on request from the logged sets, never stored. Not in the CSV export in V0.4; the SQLite backup covers it. |
| goal_forecast_snapshots | A saved goal forecast (DECISIONS 059), reached only through its goal (FK with `ON DELETE CASCADE`). `model_version_id` of the forecast rules, `generated_on` (the reference date), `snapshot` (the goal forecast response of that date as JSON, plus `config_hash`, never changed) and creation time. |
| gym_equipment_types | The equipment types the owner says a gym has (V0.5a). Gym FK (cascade) and `equipment_type` as the composite key, owner FK. Without rows, barbell, dumbbell and bodyweight are assumed. |
| plan_proposals | A saved proposal of the next workout (DECISIONS 070). Owner FK, nullable gym FK, `model_version_id`, `plan_revision_id` and `plan_module` (the module of an own plan it was made from; both null for a workout that AST chose. When the plan is deleted the first becomes null and the label stays), `generated_on` (the date of the proposed workout), `status` (`proposed`, `accepted`, `modified`, `rejected`, `superseded`), `exercises`, `sets`, `inputs` (JSON: the basis that decides whether it is shown again, the request, the usual size, the region balance; in a lighter week also `lighter`, its shares, and `lighter_workouts`, the workouts in the history that were read as lighter ones), `explanation` (JSON notes), `decision_reason`, `decided_at`. The local date of `created_at`, the day it was saved, is the first day whose workout can be its outcome (DECISIONS 072). The outcome is computed on request and never stored. |
| plan_proposal_items | An exercise of a proposal, reached only through it (FK cascade). `position` and `version` (unique together per proposal; a swap adds a version and the highest one applies), `place`, the comparison key, the target as shown (`sets`, `rep_min`, `rep_max`, `target_reps`, `load_kg`, `target_rir`), `details` (warm-ups, region credits, whether the owner chooses the load, and in a lighter week `ordinary`, the target of another day), `reasons` and `substitutes` (JSON), `avoided` (marked when the workout was rejected). A catalog merge moves its exercise and the IDs inside `substitutes`. |
| training_plans | An own training plan (DECISIONS 093). Owner FK, `name` and `activated_at`, null when it is off; a partial unique index allows one plan that is on per owner. |
| training_plan_revisions | One saved version of a plan (FK cascade). Only `hidden_hints` ever changes. `number` (unique per plan), `places` (JSON, the order as module labels), `first_place` (where the owner chose to begin, else null), `known_on` and `known_workouts` (the last day with a completed workout when it was saved, and the workouts of that day: they and everything earlier are from before it). `hidden_hints` (nullable JSON): the hints that the owner has hidden, each `{muscle}` or `{module, exercise_id}`. The next version takes over those that its change is not about (DECISIONS 100). |
| training_plan_modules | A module of a revision (FK cascade): `position`, `label` (A, B, …) and optional `name`. |
| training_plan_items | A line of a module (FK cascade): `position`, exactly one of `exercise_id` and `muscle` (a word of the vocabulary `PlanMuscle`), and optional `sets` (1–10), `rep_min` and `rep_max` (1–20), `target_load_kg` and `start_load_kg` with their `loading_convention`, and `target_by`, the day by which the target is wanted. Loads only with an exercise, a date only with a target. A catalog merge moves the exercise. |
| plan_workout_marks | A correction by the owner (plan FK and workout FK, both cascade; unique together): `module`, or null for outside the plan. Everything else about the place in a plan is computed on request. |

`mechanical_ratio` is the displayed load divided by the nominal handle load when known. AST stores it as equipment metadata and retains the original weight in each set. `loading_convention` describes what a recorded weight means. `execution` records bilateral, unilateral or unknown. History retains both fields when equipment metadata changes.

## Observations and null semantics

RIR is an independent optional estimate of repetitions in reserve, stored as a real number from 0 to 10 in steps of 0.5. Zero expresses an observed estimate of zero. Null means not recorded and never counts as zero. The API, the database check constraint and CSV import reject other values such as 1.25, 10.5 or 2.0000000001; API validation applies the database rule exactly, without rounding tolerance. CSV numeric cells must use plain ASCII notation such as `60`, `62.5` or `1e-05`.

Exercise discomfort (`workout_exercises.discomfort`) rates discomfort during one exercise from 0 (none) to 5. Null means not recorded, which differs from 0. It is separate from the session-level `readiness_logs.discomfort`. A workout copy resets it to null. From V0.3, a value of 2 or more in the last session holds that group's progression (`hold_discomfort`).

Unknown RIR and muscular failure are independently nullable. Set `status` describes whether the set was planned, completed or failed, and `set_type` describes its role. Drafts and planned sets do not count as completed training. Opposite directions of progress in assisted and added-load movements require separate analytics.

## Muscle vocabulary and assignments

The vocabulary has 22 entries: 21 frozen in migration 0002, and `obliques` from migration 0008. It is listed by `GET /api/v1/muscles`. It aligns with the free-exercise-db muscle list where that list is specific and splits its coarse labels. See [SOURCES.md](SOURCES.md).

| Group | Slugs (view) |
| --- | --- |
| chest | `pectorals` (front) |
| shoulders | `anterior_deltoids` (front), `lateral_deltoids` (both), `posterior_deltoids` (back), `rotator_cuff` (back) |
| arms | `biceps` (front), `triceps` (back), `forearms` (both) |
| core | `abdominals`, `obliques` (both front) |
| hips | `hip_flexors` (front), `glutes` (back), `abductors` (both) |
| legs | `adductors` (front), `quadriceps` (front), `hamstrings` (back), `calves` (back) |
| back | `lats`, `upper_back`, `trapezius`, `spinal_erectors` (all back) |
| neck | `neck` (both) |

Assignment weights are heuristic volume-accounting coefficients: 1.0 for primary and 0.5 for secondary by default, editable per assignment. They are not EMG activation, measured stimulus or hypertrophy estimates, and they need not sum to one.

Migration 0002 maps each V0.1 label by normalized exact name or a recorded synonym (for example `chest`, `pecs` → `pectorals`, `middle back` → `upper_back`, `lower back` → `spinal_erectors`). It never guesses. A label stays in `exercises.unmapped_muscle_labels` as `{label, role, position, reason}` when it is ambiguous (for example `shoulders`, which spans three deltoid heads), unrecognized (for example `Serratus anterior`) or a duplicate of a muscle already assigned to the exercise. The migration logs each such label. `python -m ast_app.muscles` lists the labels that still await review, and `PUT /exercises/{id}/muscles` resolves them. Its `unmapped_muscle_labels` list names the labels to keep. References are counted, so a label stored twice can be dismissed one copy at a time. `exercise_muscles.source_label` keeps the original V0.1 spelling so a downgrade restores it exactly.

## Body-mass matching policy

Body-mass-dependent analytics match a training date to the latest measurement with a body mass that was taken on or before that date and at most a number of days earlier: the owner's setting, else `AST_BODY_MASS_MAX_AGE_DAYS`, else 30 (range 0–365). A measurement taken after the training date is never used. Without a qualifying measurement the result is "no data", never zero. Circumference-only rows do not qualify. Editing or deleting a measurement changes these results on the next request, because analytics are computed on demand.

## Planned schema extensions

| Entity | Relationship and responsibility |
| --- | --- |
| user_profiles | One profile per user, locale, units, timezone and preferences; the training profile is in `user_settings` since V0.5b |
| training_plans, training_plan_items | User-owned plan and ordered exercise, equipment and target parameters |
| audit_events | Add when edits require retained before/after provenance beyond the maintained fields |

Migrate incrementally with Alembic. SQLite migrations run with foreign-key enforcement off and finish with `PRAGMA foreign_key_check`, as described in [ARCHITECTURE.md](ARCHITECTURE.md). For PostgreSQL, rehearse migration and export/import with private copies, verify referential constraints, UTC instants, revision handling, normalized name uniqueness and record counts, then switch the URL. Scope reads and mutations to an authenticated owner before exposing the service.
