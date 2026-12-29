"""Migration 0003 against a database holding synthetic V0.2 data.

The migration only adds tables: every existing row and the schema of every existing table must
stay unchanged by the upgrade, and the downgrade must restore the V0.2 schema exactly.
"""

import logging
from collections.abc import Callable, Iterator
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import (
    LOCAL_USER_ID,
    Base,
    ModelVersion,
    ProgressionRepRange,
    Recommendation,
    RecommendationOutcome,
)
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from test_migration_0002 import (
    BENCH,
    CREATED,
    WORKOUT,
    alembic_config,
    insert_v01_history,
    structure,
)

NEW_TABLES = {
    "model_versions",
    "progression_rep_ranges",
    "recommendations",
    "recommendation_outcomes",
}


# Tables, indexes and columns of 0005 and later, which compare_metadata reports below head.
OWN_PLAN_TABLES = (
    "training_plans",
    "ix_training_plans_owner",
    "uq_training_plans_on",
    "training_plan_revisions",
    "training_plan_modules",
    "training_plan_items",
    "ix_training_plan_items_exercise_id",
    "plan_workout_marks",
    "ix_plan_workout_marks_workout_id",
    "ix_plan_proposals_plan_revision_id",
)
OWN_PLAN_COLUMNS = (
    "plan_proposals.plan_revision_id",
    "plan_proposals.plan_module",
    "fk_plan_proposals_plan_revision",
)
# What 0011 adds to the tables of 0010.
TARGET_COLUMNS = ("training_plan_items.target_by", "training_plan_revisions.hidden_hints")
# What 0012 adds: a table, and columns of a table of 0007.
LIGHTER_TABLES = ("lighter_weeks",)
LIGHTER_COLUMNS = ("user_settings.lighter_load_percent", "user_settings.lighter_sets_percent")
# What 0013 adds.
CARDIO_TABLES = ("cardio_entries", "ix_cardio_entries_owner_date")
SETTINGS_TABLES = ("user_settings",)
V05A_TABLES = (
    "gym_equipment_types",
    "ix_gym_equipment_types_user_id",
    "plan_proposals",
    "ix_plan_proposals_owner",
    "plan_proposal_items",
    "ix_plan_proposal_items_exercise_id",
    "ix_plan_proposal_items_equipment_id",
)
LATER_TABLES = (
    *CARDIO_TABLES,
    *LIGHTER_TABLES,
    *OWN_PLAN_TABLES,
    *SETTINGS_TABLES,
    *V05A_TABLES,
    "goals",
    "ix_goals_owner",
    "ix_goals_exercise_id",
    "ix_goals_equipment_id",
    "goal_forecast_snapshots",
    "ix_goal_forecast_snapshots_goal",
)


def later_names(engine: Engine) -> set[str]:
    """What the models have and the database does not: tables, indexes, keys and columns."""
    with engine.connect() as connection:
        differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    return {
        f"{item[2]}.{item[3].name}" if item[0] == "add_column" else item[1].name
        for item in differences
    }


def full_snapshot(engine: Engine) -> dict[str, list[tuple]]:
    """Every row of every table, with the SQLite storage class of every value."""
    with engine.connect() as connection:
        tables = connection.execute(
            text(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT IN ('alembic_version', 'sqlite_sequence') ORDER BY name"
            )
        ).scalars()
        result = {}
        for table in list(tables):
            columns = [row[1] for row in connection.execute(text(f"PRAGMA table_info({table})"))]
            selected = ", ".join(f"{name}, typeof({name})" for name in columns)
            result[table] = connection.execute(
                text(f"SELECT {selected} FROM {table} ORDER BY 1")
            ).all()
        return result


@pytest.fixture
def v02_database(tmp_path: Path) -> Iterator[Callable[[str], tuple[Config, Engine]]]:
    """A database at 0002_v011 with synthetic V0.1 history and V0.2 values."""
    engines: list[Engine] = []

    def create(name: str) -> tuple[Config, Engine]:
        settings = Settings(database_url=f"sqlite:///{(tmp_path / name).as_posix()}")
        config = alembic_config(settings)
        command.upgrade(config, "0001_v01")
        engine = make_engine(settings)
        engines.append(engine)
        insert_v01_history(engine)
        command.upgrade(config, "0002_v011")
        with engine.begin() as connection:
            connection.execute(text("UPDATE workout_exercises SET discomfort = 1"))
            connection.execute(
                text(
                    "INSERT INTO body_measurements (id, user_id, measured_on, body_mass_kg, "
                    "updated_at, created_at) VALUES ('00000000-0000-4000-8000-0000000000m1', "
                    ":user, '2026-11-20', 80.5, :created, :created)"
                ),
                {"user": LOCAL_USER_ID, "created": CREATED},
            )
        return config, engine

    yield create
    for engine in engines:
        engine.dispose()


