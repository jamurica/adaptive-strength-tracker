# Architecture

## Runtime boundaries

Adaptive Strength Tracker is a modular monolith with a React/TypeScript browser client and one Python/FastAPI server. Vite proxies same-origin requests under `/api/v1` to the loopback API. Pydantic validates request and response boundaries, SQLAlchemy manages database sessions and Alembic owns the schema. SQLite is the local store. PostgreSQL migration requires a verified driver, migration run and data transfer before it becomes supported.

The application separates configuration and database wiring, catalog administration, the muscle vocabulary (`muscles.py`), equipment, workouts, body measurements (`body.py`), dashboard queries, strength analytics and data transfer. Strength analytics is split in two. `analytics/` is a pure calculation package with no web or database dependency (DECISIONS 022). `strength.py` (records and strength, V0.2a) and `training.py` (session bests, muscle volume, period comparison and overview, V0.2b, and the muscle map, V0.2c) are read-only routers that load observations, call `analytics` and serialize the result. `progression.py` (V0.3) computes next-session targets the same way and is the one analytics router that also writes: it stores targets when the user saves them, their outcomes and the owner's repetition ranges (DECISIONS 047). All of them read the database only through `observation_store.py`, which holds the shared read-only loaders: `load_observations` (completed workouts of the given owner up to a reference date, optionally from a start date and for one exercise), `load_body_mass` (also per owner), `load_muscles` (the vocabulary in display order), `load_muscle_assignments` (current, unversioned, primary first) the name lookups `exercise_names` and `equipment_names` (the owner's equipment only), and for progression `exercise_profiles` (equipment type and mechanics), `device_profiles` (the owner's load increment and available loads) and `workout_titles` (the owner's workouts). `load_observations` also fills each set's muscular-failure flag and its exercise's discomfort. Rounding happens only in the routers. The browser uses one typed client for resource calls and localizes copy through the English message module. V0.1 uses native HTML/CSS for a small activity chart and keyboard-friendly forms. Since V0.2b the analytics pages draw charts with Recharts (DECISIONS 038): `progress.tsx` (`#/exercises/{id}/progress`), `muscle-volume.tsx` (`#/analytics/volume`) and the table-only `period-comparison.tsx` (`#/analytics/compare`) are loaded with `React.lazy`, so Recharts stays out of the main bundle. `muscle-map.tsx` (`#/analytics/map`, V0.2c) is lazy too and uses no chart library: `body-figure.tsx` renders the original shapes of `body-shapes.ts`, whose region IDs and views a backend test compares with `BODY_REGIONS`. `next-session.tsx` (`#/progression`, V0.3) and `progression-history.tsx` (`#/progression/history`) are lazy and use no chart library. The Next session page renders a separate print sheet that only `@media print` shows, with the navigation and controls hidden; `progression-format.ts` holds its pure formatting, including the text of every reason code and the choice of the one-line reason, which follows the target's action. The dashboard section uses CSS bars. Chart helpers are in `charts.tsx` and `chart-theme.ts`; formatting is pure and tested in `analytics-format.ts`. The frontend computes no analytics of its own: it formats API values. Future analytics consume logged observations through the backend so a PWA client can reuse the API.

The notebook notation (V0.3.1, DECISIONS 054–058) has one parser for both of its uses:
- `notation/` is pure. It depends only on the standard library and `ast_app.domain`, which a test enforces.
  - `sets.py` reads the sets of one exercise in a loading convention.
  - `readiness.py` decides what a readiness line is and reads its sleep, energy and soreness. Its ranges come from `domain.py`, as those of the workout schema do.
  - `document.py` reads a pasted notebook: date and year lines, gyms, exercise and name lines, continuation lines, superset braces and skipped lines. `date_line` decides what a date line is, and `notebook.py` uses the same function to assign issues to workouts.
  - `issues.py` holds the issue codes with their severity.
  - `render.py` writes the canonical text that the examples of [NOTEBOOK_NOTATION.md](NOTEBOOK_NOTATION.md) are compared with in `tests/test_notation_guide.py`.
- `notation_api.py` serves quick entry. It reads the text it is given and nothing stored, so it is the one unscoped addition.
- `equipment.py` holds the one rule for suggested equipment. `equipment_history` reads the comparison groups of the owner's completed workouts, and `EquipmentHistory.suggestion` gives the device when it is the only one used at the gym and goes on with a group that has entries and was not left for entries without equipment since. `GET /equipment/history` (the form) and `notebook.py` (the import) both use it. In the browser, `gym-equipment.ts` applies the answer to the draft, `comparison-groups.ts` says what a choice means for the group, and `gym-fields.tsx` has the question, the offer and the list of equipment. The gym itself is never stored (DECISIONS 081, 082).
- `data_progress.py` counts the data that the next stages wait for (`NEEDED`, compared with ROADMAP by a test). It is owner-scoped, takes the outcomes of proposals from the planner and stores nothing. The browser shows it at the end of Settings (`data-progress.tsx`).
- `notebook.py` serves the notebook import. It is owner-scoped: it matches names, applies the user's choices, finds duplicates and imports in one transaction.
- In the browser:
  - `quick-entry.tsx` sits in each exercise of the workout editor and appends parsed sets to the draft.
  - `set-rows.tsx` shows the sets of an exercise there, one in a row, with the keys that go from set to set. A container query decides whether the rarer fields are in the row or on a second line, so the width of the form counts and not that of the window. `hasDetails` (`workout-draft.ts`) keeps a filled second line open.
  - The lazy `notebook-import.tsx` (`#/history/notebook`) holds the import preview. Its pure state and wording are in `notebook-format.ts`.
  - Both request their preview with `usePreview`, a debounced POST that is aborted when the input changes. The import page shows `latest`, the last preview, while the next one is read, so its fields stay mounted and focused; only the current preview enables the import.
- `scripts/backfill_personal_aliases.py` stores personal aliases from the owner's workout history once (DECISIONS 058): a dry run by default, one transaction with `--apply`, owner-scoped reads and writes.
  - Issue texts are rendered by code from `messages.ts`.

The next workout proposal (V0.5a, rules `ast-plan-v4`, [plans/V0.5.md](plans/V0.5.md), DECISIONS 068–072, 102 and 103):
- `planning/` depends only on the standard library, `ast_app.domain` and `ast_app.analytics`, which a test enforces.
  - `config.py`: `PlanConfig` with the region weights, the limits per area, the basic exercises and the payload hash.
  - `regions.py`: the size of a workout, the credits of a set per region and the need of each region.
  - `candidates.py`: which exercises may be proposed, with their V0.3 target, which are held back, and which join for a repeated or rejected one.
  - `selection.py`: the objective, the limits, and the greedy choice with a swap pass.
  - `substitutes.py`: similar exercises that fit the limits.
  - `proposal.py`: the proposal with reasons and notes, the exchange of one exercise, its basis, and the comparison with the previous one.
  - `outcomes.py`: the workout that followed a proposal, compared exercise by exercise.
- `next_workout.py` (the router) is owner-scoped. Its `Planner` reads the owner's history once per request. A GET computes and writes nothing; saving, a decision and a gym's equipment types are the only writes. It rounds values and converts results to stored JSON and responses.
- `workout-result.tsx` shows what saved workouts changed: outcome, records and next workout, at `#/history/saved/{ids}` on top of the history. `next-summary.tsx` is the short proposal there and on the dashboard. `useUnsavedEntries` (`hooks.ts`) and `navigation.ts` ask before a form with unsaved entries is left.
- `workout-save.ts` saves the workout form. The form chooses the identities, so a request repeated after a lost answer is recognized by its content (`contentKey`), as on the workout screen. `form-fields.ts` guards every form: the wheel does not change a number, a decimal comma is accepted, and a refused field in a folded section is shown.
- `user_settings.py` holds the owner's settings (DECISIONS 084). Endpoints with personal data depend on `OwnerSettings`: the settings of the process with the values of the training profile and then the owner's in them. `OwnerChoices` also knows where each value comes from. In the browser the lazy `settings.tsx` (`#/settings`) edits them and lists the repetition ranges and the names remembered from notes (`remembered-names.tsx`, `remembered_names.py`, DECISIONS 085); `settings-format.ts` holds the conversion of the fields and their check.
- `planning/profiles.py` is pure and holds the training profiles (V0.5b, DECISIONS 089): `plan_rules(name)` and `progression_rules(name)` give the rules of a profile, and the unchanged objects for Hybrid. `profile_preview.py` computes what another profile would change, with the same functions as the pages. In the browser `training-profile.tsx` is the section on **Settings**.
- In the browser, Next workout is one navigation entry with three tabs (`planning-nav.tsx`): the proposed workout, the own plan (`my-plan.tsx`, `#/progression/plan`) and the targets of all exercises (`next-session.tsx`, still at `#/progression`). The lazy `next-workout.tsx` (`#/next-workout`) shows the live or saved proposal, its decisions, the balance, saved proposals and the print sheet. `planning-format.ts` holds its choices and texts. The page keeps `latest`, the last result, while a new one is read. A decision on an unsaved proposal first stores exactly what the page shows (`expected`).

