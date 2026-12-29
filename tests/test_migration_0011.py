"""Migration 0011: the date of a target load and the hidden hints of a plan.

No existing row may change, and the downgrade must restore the schema and every row.
"""

import json
import logging

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import BENCH, structure
from test_migration_0003 import (
    CARDIO_TABLES,
    LIGHTER_COLUMNS,
    LIGHTER_TABLES,
    full_snapshot,
    later_names,
)
from test_migration_0006 import run, v04_database
from test_migration_0007 import v05a_database
from test_migration_0010 import add_line, fill

__all__ = ["v04_database", "v05a_database"]

ITEMS, REVISIONS = "training_plan_items", "training_plan_revisions"


@pytest.fixture
def plan_database(v05a_database: tuple[Config, Engine]) -> tuple[Config, Engine]:
    """At 0010, with a plan that has a line with a target and lines without."""
    config, engine = v05a_database
    command.upgrade(config, "0010_own_plans")
    fill(engine)
    add_line(engine, 2, exercise_id=BENCH, target_load_kg=100, loading_convention="total")
    return config, engine


def test_upgrade_adds_two_empty_columns_and_downgrade_restores_every_row(
    plan_database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = plan_database
    original, before = full_snapshot(engine), structure(engine)
    command.upgrade(config, "0011_plan_targets_and_hints")
    upgraded = full_snapshot(engine)
    for table, count in ((ITEMS, 3), (REVISIONS, 1)):
        rows, earlier = upgraded.pop(table), original[table]
        assert len(rows) == len(earlier) == count
        for now, then in zip(rows, earlier, strict=True):
            assert len(now) == len(then) + 2 and set(now) - set(then) <= {None, "null"}
    assert upgraded == {
        name: rows for name, rows in original.items() if name not in (ITEMS, REVISIONS)
    }
    # Only what later ones add is missing.
    assert later_names(engine) == {*LIGHTER_TABLES, *LIGHTER_COLUMNS, *CARDIO_TABLES}
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0010_own_plans")
    assert "Downgrade" not in caplog.text
    assert (full_snapshot(engine), structure(engine)) == (original, before)

    command.upgrade(config, "0011_plan_targets_and_hints")
    run(engine, f"UPDATE {ITEMS} SET target_by = '2027-03-31' WHERE target_load_kg IS NOT NULL")
    hidden = json.dumps([{"muscle": "calves"}])
    run(engine, f"UPDATE {REVISIONS} SET hidden_hints = :hidden", hidden=hidden)
    command.downgrade(config, "0010_own_plans")
    assert "drops the dates of 1 target loads" in caplog.text
    assert "shows the hidden hints of 1 plan revisions again" in caplog.text
    # The target itself stays, and coming back finds no date.
    assert (full_snapshot(engine), structure(engine)) == (original, before)
    command.upgrade(config, "head")
    with engine.connect() as connection:
        found = connection.execute(text(f"SELECT target_load_kg, target_by FROM {ITEMS}")).all()
    assert sorted(found, key=str) == [(100, None), (None, None), (None, None)]


def test_a_date_needs_a_target(plan_database: tuple[Config, Engine]) -> None:
    config, engine = plan_database
    command.upgrade(config, "0011_plan_targets_and_hints")
    with pytest.raises(IntegrityError, match="items_target_by"):
        add_line(engine, 3, muscle="chest", target_by="2027-03-31")
    with pytest.raises(IntegrityError, match="items_target_by"):
        run(engine, f"UPDATE {ITEMS} SET target_load_kg = NULL, target_by = '2027-03-31'")
