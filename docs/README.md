# Documentation

What to read, by the time you have. AST is a strength-training log that works out the next workout and says why. Two words come up everywhere: **RIR** is "repetitions in reserve", how many more repetitions were possible, and **e1RM** is the estimated heaviest weight for one repetition.

## 5 minutes: what it is

1. The [README](../README.md): what AST does, how it is built, how its rules are tested, and its limits.
2. [The demo in your browser](https://jamurica.github.io/adaptive-strength-tracker/): the real pages with artificial data. It saves nothing.
3. [A tour in pictures](TOUR.md): every page with synthetic data.

## 15 minutes: how the rules were tested

1. [The changed rules, before and after](../research/rules-after-simulation.md): four changes, the limits that were written first, one missed aim, and an error that only a review found.
2. [The criteria](../research/rules-after-simulation-plan.md) for it, committed before the first change.
3. [The first weight of a new exercise](plans/own-plan.md#2-study-of-the-careful-start): a study that ended with "no".

## 60 minutes: how it works

1. [Architecture](ARCHITECTURE.md): the parts, what each may know about the others, and the API.
2. [Methodology](METHODOLOGY.md): every rule and formula with its limits. The core is "V0.3 adaptive progression".
3. [The simulated year](../research/year-simulation.md) and its [criteria](../research/year-simulation-plan.md): artificial people, an independent referee, and what the checks leave out.
4. [Decisions](DECISIONS.md): why things are as they are, with the alternatives that were not chosen. Read the last ten first.
5. [Sources](SOURCES.md): which numbers have a study behind them, and which are judgement.
6. In the code: [`analytics/progression.py`](../backend/ast_app/analytics/progression.py), the rules of the next weight, and [`tests/test_progression.py`](../tests/test_progression.py), their examples.

## Use it

| Document | For |
| --- | --- |
| [Set up AST](SETUP.md) | Installing it for your own training, the start script, the demo on your computer, and how the online demo is built |
| [User guide](USER_GUIDE.md) | Every task, step by step |
| [Notebook notation](NOTEBOOK_NOTATION.md) and [text of a plan](PLAN_TEXT.md) | What can be typed or pasted; every example is a test |
| [Upgrade an older version](UPGRADE.md) | The steps for each version |
| [Backups](BACKUP.md) and [data transfer](DATA_TRANSFER.md) | Copies, restoring, export and import |

## Reference

| Document | For |
| --- | --- |
| [Data dictionary](DATA_DICTIONARY.md) | Every table and column |
| [Project specification](PROJECT_SPEC.md) and [roadmap](ROADMAP.md) | The scope, the releases, and which data the next stages wait for |
| [Research](../research/README.md) | All studies and how to run them again |
| [Change history](../CHANGELOG.md) | What each version changed |

## Working documents

Notes of the work itself. They are kept for whoever continues it, and nobody has to read them to understand the project.

- [Handoff](HANDOFF.md): the current state, open issues and the next step. [Its archive](handoff-archive.md) is the unabridged history of finished stages.
- [Project status](PROJECT_STATUS.md): what was verified, when and how.
- [Plans](plans/) of single stages, and the [audit of convenience](ux-audit.md).
- [Rules for contributors](../AGENTS.md) and [how work is divided](AGENT_WORKFLOW.md).