The summary of a month (DECISIONS 123, [plans/month-summary.md](plans/month-summary.md)) has no rules of its own beyond the calendar and the choice of changes:
- `analytics/months.py` (pure) gives the days of a month and of the one before, and `forecasting/month_change.py` (pure) sorts the changes of estimates by the usual spread, `usual_spread` of `stagnation.py`.
- `month_summary.py` is a read-only router. It asks `compare_periods`, `analyze`, the plan, the lighter weeks and the sums of `cardio.py`, so its numbers are those of their pages; `tests/test_month_summary.py` compares them for every month of the demo.
- In the browser the lazy `month-summary.tsx` (`#/history/month/{YYYY-MM}`) shows and prints it, and `month-format.ts` holds the texts, the choice of the main record and the size of the print.

A lighter week (DECISIONS 105, [plans/lighter-week.md](plans/lighter-week.md)) has no rules version, because it is an input like the history:
- `lighter_weeks.py` stores the days, and nothing else. `observation_store.py` reads them with the sets and marks each set by its date (`SetObservation.lighter`), so no other loader knows about weeks.
- `analytics/progression.py` decides which marked sessions are set aside (`set_lighter_aside`, `workouts_set_aside`). The outcomes of targets, goals and stagnation ask the same function. Records, volume and the map do not look at the mark.
- `planning/lighter.py` is pure and lowers a finished exercise. `Planner.lighter_on(day)` in `next_workout.py` gives it for a day, and every place that writes or shows an exercise of a proposal goes through `planned_payload`. A proposal stores the shares and the lighter workouts among its inputs, so it notices when a week was switched on, moved or undone.
- In the browser `lighter-week.tsx` has the control on Next workout and the note beside ordinary targets, and `lighter-week-format.ts` the texts.

The templates of My plan (DECISIONS 119) are data of the browser: `plan-templates.json`, read by `plan-templates.ts` and shown by `plan-template-picker.tsx`. A template becomes a draft of the form, so saving, the hints and the choice of exercises are the ones of every plan. `tests/test_plan_templates.py` reads the same file and checks it against the catalog.

Cardio (DECISIONS 118, [plans/cardio.md](plans/cardio.md)) stands beside the workouts and is no kind of workout, so no rule, record or map can read it by accident:
- `cardio.py` has the entries, the weeks, the best ones and `find_same`, which recognizes an entry again for the notebook import and the import of all data. `cardio_pace.py` works out the pace; it is never stored.
- `notation/cardio.py` reads one line. `notation/document.py` gives it only lines that have no sets, or a unit that no line of sets has, and puts the result in `NotebookDocument.cardio`. The workouts, their indexes and their issues stay as without cardio.
- `notebook.py` keeps cardio in a list of its own with its own choices, duplicates and questions. The dashboard is the only other reader.
- In the browser: `cardio.tsx` (page, with the charts), `cardio-fields.tsx` (the fields of the form and of the preview), `notebook-cardio.tsx` and `cardio-format.ts`.

The own training plan (stage 1, rules `ast-own-plan-v5`, [plans/own-plan.md](plans/own-plan.md), DECISIONS 093) has no second engine. It puts the parts above together:
- `planning/own_plan.py` is pure: which module a workout was, and which one is next. `follow` goes through the workouts since the plan was saved, each with the revision of its time. Nothing about the place is stored, so deleting or moving a workout leaves nothing wrong behind.
- `planning/own_workout.py` is pure: the workout of a module. Loads come from the V0.3 rules with the range of the line and, when the plan has an exercise with two ranges, from the sessions of that range (`closest_range`, DECISIONS 108), the exercise for a muscle from the values of the V0.5 selection, substitutes from the same search. `own_plan_rules(base)` keeps the rules of the profile and leaves out the limits that choose a whole workout.
- `planning/plan_text.py` reads and writes the text of a plan ([PLAN_TEXT.md](PLAN_TEXT.md)); `own_plan_text.py` has its endpoints and matches names with the function of the notebook import.
- `own_plans.py` stores plans and their revisions. A revision is never changed; every change of the content adds one.
- `own_plan_progress.py` joins the plan, the workouts, the corrections and the accepted proposals for the pure rules, on every request. `own_plan_workouts.py` has the endpoints of the place and of the corrections.
- `forecasting/target_path.py` is pure: the steps to a target load, from the scale of the V0.3 target and the counted sets. `forecasting/target_pace.py` compares the paces that `forecast_goal` gives for a target with a date. `own_plan_targets.py` joins both with the plan, on every request. Next workout does not use them (DECISIONS 097, 098).
- `planning/plan_hints.py` is pure: the sets of one round against the shares of the regions, and an exercise that is always replaced. `own_plan_hints.py` gives it the exercises of the next workouts. In the browser, `plan-hints-format.ts` puts a chosen change into the draft of the form, and the form saves it like any other. No endpoint changes a plan because of a hint (DECISIONS 099). For a plan in the form, `POST /plans/hints` makes the same revision that saving would, and never adds it to the session.
- `plan_proposals.py` holds what a proposal keeps about its module, and `next_workout.py` uses it in the same endpoints. Without a plan that is on, only the empty fields `plan` are new.
- In the browser `plan-draft.ts` holds the form as data, `plan-form.tsx` and `plan-paste.tsx` its parts, `plan-next.tsx` what a plan adds to Next workout with the sheet, and `counted-as.tsx` what a workout counted as, on Next workout and after a save or an import (`use-counted.ts`).

The workout screen (V0.6a, plans/V0.6.md sections 9 and 14, DECISIONS 074) is a client of the same workout API. It keeps the whole workout on the device and sends it as a whole:
- `workout-log.ts` is pure: the document of a workout in progress, the values filled in for the next set, every change (each returns the same object when nothing changes), the content that is sent and its comparison key, and the comparison of two versions. `load-steps.ts` holds one step of the load; a backend test compares its numbers with `ast_app.progression`.
- `workout-store.ts` holds one `localStorage` entry per workout (`ast.workout.v1.{id}`), written synchronously, and a slim copy of the shared catalog (`ast.catalog.v1`), without `logged`, because it holds no personal data. A change is applied to the stored entry, not to the copy a tab shows. Entries cleared while a page shows them are written back, except workouts removed on purpose (`ast.removed.v1`). Other tabs follow the `storage` event.
- `workout-sync.ts` sends in the background on every page, one request per workout at a time (Web Locks between tabs where available, waited for at most 20 seconds). Every request names the training log of the workout in `X-AST-Log`, and a workout of another log is not sent (DECISIONS 076). It remembers a digest of each content sent without an answer: when the server refuses the revision and holds one of them, the device continues from there; any other content becomes a question. Failures repeat after 2 to 30 seconds, and at once when the connection or the page returns.
- `workout-start.ts` builds the document from a proposal, a completed workout, a draft or nothing. `train.tsx` (`#/train`), `workout-screen.tsx` (`#/train/{id}`), `workout-conflict.tsx` and `workout-notice.tsx` are the pages, and `train-format.ts` their texts. They are part of the first script, not loaded on demand, so an open tab can use them without a connection. `page-boundary.tsx` shows a message when an on-demand page cannot be loaded.

- `research/planning_replay.py` holds the exact optimum and an independent checker of the limits. The product does not use them.

Goal forecasting (V0.4, rules `ast-forecast-v2`, METHODOLOGY "V0.4 goal forecasting", DECISIONS 059–065) follows the same split:
- `forecasting/` is pure. It depends only on the standard library, `ast_app.domain` and `ast_app.analytics`, which a test enforces.
  - `config.py`: `ForecastConfig` and its payload hash.
  - `series.py`: per-group histories (the raw e1RM series with the low-confidence fallback), the current repetition range, the level, the rhythm and breaks.
  - `evaluation.py`: the trend, the walk-forward replay of past forecasts and the evidence gate per horizon.
  - `stagnation.py`: the stagnation state, with the noise limit checked before any label.
  - `goals.py`: attainment, the best measured result, measurability, the conversion spread, forecasts by date, the schedule, plan effectiveness and `forecast_goal`.
- `goals.py` (the router) is owner-scoped. It loads one context per request (histories, body mass, saved targets with their live outcomes), computes the gates only when a response needs them, and writes only goals and saved forecasts. `progression.py` shares `StagnationRead` with it, so the targets of all exercises carries each group's stagnation.
- In the browser:
  - The lazy `goals.tsx` (`#/goals`) lists the goals and holds the form, whose live check uses `usePreview` on `POST /goals/preview`.
  - The lazy `goal.tsx` (`#/goals/{id}`) draws the goal chart with Recharts from `charts.tsx`, with a data table, forecasts by date, the evidence per horizon and saved forecasts.
  - `goals-format.ts` holds their pure formatting, including the text of every reason and note code. The copy never states a probability; a Vitest scan of `messages.goals` enforces it.

Hosted mode (V0.6c, plans/V0.6.md section 15, DECISIONS 075) is prepared but switched off. It cannot be started, because AST has no sign-in, and the rest of V0.6c is postponed by the user (DECISIONS 078):
- `hosting.py` checks the configuration before the database is opened (`check_hosted`), and holds the middleware of hosted mode: security headers and caching on every answer, the own host, the own origin for changes, and the built page (`BuiltPage`) for every address outside the API, and the limit on the size of a request (`LimitedBodies`). Local mode uses one part, `LocalClients`: only programs on this computer are answered.
- `create_app(settings, identify=…)` takes the sign-in as a dependency that returns the user of a request. It replaces `current_user_id` and guards every router.
- `serve.py` (`python -m ast_app.serve`) starts the server with readable refusals. `scripts/start.ps1` does not use it.
- `tests/serve_hosted.py` with `frontend/e2e/hosted.spec.ts` opens the built page in a browser that enforces the content policy. A new inline script or style, or a foreign address, fails that test.

