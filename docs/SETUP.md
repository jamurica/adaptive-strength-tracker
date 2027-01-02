# Set up AST

Installing AST for your own training, starting it, the demo in detail and the checks for contributors. To look around quickly, the [README](../README.md#try-it) has the short way.

## Run on Windows

Install **Git**, for example from [git-scm.com](https://git-scm.com/downloads/win), **Python 3.13** and **Node.js 24 LTS with npm**, for example with the Windows installer from nodejs.org, which adds `node` and `npm` to PATH. Node.js 22.13 or newer within the 22 line is also supported by the frontend manifest. Open a new PowerShell and check that `node --version` and `npm.cmd --version` answer. The first two lines get AST; every later command is run in its folder.

```powershell
git clone https://github.com/jamurica/adaptive-strength-tracker.git
cd adaptive-strength-tracker
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.seed
```

`npm ci` may warn about an install script of `esbuild`, a package that is no longer supported and a vulnerability in the tools for development. AST works all the same, and nothing has to be repaired.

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

The database defaults to `.ast-local/ast.sqlite3`. Copy `.env.example` to `.env` when you need overrides. Restart both servers after changing the proxy or origin configuration. The starter catalog contains 121 exercises with English and Polish names. Your history starts empty. Run `python -m ast_app.seed` again after an update of the catalog: it adds the new exercises and names and leaves your own exercises and edits as they are ([guide](USER_GUIDE.md#add-the-exercises-of-a-new-version)).

### Start with one command

After the setup above, one script starts both servers in one window, waits until they answer and opens the tracker:

```powershell
.\scripts\start.ps1
```

If PowerShell refuses to run scripts on your computer, run `powershell -ExecutionPolicy Bypass -File scripts\start.ps1` instead; it changes no system setting. Press Ctrl+C or close the window to stop both servers. If either server stops, the script stops the other one too. When AST runs already, the script only opens it. A line with `http proxy error` and `ECONNREFUSED` in the first seconds only means that the frontend was ready before the API.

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

Start the frontend in a second terminal as above. Close the first terminal, or run `Remove-Item Env:AST_DATABASE_URL`, to return to your own database. A workout started on **Log set by set** in the demo stays with the demo and is never sent to your own database. Without `--end-date`, the history ends on 2026-12-16, as in the screenshots. `--replace` creates the demo again; the script refuses to replace a database that holds anything else. The generator is described in [research/demo-data.md](../research/demo-data.md).

### The online demo

[jamurica.github.io/adaptive-strength-tracker/](https://jamurica.github.io/adaptive-strength-tracker/) is the same frontend with saved answers instead of a backend, for one fixed day. To build and test it, run this with the browser setting described below:

```powershell
npm.cmd --prefix frontend run demo -- --project=desktop --project=mobile
```

It builds `frontend/dist-demo/`, starts a backend on a new temporary demo database, opens every page with every choice of its lists, saves the answers and then tests the finished files. It takes a few minutes and uses the ports 8540 and 5540. CI runs it at every push and publishes the result from `main` when everything is green. To test the published demo, set `$env:AST_DEMO_URL` to its address; the list of pages comes from your last local run. How it works: [ARCHITECTURE](ARCHITECTURE.md#online-demo).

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

To check for flaky tests, add `-- --repeat-each=3`. To run two suites at the same time, set `AST_E2E_CLIENT_PORT` and `AST_E2E_API_PORT` to free ports in each terminal, and give each run its own directory inside `test-results`, such as `-- --output=test-results/desktop`. Vite watches every other folder of `frontend/`, and its server can stop when the files of a test disappear there.

To take the README and user guide screenshots again, run `npm.cmd --prefix frontend run screenshots` with the same browser setting. It serves a temporary demo database and writes `docs/images/`. It is not part of CI.
