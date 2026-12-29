"""Migration 0005 against a database holding synthetic V0.3.1 data.

The migration adds the owner-scoped goals and their saved forecasts and lets ``model_versions``
hold the forecast rules. Every existing row must stay unchanged, and the downgrade must restore the
V0.3.1 schema exactly.
"""

import logging
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import LOCAL_USER_ID
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import BENCH, CREATED, alembic_config, insert_v01_history, structure
from test_migration_0003 import (
    CARDIO_TABLES,
    LATER_TABLES,
    LIGHTER_TABLES,
    OWN_PLAN_TABLES,
    SETTINGS_TABLES,
    V05A_TABLES,
    add_progression_rows,
    full_snapshot,
    later_names,
)
from test_migration_0004 import add_alias

NEW_TABLES = {"goals", "goal_forecast_snapshots"}
GOAL = "00000000-0000-4000-8000-00000000g001"
INSERT_GOAL = (
    "INSERT INTO goals (id, user_id, exercise_id, equipment_id, loading_convention, execution, "
    "goal_type, target_load_kg, target_repetitions, deadline, priority, "
    "planned_sessions_per_week, status, notes, updated_at, revision, created_at) VALUES "
    "(:id, :user, :exercise, NULL, 'total', 'bilateral', 'load_for_reps', 110, 1, "
    "'2027-03-01', :priority, NULL, 'active', 'Synthetic goal', :at, 1, :at)"
)
INSERT_VERSION = (
    "INSERT INTO model_versions (id, version, kind, config, config_hash, created_at) VALUES "
    "(:id, :version, :kind, '{}', 'hash', :at)"
)
INSERT_SNAPSHOT = (
    "INSERT INTO goal_forecast_snapshots (id, goal_id, model_version_id, generated_on, snapshot, "
    "created_at) VALUES (:id, :goal, :version, '2026-12-01', '{}', :at)"
)
FORECAST_VERSION = "00000000-0000-4000-8000-00000000f001"


@pytest.fixture
def v031_database(tmp_path: Path) -> Iterator[Callable[[str], tuple[Config, Engine]]]:
    """A database at 0004_v031 with synthetic history, a saved target and a personal alias."""
    engines: list[Engine] = []

    def create(name: str) -> tuple[Config, Engine]:
        settings = Settings(database_url=f"sqlite:///{(tmp_path / name).as_posix()}")
        config = alembic_config(settings)
        command.upgrade(config, "0001_v01")
        engine = make_engine(settings)
        engines.append(engine)
        insert_v01_history(engine)
        command.upgrade(config, "0004_v031")
        add_progression_rows(engine)
        add_alias(engine)
        return config, engine

    yield create
    for engine in engines:
        engine.dispose()


def add_goal(engine: Engine, *, priority: int = 2, user: str = LOCAL_USER_ID) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(INSERT_GOAL),
            {"id": GOAL, "user": user, "exercise": BENCH, "priority": priority, "at": CREATED},
        )


def add_snapshot(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(INSERT_VERSION),
            {
                "id": FORECAST_VERSION,
                "version": "ast-forecast-v1",
                "kind": "forecast",
                "at": CREATED,
            },
        )
        connection.execute(
            text(INSERT_SNAPSHOT),
            {
                "id": "00000000-0000-4000-8000-00000000s001",
                "goal": GOAL,
                "version": FORECAST_VERSION,
                "at": CREATED,
            },
        )


def test_upgrade_adds_empty_tables_and_downgrade_restores_v031(
    v031_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, engine = v031_database("synthetic-v031.sqlite3")
    original = full_snapshot(engine)
    v031_structure = structure(engine)
    assert original["model_versions"] and original["recommendations"]

    command.upgrade(config, "0005_v04")
    upgraded = full_snapshot(engine)
    assert {name: rows for name, rows in upgraded.items() if name not in NEW_TABLES} == original
    assert {name: upgraded[name] for name in NEW_TABLES} == {name: [] for name in NEW_TABLES}
    tables = structure(engine)
    assert {name: tables[name] for name in v031_structure} == v031_structure
    assert {
        "ck_goals_goal_type",
        "ck_goals_target_repetitions",
        "ck_goals_priority",
        "index:ix_goals_owner",
        "index:ix_goals_exercise_id",
    } <= tables["goals"]
    assert "index:ix_goal_forecast_snapshots_goal" in tables["goal_forecast_snapshots"]
    with engine.connect() as connection:
        # The models match head, which test_migration_0010 compares; here only later ones differ.
        assert later_names(engine) == {
            *V05A_TABLES,
            *SETTINGS_TABLES,
            *OWN_PLAN_TABLES,
            *LIGHTER_TABLES,
            *CARDIO_TABLES,
        }
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []
    later = set(LATER_TABLES) - {
        *V05A_TABLES,
        *SETTINGS_TABLES,
        *OWN_PLAN_TABLES,
        *LIGHTER_TABLES,
        *CARDIO_TABLES,
    }
    assert {name for name in later if not name.startswith("ix_")} == NEW_TABLES

    add_goal(engine)
    add_snapshot(engine)
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0004_v031")
    assert "1 goals, 1 saved goal forecasts and 1 forecast rules versions" in caplog.text
    assert full_snapshot(engine) == original
    assert structure(engine) == v031_structure
    assert NEW_TABLES.isdisjoint(inspect(engine).get_table_names())
    with (
        pytest.raises(IntegrityError, match="CHECK constraint failed"),
        engine.begin() as connection,
    ):
        connection.execute(
            text(INSERT_VERSION),
            {
                "id": FORECAST_VERSION,
                "version": "ast-forecast-v1",
                "kind": "forecast",
                "at": CREATED,
            },
        )

    command.upgrade(config, "0005_v04")
    assert {
        name: rows for name, rows in full_snapshot(engine).items() if name not in NEW_TABLES
    } == original


def test_an_empty_downgrade_logs_nothing(
    v031_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, _engine = v031_database("synthetic-v031-empty.sqlite3")
    command.upgrade(config, "0005_v04")
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0004_v031")
    assert "goals" not in caplog.text


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"priority": 4}, "CHECK constraint failed: ck_goals_priority"),
        ({"user": "00000000-0000-4000-8000-00000000dead"}, "FOREIGN KEY"),
    ],
)
def test_goals_have_a_valid_priority_and_an_existing_owner(
    v031_database: Callable[[str], tuple[Config, Engine]], values: dict, constraint: str
) -> None:
    config, engine = v031_database("synthetic-v04-checks.sqlite3")
    command.upgrade(config, "0005_v04")
    with pytest.raises(IntegrityError, match=constraint):
        add_goal(engine, **values)


def test_a_deleted_goal_takes_its_saved_forecasts_and_kinds_are_checked(
    v031_database: Callable[[str], tuple[Config, Engine]],
) -> None:
    config, engine = v031_database("synthetic-v04-cascade.sqlite3")
    command.upgrade(config, "0005_v04")
    add_goal(engine)
    add_snapshot(engine)
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM goals WHERE id = :id"), {"id": GOAL})
        assert (
            connection.execute(text("SELECT count(*) FROM goal_forecast_snapshots")).scalar() == 0
        )
    with (
        pytest.raises(IntegrityError, match="ck_model_versions_kind"),
        engine.begin() as connection,
    ):
        connection.execute(
            text(INSERT_VERSION),
            {
                "id": "00000000-0000-4000-8000-00000000f002",
                "version": "x",
                "kind": "other",
                "at": CREATED,
            },
        )
