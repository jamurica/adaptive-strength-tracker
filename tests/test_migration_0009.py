"""Migration 0009: the training profile in the settings of an owner.

No existing row may change, and the downgrade must restore the schema and every row.
"""

import logging

import pytest
from alembic import command
from alembic.config import Config
from ast_app.domain import ProfileName
from ast_app.models import LOCAL_USER_ID
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import structure
from test_migration_0003 import (
    CARDIO_TABLES,
    LIGHTER_COLUMNS,
    LIGHTER_TABLES,
    OWN_PLAN_COLUMNS,
    OWN_PLAN_TABLES,
    full_snapshot,
    later_names,
)
from test_migration_0006 import run, v04_database
from test_migration_0007 import add_settings, v05a_database

__all__ = ["v04_database", "v05a_database"]


def choose(engine: Engine, name: str | None) -> None:
    run(engine, "UPDATE user_settings SET training_profile = :name", name=name)


def columns(engine: Engine) -> list[str]:
    with engine.connect() as connection:
        rows = connection.execute(text("PRAGMA table_info(user_settings)")).all()
    return [row[1] for row in rows]


def test_upgrade_adds_an_empty_choice_and_downgrade_restores_the_table(
    v05a_database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = v05a_database
    command.upgrade(config, "0008_obliques")
    add_settings(engine, default_sets=4, muscle_map_moderate_from=3.5, muscle_map_high_above=9)
    original, before, old = full_snapshot(engine), structure(engine), columns(engine)

    command.upgrade(config, "0009_profiles")
    assert columns(engine) == [*old, "training_profile"]
    upgraded = full_snapshot(engine)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT training_profile FROM user_settings")).all() == [
            (None,)
        ]
        # The models match head, which test_migration_0010 compares; here only later ones differ.
        assert later_names(engine) == {
            *OWN_PLAN_TABLES,
            *OWN_PLAN_COLUMNS,
            *LIGHTER_TABLES,
            *CARDIO_TABLES,
            *LIGHTER_COLUMNS,
        }
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []
    assert {k: v for k, v in upgraded.items() if k != "user_settings"} == {
        k: v for k, v in original.items() if k != "user_settings"
    }
    tables = structure(engine)
    added = {"ck_user_settings_profile"}
    assert tables == before | {"user_settings": before["user_settings"] | added}

    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0008_obliques")
    assert "Downgrade" not in caplog.text
    assert (full_snapshot(engine), structure(engine), columns(engine)) == (original, before, old)
    command.upgrade(config, "0009_profiles")
    choose(engine, "strength")
    command.downgrade(config, "0008_obliques")
    assert "drops the training profile of 1 owners" in caplog.text
    assert (full_snapshot(engine), structure(engine), columns(engine)) == (original, before, old)


def test_the_database_knows_the_names_of_the_profiles(
    v05a_database: tuple[Config, Engine],
) -> None:
    config, engine = v05a_database
    command.upgrade(config, "0009_profiles")
    add_settings(engine, LOCAL_USER_ID)
    for name in (*ProfileName, None):
        choose(engine, name)
    for wrong in ("bulk", "", "Strength"):
        with pytest.raises(IntegrityError, match="ck_user_settings_profile"):
            choose(engine, wrong)
    # The older limits are still checked after the table was made again.
    for column, value in {"default_sets": 7, "muscle_map_high_above": 5}.items():
        with pytest.raises(IntegrityError, match="ck_user_settings"):
            run(engine, f"UPDATE user_settings SET {column} = :value", value=value)
