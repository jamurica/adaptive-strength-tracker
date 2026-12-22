# Adaptive Strength Tracker

AST is a local strength-training journal and a foundation for explainable adaptive progression. Version 0.3.1a1 covers the complete logging workflow from exercise and equipment selection to saved sets, calendar history and CSV transfer. Sets can be typed in a short [notebook notation](docs/NOTEBOOK_NOTATION.md), one exercise at a time or as whole pasted notebook pages. It also shows personal records, strength estimates and a strength chart for each exercise, weekly volume per muscle, a muscle map and a comparison of two periods, and suggests a target for the next session of each exercise, with its reasons, which can be printed and compared with what you then did. It is designed for entering sessions after training, for example from a paper notebook, on a desktop browser. The [roadmap](docs/ROADMAP.md) covers strength estimation, muscle analytics, recommendations and goal forecasting.

The [user guide](docs/USER_GUIDE.md) walks through every task step by step: installing and starting AST, logging and importing workouts, the exercise library, equipment, records, analytics, next-session targets, CSV transfer and backups.

## Screenshots

*Synthetic demo data.* No value comes from a real person; [research/demo-data.md](research/demo-data.md) describes how the history is generated.

| View | What it shows |
| --- | --- |
| [![Dashboard, synthetic demo data](docs/images/dashboard-desktop.png)](docs/images/dashboard-desktop.png) | **Dashboard.** Training activity, the last 28 days against the 28 before, the most trained muscles and the latest sessions. |
| [![Workout editor, synthetic demo data](docs/images/workout-editor-desktop.png)](docs/images/workout-editor-desktop.png) | **Workout editor.** Each set has a load, repetitions, RIR in half steps, a type and a status. Equipment and loading convention belong to the exercise entry. Quick entry reads sets typed in the notebook notation and shows them before they are added. |
| [![Training history, synthetic demo data](docs/images/history-desktop.png)](docs/images/history-desktop.png) | **Training history.** A list or a calendar with drafts and completed sessions, the notebook import, and CSV import and export. |
| [![Notebook import, synthetic text](docs/images/notebook-import-desktop.png)](docs/images/notebook-import-desktop.png) | **Notebook import.** Pasted notebook pages with names to confirm, equipment and loading per exercise, and each workout's sets before anything is saved. |
| [![Personal records, synthetic demo data](docs/images/records-desktop.png)](docs/images/records-desktop.png) | **Personal records.** Records per equipment, loading convention and execution, marked as measured or estimated, with the previous best. |
| [![Strength chart, synthetic demo data](docs/images/strength-chart-desktop.png)](docs/images/strength-chart-desktop.png) | **Strength chart.** The best result of each workout: measured load, estimated 1RM and RIR-adjusted estimate. Lighter deload weeks and a two-week break are visible. |
| [![Muscle volume, synthetic demo data](docs/images/muscle-volume-desktop.png)](docs/images/muscle-volume-desktop.png) | **Muscle volume.** Direct or weighted sets per muscle and week, with a chart and the volume load of each exercise for the selected muscle. |
| [![Muscle map, synthetic demo data](docs/images/muscle-map-desktop.png)](docs/images/muscle-map-desktop.png) | **Muscle map.** Weighted sets per week for 15 body regions, with the exercises, muscles and effort behind the selected region. The colors are a rough guide to volume, not to fatigue or recovery. |
| [![Period comparison, synthetic demo data](docs/images/period-comparison-desktop.png)](docs/images/period-comparison-desktop.png) | **Period comparison.** Two periods side by side with the number of sessions behind each value. Descriptive, without a significance test. |
| [![Next session, synthetic demo data](docs/images/next-session-desktop.png)](docs/images/next-session-desktop.png) | **Next session.** A target for each recently trained exercise, grouped by the workout it was last trained in, with warm-ups, the reasons and the repetition range. |
| [![Next session printed, synthetic demo data](docs/images/next-session-print-desktop.png)](docs/images/next-session-print-desktop.png) | **Next session, printed.** One table per workout with an empty column to write down what you did. |

The same pages on a phone-sized screen (*synthetic demo data*):

<p>
  <img src="docs/images/dashboard-mobile.png" alt="Dashboard on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/workout-editor-mobile.png" alt="Workout editor on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/history-mobile.png" alt="Training history on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/notebook-import-mobile.png" alt="Notebook import on a narrow screen, synthetic text" width="200">
  <img src="docs/images/records-mobile.png" alt="Personal records on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/strength-chart-mobile.png" alt="Strength chart on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/muscle-volume-mobile.png" alt="Muscle volume on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/muscle-map-mobile.png" alt="Muscle map on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/period-comparison-mobile.png" alt="Period comparison on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/next-session-mobile.png" alt="Next session on a narrow screen, synthetic demo data" width="200">