Copies in a second place (V0.6b, plans/V0.6.md section 16, DECISIONS 077) are made by a script and not by the server:
- `scripts/offsite_backup.py` has the commands `copy`, `restore` and `list`. It takes a consistent copy with `backup_db.py`, stores it in a `Place`, reads it back and runs `check_copy`, the same check as for a restore. `prune` runs only after that.
- A `Place` is a folder (`FolderPlace`) or a bucket (`S3Place`). `scripts/s3_store.py` signs the four kinds of requests to the storage with the standard library.
- `tests/test_offsite_backup.py` runs every behavior on both. Its stand-in for the storage checks each signature.

## API contract

All paths below are under `/api/v1`. Identifiers are UUID strings. Optional values are nullable unless marked otherwise. Object validation rejects unsupported fields. Dates represent the user's local training calendar and use ISO `YYYY-MM-DD`. Instants use ISO 8601 UTC. Server errors use FastAPI's `detail` string or validation-error array. The server uses 404 for missing resources, 409 for conflicting identities or stale writes, 422 for invalid payloads and retryable 503 for SQLite write contention. Health reports process liveness.

| Method and path | Request | Response |
| --- | --- | --- |
| GET /health | | `{status: "ok"}` |
| GET /exercises | Optional `q` and `limit` (1–500, default 500) | `Exercise[]` by name, or the results of a search, best first. `logged` says whether the owner has a workout with it; of equal results those come first (DECISIONS 101) |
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
| GET /equipment/history | | From the completed workouts, the last used first: `groups: {exercise_id, equipment_id, loading_convention, execution, entries, last_used_on}[]`, one per comparison group, and `suggestions: {exercise_id, gym_id, equipment_id, used: {equipment_id, last_used_on}[]}[]`, one per exercise and gym. `equipment_id` of a suggestion can be filled in without asking, else it is null |
| POST /equipment | `EquipmentInput` | 201 `Equipment` |
| PUT /equipment/{id} | `EquipmentInput` | Updated `Equipment` |
| GET /workouts | | `WorkoutSummary[]`, newest training day first |
| GET /log | None | `{id}`, the identity of the owner's training log in this database. A request for one workout (create, read, update, delete) may repeat it in the header `X-AST-Log`; another log answers 412 |
| POST /workouts | `WorkoutInput`, optional `id` | 201 `Workout`. With `id`, the identities in the request are kept; one already in use, whoever owns it, gives the general 409 |
| GET /workouts/{id} | | `Workout` |
| PUT /workouts/{id} | `WorkoutInput` plus required `revision`, optional `new_ids` (default false) | Updated `Workout`. With `new_ids: true`, identities of exercises and sets that the workout does not have become new ones; otherwise they give 422 |
| DELETE /workouts/{id} | | 204 |
| POST /workouts/{id}/copy | `{performed_on}` | 201 new draft `Workout` |
| GET /dashboard | Optional `as_of` date | `Dashboard` |
| GET /body-measurements | | `BodyMeasurement[]`, newest date first |
| POST /body-measurements | `BodyMeasurementInput` | 201 `BodyMeasurement`, or 409 when the date already has one |
| GET /body-measurements/{id} | | `BodyMeasurement` |
| PUT /body-measurements/{id} | `BodyMeasurementInput` | Updated `BodyMeasurement`, or 409 for another row's date |
| DELETE /body-measurements/{id} | | 204 |
| POST /notation/sets | `{text, loading_convention}` | `{sets, issues, has_errors}`; `sets` is empty when there is an error. Nothing is stored |
| POST /notebook/preview | `NotebookInput` | `NotebookPreview`. Nothing is stored |
| GET /notebook/names | | `RememberedName[]` of the owner by name: `id`, `name`, `exercise`, `catalog_exercise` (what the import takes without this name, or null), `updated_at` |
| PUT /notebook/names/{name_id} | `{exercise_id}`; a merged exercise stands for its target | `RememberedName` |
| DELETE /notebook/names/{name_id} | | 204 |
| POST /notebook/import | `NotebookInput` | 201 `NotebookImportResult`, or 422 while anything blocks, with nothing written |
| GET /exercises/{id}/records | Optional `as_of` date (default today) and `window`: `all`, `30`, `90` or `365` | `RecordsResponse`, or 404 for an unknown or merged exercise, or 422 when the window would start before year 1 |
| GET /workouts/{id}/records | | `WorkoutRecordsResponse`, or 404. Empty for a draft |
| GET /exercises/{id}/strength | Same as records | `StrengthResponse`, with the same 404 and 422 |
| GET /exercises/{id}/session-bests | Same as records | `SessionBestsResponse`, with the same 404 and 422 |
| GET /analytics/muscle-volume | Optional `as_of` date (default today) and `weeks`, 1–52 (default 8) | `MuscleVolumeResponse`, or 422 for `weeks` out of range or when the weeks do not fit between year 1 and 9999 |
| GET /analytics/muscle-map | Optional `as_of` date (default today) and `period`: `7` (default), `week` or `28` | `MuscleMapResponse`, or 422 for another period or when it would start before year 1 |
| GET /analytics/period-comparison | Required `a_start`, `a_end`, `b_start`, `b_end` dates | `PeriodComparisonResponse`, or 422 when a period starts after it ends, covers fewer than 7 or more than 366 days, or A does not end before B starts |
| GET /analytics/overview | Optional `as_of` date (default today) | `TrainingOverviewResponse`, or 422 when its look-back would start before year 1 |
| GET /analytics/month | Optional `month` as `YYYY-MM` (default the last one that is over) and `as_of` date (default today) | `MonthSummaryRead`, or 422 for a month that has not begun or has no month before it. Writes nothing |
| GET /progression/next-session | Optional `as_of` date (default today) | `NextSessionResponse`. Computes targets and writes nothing. |
| POST /progression/recommendations | `{as_of}` (optional, default today) | 201 `SaveTargetsResponse`, 409 when the rules changed without a new version, 422 when no group has a target or a group being saved already has a session after `as_of` (a session on `as_of` is an input) |
| GET /progression/recommendations | Optional `exercise_id` and `limit`, 1–200 (default 50) | `Recommendation[]`, newest first |
| GET /progression/recommendations/{id} | | `RecommendationDetail` |
| PUT /progression/recommendations/{id}/decision | `{decision}`: `followed`, `modified`, `not_followed` or null to clear | Updated `Recommendation`, 409 for a superseded target |
| GET /progression/rep-ranges | | `RepRange[]` of the owner, by exercise name |
| PUT /progression/rep-ranges/{exercise_id} | `{rep_min, rep_max}`, 1 ≤ min < max ≤ 20 | `RepRange`, 404 for an unknown or merged exercise |
| DELETE /progression/rep-ranges/{exercise_id} | | 204, or 404 when no range is set |
| GET /progression/rep-ranges/in-use | | The range of every exercise of the last 365 days with its `source`: `own`, `profile` (also when it equals the default) or `default` |
| GET /settings | | `Settings`: `own` with nulls for what is not set, `inherited` with what then applies, `inherited_from` (`profile`, `environment`, `recent_workouts` or `default` for each), `profile: {name, source}`, `profiles[]` with every value of the four profiles (`max_rise` is the limit of a recalibrated load, null without one), `updated_at` |
| PUT /settings | All own values: `muscle_map_moderate_from` and `muscle_map_high_above` (both or none, above 0, at most 1000, two decimal places), `body_mass_max_age_days` 0–365, `default_exercises` 1–10, `default_sets` 1–6, `lighter_load_percent` 50–95, `lighter_sets_percent` 30–80. A missing or null value is not set. The training profile is left alone | `Settings` |
| PUT /settings/profile | `{profile}`: `hybrid`, `strength`, `hypertrophy`, `maintenance` or null for no choice | `Settings`. No saved target, proposal or goal changes |
| GET /settings/profiles/{name}/preview | | What the profile would change: `values[]` now and then with their source, `ranges[]` of the exercises of the last 365 days, `trained_exercises`, `own_ranges`, the next workout with both (`workout_on`, `workout_now[]`, `workout_then[]`), `levels[]` of the map over 28 days, and what stays: `open_targets`, `waiting_proposals`, `goals`. Writes nothing |
| GET /data-progress | | `counts[]` with `key`, `recorded`, `needed` and `missing`, and `proposal_profile`, the profile whose proposals are counted. Writes nothing |
| GET /cardio | | `CardioEntry[]`, newest first, with `pace` `{value, unit}` (`per_100_m` and `per_km` in seconds, `km_per_hour`), null without both values, and `original_text`, the line of the notebook |
| GET /cardio/summary | Optional `kind` (for the weeks only) and `as_of` | `weeks[]`, the last 12 with sums and the entries they cannot count, and `bests[]` with `longest`, `longest_by` and `fastest` of each kind |
| POST /cardio | `{performed_on, kind, duration_s, distance_m, notes}`; a time (1 s to 24 h) or a distance (1 m to 1,000 km) is required | 201 `CardioEntry` |
| PUT, DELETE /cardio/{id} | `PUT`: the same body | The entry; `DELETE` gives 204 |
| GET /lighter-weeks | | `{today, load_percent, sets_percent, weeks[]}`, the newest first; a week has `starts_on`, `ends_on`, `state` (`upcoming`, `current`, `past`), the completed `workouts` in it, `can_end` and `keeps_today` |
| POST /lighter-weeks | `{starts_on, ends_on}`; without `ends_on` it has 7 days, and never more | 201 with the same list. 409 when another week has one of these days, 422 for other lengths |
| PUT, DELETE /lighter-weeks/{id} | `PUT`: the same days | The list; `DELETE` gives 204, and the workouts of the week are ordinary ones again |
| POST /lighter-weeks/{id}/end | | The list. Today is an ordinary day again, unless a workout of today is logged; a week that began today without one is removed. 409 for a week that is not the current one |
| GET /planning/next-workout | Optional `as_of` (default today, or the next usual training date when today is logged), `gym` (an ID or `any`), `exercises` 1–10, `sets` 1–6, `profile=current`; with a plan that is on `module` (a label of it) and `plan` (`on` or `off`, for one workout without it) | `{proposal, regenerated[], changes[], profile, plan}`. `plan` is the place in the plan that is on, or null. In a lighter week `proposal.lighter` has its shares and `ordinary` of each exercise its target on another day; else both are null. The waiting saved proposal while its basis holds, else a new one with the reasons. One of another training profile is shown too, compared by its own rules; `profile=current` asks for a new one. Writes nothing. 404 for an unknown gym, 422 for a date in the first four weeks of the calendar |
| POST /planning/proposals | `{as_of, gym_id, module, exercises, sets, expected[], accept}`, all optional; `module` saves a module of the plan that is on | 201 `Proposal`. Replaces a waiting one. 409 when the result differs from `expected` or the rules changed without a new version, 422 when a later workout is logged or nothing can be proposed |
| GET /planning/proposals | Optional `limit`, 1–100 (default 20) | `Proposal[]` with their outcomes, newest first |
| GET /planning/proposals/{id} | | `Proposal` |
| POST /planning/proposals/{id}/accept | | `Proposal`; a second time changes nothing |
| POST /planning/proposals/{id}/swap | `{item_id, exercise_id, scope}`: an offered substitute, or an exercise swapped out here before. `scope` is `once` (default) or `plan`, which also adds a revision of the plan with the exercise in the line | `Proposal` with status `modified`; 409 when the history, the gym or the rules changed since |
| POST /planning/proposals/{id}/reject | `{reason, avoid[]}`, both optional; `avoid` holds exercises of the proposal | `Proposal` |
| GET, POST /plans | `{name, order[], next_place, modules[], activate}`; a module has `label`, `name` and `items[]` with `exercise_id` or `muscle`, and optional `sets`, `rep_min`, `rep_max`, `target_load_kg`, `start_load_kg` and `loading_convention`. Optional `hidden_hints[]`, hidden in the form | `Plan[]`, 201 `Plan` with its current revision |
| GET, PUT, DELETE /plans/{id} | `PUT`: the same with the `revision` that was edited instead of `activate` | `Plan`; a change of the content adds a revision, a new name alone does not; 409 for an outdated one. Deleting a plan keeps workouts and proposals |
| POST /plans/{id}/activate, /deactivate | | `Plan`; one plan can be on |
| POST /plans/parse | `{text, names[]}` | The lines that were read, names to choose and issues with their line. Stores nothing |
| GET /plans/{id}/text | | The plan as text, which reads back as the same plan |
| GET /plans/progress, /plans/{id}/progress | | The next module, the last counted workout, what was skipped and what only the owner can answer. Null without a plan that is on |
| GET /plans/{id}/hints | Optional `as_of` | At most three `hints[]`: `key`, `subject` (what of the plan it is about, compared as a whole), `kind` (`swapped`, `left_out`, `few_sets`), the weighted sets and the share of a round, and `options[]` with the share after each. `hidden[]` and how many of them there would be now. Writes nothing |
| POST /plans/hints | `{order[], modules[], plan_id, hidden[], keep_hidden}`; a line only has `exercise_id` or `muscle`, and `sets`. `hidden[]` has `{key, subject}` of what was hidden in the form. Optional `as_of` | The same for a plan that is still in the form, with the workouts and the hidden hints of the saved plan `plan_id`. Stores nothing |
| PUT /plans/{id}/hidden-hints | `{revision, hidden[]}` | The same after the hidden ones are replaced. 409 when the plan has changed |
| GET /plans/{id}/targets | Optional `as_of` | The steps to every target load of the plan: `state`, `start`, `steps[]` with the set that did each, `next_load_kg`, the load of the next workout, `best`, and `now_lower` when the next workout is clearly lighter than it. With a date also `pace`: the needed and the recent one, or how many sessions are missing. `goal_id` is the active goal that asks for the same |
| GET /plans/{id}/workouts | Optional `workout` (repeated) and `limit` | What workouts since the plan was saved counted as, newest first |
| PUT, DELETE /plans/{id}/workouts/{workout_id} | `{module}`, null for outside the plan | The corrected workout; `DELETE` leaves it to the rules again. 409 for a draft or a workout from before the plan |
| GET /planning/gyms | | `Gym[]` with `equipment_types`, `assumed` and the number of registered `devices` |
| PUT /planning/gyms/{id}/equipment-types | `{equipment_types}`, at least one | Updated `Gym` |
| GET /goals | Optional `as_of` date (default today) | `GoalSummary[]`: active first, then by priority, the nearest deadline and creation time |
| POST /goals/preview | `GoalInput` plus optional `as_of` | `GoalPreview`. Nothing is stored |
| POST /goals | `GoalInput` | 201 `GoalSummary` |
| GET /goals/{id} | Optional `as_of` date | `GoalSummary` |
| PUT /goals/{id} | `GoalInput` plus `status` (`active` or `abandoned`) and required `revision` | Updated `GoalSummary`, or 409 for a stale `revision` |
| DELETE /goals/{id} | | 204; its saved forecasts are deleted with it |
| GET /goals/{id}/forecast | Optional `as_of` date | `GoalForecast`. Writes nothing |
| POST /goals/{id}/forecast-snapshots | `{as_of}` (optional, default today) | 201 `ForecastSnapshot`, or 409 when the forecast rules changed without a new version |
| GET /goals/{id}/forecast-snapshots | | `ForecastSnapshot[]`, newest reference date first |
| GET /analytics/stagnation | Optional `as_of` date | `{as_of, version, groups: {group, stagnation}[]}` for every active group |
| GET /transfer/workouts.csv | | AST CSV v2 attachment |
| POST /transfer/workouts.csv | UTF-8 `text/csv` body, AST CSV v1 or v2 | `{created, skipped}` workout counts |
| GET /transfer/body-measurements.csv | | AST body CSV v1 attachment |
| POST /transfer/body-measurements.csv | UTF-8 `text/csv` body, AST body CSV v1 | `{created, skipped}` measurement counts, or 409 when a date already has a different measurement |
| GET /transfer/data.json | | Everything of the owner, "AST data" v1, as a JSON attachment |
| POST /transfer/data/preview | `application/json` body, AST data v1 | `DataImportResult`: `exported_at`, `tables` (each with `table` and `rows`, which are the sum of `added`, `present` and `different`), `other_names: {name, here}[]` (exercises that join one with another name) and `other_muscles` (exercises whose muscles differ here). Writes nothing |
| POST /transfer/data | the same | The same result, stored. 422 for a wrong file with the table and the row, 409 for another owner's identity or for other rules under a known version |

