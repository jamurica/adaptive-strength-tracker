"""Migration 0010: the own training plans.

No existing row may change, and the downgrade must restore the schema and every row.
"""

import json
import logging
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from ast_app.domain import LoadingConvention, PlanMuscle
from ast_app.models import LOCAL_USER_ID, Base
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import BENCH, CREATED, structure
from test_migration_0003 import (
    CARDIO_TABLES,
    LIGHTER_COLUMNS,
    LIGHTER_TABLES,
    OWN_PLAN_TABLES,
    TARGET_COLUMNS,
    full_snapshot,
    later_names,
)
from test_migration_0006 import PROPOSAL, run, v04_database
from test_migration_0007 import add_settings, v05a_database

__all__ = ["v04_database", "v05a_database"]

NEW_TABLES = {name for name in OWN_PLAN_TABLES if not name.startswith(("ix_", "uq_"))}
PLAN = "00000000-0000-4000-8000-0000000e0001"
REVISION = "00000000-0000-4000-8000-0000000e0002"
MODULE = "00000000-0000-4000-8000-0000000e0003"
NOBODY = "00000000-0000-4000-8000-00000000dead"


def insert(engine: Engine, table: str, **values: object) -> None:
    run(
        engine,
        f"INSERT INTO {table} ({', '.join(values)}) "
        f"VALUES ({', '.join(f':{name}' for name in values)})",
        **values,
    )


def add_plan(engine: Engine, name: str = "0001", **changes: object) -> None:
    values = {
        "id": PLAN[:-4] + name,
        "user_id": LOCAL_USER_ID,
        "name": "Synthetic plan",
        "activated_at": CREATED,
        "created_at": CREATED,
    }
    insert(engine, "training_plans", **values | changes)


def add_revision(engine: Engine, **changes: object) -> None:
    values = {
        "id": REVISION,
        "plan_id": PLAN,
        "number": 1,
        "places": json.dumps(["A"]),
        "known_workouts": "[]",
        "created_at": CREATED,
    }
    insert(engine, "training_plan_revisions", **values | changes)


def add_module(engine: Engine, **changes: object) -> None:
    values = {"id": MODULE, "revision_id": REVISION, "position": 0, "label": "A"}
    insert(engine, "training_plan_modules", **values | changes)


def add_line(engine: Engine, number: int, **values: object) -> None:
    insert(
        engine,
        "training_plan_items",
        **{"id": f"{PLAN[:-4]}f{number:03}", "module_id": MODULE, "position": number} | values,
    )


def add_mark(engine: Engine, **changes: object) -> None:
    with engine.connect() as connection:
        workout = connection.execute(text("SELECT id FROM workouts ORDER BY id")).scalars().first()
    values = {"plan_id": PLAN, "workout_id": workout, "updated_at": CREATED, "created_at": CREATED}
    insert(engine, "plan_workout_marks", **values | changes)


def fill(engine: Engine) -> None:
    add_plan(engine)
    add_revision(engine)
    add_module(engine)
    add_line(engine, 0, exercise_id=BENCH, sets=4, rep_min=5, rep_max=8)
    add_line(engine, 1, muscle="shoulders")
    add_mark(engine, module="A")


