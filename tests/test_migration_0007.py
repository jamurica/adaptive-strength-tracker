"""Migration 0007 against a database holding synthetic data of every table before it.

The migration adds the owner's settings. Every existing row must stay unchanged, and the downgrade
must restore the schema exactly.
"""

import logging
from collections.abc import Callable

import pytest
from alembic import command
from alembic.config import Config
from ast_app.models import LOCAL_USER_ID
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import CREATED, structure
from test_migration_0003 import (
    CARDIO_TABLES,
    LIGHTER_COLUMNS,
    LIGHTER_TABLES,
    OWN_PLAN_COLUMNS,
    OWN_PLAN_TABLES,
    full_snapshot,
    later_names,
)
from test_migration_0006 import add_item, add_proposal, add_type, run, v04_database

__all__ = ["v04_database"]
TABLE = "user_settings"
COLUMNS = (
    "muscle_map_moderate_from",
    "muscle_map_high_above",
    "body_mass_max_age_days",
    "default_exercises",
    "default_sets",
)


def add_settings(engine: Engine, user: str = LOCAL_USER_ID, **values: object) -> None:
    run(
        engine,
        f"INSERT INTO user_settings (user_id, {', '.join(COLUMNS)}, updated_at, created_at) "
        f"VALUES (:user, {', '.join(f':{name}' for name in COLUMNS)}, :at, :at)",
        user=user,
        at=CREATED,
        **dict.fromkeys(COLUMNS) | values,
    )


@pytest.fixture
def v05a_database(
    v04_database: Callable[[str], tuple[Config, Engine]],
) -> tuple[Config, Engine]:
    config, engine = v04_database("synthetic-v05a.sqlite3")
    command.upgrade(config, "0006_v05a")
    add_proposal(engine)
    add_item(engine)
    add_type(engine)
    return config, engine


def test_upgrade_adds_an_empty_table_and_downgrade_restores_v05a(
    v05a_database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = v05a_database
    original, before = full_snapshot(engine), structure(engine)

    command.upgrade(config, "0007_settings")
    upgraded = full_snapshot(engine)
    assert upgraded.pop(TABLE) == []
    assert upgraded == original
    tables = structure(engine)
    assert {name: tables[name] for name in before} == before
    with engine.connect() as connection:
        # The models match head, which test_migration_0010 compares; here only later ones differ.
        assert later_names(engine) == {
            "user_settings.training_profile",
            *OWN_PLAN_TABLES,
            *OWN_PLAN_COLUMNS,
            *LIGHTER_TABLES,
            *CARDIO_TABLES,
            *LIGHTER_COLUMNS,
        }
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0006_v05a")
    assert "Downgrade" not in caplog.text
    command.upgrade(config, "0007_settings")
    add_settings(engine, default_sets=4)
    command.downgrade(config, "0006_v05a")
    assert "drops the settings of 1 owners" in caplog.text
    assert (full_snapshot(engine), structure(engine)) == (original, before)
    assert TABLE not in inspect(engine).get_table_names()


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"muscle_map_moderate_from": 5}, "ck_user_settings_map_pair"),
        (
            {"muscle_map_moderate_from": 9, "muscle_map_high_above": 8},
            "ck_user_settings_map_limits",
        ),
        (
            {"muscle_map_moderate_from": 0, "muscle_map_high_above": 8},
            "ck_user_settings_map_limits",
        ),
        ({"body_mass_max_age_days": 366}, "ck_user_settings_body_mass_age"),
        ({"default_exercises": 11}, "ck_user_settings_exercises"),
        ({"default_sets": 0}, "ck_user_settings_sets"),
        ({"user": "00000000-0000-4000-8000-00000000dead"}, "FOREIGN KEY"),
    ],
)
def test_the_database_checks_the_values_and_the_owner(
    v05a_database: tuple[Config, Engine], values: dict[str, object], constraint: str
) -> None:
    config, engine = v05a_database
    command.upgrade(config, "0007_settings")
    with pytest.raises(IntegrityError, match=constraint):
        add_settings(engine, **values)
    add_settings(engine)
    with pytest.raises(IntegrityError, match="UNIQUE"):
        add_settings(engine)
