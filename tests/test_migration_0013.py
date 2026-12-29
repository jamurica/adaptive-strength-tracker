"""Migration 0013: the table of the cardio entries.

No existing row may change, and the downgrade must restore the schema and every row.
"""

import logging

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import structure
from test_migration_0003 import full_snapshot, later_names
from test_migration_0006 import run, v04_database
from test_migration_0007 import v05a_database
from test_migration_0010 import fill
from test_migration_0012 import add_week

__all__ = ["v04_database", "v05a_database"]

BEFORE, REVISION, TABLE = "0012_lighter_weeks", "0013_cardio", "cardio_entries"


@pytest.fixture
def database(v05a_database: tuple[Config, Engine]) -> tuple[Config, Engine]:
    """At 0012, with a history, a plan and a lighter week."""
    config, engine = v05a_database
    command.upgrade(config, "0010_own_plans")
    fill(engine)
    command.upgrade(config, BEFORE)
    add_week(engine, "week-1", "2026-12-07", "2026-12-13")
    return config, engine


def add_cardio(engine: Engine, name: str, **values: object) -> None:
    row = {"kind": "pool", "duration_s": 1500, "distance_m": 600} | values
    run(
        engine,
        f"INSERT INTO {TABLE} "
        "(id, user_id, performed_on, kind, duration_s, distance_m, created_at, updated_at) VALUES "
        "(:name, (SELECT id FROM users LIMIT 1), '2026-12-01', :kind, :duration_s, :distance_m, "
        "'2026-12-01', '2026-12-01')",
        name=name,
        **row,
    )


def test_upgrade_adds_an_empty_table_and_downgrade_restores_every_row(
    database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = database
    original, before = full_snapshot(engine), structure(engine)
    command.upgrade(config, REVISION)
    upgraded = full_snapshot(engine)
    assert upgraded.pop(TABLE) == []
    assert upgraded == original
    # The models match the newest migration.
    assert later_names(engine) == set()
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, BEFORE)
    assert "Downgrade" not in caplog.text
    assert (full_snapshot(engine), structure(engine)) == (original, before)

    command.upgrade(config, REVISION)
    add_cardio(engine, "swim")
    add_cardio(engine, "ride", kind="bike", distance_m=None)
    command.downgrade(config, BEFORE)
    assert "drops 2 cardio entries" in caplog.text
    # Every workout is still there, and coming back finds no entry.
    assert (full_snapshot(engine), structure(engine)) == (original, before)
    command.upgrade(config, "head")
    assert full_snapshot(engine)[TABLE] == []


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"kind": "chess"}, "kind"),
        ({"duration_s": 0}, "duration"),
        ({"duration_s": 86_401}, "duration"),
        ({"distance_m": 0}, "distance"),
        ({"distance_m": 1_000_001}, "distance"),
        ({"duration_s": None, "distance_m": None}, "recorded"),
    ],
)
def test_the_database_refuses_what_the_form_refuses(
    database: tuple[Config, Engine], values: dict, constraint: str
) -> None:
    config, engine = database
    command.upgrade(config, REVISION)
    with pytest.raises(IntegrityError, match=f"ck_cardio_entries_{constraint}"):
        add_cardio(engine, "entry", **values)
