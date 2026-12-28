# Adaptive Strength Tracker

AST is a local strength-training journal and a foundation for explainable adaptive progression. It runs on your PC: before a workout it proposes what to train, and after it you enter the results, for example from a paper notebook. Version 0.6.0a7 covers the complete logging workflow from exercise and equipment selection to saved sets, calendar history and CSV transfer. Sets can be typed in a short [notebook notation](docs/NOTEBOOK_NOTATION.md), one exercise at a time or as whole pasted notebook pages. It also shows personal records, strength estimates and a strength chart for each exercise, weekly volume per muscle, a muscle map and a comparison of two periods, and suggests a target for the next session of each exercise, with its reasons, which can be printed and compared with what you then did. It proposes the exercises of your next workout from what you trained recently, with a reason and substitutes for each, or shows the next module of [a plan of your own](docs/USER_GUIDE.md#20-train-by-your-own-plan). Goals for one exercise show the best measured set, the remaining difference, the pace so far and two simple forecasts with how wrong such forecasts were in your own history, never a probability of success. **Settings** holds your own values and a training profile, Hybrid, Strength, Hypertrophy or Maintenance, and exports everything you entered to one file. An optional page, **Log set by set**, logs one set at a time during a workout. The [roadmap](docs/ROADMAP.md) lists the releases and says [what waits for data](docs/ROADMAP.md#what-waits-for-data).

The [user guide](docs/USER_GUIDE.md) walks through every task step by step: installing and starting AST, logging and importing workouts, the exercise library, equipment, records, analytics, the next workout, next-session targets, goals, settings and training profiles, your own training plan, moving your data and backups.

## How it is used

1. **Before the workout** open **Next workout**. AST proposes the exercises with targets, reasons and substitutes; with a plan of your own it shows the next module. Change what you want and select **Accept and print**, or copy the workout into your notebook.
2. **Train,** and write down what you did.
3. **After the workout** enter it: **Import notebook** reads typed or pasted notebook text, and **Enter workout** with **Quick entry** takes one exercise after another. AST then shows how it compares with the accepted proposal, your new records and what comes next, and the next proposal follows from it.

The user guide has the same steps [in more detail](docs/USER_GUIDE.md#the-usual-way-before-and-after-a-workout). A phone, a server and accounts are [postponed](docs/ROADMAP.md#postponed-by-the-user): AST answers only on the computer it runs on.

## Screenshots

*Synthetic demo data.* No value comes from a real person; [research/demo-data.md](research/demo-data.md) describes how the history is generated.

| View | What it shows |
| --- | --- |
| [![Dashboard, synthetic demo data](docs/images/dashboard-desktop.png)](docs/images/dashboard-desktop.png) | **Dashboard.** The next workout, the ways to enter a finished one, training activity, the last 28 days against the 28 before, the most trained muscles and the latest sessions. |
| [![Workout editor, synthetic demo data](docs/images/workout-editor-desktop.png)](docs/images/workout-editor-desktop.png) | **Workout editor.** Each set has a load, repetitions, RIR in half steps, a type and a status. Equipment and loading convention belong to the exercise entry. Quick entry reads sets typed in the notebook notation and shows them before they are added. |
| [![Workout screen, synthetic demo data](docs/images/workout-screen-desktop.png)](docs/images/workout-screen-desktop.png) | **Workout screen, optional.** One set at a time while you train: the target, the last result, large buttons, and a line that always says where the workout is saved. |
| [![Training history, synthetic demo data](docs/images/history-desktop.png)](docs/images/history-desktop.png) | **Training history.** A list or a calendar with drafts and completed sessions, the notebook import, and CSV import and export. |
| [![Notebook import, synthetic text](docs/images/notebook-import-desktop.png)](docs/images/notebook-import-desktop.png) | **Notebook import.** Pasted notebook pages with names to confirm, equipment and loading per exercise, and each workout's sets before anything is saved. |
| [![Personal records, synthetic demo data](docs/images/records-desktop.png)](docs/images/records-desktop.png) | **Personal records.** Records per equipment, loading convention and execution, marked as measured or estimated, with the previous best. |
| [![Strength chart, synthetic demo data](docs/images/strength-chart-desktop.png)](docs/images/strength-chart-desktop.png) | **Strength chart.** The best result of each workout: measured load, estimated 1RM and RIR-adjusted estimate. Lighter deload weeks and a two-week break are visible. |
| [![Muscle volume, synthetic demo data](docs/images/muscle-volume-desktop.png)](docs/images/muscle-volume-desktop.png) | **Muscle volume.** Direct or weighted sets per muscle and week, with a chart and the volume load of each exercise for the selected muscle. |
| [![Muscle map, synthetic demo data](docs/images/muscle-map-desktop.png)](docs/images/muscle-map-desktop.png) | **Muscle map.** Weighted sets per week for 16 body regions, with the exercises, muscles and effort behind the selected region. The colors are a rough guide to volume, not to fatigue or recovery. |
| [![Period comparison, synthetic demo data](docs/images/period-comparison-desktop.png)](docs/images/period-comparison-desktop.png) | **Period comparison.** Two periods side by side with the number of sessions behind each value. Descriptive, without a significance test. |
| [![Next workout, synthetic demo data](docs/images/next-workout-desktop.png)](docs/images/next-workout-desktop.png) | **Next workout, proposed workout.** What to train next: a few exercises in order, each with its target, the reason and substitutes. You accept, change or reject it. |
| [![Next workout printed, synthetic demo data](docs/images/next-workout-print-desktop.png)](docs/images/next-workout-print-desktop.png) | **Next workout, printed.** The workout with its substitutes and an empty column to write down what you did. |
| [![My plan, synthetic demo data](docs/images/my-plan-desktop.png)](docs/images/my-plan-desktop.png) | **My plan.** Your own modules with exercises or only muscles, and their order. The plan can also be pasted as text. |
| [![Steps to three targets, synthetic demo data](docs/images/plan-targets-desktop.png)](docs/images/plan-targets-desktop.png) | **Steps to your targets.** The available loads up to a target load, and for a date whether your recent pace is enough. A target never raises a load sooner. |
| [![Preview of a hint for the plan, synthetic demo data](docs/images/plan-hint-desktop.png)](docs/images/plan-hint-desktop.png) | **A hint for the plan.** At most three, each with a preview. The plan changes only when you save it. |
| [![Next workout from a plan, synthetic demo data](docs/images/plan-workout-desktop.png)](docs/images/plan-workout-desktop.png) | **Next workout with a plan.** The next module with its loads, what counted last, and **Busy** for a rack that is taken. |
| [![Printed module, synthetic demo data](docs/images/plan-print-desktop.png)](docs/images/plan-print-desktop.png) | **A module, printed.** Substitutes with their loads and a place for every set. |
| [![A lighter week, synthetic demo data](docs/images/lighter-week-desktop.png)](docs/images/lighter-week-desktop.png) | **A lighter week.** When you switch it on: the same exercises with fewer sets and lighter loads, beside the ordinary ones. AST never suggests it. |
| [![Lighter week printed, synthetic demo data](docs/images/lighter-week-print-desktop.png)](docs/images/lighter-week-print-desktop.png) | **A lighter week, printed.** The sheet says that it is one. |
| [![All targets, synthetic demo data](docs/images/next-session-desktop.png)](docs/images/next-session-desktop.png) | **Next workout, all targets.** A target for each recently trained exercise, grouped by the workout it was last trained in, with warm-ups, the reasons and the repetition range. |
| [![All targets printed, synthetic demo data](docs/images/next-session-print-desktop.png)](docs/images/next-session-print-desktop.png) | **All targets, printed.** One table per workout with an empty column to write down what you did. |
| [![Goals, synthetic demo data](docs/images/goals-desktop.png)](docs/images/goals-desktop.png) | **Goals.** Each goal with its best measured set, current level, remaining difference and stagnation state; reached and abandoned goals apart. |
| [![A goal, synthetic demo data](docs/images/goal-desktop.png)](docs/images/goal-desktop.png) | **A goal.** Required and observed pace, a chart with the no-change, recent-pace and required-pace lines and the past forecast error, and the evidence behind each forecast. A single outside the current repetition range says how much the conversion can shift the remaining difference. |
| [![What changes with a training profile, synthetic demo data](docs/images/training-profile-desktop.png)](docs/images/training-profile-desktop.png) | **Training profile, in Settings.** Hybrid, Strength, Hypertrophy or Maintenance as starting values for proposals, targets and the muscle map. Before you use one, AST shows what it would change and what stays. Your own values always go first. |

The same pages on a phone-sized screen (*synthetic demo data*):

<p>
  <img src="docs/images/dashboard-mobile.png" alt="Dashboard on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/workout-screen-mobile.png" alt="Workout screen at phone size, synthetic demo data" width="200">
  <img src="docs/images/workout-editor-mobile.png" alt="Workout editor on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/history-mobile.png" alt="Training history on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/notebook-import-mobile.png" alt="Notebook import on a narrow screen, synthetic text" width="200">
  <img src="docs/images/records-mobile.png" alt="Personal records on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/strength-chart-mobile.png" alt="Strength chart on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/muscle-volume-mobile.png" alt="Muscle volume on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/muscle-map-mobile.png" alt="Muscle map on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/period-comparison-mobile.png" alt="Period comparison on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/next-workout-mobile.png" alt="Next workout on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/next-session-mobile.png" alt="All targets on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/goals-mobile.png" alt="Goals on a narrow screen, synthetic demo data" width="200">
  <img src="docs/images/goal-mobile.png" alt="A goal on a narrow screen, synthetic demo data" width="200">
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

The database defaults to `.ast-local/ast.sqlite3`. Copy `.env.example` to `.env` when you need overrides. Restart both servers after changing the proxy or origin configuration. The starter catalog contains 121 exercises with English and Polish names. Your history starts empty. Run `python -m ast_app.seed` again after an update of the catalog: it adds the new exercises and names and leaves your own exercises and edits as they are ([guide](docs/USER_GUIDE.md#add-the-exercises-of-a-new-version)).

### Start with one command

After the setup above, one script starts both servers in one window, waits until they answer and opens the tracker:

```powershell
.\scripts\start.ps1
```

If PowerShell refuses to run scripts on your computer, run `powershell -ExecutionPolicy Bypass -File scripts\start.ps1` instead; it changes no system setting. Press Ctrl+C or close the window to stop both servers. If either server stops, the script stops the other one too. When AST runs already, the script only opens it.

To start AST with a double click, create a shortcut on your desktop once:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\create_shortcut.ps1
```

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

Start the frontend in a second terminal as above. Close the first terminal, or run `Remove-Item Env:AST_DATABASE_URL`, to return to your own database. A workout started on **Log set by set** in the demo stays with the demo and is never sent to your own database. Without `--end-date`, the history ends on 2026-12-16, as in the screenshots. `--replace` creates the demo again; the script refuses to replace a database that holds anything else. The generator is described in [research/demo-data.md](research/demo-data.md).

### Upgrade a V0.5 or V0.6 database

Version 0.6.0a7 changes rules and adds no migration. Some targets change: a result above the repetition range now raises the load at least as the top of the range does ([CHANGELOG](CHANGELOG.md)). Restart both servers.

Version 0.6.0a6 adds one migration: `0012_lighter_weeks` creates the table of your lighter weeks and adds two empty columns to your settings; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0011_plan_targets_and_hints` removes the weeks and logs how many; their workouts stay and count as ordinary ones.

Version 0.6.0a5 adds one migration: `0011_plan_targets_and_hints` adds two empty columns to the own plans, for the date of a target and for hidden hints; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0010_own_plans` removes the dates and the hidden hints and logs how many; the targets stay. It also has 61 more exercises, without a migration: `.\.venv\Scripts\python.exe -m ast_app.seed` adds them, when you want them.

Version 0.6.0a4 adds one migration: `0010_own_plans` creates the tables of your own training plans and adds two empty columns to the saved proposals; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0009_profiles` removes the plans and logs how many; proposals made from a plan stay.

Version 0.6.0a3 adds three migrations. `0007_settings` creates the table of your own settings; no existing row changes. `0008_obliques` adds the obliques to the muscles and assigns them to two leg raises of the catalog, unless you edited their muscles. `0009_profiles` adds an empty column for the training profile; no existing row changes, and without a choice the profile is Hybrid, which works as before. Stop the API, back up the database (see [Back up your database](#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head` and `.\.venv\Scripts\python.exe -m ast_app.seed`, which adds three exercises for the obliques, and restart both servers. `alembic downgrade 0006_v05a` removes the table and the obliques, and logs how many owners lose their settings and how many exercises lose the obliques you assigned yourself.

### Upgrade a V0.4 database

Versions 0.5.0a2, 0.6.0a1 and 0.6.0a2 need no migration after 0.5.0a1; restart both servers. Version 0.5.0a1 adds migration `0006_v05a`, which creates the tables for saved workout proposals and the equipment types of a gym and lets the rules versions table hold planning rules; no existing row changes. Stop the API, back up the database (see [Back up your database](#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head` and `.\.venv\Scripts\python.exe -m ast_app.seed`, which adds one new catalog exercise. `alembic downgrade 0005_v04` removes the new tables and logs how many proposals, equipment types and planning rules versions it drops. Proposals are not in the CSV export; the database backup keeps them.

### Upgrade a V0.3.1 database

Version 0.4.0a1 adds migration `0005_v04`, which creates the tables for goals and saved goal forecasts and lets the rules versions table hold forecast rules; no existing row changes. Stop the API, back up the database (see [Back up your database](#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head`. `alembic downgrade 0004_v031` removes the new tables and logs how many goals, saved forecasts and forecast rules versions it drops. Goals are not in the CSV export; the database backup keeps them.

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

`alembic downgrade 0001_v01` returns to the V0.1 schema. It refuses to run while any set has a half-step RIR such as 2.5, and it drops exercise discomfort values, body measurements and custom muscle weights, which V0.1 cannot store. Export body measurements to their own CSV first (see [Data transfer](#data-transfer)).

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

**Also keep a copy in a second place.** `scripts/offsite_backup.py` keeps checked copies in another folder (a second disk or a folder synchronized with a cloud) or in storage compatible with S3, deletes those older than 30 days but never the last good one, and restores the newest one to a new file with a full check. The [user guide](docs/USER_GUIDE.md#keep-a-copy-in-a-second-place) has the steps and the commands for Task Scheduler.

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

Register your equipment in **Equipment**. After a workout, **Import notebook** on the dashboard takes whole pasted pages in the [notebook notation](docs/NOTEBOOK_NOTATION.md). Or select **Enter workout**, choose an exercise and its equipment, and enter each set's actual weight and repetitions, with RIR when you estimated it; **Quick entry** takes the same notation for one exercise. Save a draft or finish the workout. If you prefer to log while you train, the optional page **Log set by set** takes one set after another, also from an accepted proposal. Records, the strength chart, **Analytics** and **Next workout** are then calculated from your history.

The [user guide](docs/USER_GUIDE.md) describes each step and page: [logging a workout](docs/USER_GUIDE.md#4-log-a-workout), [notebook import](docs/USER_GUIDE.md#5-import-pages-of-a-paper-notebook), [records and the strength chart](docs/USER_GUIDE.md#9-records-and-the-strength-chart) (what is measured and what is estimated), [muscle volume](docs/USER_GUIDE.md#10-muscle-volume), [the muscle map](docs/USER_GUIDE.md#11-the-muscle-map), [period comparison](docs/USER_GUIDE.md#12-compare-two-periods), [the next workout](docs/USER_GUIDE.md#13-choose-the-next-workout), [next-session targets](docs/USER_GUIDE.md#14-see-the-targets-of-all-exercises) [goals](docs/USER_GUIDE.md#15-set-goals-and-follow-their-forecasts) and [the settings with the training profiles](docs/USER_GUIDE.md#19-settings). To replay the next-session rules or the goal forecasts over your own history read-only, see [research/README.md](research/README.md).

## Data transfer

**Settings** → **All your data in one file** exports everything one person entered to a JSON file, "AST data" v1: workouts, body measurements, gyms and equipment, goals, saved targets and proposals, repetition ranges, remembered names and settings, with the exercises they use. An import shows first what it would add, only adds, and stores everything or nothing. The format is described in [ARCHITECTURE.md](docs/ARCHITECTURE.md#ast-data-v1). It does not replace a database backup.

The CSV files hold less, for spreadsheets and for older versions. Use the import and export controls in **Training history**. Export writes AST CSV v2, which adds exercise discomfort and half-step RIR to v1. Import accepts v1 files from AST 0.1.0 and v2 files. An export contains ordered workout, exercise and set rows with UTF-8 text, stable IDs and equipment metadata used by the referenced sessions. Imports accept files up to 20 MiB, skip known workout IDs and roll back invalid files. Import into an empty or compatible AST database for migration. Unknown exercises enter the review queue. Equipment name conflicts within the same gym require resolving the conflict before retrying.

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

For browser tests, use the installed Chrome channel on Windows or install Playwright Chromium with `npx playwright install chromium` from `frontend/`. The iPhone project needs WebKit in any case: `npx playwright install webkit`. Playwright starts its own services on ports 5517 and 8510 with a temporary database. Its temporary folder (`ast-e2e-*` or `ast-demo-*` in the system temporary folder) is removed when the run ends; after an aborted run, the servers stop on their own and the next run removes what is left.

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
