# Upgrade an older version

What each version needs when you already have a database. The newest is on top. What changed is in the [change history](../CHANGELOG.md).

## Upgrade a V0.5 or V0.6 database

Version 0.6.0a11 adds the preview of a plan over 8 weeks, the calendar of a year and one button for the menu on a narrow screen. It has no migration and no new dependency of the program, and no target or proposal changes. Restart both servers.

Version 0.6.0a10 adds the summary of a month and no migration. No target changes. Restart both servers.

Version 0.6.0a9 adds one migration: `0013_cardio` creates the table of the cardio entries; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0012_lighter_weeks` removes the entries and logs how many; every workout stays.

Version 0.6.0a8 changes rules and adds no migration. Some targets change: a next load that is a third heavier or more waits until it can be done, a result in the range of your plan never lowers the load, and a break in a plan is a break of the exercise ([CHANGELOG](../CHANGELOG.md)). Restart both servers.

Version 0.6.0a7 changes rules and adds no migration. Some targets change: a result above the repetition range now raises the load at least as the top of the range does ([CHANGELOG](../CHANGELOG.md)). Restart both servers.

Version 0.6.0a6 adds one migration: `0012_lighter_weeks` creates the table of your lighter weeks and adds two empty columns to your settings; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0011_plan_targets_and_hints` removes the weeks and logs how many; their workouts stay and count as ordinary ones.

Version 0.6.0a5 adds one migration: `0011_plan_targets_and_hints` adds two empty columns to the own plans, for the date of a target and for hidden hints; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0010_own_plans` removes the dates and the hidden hints and logs how many; the targets stay. It also has 61 more exercises, without a migration: `.\.venv\Scripts\python.exe -m ast_app.seed` adds them, when you want them.

Version 0.6.0a4 adds one migration: `0010_own_plans` creates the tables of your own training plans and adds two empty columns to the saved proposals; no existing row changes. Stop the API, back up the database, run `.\.venv\Scripts\python.exe -m alembic upgrade head` and restart both servers. `alembic downgrade 0009_profiles` removes the plans and logs how many; proposals made from a plan stay.

Version 0.6.0a3 adds three migrations. `0007_settings` creates the table of your own settings; no existing row changes. `0008_obliques` adds the obliques to the muscles and assigns them to two leg raises of the catalog, unless you edited their muscles. `0009_profiles` adds an empty column for the training profile; no existing row changes, and without a choice the profile is Hybrid, which works as before. Stop the API, back up the database (see [Back up your database](BACKUP.md#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head` and `.\.venv\Scripts\python.exe -m ast_app.seed`, which adds three exercises for the obliques, and restart both servers. `alembic downgrade 0006_v05a` removes the table and the obliques, and logs how many owners lose their settings and how many exercises lose the obliques you assigned yourself.

## Upgrade a V0.4 database

Versions 0.5.0a2, 0.6.0a1 and 0.6.0a2 need no migration after 0.5.0a1; restart both servers. Version 0.5.0a1 adds migration `0006_v05a`, which creates the tables for saved workout proposals and the equipment types of a gym and lets the rules versions table hold planning rules; no existing row changes. Stop the API, back up the database (see [Back up your database](BACKUP.md#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head` and `.\.venv\Scripts\python.exe -m ast_app.seed`, which adds one new catalog exercise. `alembic downgrade 0005_v04` removes the new tables and logs how many proposals, equipment types and planning rules versions it drops. Proposals are not in the CSV export; the database backup keeps them.

## Upgrade a V0.3.1 database

Version 0.4.0a1 adds migration `0005_v04`, which creates the tables for goals and saved goal forecasts and lets the rules versions table hold forecast rules; no existing row changes. Stop the API, back up the database (see [Back up your database](BACKUP.md#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head`. `alembic downgrade 0004_v031` removes the new tables and logs how many goals, saved forecasts and forecast rules versions it drops. Goals are not in the CSV export; the database backup keeps them.

## Upgrade a V0.3 database

Version 0.3.1a1 adds migration `0004_v031`, which only creates the table of personal exercise aliases (names you confirm in a notebook import); no existing row changes. Stop the API, back up the database (see [Back up your database](BACKUP.md#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head`. `alembic downgrade 0003_v03` removes the table and logs how many aliases it drops. The start script refuses to start a database that is not migrated.

To have the names of the workouts you already logged recognized in your first notebook import, remember them once:

```powershell
.\.venv\Scripts\python.exe scripts\backfill_personal_aliases.py
.\.venv\Scripts\python.exe scripts\backfill_personal_aliases.py --apply
```

The first command only lists what it would store. A name is remembered only when all your entries with that name are the same exercise. A name stored as several exercises, a name the catalog gives to another exercise, or a name already remembered for another exercise is listed for you to decide, and never stored. `--report .ast-local\aliases.txt` also writes the list to a file; the script refuses a report path inside the repository outside `.ast-local`.

## Upgrade a V0.2 database

Version 0.3.0a1 adds migration `0003_v03`, which only creates the tables for saved targets, their outcomes, repetition ranges and rules versions; no existing row changes. Stop the API, back up the database (see [Back up your database](BACKUP.md#back-up-your-database)), then run `.\.venv\Scripts\python.exe -m alembic upgrade head`. `alembic downgrade 0002_v011` removes the new tables and logs how many rows it drops.

## Upgrade a V0.1 database

Versions 0.2.0a1 to 0.2.0a3 add no migration beyond 0.1.1. Stop the API, copy the database file as a backup (or use the [backup script](BACKUP.md#back-up-your-database)), then migrate:

```powershell
Copy-Item .ast-local\ast.sqlite3 .ast-local\ast-before-0.1.1.sqlite3
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m ast_app.muscles
```

The migration moves the free-text muscle labels of V0.1 into the new muscle vocabulary. It logs every label it cannot map unambiguously, for example "Shoulders", which could mean any of three deltoid heads. Such labels are kept on the exercise, not deleted. `python -m ast_app.muscles` lists the labels that still await review. Resolve them in **Administration** by selecting the exercise, assigning vocabulary muscles and dismissing each label. Training history, loads and RIR values are unchanged.

`alembic downgrade 0001_v01` returns to the V0.1 schema. It refuses to run while any set has a half-step RIR such as 2.5, and it drops exercise discomfort values, body measurements and custom muscle weights, which V0.1 cannot store. Export body measurements to their own CSV first (see [Data transfer](DATA_TRANSFER.md)).