def add_progression_rows(engine: Engine) -> str:
    with Session(engine) as session, session.begin():
        version = ModelVersion(
            version="ast-progression-v1", kind="progression", config={}, config_hash="0" * 64
        )
        recommendation = Recommendation(
            user_id=LOCAL_USER_ID,
            model_version=version,
            exercise_id=BENCH,
            equipment_id=None,
            loading_convention="total",
            execution="bilateral",
            generated_on=date(2026, 11, 21),
            status="evaluated",
            action="increase_reps",
            load_kg=80.0,
            rep_min=5,
            rep_max=8,
            rep_range_source="exercise_default",
            target_reps=6,
            sets=3,
            target_rir=2.0,
            warm_ups=[],
            explanation=[{"code": "add_reps", "params": {}}],
            inputs={"version": "ast-progression-v1"},
        )
        recommendation.outcome = RecommendationOutcome(
            user_id=LOCAL_USER_ID,
            workout_id=WORKOUT,
            performed_on=date(2026, 11, 22),
            computed_decision="followed",
            result="met",
            actual={"sets": 3},
        )
        session.add_all(
            [
                recommendation,
                ProgressionRepRange(user_id=LOCAL_USER_ID, exercise_id=BENCH, rep_min=4, rep_max=6),
            ]
        )
        session.flush()
        return recommendation.id


def test_upgrade_adds_empty_tables_and_downgrade_restores_v02(
    v02_database: Callable[[str], tuple[Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    config, engine = v02_database("synthetic-v02.sqlite3")
    original = full_snapshot(engine)
    v02_structure = structure(engine)

    command.upgrade(config, "0003_v03")
    upgraded = full_snapshot(engine)
    assert {name: rows for name, rows in upgraded.items() if name not in NEW_TABLES} == original
    assert {name: upgraded[name] for name in NEW_TABLES} == {name: [] for name in NEW_TABLES}
    tables = structure(engine)
    assert {name: tables[name] for name in v02_structure} == v02_structure
    assert {
        "ck_recommendations_action",
        "ck_recommendations_target_rir",
        "index:ix_recommendations_owner_date",
        "index:ix_recommendations_owner_exercise",
    } <= tables["recommendations"]
    assert "uq_progression_rep_ranges_owner" in tables["progression_rep_ranges"]
    with engine.connect() as connection:
        # The models match head, which test_migration_0007 compares; here only the tables of
        # 0004 and later differ.
        assert later_names(engine) == {
            "user_exercise_aliases",
            "ix_user_exercise_aliases_exercise_id",
            *LATER_TABLES,
        }
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []

    add_progression_rows(engine)
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0002_v011")
    assert (
        "1 saved targets, 1 stored outcomes, 1 personal repetition ranges and 1 rules versions"
        in caplog.text
    )
    assert full_snapshot(engine) == original
    assert structure(engine) == v02_structure
    assert NEW_TABLES.isdisjoint(inspect(engine).get_table_names())

    command.upgrade(config, "0003_v03")
    assert {
        name: rows for name, rows in full_snapshot(engine).items() if name not in NEW_TABLES
    } == (original)


def test_outcomes_lose_a_deleted_workout_and_follow_their_recommendation(
    v02_database: Callable[[str], tuple[Config, Engine]],
) -> None:
    config, engine = v02_database("synthetic-v03-keys.sqlite3")
    command.upgrade(config, "head")
    recommendation_id = add_progression_rows(engine)
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM workouts WHERE id = :id"), {"id": WORKOUT})
        assert connection.execute(
            text("SELECT workout_id, performed_on FROM recommendation_outcomes")
        ).one() == (None, "2026-11-22")
        connection.execute(
            text("DELETE FROM recommendations WHERE id = :id"), {"id": recommendation_id}
        )
        assert (
            connection.execute(text("SELECT count(*) FROM recommendation_outcomes")).scalar() == 0
        )


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        ("UPDATE recommendations SET target_rir = 1.25", "ck_recommendations_target_rir"),
        ("UPDATE recommendations SET action = 'insufficient_data'", "ck_recommendations_action"),
        ("UPDATE recommendations SET rep_min = 8", "ck_recommendations_rep_range"),
        ("UPDATE recommendations SET sets = 0", "ck_recommendations_sets"),
        ("UPDATE recommendations SET status = 'pending'", "ck_recommendations_status"),
        ("UPDATE progression_rep_ranges SET rep_max = 21", "ck_progression_rep_ranges_bounds"),
        (
            "UPDATE recommendation_outcomes SET result = NULL",
            "ck_recommendation_outcomes_computed",
        ),
        (
            "UPDATE recommendation_outcomes SET manual_decision = 'skipped'",
            "ck_recommendation_outcomes_manual_decision",
        ),
    ],
)
def test_constraints_refuse_invalid_progression_rows(
    v02_database: Callable[[str], tuple[Config, Engine]],
    statement: str,
    constraint: str,
) -> None:
    config, engine = v02_database("synthetic-v03-checks.sqlite3")
    command.upgrade(config, "head")
    add_progression_rows(engine)
    with pytest.raises(IntegrityError, match=constraint), engine.begin() as connection:
        connection.execute(text(statement))