`ExerciseInput` contains `canonical_name`, `category`, `movement_pattern`, `equipment_type`, `mechanics`, `execution`, `loading_convention`, optional `description` and `muscles: MuscleAssignmentInput[]`. The two taxonomy strings are user-editable. `mechanics` is `compound`, `isolation` or `unknown`. `MuscleAssignmentInput` is `{muscle, role, weight}`: a vocabulary slug, `primary` or `secondary`, and an optional weight in (0, 1] that defaults to 1.0 or 0.5 by role. Each muscle appears at most once per exercise. An unknown slug returns 422. `Exercise` adds `id`, `aliases: {id, name}[]`, `status: active | pending`, `source`, `muscles: {muscle, name, group, role, weight}[]` (primary first, then by position) and `unmapped_muscle_labels: {label, role, reason}[]`, where `reason` is `ambiguous`, `unrecognized` or `duplicate`. A merged exercise is excluded from search. `ExerciseRequest` has `id`, `exercise_id`, `original_name`, `status: pending | approved | merged`, `resolved_exercise_id`, `created_at` and `resolved_at`.

`ExerciseMusclesUpdate` replaces all assignments with `muscles[]`. Optional `unmapped_muscle_labels: {label, role}[]` lists the stored unmapped labels to keep. Omit it to keep all of them, or send an empty list after review. Labels not already stored return 422, so free text cannot re-enter the catalog. Assignments are updated in place, so a role or weight change keeps the row's identity. `Muscle` is `{slug, name, group, view}`, with `view` set to `front`, `back` or `both`.

`EquipmentInput` contains `name`, `gym_name`, `manufacturer`, `model`, `equipment_type`, `mechanical_ratio`, `load_increment_kg`, `available_loads_kg[]`, `loading_convention` and `execution`. `Equipment` adds `id` and `gym_id`. Gym, manufacturer, model, ratio and increment are optional. Equipment types are `barbell`, `dumbbell`, `kettlebell`, `machine`, `cable`, `bodyweight`, `band`, `other` and `unknown`. Loading conventions are `total`, `per_hand`, `per_side`, `bodyweight`, `added`, `assistance` and `unknown`. Execution is `bilateral`, `unilateral` or `unknown`.

