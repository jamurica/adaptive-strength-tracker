# Adaptive Strength Tracker

AST is a local strength-training journal and a foundation for explainable adaptive progression. V0.1 follows the complete logging workflow from exercise and equipment selection to saved sets, calendar history and CSV transfer. The [roadmap](docs/ROADMAP.md) covers strength estimation, muscle analytics, recommendations and goal forecasting.

## Run on Windows

Install **Python 3.13** and **Node.js 24 LTS with npm**. Node.js 22.12 or newer within the 22 line is also supported by the frontend manifest. Open PowerShell in the repository root.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.seed
```

If `py -3.13` resolves to an inaccessible Microsoft Store alias, use the installed Python 3.13 executable to create the virtual environment. For example, `& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv .venv`. A virtual environment can be reused. For a portable Node distribution, prepend the directory containing `node.exe` and `npm.cmd` to PATH for each terminal session.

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

## Log a session

1. In **Equipment**, register the bar, machine or other device you use. Select the convention that describes the weight you will enter.
2. Select **Start workout**, choose an exercise such as **Barbell Bench Press**, and select the equipment. Add a set and enter the actual weight and reps. Leave RIR blank when you did not estimate it.
3. Use **Save draft** to resume later or **Finish workout** to record it as complete. History lets you edit, copy or delete a session. A copy starts as a new draft with planned sets.
4. Search the **Exercise library** for variants or aliases. A new provisional entry appears in **Administration**, where you can approve or merge it while preserving the original logged name.

## CSV transfer

Use the import and export controls in **Training history**. An AST CSV v1 export contains ordered workout, exercise and set rows with UTF-8 text, stable IDs and equipment metadata used by the referenced sessions. Imports accept files up to 20 MiB, skip known workout IDs and roll back invalid files. Import into an empty or compatible AST database for migration. Unknown exercises enter the review queue. Equipment name conflicts within the same gym require resolving the conflict before retrying.

Preserve the header, row order and IDs when processing exports. Keep CSV exports private. Spreadsheet protection prefixes formula-like text with an apostrophe that AST decodes on import. The CSV covers workout history, including drafts and associated equipment, and is distinct from a full database backup. Use SQLite backups to retain standalone catalog and equipment records.

## Verification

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

Under a restricted Windows shell, pytest may need a fresh project-local base directory. Run `pytest --basetemp .ast-local/pytest-run` through the virtual environment. Use a new directory name for each run.

## Project reference

- [Project specification](docs/PROJECT_SPEC.md) and [architecture and API](docs/ARCHITECTURE.md)
- [Data dictionary](docs/DATA_DICTIONARY.md), [methodology](docs/METHODOLOGY.md) and [sources](docs/SOURCES.md)
- [Roadmap](docs/ROADMAP.md), [status and verification](docs/PROJECT_STATUS.md) and [handoff](docs/HANDOFF.md)
- [Decisions](docs/DECISIONS.md), [change history](CHANGELOG.md) and [contributor instructions](AGENTS.md)