</p>

## Run on Windows

Install **Python 3.13** and **Node.js 24 LTS with npm**, for example with the Windows installer from nodejs.org, which adds `node` and `npm` to PATH. Node.js 22.12 or newer within the 22 line is also supported by the frontend manifest. Open a new PowerShell in the repository root and check that `node --version` and `npm.cmd --version` answer.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.seed
```

If `py -3.13` resolves to an inaccessible Microsoft Store alias, use the installed Python 3.13 executable to create the virtual environment. For example, `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv`. A virtual environment can be reused.

In the first terminal, run the API.

```powershell
.\.venv\Scripts\python.exe -m uvicorn ast_app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal at the repository root, run the frontend.

```powershell
npm.cmd --prefix frontend run dev
```

Open [the tracker](http://127.0.0.1:5173). The API publishes [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) and [Swagger UI](http://127.0.0.1:8000/docs). The tracker uses loopback services and local data. Swagger UI's interactive assets use FastAPI's default CDN.

The database defaults to `.ast-local/ast.sqlite3`. Copy `.env.example` to `.env` when you need overrides. Restart both servers after changing the proxy or origin configuration. The starter catalog contains 56 exercise definitions. Your history starts empty. Run `python -m ast_app.seed` again after an update of the catalog: it adds the new exercises and leaves existing ones, including your edits, as they are.

### Start with one command

After the setup above, one script starts both servers in one window, waits until they answer and opens the tracker:

```powershell
.\scripts\start.ps1
```

If PowerShell refuses to run scripts on your computer, run `powershell -ExecutionPolicy Bypass -File scripts\start.ps1` instead; it changes no system setting. Press Ctrl+C or close the window to stop both servers. If either server stops, the script stops the other one too.

Before starting, the script checks that the database file exists and is at the newest migration. A missing file is reported, never created. A database that is not migrated stops the script, which tells you to back up the database and run `alembic upgrade head`; it never migrates on its own. The environment variables it sets for the servers are restored when it ends. Options:
- `-ApiPort` and `-ClientPort` choose other ports (defaults 8000 and 5173).
- `-NoBrowser` does not open the browser.
- `-Check` starts both servers, waits until the tracker answers through its proxy, stops them and exits with code 0.

### Try the demo data

To look around without entering data, create a separate database with about five months of synthetic training. It never touches your own database, and Git ignores it.

```powershell
.\.venv\Scripts\python.exe scripts\seed_demo.py --end-date (Get-Date -Format yyyy-MM-dd)
$env:AST_DATABASE_URL = 'sqlite:///./.ast-local/ast-demo.sqlite3'
.\.venv\Scripts\python.exe -m uvicorn ast_app.main:app --host 127.0.0.1 --port 8000
```

Start the frontend in a second terminal as above. Close the first terminal, or run `Remove-Item Env:AST_DATABASE_URL`, to return to your own database. Without `--end-date`, the history ends on 2026-12-16, as in the screenshots. `--replace` creates the demo again; the script refuses to replace a database that holds anything else. The generator is described in [research/demo-data.md](research/demo-data.md).

### Upgrade a V0.3 database

Version 0.3.1a1 adds migration `0004_v031`, which only creates the table of personal exercise aliases (names you confirm in a notebook import); no existing row changes. Stop the API, back up the database (see [Back up your database](#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head`. `alembic downgrade 0003_v03` removes the table and logs how many aliases it drops. The start script refuses to start a database that is not migrated.

To have the names of the workouts you already logged recognized in your first notebook import, remember them once:

```powershell
.\.venv\Scripts\python.exe scripts\backfill_personal_aliases.py
.\.venv\Scripts\python.exe scripts\backfill_personal_aliases.py --apply
```

The first command only lists what it would store. A name is remembered only when all your entries with that name are the same exercise. A name stored as several exercises, a name the catalog gives to another exercise, or a name already remembered for another exercise is listed for you to decide, and never stored. `--report .ast-local\aliases.txt` also writes the list to a file; the script refuses a report path inside the repository outside `.ast-local`.

### Upgrade a V0.2 database

Version 0.3.0a1 adds migration `0003_v03`, which only creates the tables for saved targets, their outcomes, repetition ranges and rules versions; no existing row changes. Stop the API, back up the database (see [Back up your database](#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head`. `alembic downgrade 0002_v011` removes the new tables and logs how many rows it drops.

### Upgrade a V0.1 database

Versions 0.2.0a1 to 0.2.0a3 add no migration beyond 0.1.1. Stop the API, copy the database file as a backup (or use the [backup script](#back-up-your-database)), then migrate:

```powershell
Copy-Item .ast-local\ast.sqlite3 .ast-local\ast-before-0.1.1.sqlite3
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.muscles
```

The migration moves the free-text muscle labels of V0.1 into the new muscle vocabulary. It logs every label it cannot map unambiguously, for example "Shoulders", which could mean any of three deltoid heads. Such labels are kept on the exercise, not deleted. `python -m ast_app.muscles` lists the labels that still await review. Resolve them in **Administration** by selecting the exercise, assigning vocabulary muscles and dismissing each label. Training history, loads and RIR values are unchanged.

`alembic downgrade 0001_v01` returns to the V0.1 schema. It refuses to run while any set has a half-step RIR such as 2.5, and it drops exercise discomfort values, body measurements and custom muscle weights, which V0.1 cannot store. Export body measurements to their own CSV first (see [CSV transfer](#csv-transfer)).

### Back up your database

`scripts/backup_db.py` copies your working database to a folder you choose. It uses the SQLite backup API, which is safe while the API is running.

- Each copy is named after the date and time, for example `ast-backup-20261221-201500.sqlite3`. An existing file is never replaced.
- A copy keeps its name only after `PRAGMA integrity_check` on it reports `ok`.
- `--keep 8` then deletes the oldest copies made by the script in that folder, so the newest eight remain. Other files in the folder are left alone.
- A backup holds your training data. Choose a folder outside the repository; the script refuses one inside it, except `.ast-local`.

```powershell
.\.venv\Scripts\python.exe scripts\backup_db.py --to D:\Backups\AST --keep 8
```

The script backs up the database of your settings (`AST_DATABASE_URL`, `.env` or `.ast-local/ast.sqlite3`), and `--database` names another file. To restore, stop the API, rename the current `.ast-local\ast.sqlite3` and copy a backup in its place under that name.

#### Weekly backup with Windows Task Scheduler

This task runs the script every Sunday at 20:00, or as soon as possible after a missed start, without a console window. Run it in PowerShell at the repository root, with your folder after `--to`:

```powershell
$repo = (Get-Location).Path
$action = New-ScheduledTaskAction -Execute "$repo\.venv\Scripts\pythonw.exe" `
  -Argument 'scripts\backup_db.py --to "D:\Backups\AST" --keep 8' -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Sunday -At 20:00
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName 'AST weekly database backup' -Action $action -Trigger $trigger -Settings $settings
```

The task runs under your account and only while you are signed in, so it needs no password.

- **Check it:** `Get-ScheduledTaskInfo -TaskName 'AST weekly database backup'`. `LastTaskResult` 0 means the last run succeeded, 267011 that it has not run yet, and `NextRunTime` shows the next run. To see the script's message after a failure, run the command above by hand.
- **Run it now:** `Start-ScheduledTask -TaskName 'AST weekly database backup'`.
- **Remove it:** `Unregister-ScheduledTask -TaskName 'AST weekly database backup' -Confirm:$false`. The copies stay in the folder.

## Log a session

1. In **Equipment**, register the bar, machine or other device you use. Select the convention that describes the weight you will enter.
2. Select **Start workout**, set the training date, choose an exercise such as **Barbell Bench Press**, and select the equipment. Add a set and enter the actual weight and reps. RIR accepts steps of 0.5. Leave it blank when you did not estimate it. **Exercise discomfort** (0–5) is optional: leave it blank when not recorded, and enter 0 for none.
   - **Quick entry**, below the sets, takes the notebook notation, for example `70, 75x9, 80x8(!)` for 70 and 75 kg × 9 and 80 kg × 8 at RIR 1. The sets and any problems appear as you type. **Add N sets** (or Ctrl+Enter) appends them, and nothing is saved until you save the workout. The [notation guide](docs/NOTEBOOK_NOTATION.md) lists every mark: `(3)` repeats a set, `(X)` is a failed last repetition, `r2` is RIR 2, and other text in parentheses is a note.
   - **Import notebook** in Training history takes whole pasted pages: a date line such as `12.03 Gym name` starts each workout, followed by one exercise per line. The preview asks you to confirm the names the catalog does not recognize. Tick **Remember** to have them recognized next time, or create a new provisional exercise. Choose the equipment and loading convention; equipment is suggested only when the date line names a gym where you used it. Check each workout's date, title and sets, and import them all at once. A workout already in your history with the same date and sets is left out unless you include it. A different workout on a date that already has one is marked, so a second paste of the same notebook does not add copies unnoticed. Imported workouts carry the note "Imported from a notebook."
3. Use **Save draft** to resume later or **Finish workout** to record it as complete. History lets you edit, copy or delete a session and lists recorded exercise discomfort. A copy starts as a new draft with planned sets and no discomfort values.
4. Search the **Exercise library** for variants or aliases and their muscles. A new provisional entry appears in **Administration**, where you can approve or merge it while preserving the original logged name, and assign muscles from the vocabulary. Muscle weights are heuristic volume-accounting coefficients, not measured muscle activation.
5. In **Body measurements**, record dated body mass and optional circumferences. Records and strength estimates use the latest body mass on or before a training date and at most 30 days earlier (`AST_BODY_MASS_MAX_AGE_DAYS`). Without one, bodyweight-exercise loads and relative strength show no data.
6. In the **Exercise library**, select **Records** on an exercise. The page lists personal records for each combination of equipment, loading convention and execution, for all time or the last 30, 90 or 365 days before a reference date.
   - Each record is marked **Measured** (from logged sets) or **Estimated** (e1RM from the Epley/Brzycki model).
   - **Estimates per set** shows both formulas and their divergence, and why an estimate is missing.
   - Warm-ups and failed attempts are listed as excluded. Sets that count but lack one result, for example without RIR, are listed with the reason.
   - For bodyweight, added-load and assisted exercises, loads follow body mass. A record that improved only because body mass changed, with the same recorded weight and repetitions, says **Body mass only** with both body masses.
   - Records are recalculated from your history each time, so edits and deletions apply immediately.
7. Select **Strength chart** on an exercise, or on its Records page, to see the best result of each workout over time, per combination of equipment, loading convention and execution.
   - The best load is **measured**: a solid line with filled markers. The estimated 1RM, raw and RIR-adjusted, is **estimated**: dashed lines with hollow circles and diamonds. Only normal-confidence estimates are plotted.
   - Hover or use the keyboard on the chart for the set behind a point and both formulas. **Data table** lists every plotted value.
8. Open **Analytics** for training volume.
   - **Muscle volume** shows direct sets (exercises where the muscle is primary) and weighted sets (assignment weights, by default 1.0 primary and 0.5 secondary) per muscle and Monday-start week. The current week is marked in progress. Select a muscle for its weekly chart and the volume load (load × repetitions) of each comparison group that trains it. Volume load is never added across groups.
   - **Muscle map** colors 15 body regions, front and back, by weighted sets per week: none, low (under 10), moderate (10 to 20) or high (over 20). Choose the last 7 days, the current week or the last 28 days as a weekly average. Point at a region, tap it or move to it with Tab for its numbers, including how many sets had an RIR of 4 or less. Select it for its exercises and muscles. A table below lists the same numbers. A set counts once per region, with the largest weight among its muscles there.
     - The colors are a rough guide to volume. They do not show overtraining, fatigue or recovery. Change the limits with `AST_MUSCLE_MAP_MODERATE_FROM` and `AST_MUSCLE_MAP_HIGH_ABOVE` in `.env`.
   - **Period comparison** compares two periods, the last 4 or 12 weeks with the same number of weeks before, or custom dates. Each value shows **n**, the number of sessions behind it. Sessions, sets and volume load are always compared. A best (best load or estimated 1RM) is compared only with at least 2 sessions with that best in each period, otherwise it says **Insufficient data**. A volume load that cannot be computed, for example without body mass, says **No data**. The comparison is descriptive: no significance test and no cause.
   - Counted sets are completed sets and failed sets with at least one completed repetition. Failed sets never count as a best or an estimate.
9. Open **Next session** before training. Each exercise trained recently gets a target for each combination of equipment, loading convention and execution: sets, a repetition range, the load, the repetitions to aim for and a target RIR of 2, with warm-ups for heavy barbell lifts. Exercises are grouped by the workout they were last trained in, the one longest ago first.
   - The rules are double progression: add repetitions until every working set reaches the top of the range, then add the smallest available load step. The default range is 8–10 (5–8 for the barbell bench press, back squat and deadlift). Change it per exercise under **Why this target**.
   - A load is held after recorded exercise discomfort of 2 or more, after one weaker session, once when every set was at RIR 1 or less, and after a gap longer than usual for that exercise. Two weaker sessions at the same load lower it by about 5%. After a long break, a range change or results far outside the range, the load is recalibrated from the estimated 1RM.
   - **Why this target** lists every reason, the last session and how often you train the exercise. No reason is a medical or coaching judgment.
   - **Print** gives one table per workout with an empty **Done** column, for a paper notebook.
   - **Save targets** stores them, for today or the date of your latest session; a date with sessions after it is refused, because those sessions would judge the targets. **Saved targets** then compares each target with the next session of the same exercise and shows whether it was followed, modified or not followed, and whether the repetitions were met. You can change that decision. Unsaved targets are only computed and never stored.
   - `research/progression_replay.py --database .ast-local\ast.sqlite3` replays your history read-only and writes a summary to `.ast-local/progression-replay.md` (see [research/README.md](research/README.md)).
10. The **Dashboard** adds sessions and counted sets for the last 28 days against the 28 days before, the muscles with the most weighted sets and the latest sessions with their best load and estimate.

## CSV transfer

Use the import and export controls in **Training history**. Export writes AST CSV v2, which adds exercise discomfort and half-step RIR to v1. Import accepts v1 files from AST 0.1.0 and v2 files. An export contains ordered workout, exercise and set rows with UTF-8 text, stable IDs and equipment metadata used by the referenced sessions. Imports accept files up to 20 MiB, skip known workout IDs and roll back invalid files. Import into an empty or compatible AST database for migration. Unknown exercises enter the review queue. Equipment name conflicts within the same gym require resolving the conflict before retrying.

Preserve the header, row order and IDs when processing exports. Keep CSV exports private. Spreadsheet protection prefixes formula-like text with an apostrophe that AST decodes on import. The workout CSV covers workout history, including drafts and associated equipment, and is distinct from a full database backup. It does not contain body measurements, catalog muscle assignments or standalone equipment. Use SQLite backups to retain catalog and equipment records.

Body measurements have their own file. Use the import and export controls in **Body measurements**. Export writes AST body CSV v1: one row per date, oldest first, with the measurement ID, body mass, circumferences and notes. Import adds measurements with new IDs, skips known IDs and rolls back the whole file if any row is invalid or if a date already has a different measurement. Records for bodyweight, added-load and assisted exercises depend on body mass, so transfer both files to reproduce them.

## Verification

`alembic check` compares the local database with the models, so run it after the setup's `alembic upgrade head`.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m ruff check backend scripts tests research
.\.venv\Scripts\python.exe -m ruff format --check backend scripts tests research
.\.venv\Scripts\python.exe -m pytest
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run build
```

For browser tests, use the installed Chrome channel on Windows or install Playwright Chromium with `npx playwright install chromium` from `frontend/`. Playwright starts its own services on ports 5517 and 8510 with a temporary database. Its temporary folder (`ast-e2e-*` or `ast-demo-*` in the system temporary folder) is removed when the run ends; after an aborted run, the servers stop on their own and the next run removes what is left.

```powershell
$env:AST_E2E_BROWSER_CHANNEL = 'chrome'
npm.cmd --prefix frontend run test:e2e
```

To check for flaky tests, add `-- --repeat-each=3`. To run two suites at the same time, set `AST_E2E_CLIENT_PORT` and `AST_E2E_API_PORT` to free ports in each terminal, and give each run its own `-- --output=` directory.

To take the README and user guide screenshots again, run `npm.cmd --prefix frontend run screenshots` with the same browser setting. It serves a temporary demo database and writes `docs/images/`. It is not part of CI.

## Project reference

- [User guide](docs/USER_GUIDE.md) and [notebook notation](docs/NOTEBOOK_NOTATION.md)
- [Project specification](docs/PROJECT_SPEC.md) and [architecture and API](docs/ARCHITECTURE.md)
- [Data dictionary](docs/DATA_DICTIONARY.md), [methodology](docs/METHODOLOGY.md) and [sources](docs/SOURCES.md)
- [Roadmap](docs/ROADMAP.md), [status and verification](docs/PROJECT_STATUS.md) and [handoff](docs/HANDOFF.md)
- [Decisions](docs/DECISIONS.md), [change history](CHANGELOG.md) and [contributor instructions](AGENTS.md)
