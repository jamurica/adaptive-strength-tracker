# Adaptive Strength Tracker

[![Verify](https://github.com/jamurica/adaptive-strength-tracker/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/jamurica/adaptive-strength-tracker/actions/workflows/ci.yml)

Adaptive Strength Tracker (AST) turns a strength-training log into the next workout: which exercises, how much weight, and the reason for each. It is for someone who trains with weights, writes the results down and wants to check a suggestion instead of trusting it.

**[Try the demo](https://jamurica.github.io/adaptive-strength-tracker/)** in your browser: the real pages with artificial data. There is nothing to install, and nothing is saved.

[![A proposed workout with targets, reasons and substitutes](docs/images/next-workout-top-desktop.png)](docs/TOUR.md)

*All screenshots show synthetic data. **RIR** is "repetitions in reserve", how many more were possible. **1RM** is the heaviest weight for one repetition.*

## What it does

- **Reads training notes.** `80x8, 7, 6 r2` becomes three sets, and an unclear line becomes a question, never a guess.
- **Proposes the next workout** from recent training or from your own plan, with substitutes when a machine is taken.
- **Shows a plan over 8 weeks** by the same rules, if you train as assumed. It calls that a display of the rules, not a forecast.
- **Has room for cardio and ready plans:** swims, runs and rides with their pace, beside the training, and five templates to start your own plan from.
- **Keeps measured and estimated apart** in records, charts and a map of the muscles.
- **Follows goals** with the pace so far and the error of past forecasts, without a probability of success.

## How it is built

**Backend:** Python 3.13, FastAPI, SQLAlchemy, Alembic, SQLite. **Frontend:** React 19, TypeScript, Vite, Recharts. **Tests:** pytest, Vitest, Playwright, GitHub Actions.

```mermaid
flowchart LR
    UI["Browser<br/>React, TypeScript"] -->|"JSON"| API["FastAPI<br/>validation, transactions"]
    API <--> DB[("SQLite<br/>13 migrations")]
    API --> RULES["Pure rules<br/>analytics, planning,<br/>forecasting, notation"]
    SIM["Simulated year<br/>artificial people"] -->|"same API"| API
    SIM --> REF["Independent referee<br/>works every target out again"]
```

- **The rules are pure functions.** They know neither the database nor the web, and a test enforces that. The same log always gives the same answer.
- **Results are computed from the logged sets,** not stored, so a corrected set corrects everything that follows from it.
- **Rules have versions.** A saved target or forecast keeps the version that made it.
- **Every push** runs about 2,300 backend, 350 frontend and 200 browser tests, 28 tests of the study with powerlifters, and the browser tests once more as on an iPhone. It also builds the online demo and opens every page of it.

## How the rules are tested

A limit that is chosen after the result proves nothing, so the aim and the limit are set first. For the simulated year, the changed rules and the questions in ordinary words, the git history shows it. The limit for forecasts is weaker: it was chosen on the demo and only then tried on a real log.

| Question | Limit | Result | Decision |
| --- | --- | --- | --- |
| Can similar exercises give the first weight of a new one? | Median error of at most 15% | 38% on one real log | **Rejected.** AST leaves the choice to you |
| When may a goal show a trend? | 20 past forecasts, 10% better than two simple ones | In the demo for one of four time spans; a real log was too short | Shown only where it passes, with its past error |
| Does the program follow its own rules for a year? | No difference from the independent referee | None in 103,181 targets, but one broken promise and nine odd results | **Four rules changed** |
| Did the changes help? | 25% fewer standstills (the weight stays while strength grows), nothing else clearly worse | 17% fewer; large drops in weight from 71 to 14 | Kept, **aim missed** |
| May AST say "Declining"? | True in 70% of the weeks | 10%, and 14% with another rule | **Word removed** |
| Does the last pace go on? Tried on 8,313 [competitive powerlifters](research/openpowerlifting.md), who are **not users of AST** | At least 10% less error than "no change" | **Limit missed:** 10% to 60% more error. No other forecast met every limit either | The rule for goals stays as it is |
| Can AST answer [questions in ordinary words](research/ask-your-data.md)? Tried with simple rules and three small language models | At least 90% right, at most 3% wrong answers | **Limit missed by all four:** at best 87.5% right and 3.3% wrong | **Not built.** AST has no such feature |

**What did not work** is in the reports too. The missed aim stayed as it was written. A later review found an error by hand that the simulation could not see, because none of its people trained that way.

**A simulation does not prove that the rules are good for a person.** Its people follow a formula with invented numbers. It finds errors and odd behaviour of the program and says nothing about training.

Reports: [the simulated year](research/year-simulation.md), [the changed rules before and after](research/rules-after-simulation.md), [the first weight](docs/plans/own-plan.md#2-study-of-the-careful-start), [the forecasts](research/forecast-replay.md), [the powerlifters](research/openpowerlifting.md), [questions in ordinary words](research/ask-your-data.md).

## Limits

- **One user so far,** its author, on one Windows computer. There are no accounts and no server.
- **The demo is artificial.** It is made with one of the formulas that AST uses, so estimates fit it better than real training.
- **The online demo saves nothing.** It shows answers that were prepared for one day, 2026-12-16. To enter something, [install AST](#try-it).
- **Many numbers are judgement,** for example how much a muscle counts as "secondary" or when a week is "high". [SOURCES](docs/SOURCES.md) says which have a study behind them and which have none.
- It is an alpha version, and no medical or coaching advice.

## Try it

To look around only, [the demo in your browser](https://jamurica.github.io/adaptive-strength-tracker/) is enough. To enter workouts, install AST.

You need Windows, [Git](https://git-scm.com/downloads/win), [Python 3.13](https://www.python.org/downloads/) and [Node.js 24](https://nodejs.org). In PowerShell:

```powershell
git clone https://github.com/jamurica/adaptive-strength-tracker.git
cd adaptive-strength-tracker
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe scripts\seed_demo.py --end-date (Get-Date -Format yyyy-MM-dd)
$env:AST_DATABASE_URL = 'sqlite:///./.ast-local/ast-demo.sqlite3'
powershell -ExecutionPolicy Bypass -File scripts\start.ps1
```

The last command opens the tracker with five months of synthetic training. Ctrl+C stops it. To start the demo again, open PowerShell in that folder and run the last two lines. For your own training, see [Set up AST](docs/SETUP.md).

## Screenshots

| | |
| --- | --- |
| [![Chart of a goal with three lines and the past forecast error](docs/images/goal-chart-desktop.png)](docs/images/goal-desktop.png)<br>**A goal:** no change, recent pace, required pace, and how wrong such forecasts were | [![Chart of the best weight and two estimates per workout](docs/images/strength-chart-only-desktop.png)](docs/images/strength-chart-desktop.png)<br>**Strength:** the measured weight beside two estimates |
| [![Pasted notes with one uncertain and one unknown name](docs/images/notebook-import-top-desktop.png)](docs/images/notebook-import-desktop.png)<br>**Notes:** pasted pages, with names to confirm before saving | [![Front and back of a body, colored by weekly sets](docs/images/muscle-map-desktop.png)](docs/images/muscle-map-desktop.png)<br>**Muscle map:** weekly sets for 16 regions |

[Every page in a picture](docs/TOUR.md)

## How it was made

The code was written with Claude Code, and the rules were worked out with Claude. The author set the scope, made the decisions and answers for them.

AST is open source under the [MIT License](LICENSE).

## Read more

[Documentation, for 5, 15 or 60 minutes](docs/README.md) · [User guide](docs/USER_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md) · [Methodology](docs/METHODOLOGY.md) · [Decisions](docs/DECISIONS.md) · [Changes](CHANGELOG.md) · [Upgrade](docs/UPGRADE.md) · [Backups](docs/BACKUP.md)