def test_upgrade_adds_empty_tables_and_downgrade_restores_every_row(
    v05a_database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = v05a_database
    command.upgrade(config, "0009_profiles")
    add_settings(engine, default_sets=4)
    original, before = full_snapshot(engine), structure(engine)

    command.upgrade(config, "0010_own_plans")
    upgraded = full_snapshot(engine)
    assert {name: upgraded.pop(name) for name in NEW_TABLES} == {name: [] for name in NEW_TABLES}
    # The proposals got two empty columns, and nothing else changed.
    [proposal] = upgraded.pop("plan_proposals")
    [earlier] = original["plan_proposals"]
    assert set(proposal) - set(earlier) <= {None, "null"} and len(proposal) == len(earlier) + 4
    assert upgraded == {name: rows for name, rows in original.items() if name != "plan_proposals"}
    tables = structure(engine)
    assert {name: tables[name] for name in before if name != "plan_proposals"} == {
        name: names for name, names in before.items() if name != "plan_proposals"
    }
    assert tables["plan_proposals"] - before["plan_proposals"] == {
        "fk_plan_proposals_plan_revision",
        "index:ix_plan_proposals_plan_revision_id",
    }
    assert before["plan_proposals"] <= tables["plan_proposals"]
    # Only what later ones add is missing. test_migration_0013 compares the models with head.
    assert later_names(engine) == {
        *TARGET_COLUMNS,
        *LIGHTER_TABLES,
        *LIGHTER_COLUMNS,
        *CARDIO_TABLES,
    }
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0009_profiles")
    assert "Downgrade" not in caplog.text
    assert (full_snapshot(engine), structure(engine)) == (original, before)

    command.upgrade(config, "0010_own_plans")
    fill(engine)
    run(
        engine,
        "UPDATE plan_proposals SET plan_revision_id = :id, plan_module = 'A'",
        id=REVISION,
    )
    command.downgrade(config, "0009_profiles")
    assert "1 own training plans with 1 revisions and 1 corrected workouts" in caplog.text
    # The proposal made from the plan stays as an ordinary one, with its items.
    assert (full_snapshot(engine), structure(engine)) == (original, before)
    assert NEW_TABLES.isdisjoint(inspect(engine).get_table_names())
    command.upgrade(config, "head")
    assert full_snapshot(engine)["training_plans"] == []


def test_the_tables_check_their_values_and_owners(
    v05a_database: tuple[Config, Engine],
) -> None:
    config, engine = v05a_database
    command.upgrade(config, "0010_own_plans")
    fill(engine)
    wrong = (
        # One plan of an owner is on. Any number can be off.
        (lambda: add_plan(engine, "0009"), "UNIQUE constraint failed"),
        (lambda: add_plan(engine, "0009", user_id=NOBODY), "FOREIGN KEY"),
        (lambda: add_revision(engine, id=NOBODY), "UNIQUE constraint failed"),
        (lambda: add_revision(engine, id=NOBODY, number=0), "revisions_number"),
        (lambda: add_revision(engine, id=NOBODY, number=2, plan_id=NOBODY), "FOREIGN KEY"),
        (lambda: add_module(engine, id=NOBODY, position=1), "UNIQUE constraint failed"),
        (lambda: add_module(engine, id=NOBODY, label="B"), "UNIQUE constraint failed"),
        (lambda: add_line(engine, 2), "items_what"),
        (lambda: add_line(engine, 2, exercise_id=BENCH, muscle="chest"), "items_what"),
        (lambda: add_line(engine, 2, muscle="wings"), "items_muscle"),
        (lambda: add_line(engine, 2, muscle="chest", sets=0), "items_sets"),
        (lambda: add_line(engine, 2, muscle="chest", sets=80), "items_sets"),
        (lambda: add_line(engine, 2, muscle="chest", rep_min=5), "items_rep_pair"),
        (lambda: add_line(engine, 2, muscle="chest", rep_min=8, rep_max=8), "items_rep_range"),
        (lambda: add_line(engine, 2, exercise_id=BENCH, start_load_kg=20), "load_convention"),
        (lambda: add_line(engine, 2, exercise_id=BENCH, loading_convention="total"), "load_conv"),
        (
            lambda: add_line(
                engine, 2, muscle="chest", target_load_kg=20, loading_convention="total"
            ),
            "load_convention",
        ),
        (
            lambda: add_line(
                engine, 2, exercise_id=BENCH, start_load_kg=1001, loading_convention="total"
            ),
            "items_loads",
        ),
        (lambda: add_mark(engine), "UNIQUE constraint failed"),
        (lambda: add_mark(engine, workout_id=NOBODY), "FOREIGN KEY"),
    )
    for attempt, message in wrong:
        with pytest.raises(IntegrityError, match=message):
            attempt()
    add_plan(engine, "0009", activated_at=None)
    add_plan(engine, "0010", activated_at=None)
    for number, muscle in enumerate(PlanMuscle, start=2):
        add_line(engine, number, muscle=muscle)
    for number, convention in enumerate(LoadingConvention, start=50):
        add_line(
            engine, number, exercise_id=BENCH, target_load_kg=20, loading_convention=convention
        )


def test_a_deleted_plan_or_workout_takes_its_rows_and_leaves_the_proposal(
    v05a_database: tuple[Config, Engine],
) -> None:
    config, engine = v05a_database
    command.upgrade(config, "0010_own_plans")
    fill(engine)
    run(engine, "UPDATE plan_proposals SET plan_revision_id = :id, plan_module = 'A'", id=REVISION)
    run(engine, "DELETE FROM workouts")
    assert full_snapshot(engine)["plan_workout_marks"] == []
    run(engine, "DELETE FROM training_plans")
    left = full_snapshot(engine)
    assert all(left[name] == [] for name in NEW_TABLES)
    assert len(left["plan_proposals"]) == len(left["plan_proposal_items"]) == 1
    with engine.connect() as connection:
        found = connection.execute(
            text("SELECT id, plan_revision_id, plan_module FROM plan_proposals")
        ).one()
    assert tuple(found) == (PROPOSAL, None, "A")


def test_the_migration_lists_the_muscles_and_conventions_of_the_program() -> None:
    names = {item.name for item in Base.metadata.tables["training_plan_items"].constraints}
    assert "ck_training_plan_items_muscle" in names
    source = (
        Path(__file__).resolve().parents[1] / "backend/migrations/versions/0010_own_plans.py"
    ).read_text(encoding="utf-8")
    values = (*PlanMuscle, *LoadingConvention)
    assert all(f'"{value}"' in source for value in values)
