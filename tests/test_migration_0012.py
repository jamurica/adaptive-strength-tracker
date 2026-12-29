"""Migration 0012: the lighter weeks and their shares in the settings.

No existing row may change, and the downgrade must restore the schema and every row.
"""

import logging

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import structure
from test_migration_0003 import CARDIO_TABLES, full_snapshot, later_names
from test_migration_0006 import run, v04_database
from test_migration_0007 import v05a_database
from test_migration_0010 import fill

__all__ = ["v04_database", "v05a_database"]

BEFORE, REVISION = "0011_plan_targets_and_hints", "0012_lighter_weeks"
WEEKS, SETTINGS = "lighter_weeks", "user_settings"
OWNER = "SELECT id FROM users LIMIT 1"


@pytest.fixture
def database(v05a_database: tuple[Config, Engine]) -> tuple[Config, Engine]:
    """At 0011, with a history, a plan and settings of the owner."""
    config, engine = v05a_database
    command.upgrade(config, "0010_own_plans")
    fill(engine)
    command.upgrade(config, BEFORE)
    run(
        engine,
        f"INSERT INTO {SETTINGS} (user_id, default_sets, created_at, updated_at) "
        f"SELECT id, 4, '2026-12-01', '2026-12-01' FROM users LIMIT 1",
    )
    return config, engine


def add_week(engine: Engine, name: str, first: str, last: str) -> None:
    run(
        engine,
        f"INSERT INTO {WEEKS} (id, user_id, starts_on, ends_on, created_at) "
        f"VALUES (:name, ({OWNER}), :first, :last, '2026-12-01')",
        name=name,
        first=first,
        last=last,
    )


def test_upgrade_adds_an_empty_table_and_downgrade_restores_every_row(
    database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = database
    original, before = full_snapshot(engine), structure(engine)
    command.upgrade(config, REVISION)
    upgraded = full_snapshot(engine)
    assert upgraded.pop(WEEKS) == []
    [settings], [earlier] = upgraded.pop(SETTINGS), original[SETTINGS]
    assert len(settings) == len(earlier) + 4
    assert set(settings) - set(earlier) <= {None, "null"}
    assert upgraded == {name: rows for name, rows in original.items() if name != SETTINGS}
    # Only what 0013 adds is missing.
    assert later_names(engine) == set(CARDIO_TABLES)
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, BEFORE)
    assert "Downgrade" not in caplog.text
    assert (full_snapshot(engine), structure(engine)) == (original, before)

    command.upgrade(config, REVISION)
    add_week(engine, "week-1", "2026-12-07", "2026-12-13")
    add_week(engine, "week-2", "2026-12-14", "2026-12-14")
    run(engine, f"UPDATE {SETTINGS} SET lighter_load_percent = 85")
    command.downgrade(config, BEFORE)
    assert "drops 2 lighter weeks" in caplog.text
    assert "drops the own shares of a lighter week of 1 owners" in caplog.text
    # Every workout is still there, and coming back finds no week.
    assert (full_snapshot(engine), structure(engine)) == (original, before)
    command.upgrade(config, "head")
    assert full_snapshot(engine)[WEEKS] == []


@pytest.mark.parametrize(
    ("first", "last", "message"),
    [
        ("2026-12-07", "2026-12-06", "ck_lighter_weeks_days"),
        ("2026-12-07", "2026-12-14", "ck_lighter_weeks_days"),
        ("2026-12-21", "2026-12-22", "UNIQUE constraint failed"),
    ],
)
def test_a_week_has_one_to_seven_days_and_its_own_first_day(
    database: tuple[Config, Engine], first: str, last: str, message: str
) -> None:
    config, engine = database
    command.upgrade(config, REVISION)
    add_week(engine, "week-1", "2026-12-21", "2026-12-27")
    with pytest.raises(IntegrityError, match=message):
        add_week(engine, "week-2", first, last)


@pytest.mark.parametrize(
    ("column", "value"),
    [
        ("lighter_load_percent", 49),
        ("lighter_load_percent", 96),
        ("lighter_sets_percent", 29),
        ("lighter_sets_percent", 81),
    ],
)
def test_the_shares_have_limits(database: tuple[Config, Engine], column: str, value: int) -> None:
    config, engine = database
    command.upgrade(config, REVISION)
    with pytest.raises(IntegrityError, match="ck_user_settings_lighter"):
        run(engine, f"UPDATE {SETTINGS} SET {column} = {value}")
