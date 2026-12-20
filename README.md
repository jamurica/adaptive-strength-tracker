# Adaptive Strength Tracker

AST is a local strength-training journal and a foundation for explainable adaptive progression. Version 0.2.0a2 covers the complete logging workflow from exercise and equipment selection to saved sets, calendar history and CSV transfer. It also shows personal records, strength estimates and a strength chart for each exercise, weekly volume per muscle and a comparison of two periods. It is designed for entering sessions after training, for example from a paper notebook, on a desktop browser. The [roadmap](docs/ROADMAP.md) covers strength estimation, muscle analytics, recommendations and goal forecasting.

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

The database defaults to `.ast-local/ast.sqlite3`. Copy `.env.example` to `.env` when you need overrides. Restart both servers after changing the proxy or origin configuration. The starter catalog contains exercise definitions. Your history starts empty.

### Upgrade a V0.1 database

Versions 0.2.0a1 and 0.2.0a2 add no migration beyond 0.1.1. Stop the API, copy the database file as a backup, then migrate:

```powershell
Copy-Item .ast-local\ast.sqlite3 .ast-local\ast-before-0.1.1.sqlite3
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.muscles
```

The migration moves the free-text muscle labels of V0.1 into the new muscle vocabulary. It logs every label it cannot map unambiguously, for example "Shoulders", which could mean any of three deltoid heads. Such labels are kept on the exercise, not deleted. `python -m ast_app.muscles` lists the labels that still await review. Resolve them in **Administration** by selecting the exercise, assigning vocabulary muscles and dismissing each label. Training history, loads and RIR values are unchanged.

`alembic downgrade 0001_v01` returns to the V0.1 schema. It refuses to run while any set has a half-step RIR such as 2.5, and it drops exercise discomfort values, body measurements and custom muscle weights, which V0.1 cannot store. Export body measurements to their own CSV first (see [CSV transfer](#csv-transfer)).

## Log a session

1. In **Equipment**, register the bar, machine or other device you use. Select the convention that describes the weight you will enter.
2. Select **Start workout**, set the training date, choose an exercise such as **Barbell Bench Press**, and select the equipment. Add a set and enter the actual weight and reps. RIR accepts steps of 0.5. Leave it blank when you did not estimate it. **Exercise discomfort** (0–5) is optional: leave it blank when not recorded, and enter 0 for none.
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
   - **Period comparison** compares two periods, the last 4 or 12 weeks with the same number of weeks before, or custom dates. Each value shows **n**, the number of sessions behind it. Sessions, sets and volume load are always compared. A best (best load or estimated 1RM) is compared only with at least 2 sessions with that best in each period, otherwise it says **Insufficient data**. A volume load that cannot be computed, for example without body mass, says **No data**. The comparison is descriptive: no significance test and no cause.
   - Counted sets are completed sets and failed sets with at least one completed repetition. Failed sets never count as a best or an estimate.
9. The **Dashboard** adds sessions and counted sets for the last 28 days against the 28 days before, the muscles with the most weighted sets and the latest sessions with their best load and estimate.

## CSV transfer

Use the import and export controls in **Training history**. Export writes AST CSV v2, which adds exercise discomfort and half-step RIR to v1. Import accepts v1 files from AST 0.1.0 and v2 files. An export contains ordered workout, exercise and set rows with UTF-8 text, stable IDs and equipment metadata used by the referenced sessions. Imports accept files up to 20 MiB, skip known workout IDs and roll back invalid files. Import into an empty or compatible AST database for migration. Unknown exercises enter the review queue. Equipment name conflicts within the same gym require resolving the conflict before retrying.

Preserve the header, row order and IDs when processing exports. Keep CSV exports private. Spreadsheet protection prefixes formula-like text with an apostrophe that AST decodes on import. The workout CSV covers workout history, including drafts and associated equipment, and is distinct from a full database backup. It does not contain body measurements, catalog muscle assignments or standalone equipment. Use SQLite backups to retain catalog and equipment records.

Body measurements have their own file. Use the import and export controls in **Body measurements**. Export writes AST body CSV v1: one row per date, oldest first, with the measurement ID, body mass, circumferences and notes. Import adds measurements with new IDs, skips known IDs and rolls back the whole file if any row is invalid or if a date already has a different measurement. Records for bodyweight, added-load and assisted exercises depend on body mass, so transfer both files to reproduce them.

## Verification

`alembic check` compares the local database with the models, so run it after the setup's `alembic upgrade head`.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m ruff check backend tests
.\.venv\Scripts\python.exe -m ruff format --check backend tests
.\.venv\Scripts\python.exe -m pytest
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run test
npm.cmd --prefix frontend run build
```

For browser tests, use the installed Chrome channel on Windows or install Playwright Chromium with `npx playwright install chromium` from `frontend/`. Playwright starts its own services on ports 5517 and 8510 with a temporary database.

```powershell
$env:AST_E2E_BROWSER_CHANNEL = 'chrome'
npm.cmd --prefix frontend run test:e2e
```

To check for flaky tests, add `-- --repeat-each=3`. To run two suites at the same time, set `AST_E2E_CLIENT_PORT` and `AST_E2E_API_PORT` to free ports in each terminal, and give each run its own `-- --output=` directory.

## Project reference

- [Project specification](docs/PROJECT_SPEC.md) and [architecture and API](docs/ARCHITECTURE.md)
- [Data dictionary](docs/DATA_DICTIONARY.md), [methodology](docs/METHODOLOGY.md) and [sources](docs/SOURCES.md)
- [Roadmap](docs/ROADMAP.md), [status and verification](docs/PROJECT_STATUS.md) and [handoff](docs/HANDOFF.md)
- [Decisions](docs/DECISIONS.md), [change history](CHANGELOG.md) and [contributor instructions](AGENTS.md)
