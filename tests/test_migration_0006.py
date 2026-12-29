"""Migration 0006 against a database holding synthetic V0.4 data.

The migration adds the owner-scoped workout proposals and the equipment types of a gym and lets
``model_versions`` hold the planning rules. Every existing row must stay unchanged, and the
downgrade must restore the V0.4 schema exactly.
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
    LIGHTER_TABLES,
    OWN_PLAN_COLUMNS,
    OWN_PLAN_TABLES,
    SETTINGS_TABLES,
    V05A_TABLES,
    add_progression_rows,
    full_snapshot,
    later_names,
)
from test_migration_0004 import add_alias
from test_migration_0005 import INSERT_VERSION, add_goal, add_snapshot

NEW_TABLES = {name for name in V05A_TABLES if not name.startswith("ix_")}
GYM = "00000000-0000-4000-8000-00000000a001"
PROPOSAL = "00000000-0000-4000-8000-00000000b001"
VERSION = "00000000-0000-4000-8000-00000000c001"
INSERT_GYM = (
    "INSERT INTO gyms (id, user_id, name, normalized_name, created_at) VALUES "
    "(:id, :user, 'Synthetic gym', 'synthetic gym', :at)"
)
INSERT_PROPOSAL = (
    "INSERT INTO plan_proposals (id, user_id, gym_id, model_version_id, generated_on, status, "
    "exercises, sets, inputs, explanation, created_at) VALUES "
    "(:id, :user, :gym, :version, '2026-12-24', :status, 5, 3, '{}', '[]', :at)"
)
INSERT_ITEM = (
    "INSERT INTO plan_proposal_items (id, proposal_id, position, version, place, exercise_id, "
    "loading_convention, execution, sets, rep_min, rep_max, target_rir, details, reasons, "
    "substitutes, avoided) VALUES (:id, :proposal, :position, :version, 'chest', :exercise, "
    "'total', 'bilateral', 3, :low, 8, 2, '{}', '[]', '[]', 0)"
)


@pytest.fixture
def v04_database(tmp_path: Path) -> Iterator[Callable[[str], tuple[Config, Engine]]]:
    """A database at 0005_v04 with a history, a saved target, an alias, a goal and a gym."""
    engines: list[Engine] = []

    def create(name: str) -> tuple[Config, Engine]:
        settings = Settings(database_url=f"sqlite:///{(tmp_path / name).as_posix()}")
        config = alembic_config(settings)
        command.upgrade(config, "0001_v01")
        engine = make_engine(settings)
        engines.append(engine)
        insert_v01_history(engine)
        command.upgrade(config, "0005_v04")
        add_progression_rows(engine)
        add_alias(engine)
        add_goal(engine)
        add_snapshot(engine)
        run(engine, INSERT_GYM, id=GYM, user=LOCAL_USER_ID, at=CREATED)
        return config, engine

    yield create
    for engine in engines:
        engine.dispose()


def run(engine: Engine, statement: str, **values: object) -> None:
    with engine.begin() as connection:
        connection.execute(text(statement), values)


def add_proposal(engine: Engine, **changes: object) -> None:
    run(engine, INSERT_VERSION, id=VERSION, version="ast-plan-v1", kind="planning", at=CREATED)
    values = {
        "id": PROPOSAL,
        "user": LOCAL_USER_ID,
        "gym": GYM,
        "version": VERSION,
        "status": "proposed",
        "at": CREATED,
    }
    run(engine, INSERT_PROPOSAL, **values | changes)


def add_item(engine: Engine, name: str = "d001", **changes: object) -> None:
    values = {
        "id": f"00000000-0000-4000-8000-00000000{name}",
        "proposal": PROPOSAL,
        "position": 0,
        "version": 0,
        "exercise": BENCH,
        "low": 5,
    }
    run(engine, INSERT_ITEM, **values | changes)


def add_type(engine: Engine, **changes: object) -> None:
    run(
        engine,
        "INSERT INTO gym_equipment_types (gym_id, equipment_type, user_id) "
        "VALUES (:gym, :type, :user)",
        **{"gym": GYM, "type": "cable", "user": LOCAL_USER_ID} | changes,
    )


def test_upgrade_adds_empty_tables_and_downgrade_restores_v04(
    v04_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, engine = v04_database("synthetic-v04.sqlite3")
    original = full_snapshot(engine)
    v04_structure = structure(engine)
    assert original["goals"] and len(original["model_versions"]) == 2

    command.upgrade(config, "0006_v05a")
    upgraded = full_snapshot(engine)
    assert {name: rows for name, rows in upgraded.items() if name not in NEW_TABLES} == original
    assert {name: upgraded[name] for name in NEW_TABLES} == {name: [] for name in NEW_TABLES}
    tables = structure(engine)
    assert {name: tables[name] for name in v04_structure} == v04_structure
    with engine.connect() as connection:
        # The models match head, which test_migration_0010 compares; here only later ones differ.
        assert later_names(engine) == {
            *SETTINGS_TABLES,
            *OWN_PLAN_TABLES,
            *OWN_PLAN_COLUMNS,
            *LIGHTER_TABLES,
            *CARDIO_TABLES,
        }
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    add_proposal(engine)
    add_item(engine)
    add_type(engine)
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0005_v04")
    assert (
        "1 saved workout proposals, 1 equipment types of gyms and 1 planning rules versions"
        in caplog.text
    )
    assert full_snapshot(engine) == original
    assert structure(engine) == v04_structure
    assert NEW_TABLES.isdisjoint(inspect(engine).get_table_names())
    with pytest.raises(IntegrityError, match="CHECK constraint failed"):
        run(engine, INSERT_VERSION, id=VERSION, version="x", kind="planning", at=CREATED)

    command.upgrade(config, "0006_v05a")
    assert {
        name: rows for name, rows in full_snapshot(engine).items() if name not in NEW_TABLES
    } == original


def test_an_empty_downgrade_logs_nothing(
    v04_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, _engine = v04_database("synthetic-v04-empty.sqlite3")
    command.upgrade(config, "0006_v05a")
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0005_v04")
    assert "Downgrade" not in caplog.text


def test_the_new_tables_check_their_values_and_owners(
    v04_database: Callable[[str], tuple[Config, Engine]],
) -> None:
    config, engine = v04_database("synthetic-v05a-checks.sqlite3")
    command.upgrade(config, "0006_v05a")
    nobody = "00000000-0000-4000-8000-00000000dead"
    add_proposal(engine)
    add_item(engine)
    for insert, message in (
        (lambda: add_item(engine, "d002"), "UNIQUE constraint failed"),
        (lambda: add_item(engine, "d003", version=1, low=9), "items_rep_range"),
        (lambda: add_type(engine, type="spaceship"), "ck_gym_equipment_types_type"),
        (lambda: add_type(engine, user=nobody), "FOREIGN KEY"),
    ):
        with pytest.raises(IntegrityError, match=message):
            insert()
    add_item(engine, "d004", version=1)
    values = {"gym": None, "version": VERSION, "at": CREATED, "id": nobody}
    for changes, message in (
        ({"user": nobody, "status": "proposed"}, "FOREIGN KEY"),
        ({"user": LOCAL_USER_ID, "status": "trained"}, "ck_plan_proposals_status"),
    ):
        with pytest.raises(IntegrityError, match=message):
            run(engine, INSERT_PROPOSAL, **values | changes)


def test_a_deleted_proposal_or_gym_takes_its_rows(
    v04_database: Callable[[str], tuple[Config, Engine]],
) -> None:
    config, engine = v04_database("synthetic-v05a-cascade.sqlite3")
    command.upgrade(config, "0006_v05a")
    add_proposal(engine)
    add_item(engine)
    add_type(engine)
    run(engine, "DELETE FROM plan_proposals WHERE id = :id", id=PROPOSAL)
    run(engine, "DELETE FROM gyms WHERE id = :id", id=GYM)
    left = full_snapshot(engine)
    assert left["plan_proposal_items"] == left["gym_equipment_types"] == []