`WorkoutInput` contains `title`, `performed_on`, `status: draft | completed`, optional `notes` and `readiness`, and ordered `exercises[]`. Readiness holds optional `sleep_hours`, `energy`, `mood`, `soreness` and `discomfort`. Exercise entries contain optional `id` on update, `exercise_id`, optional `equipment_id` and `original_name`, `loading_convention`, `execution`, optional `notes`, optional `discomfort` (integer 0–5, null when not recorded) and ordered `sets[]`. Set entries contain optional `id` on update, `set_type`, `status`, optional `weight_kg`, `repetitions`, optional `rir`, optional `muscular_failure` and optional `notes`.

The six set types are `warm_up`, `working`, `back_off`, `drop`, `amrap` and `failed_attempt`. Set status is `planned`, `completed` or `failed`. Completed sets require at least one repetition. Failed sets can retain completed repetitions before the failed attempt. Planned repetitions are targets. Completed and failed sets for explicit external load conventions require a weight. Bodyweight entries use null weight. Unknown conventions accept null or a nonnegative raw load. RIR is an optional number from 0 to 10 in steps of 0.5. Strict validation rejects strings, booleans and other fractions, exactly as the database check does: twice the value must be a whole number, with no rounding tolerance, so 2.0000000001 is refused with 422. Sleep is 0–24 hours. Energy, mood and soreness use 1–5, and discomfort uses 0–5.

`Workout` adds identifiers (issued by the server unless the client chose them), `revision`, `created_at` and `updated_at`. Each exercise entry additionally has `exercise_name` and `equipment_name`. `WorkoutSummary` has `id`, `title`, `performed_on`, `status`, `exercise_count`, `set_count` and `discomfort: {exercise_name, discomfort}[]`, which lists only the exercises with a recorded value, in workout order, under the name recorded in the workout. A completed workout requires at least one attempted set. The nested write is atomic. Copy uses new identities, resets set status to planned, clears muscular failure and resets readiness and exercise discomfort.

`BodyMeasurementInput` contains `measured_on`, optional `body_mass_kg` in (0, 500], optional circumferences `neck_cm`, `chest_cm`, `waist_cm`, `hips_cm`, `arm_cm`, `thigh_cm` and `calf_cm` in (0, 300], and optional `notes`. At least one mass or circumference is required. `BodyMeasurement` adds `id`, `created_at` and `updated_at`. The body-mass matching policy for analytics is in [DATA_DICTIONARY.md](DATA_DICTIONARY.md). Its maximum age is `AST_BODY_MASS_MAX_AGE_DAYS`, 30 by default. The other analytics settings are the muscle map limits `AST_MUSCLE_MAP_MODERATE_FROM` (10) and `AST_MUSCLE_MAP_HIGH_ABOVE` (20), with at most two decimal places; the application does not start if the second is lower than the first.

The records and strength endpoints are read-only and computed on each request (DECISIONS 013). They read completed workouts dated on or before `as_of`, plus body measurements with a body mass. Rules and formulas are in [METHODOLOGY.md](METHODOLOGY.md).
- **Shared header:** both responses start with `exercise_id`, `exercise_name`, `as_of`, `window`, `window_start` (null for `all`) and `model`, which holds `version`, `formulas`, `ensemble`, the two effective-rep limits and `body_mass_max_age_days`.
- **`groups[]`:** one entry per comparison key. Each `group` has `exercise_id`, `equipment_id`, `equipment_name`, `loading_convention`, `execution` and `load_basis`, which is `recorded` or `effective` (computed from body mass).
- **`WorkoutRecordsResponse`:** `workout_id`, `title`, `performed_on`, `model` and `exercises[]` of `{exercise_name, group, first_time, records[]}`. It has the records that still stand today and that this workout reached first, only where an earlier value was improved (`previous`), and not when only the body mass changed. `first_time` marks a group without earlier results.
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

