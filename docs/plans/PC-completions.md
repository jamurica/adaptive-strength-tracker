# PC completions: settings, remembered names, everything in one file, obliques

2026-12-25, branch `feat/pc-completions` from `main`. The user's stage C. Four points, each with its own commit, tests and guide. No merge and no push: the user reviews first.

**Reviewed and merged on 2026-12-26.** What the review changed is in [DECISIONS](../DECISIONS.md) 088: how the import counts, what counts as the same workout, and that a file must be complete.

## Rules for all points

- Owner scoping (DECISIONS 039): new tables have `user_id`, every endpoint reads and writes only the owner's rows, and `tests/test_owner_scoping.py` covers each new endpoint.
- Migrations go up and down on a filled database. The downgrade says what it drops.
- The user's database is not migrated. Trials run on demo data or on a temporary copy.
- No new dependency.

## 1. Settings page

**What can be set**

| Setting | Default | Until now |
| --- | --- | --- |
| Repetition range of an exercise | 8–10, some exercises 5–8 or 12–20 | Only in **All targets**, inside one exercise |
| Muscle map: moderate from, high above | 10 and 20 sets a week | `AST_MUSCLE_MAP_MODERATE_FROM`, `AST_MUSCLE_MAP_HIGH_ABOVE` |
| Age of a body measurement that still counts | 30 days | `AST_BODY_MASS_MAX_AGE_DAYS` |
| Exercises and sets of a proposed workout | Usual: medians of the last 8 workouts | Chosen again on every visit of **Next workout** |

**Which value applies:** the owner's own value, else the environment variable, else the default. An empty field means "not set". So an installation without a visit to the page works exactly as before, also with `.env`. The page shows the value that applies without an own one.

**Storage:** one table `user_settings` with one row for each owner and nullable columns (migration `0007_settings`). One table and not key–value, so that the database checks the limits. The map limits are set together or not at all: one own limit beside one of the environment could contradict it after a change there.

**How the code reads it:** the settings of a request become the settings of its owner in one place, a dependency that replaces `get_settings` for the endpoints with personal data. The analytics code does not change.

**Size of a workout:** an own default takes the place of the medians. A choice on **Next workout** still goes first. The proposal says where the size comes from. The rules version does not change: the size is an input of a proposal, and a changed size already makes a new one (`size_changed`).

**Ranges:** the same table and endpoints as in **All targets**. The page lists the exercises with an own range, changes and removes them, and adds one for any exercise.

## 2. Remembered names from notes

- `GET /notebook/names`, `PUT /notebook/names/{id}` (another exercise), `DELETE /notebook/names/{id}`. No migration, the table exists since `0004_v031`.
- On the Settings page, below the ranges, and linked from the notebook import.
- A change or a removal acts on future imports only. Imported workouts keep their exercises. The page says so.
- A name the shared catalog knows too is marked, because removing it goes back to the catalog's exercise instead of "unknown".

## 3. Everything in one file

**Format:** one JSON file, "AST data v1": the format, its version, the time, and for each table its rows. The workout CSV and the body CSV stay as they are, for spreadsheets and for older versions.

**What is in it:** all personal data: gyms, equipment, equipment types of gyms, workouts with exercises, sets and readiness, body measurements, goals and their saved forecasts, repetition ranges, remembered names, saved targets with outcomes, proposals with their exercises, the settings. In addition the exercises of the catalog that these rows use, with names and muscles, and the rules versions, because the rows point to them.

**One list of tables** decides about export and import. A test compares it with the tables of the database, so a table that is added later and forgotten fails the test, and so does a column.

**Import**

- Everything in one transaction, or nothing. The preview does the same and takes it back.
- A row that exists already for the owner is left alone and counted as skipped, as in the CSV import. Nothing is overwritten and nothing is deleted.
- Rows that mean the same under another identity are matched: the exercise by its catalog name, a gym and equipment by name, a body measurement by date, a range by exercise, a remembered name by its text. The references follow.
- An identity that belongs to somebody else gives 409, as in the CSV import.
- Before importing, the page shows what the file holds and what would be added.
- Rows are checked with the same limits as in the forms; a wrong value names the table and the row.

**It is not a backup.** The SQLite backup stays the complete copy; the file moves the data of one owner to another database.

## 4. Obliques

- **Vocabulary:** `obliques`, group core, view front (migration `0008_obliques`).
- **Map:** a region of its own beside the abdominals. No other region changes its muscles, so none changes its value. `ast-muscle-map-v2`, because the list of regions is part of the rules.
- **Catalog:** the obliques are added as secondary muscles where they clearly work with the abdominals or hold the trunk against a turn, and a few exercises that train them directly are added (Cable Woodchop, Dumbbell Side Bend, Russian Twist). In an existing database the migration adds the muscle only to catalog exercises whose muscles are still those of the catalog; own changes stay.
- **Proposals:** the planner keeps its own list of regions without the obliques, so no weight, share or proposal changes, and `ast-plan-v2` stays. Giving them a share would lower the share of every other region; that is a decision for the user.
- **Proof:** all analytics responses before and after, on demo data and on a temporary copy of the user's database. The only differences allowed are the new muscle, the new region and the version of the map.

## Order and checks

1, 2, 3, 4. Point 3 comes after the settings, so that they are in the file. After each point: `pytest`, Ruff, Alembic up and down, ESLint, `tsc`, Vitest, the new browser tests on both devices, USER_GUIDE, handoff, commit. At the end the whole browser suite as in CI, axe-core on the new pages, screenshots.
