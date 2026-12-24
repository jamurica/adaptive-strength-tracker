"""Migration 0004 against a database holding synthetic V0.3 data.

The migration only adds the owner-scoped table of personal exercise aliases: every existing row
and table must stay unchanged, and the downgrade must restore the V0.3 schema exactly.
"""

import logging
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import LOCAL_USER_ID, Base
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from test_migration_0002 import BENCH, CREATED, alembic_config, insert_v01_history, structure
from test_migration_0003 import LATER_TABLES, full_snapshot

TABLE = "user_exercise_aliases"
INSERT = (
    "INSERT INTO user_exercise_aliases (id, user_id, exercise_id, name, normalized_name, "
    "updated_at, created_at) VALUES (:id, :user, :exercise, :name, :normalized, :at, :at)"
)


@pytest.fixture
def v03_database(tmp_path: Path) -> Iterator[Callable[[str], tuple[Config, Engine]]]:
    """A database at 0003_v03 with synthetic V0.1 history and a V0.3 repetition range."""
    engines: list[Engine] = []

    def create(name: str) -> tuple[Config, Engine]:
        settings = Settings(database_url=f"sqlite:///{(tmp_path / name).as_posix()}")
        config = alembic_config(settings)
        command.upgrade(config, "0001_v01")
        engine = make_engine(settings)
        engines.append(engine)
        insert_v01_history(engine)
        command.upgrade(config, "0003_v03")
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO progression_rep_ranges (id, user_id, exercise_id, rep_min, "
                    "rep_max, updated_at, created_at) VALUES "
                    "('00000000-0000-4000-8000-0000000000r1', :user, :bench, 10, 15, :at, :at)"
                ),
                {"user": LOCAL_USER_ID, "bench": BENCH, "at": CREATED},
            )
        return config, engine

    yield create
    for engine in engines:
        engine.dispose()


def add_alias(engine: Engine, *, number: int = 1, user: str = LOCAL_USER_ID) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(INSERT),
            {
                "id": f"00000000-0000-4000-8000-00000000aa{number:02d}",
                "user": user,
                "exercise": BENCH,
                "name": "Synthetic bench thing",
                "normalized": "synthetic bench thing",
                "at": CREATED,
            },
        )


def test_upgrade_adds_an_empty_table_and_downgrade_restores_v03(
    v03_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, engine = v03_database("synthetic-v03.sqlite3")
    original = full_snapshot(engine)
    v03_structure = structure(engine)

    command.upgrade(config, "0004_v031")
    upgraded = full_snapshot(engine)
    assert {name: rows for name, rows in upgraded.items() if name != TABLE} == original
    assert upgraded[TABLE] == []
    tables = structure(engine)
    assert {name: tables[name] for name in v03_structure} == v03_structure
    assert {
        "uq_user_exercise_aliases_owner_name",
        "index:ix_user_exercise_aliases_exercise_id",
    } <= tables[TABLE]
    with engine.connect() as connection:
        # The models match head, which test_migration_0006 compares; here only later ones differ.
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)
        assert {item[1].name for item in differences} == set(LATER_TABLES)
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    add_alias(engine)
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0003_v03")
    assert "1 personal exercise aliases" in caplog.text
    assert full_snapshot(engine) == original
    assert structure(engine) == v03_structure
    assert TABLE not in inspect(engine).get_table_names()

    command.upgrade(config, "0004_v031")
    assert {name: rows for name, rows in full_snapshot(engine).items() if name != TABLE} == (
        original
    )


def test_an_empty_downgrade_logs_nothing(
    v03_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, _engine = v03_database("synthetic-v03-empty.sqlite3")
    command.upgrade(config, "head")
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0003_v03")
    assert "personal exercise aliases" not in caplog.text


@pytest.mark.parametrize(
    ("second", "constraint"),
    [
        ({"number": 2}, "UNIQUE constraint failed"),
        ({"number": 2, "user": "00000000-0000-4000-8000-00000000dead"}, "FOREIGN KEY"),
    ],
)
def test_an_owner_has_one_alias_per_name_and_must_exist(
    v03_database: Callable[[str], tuple[Config, Engine]], second: dict, constraint: str
) -> None:
    config, engine = v03_database("synthetic-v031-checks.sqlite3")
    command.upgrade(config, "head")
    add_alias(engine)
    with pytest.raises(IntegrityError, match=constraint):
        add_alias(engine, **second)