The four training-analytics endpoints (`training.py`, V0.2b) are read-only and computed on each request from the same snapshot: completed workouts dated on or before the reference date, current muscle assignments and body measurements with a body mass. The rules, including which sets count toward volume (failed sets with completed repetitions count, DECISIONS 034), are in METHODOLOGY "V0.2b training analytics".
- **`TrainingModelRead`:** `version` (`ast-training-v2`, DECISIONS 040), `min_sessions_for_bests`, `min_period_days`, `max_period_days` and `max_weeks`. Each response carries it next to the strength `ModelRead` (`ast-strength-v1`).
- **`SessionPointRead`:** one session best with `kind` (`measured` for load, `estimated` for e1RM), `value_kg`, `performed_on`, `workout_id`, `set_id` (the first set on a tie), `recorded_weight_kg`, `repetitions`, `body_mass_kg` and `estimate` (an estimate as above, null for load).
- **`SessionBestRead`:** `workout_id`, `performed_on`, `counted_sets`, `best_load`, `best_raw_e1rm` and `best_rir_adjusted_e1rm`, each a `SessionPointRead` or null. `best_load` is null for the `bodyweight` convention. Only normal-confidence estimates are session bests.
- **`DifferenceRead`:** `{value, status}`, where `status` is `ok`, `insufficient_data` (a best with too few sessions) or `no_data` (a volume load that is itself unknown), and `value` is null unless `ok`. The value is the rounded later value minus the rounded earlier value. It is descriptive: no significance test and no causal reading.
- **`SessionBestsResponse`:** the records header (`exercise_id`, `exercise_name`, `as_of`, `window`, `window_start`, `model`), `training_model` and `groups[]`. Each group has `group` (as in records), `sessions[]` oldest first, one per workout with at least one counted set, and `excluded: {reason, sets}[]` with the records' exclusion reasons.
- **`MuscleVolumeResponse`:**
  - `as_of`, `model` (`TrainingModelRead`) and `weeks[]`, oldest first: `{week_start, week_end, complete}`, Monday to Sunday. `complete` is false for the week of `as_of` before its Sunday.
  - `muscles[]`: every vocabulary muscle in display order, with `muscle` (slug), `name`, `group`, `view`, `weeks[]` aligned with `weeks` and `total`. Each count is `{direct_sets, weighted_sets, sessions}`.
  - `unassigned`: `weeks[]`, the counted sets per week of exercises without any muscle assignment, and `exercises: {exercise_id, exercise_name}[]`.
  - `load_groups[]`, one per comparison key: `group` (the records group plus `exercise_name`), `muscles: {muscle, role, weight}[]` (the exercise's current assignments), `weeks[]` and `total`. Each is `{sets, sessions, sets_without_load, volume_load_kg}`. `volume_load_kg` is null when any counted set lacks a positive comparable load, and 0 when there are no sets. Volume load is never summed across groups or into a muscle.
  - `excluded: {reason, sets}[]`: sets left out of volume, with the reasons `warm_up`, `failed_attempt` (also a failed set with 0 repetitions) and `not_completed`.
- **`MuscleMapResponse`** (V0.2c, METHODOLOGY "V0.2c muscle map"):
  - `as_of`, `model` (`TrainingModelRead`) and `period`: `{kind, start, end, days, complete}`. `end` is the reference date. `complete` is false only for a current week before its Sunday.
  - `map_rules`: `version` (`ast-muscle-map-v2`), `moderate_from`, `high_above` (weighted sets per week, from the owner's settings, at most two decimal places) and `effort_rir_limit`.
  - `regions[]`: all 16 regions in display order, with `region` (slug; the client holds the display name), `views`, `level` (`none`, `low`, `moderate` or `high`, decided on `weighted_sets_per_week` as returned, rounded half up to 0.01), `sets`, `sessions`, `weighted_sets` (the period's total), `weighted_sets_per_week` and `effort: {within_limit, above_limit, not_recorded}`, whose parts add up to `sets`. `muscles[]` holds `{muscle, name, direct_sets, weighted_sets, sessions}`, which do not add up to the region. `exercises[]` holds `{exercise_id, exercise_name, sets, weighted_sets}`, largest contribution first, which do.
  - `unassigned: {sets, exercises[]}` and `excluded[]`, as in muscle volume.
- **`PeriodComparisonResponse`:**
  - `a` and `b`: `{start, end, days}`. `model` and `strength_model`.
  - `totals`: `a` and `b` with `sessions`, `sets`, `sessions_per_week`, `sets_per_week` and `unassigned_sets`, and `difference` for `sessions_per_week` and `sets_per_week`.
  - `groups[]`, one per comparison key trained in either period: `group` (with `exercise_name`), then `a` and `b` with `sessions`, `sets`, `sets_per_week`, `sets_without_load`, `volume_load_kg`, `volume_load_per_week_kg`, `best_load`, `load_sessions`, `best_raw_e1rm`, `raw_sessions`, `best_rir_adjusted_e1rm` and `adjusted_sessions`. Each best is the highest session best in the period, and its `*_sessions` count is the number of sessions that had such a best. `difference` holds `sets_per_week`, `volume_load_per_week_kg`, `best_load_kg`, `best_raw_e1rm_kg` and `best_rir_adjusted_e1rm_kg`.
  - `muscles[]`: every vocabulary muscle in display order, with `muscle`, `name`, `group`, `a` and `b` (`sessions`, `direct_sets`, `weighted_sets`, `direct_sets_per_week`, `weighted_sets_per_week`) and `difference` for the two per-week values.
  - Differences of totals (sessions, sets and volume load, per week) are always `ok`, also from or to 0 sessions, except a volume load that is null in either period, which gives `no_data`. A difference of a best is `insufficient_data` unless both periods have at least `min_sessions_for_bests` (2) sessions with that best (DECISIONS 040).
- **`TrainingOverviewResponse`:**
  - `as_of`, `current` (the 28 days ending on `as_of`), `previous` (the 28 days before), `model` and `strength_model`.
  - `sessions` and `sets`: `{previous, current, difference}` with counted sets and the sessions that contain them. The difference is always `ok`.
  - `top_muscles[]`: at most 5 muscles with weighted sets in the current period, most weighted sets first, each `{muscle, name, direct_sets, weighted_sets}`.
  - `recent[]`: at most 3 comparison keys with a session in the 365 days ending on `as_of`, most recent first. Sessions here follow the session-bests counting, so a key trained only with failed sets does not appear. Each entry is `{group, sessions, session}`, where `session` is the latest `SessionBestRead` and `sessions` counts that key's sessions in the look-back.
- **Rounding:** kg values, weighted sets and per-week rates are rounded to 0.01 when the response is serialized. Whole counts stay integers.

The progression endpoints (`progression.py`, V0.3, rules `ast-progression-v6`, in METHODOLOGY "V0.3 adaptive progression") read the same snapshot. Targets and live outcomes are computed on each request; only a save, a manual decision and a range change write.
- **`TargetRead`:** `load_kg` (the recorded value of the convention: per hand, added kg or assistance kg; null for bodyweight), `sets`, `rep_low`, `rep_high`, `target_reps`, `target_rir` and `warm_ups: {load_kg, repetitions}[]`.
- **`ReasonRead`:** `{code, params}`. The frontend renders each code from `messages.ts`; no text is stored. Decimal parameters are rounded to 0.01.
- **`NextSessionResponse`:** `as_of`, `version` (`ast-progression-v6`), `strength_version` and `groups[]`, active groups only, ordered by their last workout (oldest first) and the exercise's position in it. Each group has `group` (with `exercise_name`), `action`, `target` (null for `insufficient_data` and `unavailable`), `reasons[]`, `rep_range: {low, high, source}` (`user`, `exercise_default` or `default`), `last_session` (`workout_id`, `workout_title`, `performed_on`, `position`, `working_load_kg`, `discomfort` and every set), `rhythm` (`gaps`, `rhythm_days`, `gap_after_days`, `break_after_days`, `active_until_days`, `days_since_last`) and `saved`: the latest open saved target without a next session, with `matches_live`, or null.
- **`SaveTargetsResponse`:** `generated_on`, `saved: Recommendation[]`, and the counts `superseded` and `evaluated`. In one transaction the save evaluates every earlier target of the owner, stores each outcome that has a next session, supersedes the open targets of the groups it saves, and inserts one row per group with a target. The rules version is stored in `model_versions` on first use.
- **`Recommendation`:** `id`, `group`, `generated_on`, `created_at`, `status` (`open`, `evaluated` or `superseded`, from the live outcome), `version`, `action`, `target`, `rep_range`, `reasons[]` and `outcome`: null for a superseded target, else `status` (`pending` or `evaluated`), `workout_id`, `workout_title`, `performed_on`, `computed_decision`, `manual_decision`, `decision` (manual when set), `result` (`met`, `partly_met`, `missed` or `not_comparable`), `load_kg`, `sets`, `repetitions[]`, `rir[]`, `discomfort` and `stored_at` (the last stored evaluation, null before one). `RecommendationDetail` adds `inputs`, the stored snapshot with decimals as strings.
- **`RepRange`:** `exercise_id`, `exercise_name`, `rep_min`, `rep_max` and `updated_at`.

The goal endpoints (`goals.py`, V0.4) compute every state, forecast and gate on each request from the same snapshot. A reference date whose 84-day look-back or 189 days ahead leave years 1–9999 gives 422.
- **`GoalInput`:** the comparison key (`exercise_id`, optional `equipment_id`, `loading_convention`, `execution`), `goal_type` (`load_for_reps` or `reps_at_load`), `target_load_kg` (in the group's recorded convention; required except for `bodyweight`, which has only repetition goals and no load), `target_repetitions` (1–100), optional `deadline`, `priority` (1 high, 2 medium by default, 3 low), optional `planned_sessions_per_week` (1–14) and `notes`. A merged exercise resolves to the survivor; unknown exercises and another owner's equipment give 404.
- **`Goal`:** `id`, `group` (with `exercise_name`), the fields above, `status` (`active` or `abandoned`), `created_at`, `updated_at` and `revision`.
- **`GoalSummary`:** `Goal` plus `as_of`, `state` (`active`, `reached`, `expired` or `abandoned`), `reached_on`, `reached_late`, `measurability` (`measurable`, `partly_measurable` or `not_measurable`), `reasons[]` and `notes_codes[]` (`ReasonRead`; notes are `low_confidence_series`, `recent_break`, `target_outside_rep_range` and `faster_than_history`), `unit` (`kg` or `reps`), `best: {for_target, heaviest}` (logged sets with `performed_on`, `workout_id`, `set_id`, `weight_kg`, `repetitions` and the comparable `load_kg`), `level`, `level_points` (how many of the last points the level is the median of, at most 3), `target_value`, `required_change`, `required_change_pct`, `required_pace`, `observed_pace` (`{per_week, pct_per_week, origin}`) and `stagnation`.
- **`GoalPreview`:** the summary's computed fields without the stored goal, plus `rep_range`, `low_confidence` and `conversion_spread`.
- **`GoalForecast`:** `goal`, `as_of`, `version`, `strength_version`, the summary's computed fields and:
  - `reached_by`, `low_confidence`, `series[]` (`performed_on`, `value`, `repetitions`, `low_confidence`, `in_range`), `rep_range` (`reference`, `low`, `high`, `changed_on`, `previous_repetitions`), `target_load_kg` (the comparable load, after body mass), `pace_reasons[]`, `fastest_pace` (a pace plus `windows`, `first_origin`, `last_origin` and `comparable`) and `trend_line` (start and end of the fitted trend, or null);
  - `longest_horizon_days` and `forecasts[]`, one per display date and the deadline: `on`, `is_deadline`, `days_ahead`, `days_from_last`, `gate_horizon`, `no_change`, `trend` (null unless the gate at `gate_horizon` passes), `no_change_error` (past error of the median-of-3 model), `trend_error` and `reasons[]`. `gate_horizon` is the smallest horizon h with `days_from_last` ≤ h + 7;
  - `gates[]`, one per evaluated horizon: `horizon`, `forecasts`, `groups`, `groups_with_minimum`, `target_dates`, `per_group: {group, forecasts}[]`, `skill` (against naive), `skill_median` (against the median of 3), `evidence`, `passes`, `naive_error`, `median_error` and `trend_error`, for the goal series' confidence class, named by `gate_class` (`normal` or `low_confidence`). A past error has `horizon`, `median_pct`, `p80_pct`, `mae_pct`, `bias_pct`, `forecasts`, `groups` and `target_dates`. `gate_rules` gives the thresholds, `reference_models`, `target_window_days`, `fastest_windows` and `fastest_span_days`;
  - `stagnation`, `schedule` (`days_left`, `rhythm_days`, `rhythm_default`, `sessions_left`, `change_per_session`, `planned_sessions_left`, `change_per_planned_session`, or null without a deadline), `effectiveness` (`shown`, `evaluated`, `followed`, `met_when_followed`, `start`, `level_start`, `level_now`, `level_change`, `level_change_pct`, `required`), `conversion_spread` (`{low_pct, high_pct}` for `target_outside_rep_range`) and `body_mass_kg`.
- **`StagnationRead`:** `state` (`stalled`, `lower`, `not_stalled` or `not_assessed`), `reason` (for `not_assessed`: `no_estimate`, `rep_range_changed`, `few_sessions`, `no_recent_session`, `after_break`, `inconsistent_history` or `no_level_before`), `sessions`, `noise_band_pct`, `noise_floor_pct`, `noise_limit_pct`, `level_now_kg`, `level_before_kg`, `change_pct`, `sessions_since_best`, `last_best_on`, `value_low_kg`, `value_high_kg`, `low_confidence`, `resumed_on`, `last_session_on`, `break_after_days` and `not_stalled_by` (`recent_best` or `level_rise`).
- **`ForecastSnapshot`:** `id`, `goal_id`, `generated_on`, `created_at`, `version` and `snapshot`, the `GoalForecast` of that reference date as JSON plus `config_hash`. The rules version is stored in `model_versions` (kind `forecast`) on the first save.
- **Rounding:** kg values, repetitions in a series and percentages are rounded to 0.01 when the response is serialized.

The planning endpoints (`next_workout.py`, V0.5a) return one shape for live and saved proposals.
- **`Proposal`:** `id` and `status` (null while not saved), `as_of` (the date of the workout), `version`, `gym`, `size` (`exercises`, `sets`, `sessions_per_week`, `workouts` behind the medians, and whether each number was chosen), `items[]`, `notes[]`, `regions[]` (`slug`, `weight`, `weekly_target`, `weekly_sets`, `days_since`, `planned_sets`), `decision_reason`, `created_at`, `decided_at` and `outcome` (with counts and added exercises: the first workout dated on or after the local day of `created_at` that the proposal did not know, or null).
- **Item:** `place` (`legs_glutes`, `chest`, `back`, `arms_shoulders` or `free`), `group`, the target (`sets`, `rep_low`, `rep_high`, `target_reps`, `target_rir`, `load_kg`, `warm_ups`), `above_range` (the aim stands above the range while a very large step waits, so a page shows it in place of the range), `needs_own_load`, `reasons[]`, `substitutes[]`, `replaced[]`, `avoided`, `outcome` and `trained_instead`.
- **`regenerated`:** `workouts_changed`, `gym_changed`, `size_changed`, `rules_changed`, `break_passed`, `date_changed` or `exercises_merged` (two exercises of the proposal became one). **`changes`:** `kept`, `added` or `removed` with `why`.
- A proposal that was rejected, replaced or followed by a workout cannot be decided any more (409).

The notation endpoints (V0.3.1) share `IssueRead` (`code`, `severity` `error` or `warning`, an English `message`, `token`, `start`, `end`, and `line` and `column` in a notebook) and `ParsedSetRead` (`set_type`, `status` always `completed`, `weight_kg`, `repetitions`, `rir`, `muscular_failure`, `notes`, `start`, `end`). The issue codes are listed in `notation/issues.py`, and a test checks that `frontend/src/types.ts` lists the same ones.
- **`NotebookInput`:**
  - `gym_id` is optional: the gym of every workout whose date line names none.
  - The text is at most 200,000 characters. `year` (1900–2100) is the year of dates written without one. `today` is optional and defaults to the server's date.
  - `names[]`: `{name, exercise_id?, new, remember}`. A name is matched by its key: `personal_name_key` (`domain.py`), the catalog normalization that also folds `ł` and other letters without a decomposition. `new` asks for a provisional exercise and is refused for a name the catalog gives.
  - `equipment[]`: `{name, gym, equipment_id?, loading_convention?, execution?}`. A field that is left out keeps the suggestion; an `equipment_id` of null means no equipment.
  - `workouts[]`: `{index, performed_on?, title?, include?, gym_id?}`. A `gym_id` goes before the date line and the gym of the text; null means no gym.
  - Another owner's equipment or gym, an unknown exercise, unknown equipment or an unknown gym gives 404.
- **`NotebookPreview`:**
  - `names[]`: `key`, `name`, `match` (`personal_alias`, `catalog`, `uncertain` with up to 5 `candidates`, or `unrecognized`), `matched_exercise_id` and `matched_exercise_name`, the chosen `exercise_id` and `exercise_name`, `new`, `remember`, `resolved` and the number of `exercises`. A candidate shares a word or prefix with the name, or has a WRatio score of at least 80 (`FUZZY_CANDIDATE_SCORE`). The first 3 come from the names of the first catalog and of the owner, so they are the same as before version 2; up to 2 more come from the names of version 2 (`starter_catalog.later_names`, DECISIONS 101).
  - `equipment[]`: one per name and gym, with the equipment, convention and execution that will be used, `suggested` while the user has not changed them, `gym` and `gym_id` (null for words that are no known gym), `used` (the devices used there, the last used first) and `ask` while several were used and none is chosen. Without a gym none is suggested.
  - `workouts[]`: `index`, `line`, `written_on`, `performed_on`, `title`, `default_title` (the words on the date line, else the chosen gym, else "Notebook workout DD.MM.YYYY"), `gym`, `gym_id`, `written_gym` (the words on the date line), `include`, `duplicate` (`existing`, `paste` or null), `same_date` (the owner's stored workouts on that date, when this one is not their duplicate), `readiness` (sleep, energy and soreness of the readiness line, or null), `issues` and `exercises[]`. Each exercise has its original name, exercise, equipment, convention, execution, superset note, `drop_set`, `superset`, sets and issues. While a name is unresolved, the issues that depend on the convention (`CONVENTION_DEPENDENT` in `notation/issues.py`) are left out.
  - `issues[]` outside any workout, the `summary` (workouts, included, exercises, sets, blocking errors, warnings, unresolved names, open questions about equipment, included workouts on a date that already has one) and `can_import`.
- **`NotebookImportResult`:** `workouts`, `skipped`, `exercises`, `sets`, `new_exercises`, `remembered_names`, `working_sets_without_rir` and `workout_ids`. Each imported workout has the note "Imported from a notebook."
- **Import refusals (422):** blocking errors, unresolved names or open questions about equipment; no workout included; or a workout the stored model refuses, with its date, line, field and message.

`Dashboard` contains `completed_workouts`, `draft_workouts`, `logged_sets`, `recent_workouts: WorkoutSummary[]` and `weekly_activity: {week_start, workouts}[]`. Logged sets count attempted sets in completed workouts. Weekly activity covers eight Monday-start weeks including the `as_of` date.

## Write consistency and access

- Saving targets (with its outcome updates), a manual decision and a range change each use a transaction. A catalog merge moves the source's saved targets and repetition ranges to the target; an owner's range for the target is kept and the source's is dropped. Snapshots keep the IDs they were made from.
- Goals are written one row per request. A goal's saved forecasts are deleted with it (`ON DELETE CASCADE`). A catalog merge moves goals to the surviving exercise and raises their revision.
- Saving a workout proposal with its items and replacing the waiting one is one transaction, as is each decision. A catalog merge moves proposal items and their substitutes to the surviving exercise.
- A notebook import reads the text again and writes its provisional exercises, workouts and personal aliases in one transaction. It writes nothing while a blocking issue or an unresolved name remains in an included workout. A catalog merge moves personal aliases to the target; each keeps its owner and name.
- Composite workout changes, catalog merges, muscle assignment updates, body measurement writes, seed and CSV imports each use a transaction. Foreign keys are enforced on application SQLite connections.
- Alembic runs SQLite migrations with foreign-key enforcement off. With enforcement on, SQLite's batch table rebuild (copy, drop, rename) cascades deletes to child rows: a rehearsal of migration 0002 lost every workout set this way. `migrations/env.py` opens its connection with `make_engine(settings, enforce_foreign_keys=False)`, runs the migration in one transaction and then runs `PRAGMA foreign_key_check`. Any violation raises and rolls the migration back. The same check runs before migrating: a database that already holds violations is refused with its own message, so they are not mistaken for migration damage. Migration 0002 also refuses to run with enforcement on, or in offline SQL mode, and compares row counts in every pre-existing table before and after. The workout revision prevents a stale edit from replacing a newer session.
- Canonical names and aliases share a normalized registry. Search suggestions do not change identities. A deliberate merge moves log references and leaves the original display name and recorded set data intact.
- Loopback binding, allowed host validation and same-origin browser use constrain the initial single-person deployment. The local owner owns workouts (with their exercises, sets and readiness), body measurements, equipment and gyms. The local owner also owns saved targets, their outcomes, repetition ranges, personal exercise aliases, goals and (through goals) saved goal forecasts, workout proposals with their items and the equipment types of gyms. The exercise catalog, the muscle vocabulary and the rules versions in `model_versions` are shared and have no owner (DECISIONS 039 and 052).
- Every endpoint with personal data takes the owner from the FastAPI dependency `current_user_id` (`identity.py`, DECISIONS 041), which returns the local owner until the postponed V0.6c adds a sign-in. The endpoint passes `user_id` explicitly to queries, helpers and analytics loaders. A helper that receives an owned row uses that row's `user_id`, so a workout can only take its own owner's equipment. Another owner's record gives the same 404 as an unknown ID. Tests with two owners cover every such endpoint, and a new endpoint must take the dependency or be listed as unscoped in `tests/test_owner_scoping.py`.
- The database itself does not require an equipment reference or a gym to have the same owner; only the API does. A CSV import that reuses another owner's identity gives 409. Both are decided in section 5 of plans/V0.6.md and postponed with V0.6d.
- Public access requires authenticated and authorized routes, user isolation and a deployment review.

## Online demo

The demo on GitHub Pages is the frontend built with `vite build --mode demo`, and files. There is no server ([plan](plans/online-demo.md), DECISIONS 126).

- **Start:** in this mode Vite puts `src/demo/main.tsx` in the place of `src/main.tsx`. It stops the clock on the last day of the data, replaces `fetch` and then loads the same `App`. Nothing in the other files imports `src/demo`; `frontend/tests/demo.test.ts` builds both modes and checks that the ordinary one has no module, text or data of the demo.
- **Answers:** `src/demo/answers.ts` looks for a request, by its method, path, sorted parameters and a checksum of the body, in `demo/index.json` and loads the file with the answer. Pages load only their own answers. Every other request is refused with a text and a link to the installation: 403 for a change, 404 for what was not prepared. Entries of **Log set by set** are refused in the same way, because they would stay in the browser.
- **Recording:** `frontend/demo/record.spec.ts` opens the demo with the backend of `scripts/serve_online_demo.py` behind it and follows every link, every combination of lists and the buttons that ask for something (`crawl.ts`). A new page is found by its link; an address of `navigation.ts` that was not reached stops the build. The database is new, and its clock and identities are the same at every build.
- **A new POST that only computes** must be named in `computingPaths` of `answers.ts`; a test compares the list with the calls in the source.
- **Publication:** the job `demo` of the workflow "Verify" builds and tests the files, and the job `publish` puts exactly these online, from `main` only and after all other jobs. Only `publish` may write to Pages.
- A policy in the page allows requests to its own address only. There are no cookies, no storage and no visitor counts of AST; GitHub, as the host, sees the addresses of visitors as for any page.

## AST CSV v1 and v2

The ordered headers are defined in the transfer module (`CSV_HEADERS`). UTF-8 with optional BOM is accepted. Workout rows contain workout fields and readiness, exercise rows carry historical names and equipment references, and set rows contain set observations. The ordered hierarchy can represent drafts with zero exercises and exercises with zero sets. Existing workout IDs are skipped on import. Invalid rows abort the whole import. Export protects spreadsheet formula-like text and import reverses the escape. See README.md for transfer usage.

Export writes v2. Import detects the version from the exact header row, and every row must repeat that version in its `version` column.

- v1 (V0.1) has no exercise discomfort, and its RIR must be a whole number. Imported v1 entries get a null exercise discomfort.
- v2 adds `exercise_discomfort` on exercise rows, directly after `equipment_execution`. RIR is written as `2` for whole values and `2.5` for half steps.

## AST body CSV v1

Body measurements transfer in their own file (DECISIONS 031), not in AST CSV v2. The header is `version, measurement_id, measured_on, body_mass_kg, neck_cm, chest_cm, waist_cm, hips_cm, arm_cm, thigh_cm, calf_cm, notes` (`BODY_CSV_FIELDS` in the transfer module), and every row has version `1`. Export writes one row per measurement, oldest date first. Import applies the same rules as the workout CSV: UTF-8 with optional BOM, ASCII numeric cells, spreadsheet escapes reversed, validation by `BodyMeasurementInput`, at most 20 MiB and one transaction. Known measurement IDs are skipped. A repeated ID or date within the file returns 422 with its line. A different measurement on a date that already has one returns 409 with its line, and nothing is imported.

## AST data v1

`data_file.py` writes and reads one JSON file with everything of one owner (DECISIONS 086): `format`, `version`, `made_by` (the version of AST), `exported_at` and `tables`, a list of rows for each table. It is separate from the CSV files, which stay as they are.

- `PERSONAL` lists the tables with the owner's rows, parents before children. `SHARED` lists what these rows point to: the exercises they use with names and muscles, and the rules versions. `NOT_IN_FILE` and `LEFT_OUT` name every table and column that is left out, with the reason. `tests/test_data_file.py` compares them with the tables of the database: **a new table must be added to one of the lists**.
- The columns come from the models. An owner is not in the file; the rows go to whoever imports them. A muscle is written as its slug.
- **A file is complete or refused:** every table and column of its version must be there. `ADDED_LATER` names the tables and columns that came after the first files of version 1; only these may be missing. **A new table or column must be added there too.**
- The import runs in one transaction: read and check the cells, the references inside the file and the limits of the forms; match with what is here; insert; read the targets and proposals back. The preview does the same and rolls back.
- A row is here already when its identity is, or its twin: a gym or equipment by name, a measurement by date, a range by exercise, a remembered name by its text, a workout by its date and all its sets (the fingerprint of the notebook import; each workout here stands for one of the file). Rows that belong to it are skipped with it, except the equipment types of a gym that has no list yet and the later forecasts of a goal.
- A row that is here with other values, or a part that is not here of something that is, counts as `different`. It stays out, and so does what belongs to it. Bookkeeping such as `updated_at` and `revision` is not compared.
- Exercises are matched by identity, then by name; a merged one stands for its target. Later references follow, also inside stored documents.
- An exercise that is not here is added with its aliases and muscles. One that waits for a review gets its request again.
- The limit is 20 MiB, as for the CSV files. A workout with five exercises takes about 6 KiB, so the limit is near 3,000 workouts.

## Migrations

| Revision | Content |
| --- | --- |
| `0001_v01` | V0.1 schema and the local owner |
| `0002_v011` | Muscle vocabulary and `exercise_muscles`, migration of V0.1 JSON muscle labels, `exercises.unmapped_muscle_labels`, `workout_exercises.discomfort`, RIR as a real number in 0.5 steps, `body_measurements` |
| `0003_v03` | `model_versions`, `progression_rep_ranges`, `recommendations` and `recommendation_outcomes`; no existing row or table changes |
| `0004_v031` | `user_exercise_aliases`, owner-scoped and unique per owner and normalized name; no existing row or table changes |
| `0005_v04` | `goals` and `goal_forecast_snapshots`; `model_versions.kind` also accepts `forecast`; no existing row changes |
| `0006_v05a` | `plan_proposals`, `plan_proposal_items` and `gym_equipment_types`; `model_versions.kind` also accepts `planning`; no existing row changes |
| `0007_settings` | `user_settings`, one row for each owner who set something; no existing row or table changes |
| `0008_obliques` | The muscle `obliques`, after the abdominals in the order of the vocabulary, and its assignment to the catalog exercises that train it and whose muscles nobody edited; no other row and no schema changes |
| `0009_profiles` | The column `user_settings.training_profile`, null for no choice; no existing row changes |
| `0010_own_plans` | `training_plans`, `training_plan_revisions`, `training_plan_modules`, `training_plan_items` and `plan_workout_marks`; the empty columns `plan_revision_id` and `plan_module` of `plan_proposals`; no existing row changes |
| `0011_plan_targets_and_hints` | The empty columns `training_plan_items.target_by` and `training_plan_revisions.hidden_hints`; no existing row changes |
| `0012_lighter_weeks` | `lighter_weeks`, and the empty columns `lighter_load_percent` and `lighter_sets_percent` of `user_settings`; no existing row changes |
| `0013_cardio` | `cardio_entries`; no existing row changes |

Downgrading 0002 refuses to run while any set has a half-step RIR, because V0.1 cannot store it, and changes nothing in that case. Otherwise it logs how many exercise discomfort values, body measurements and non-default muscle weights it drops, then restores the V0.1 JSON muscle columns from `source_label` (or the vocabulary name for later assignments) and the V0.1 column order of `exercises`. Exercises whose muscles were not edited after the upgrade get their labels back in the original order. After an edit, assignments are renumbered, so restored labels can come back in a different order, and unmapped labels dismissed during review are not restored. `tests/test_migration_0002.py` checks upgrade, downgrade and upgrade again on a database with V0.1 data, including values, constraints and column order.

Migration 0003 only creates tables. Its downgrade drops them and logs how many saved targets, stored outcomes, repetition ranges and rules versions it drops. `tests/test_migration_0003.py` checks that a database with V0.2 data keeps every row, storage class and constraint through upgrade, downgrade and upgrade again, and that the schema matches the models.

Migration 0004 only creates `user_exercise_aliases`. Its downgrade drops the table and logs how many personal aliases it drops. `tests/test_migration_0004.py` checks a database with V0.3 data the same way, plus the per-owner uniqueness and the owner's foreign key. `tests/test_migration_0003.py` stops at `0003_v03` and expects only the 0004 table and its index as differences from the models.

Migration 0005 creates `goals` (owner FK, choice and range checks, `revision`) and `goal_forecast_snapshots` (goal FK with `ON DELETE CASCADE`, rules version FK, reference date and JSON) and rebuilds the check on `model_versions.kind` to accept `forecast`. Its downgrade logs how many goals, saved forecasts and forecast rules versions it drops, deletes those versions and restores the 0004 check. `tests/test_migration_0005.py` checks a database with V0.3.1 data through upgrade, downgrade and upgrade again. `tests/test_migration_0003.py` and `tests/test_migration_0004.py` stop at their own revisions and expect the later tables as differences from the models.

Migration 0006 creates the three planning tables and rebuilds the check on `model_versions.kind` to accept `planning`. Its downgrade logs how many proposals, equipment types and planning rules versions it drops and restores the 0005 schema. `tests/test_migration_0006.py` checks a database with V0.4 data the same way and compares the models with head.

Migration 0010 creates the five tables of the own plans and adds two nullable columns to `plan_proposals`, which it makes again (batch mode). The downgrade drops them and logs how many plans, revisions and corrected workouts are lost; proposals made from a plan stay as ordinary ones. `tests/test_migration_0010.py` checks both directions on a database with data of every earlier table.

Migration 0011 adds the nullable columns `target_by` to `training_plan_items`, with a check that a date has a target, and `hidden_hints` to `training_plan_revisions`. SQLite adds and drops them without making the tables again. The downgrade logs how many dates and hidden hints are lost; the targets stay. `tests/test_migration_0011.py` checks both directions on a database with a plan and compares the models with head.

Migration 0012 creates `lighter_weeks` (owner FK, 1 to 7 days, one week per owner and first day) and adds two nullable columns to `user_settings`, each with a check of its limits. The downgrade drops both and logs how many weeks and shares are lost; the workouts of a week stay and count as ordinary ones. `tests/test_migration_0012.py` checks both directions on a database with a history, a plan and settings, and compares the models with head.

Migration 0013 creates `cardio_entries` (owner FK, checks of the kind, of both values and that one of them is there). The downgrade drops it and logs how many entries are lost; no other row belongs to one. `tests/test_migration_0013.py` compares the models with it.

Migration 0009 adds the nullable column `training_profile` to `user_settings` with a check of the four names; it makes that table again (batch mode) and changes no row. The downgrade drops the column and logs how many owners lose a choice; results saved under a profile keep their rules. `tests/test_migration_0009.py` checks both directions and compares the models with head.

Migration 0007 only creates `user_settings`. Its downgrade drops the table and logs of how many owners it drops settings; the environment and the defaults apply again. `tests/test_migration_0007.py` checks a database with data of every earlier table the same way.
