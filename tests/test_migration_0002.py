"""Migration 0002 against a database holding synthetic V0.1 data.

V0.1 rows are written with SQL at revision 0001_v01, because the V0.1 application code is no
longer present. All names and values are synthetic test data.
"""

import importlib.util
import json
import logging
import re
from collections.abc import Callable
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.models import LOCAL_USER_ID, Base
from sqlalchemy import Engine, text

ROOT = Path(__file__).resolve().parents[1]
MIGRATION_PATH = (
    ROOT / "backend" / "migrations" / "versions" / "0002_v011_data_model_corrections.py"
)
CREATED = "2026-11-01 10:00:00.000000"
BENCH = "00000000-0000-4000-8000-0000000000b1"
CUSTOM = "00000000-0000-4000-8000-0000000000c1"
EMPTY = "00000000-0000-4000-8000-0000000000e1"
MERGED = "00000000-0000-4000-8000-0000000000d1"
WORKOUT = "00000000-0000-4000-8000-0000000000a1"
DRAFT = "00000000-0000-4000-8000-0000000000a2"
BAR = "00000000-0000-4000-8000-0000000000f1"
V01_EXERCISES = (
    (BENCH, "Synthetic Bench", ["Pectorals"], ["Anterior deltoids", "Triceps"], "active", None),
    (
        CUSTOM,
        "Synthetic Lunge",
        ["quadriceps", "Serratus anterior", "Chest"],
        ["glutes", "Shoulders", "Pecs", "Lower back"],
        "active",
        None,
    ),
    (EMPTY, "Synthetic Unlabelled", [], [], "pending", None),
    (MERGED, "Synthetic Old Bench", ["Pectorals"], [], "merged", BENCH),
)
# Tables and columns that exist in V0.1, compared by name so column order does not matter.
V01_TABLES = {
    "exercises": (
        "id, canonical_name, category, movement_pattern, primary_muscles, secondary_muscles, "
        "equipment_type, mechanics, execution, loading_convention, description, status, source, "
        "merged_into_id, created_at"
    ),
    "exercise_aliases": "*",
    "exercise_requests": "*",
    "users": "*",
    "gyms": "*",
    "equipment": "*",
    "workouts": "*",
    "readiness_logs": "*",
    "workout_exercises": (
        "id, workout_id, exercise_id, equipment_id, position, original_name, "
        "loading_convention, execution, notes"
    ),
    "workout_sets": "*",
}


def alembic_config(settings: Settings) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["settings"] = settings
    return config


def insert_v01_history(engine: Engine) -> None:
    with engine.begin() as connection:
        run = connection.execute
        for index, (exercise_id, name, primary, secondary, status, merged_into) in enumerate(
            V01_EXERCISES
        ):
            run(
                text(
                    "INSERT INTO exercises VALUES (:id, :name, 'Strength', 'Push', :primary, "
                    ":secondary, 'barbell', 'compound', 'bilateral', 'total', NULL, :status, "
                    "'Synthetic fixture', :merged, :created)"
                ),
                {
                    "id": exercise_id,
                    "name": name,
                    "primary": json.dumps(primary),
                    "secondary": json.dumps(secondary),
                    "status": status,
                    "merged": merged_into,
                    "created": CREATED,
                },
            )
            run(
                text("INSERT INTO exercise_aliases VALUES (:id, :exercise, :name, :key, 1)"),
                {
                    "id": f"00000000-0000-4000-8000-00000000009{index}",
                    "exercise": exercise_id,
                    "name": name,
                    "key": name.lower(),
                },
            )
        run(
            text(
                "INSERT INTO exercise_requests VALUES ('00000000-0000-4000-8000-0000000000r1', "
                ":exercise, 'Synthetic Unlabelled', 'pending', NULL, NULL, :created)"
            ),
            {"exercise": EMPTY, "created": CREATED},
        )
        run(
            text(
                "INSERT INTO equipment VALUES (:id, :user, NULL, 'Synthetic bar', 'synthetic bar', "
                "NULL, NULL, 'barbell', 1.0, 2.5, '[20.0, 40.0]', 'total', 'bilateral', :created)"
            ),
            {"id": BAR, "user": LOCAL_USER_ID, "created": CREATED},
        )
        for workout_id, status, day in (
            (WORKOUT, "completed", "2026-11-20"),
            (DRAFT, "draft", "2026-11-25"),
        ):
            run(
                text(
                    "INSERT INTO workouts VALUES (:id, :user, 'Synthetic session', :day, :status, "
                    "'Synthetic notes', 3, :created, :created)"
                ),
                {
                    "id": workout_id,
                    "user": LOCAL_USER_ID,
                    "day": day,
                    "status": status,
                    "created": CREATED,
                },
            )
        run(text(f"INSERT INTO readiness_logs VALUES ('{WORKOUT}', 7.5, 4, NULL, 2, 1)"))
        entries = (
            ("00000000-0000-4000-8000-0000000000e2", WORKOUT, BENCH, BAR, 0, "total"),
            ("00000000-0000-4000-8000-0000000000e3", WORKOUT, CUSTOM, None, 1, "bodyweight"),
            ("00000000-0000-4000-8000-0000000000e4", DRAFT, BENCH, None, 0, "total"),
        )
        for entry_id, workout_id, exercise_id, equipment_id, position, convention in entries:
            run(
                text(
                    "INSERT INTO workout_exercises VALUES (:id, :workout, :exercise, :equipment, "
                    ":position, 'Synthetic logged name', :convention, 'bilateral', NULL)"
                ),
                {
                    "id": entry_id,
                    "workout": workout_id,
                    "exercise": exercise_id,
                    "equipment": equipment_id,
                    "position": position,
                    "convention": convention,
                },
            )
        sets = (
            ("e2", 0, "warm_up", "completed", 60.0, 5, None, None),
            ("e2", 1, "working", "completed", 80.0, 9, 0, None),
            ("e2", 2, "working", "completed", 95.0, 8, 0, 0),
            ("e2", 3, "working", "completed", 100.0, 1, 0, None),
            ("e2", 4, "failed_attempt", "failed", 105.0, 0, 0, 1),
            ("e3", 0, "working", "completed", None, 12, 3, None),
            ("e4", 0, "working", "planned", None, 5, None, None),
        )
        for index, (entry, position, kind, status, weight, reps, rir, failure) in enumerate(sets):
            run(
                text(
                    "INSERT INTO workout_sets VALUES (:id, :entry, :position, :kind, :status, "
                    ":weight, :reps, :rir, :failure, NULL)"
                ),
                {
                    "id": f"00000000-0000-4000-8000-00000000050{index}",
                    "entry": f"00000000-0000-4000-8000-0000000000{entry}",
                    "position": position,
                    "kind": kind,
                    "status": status,
                    "weight": weight,
                    "reps": reps,
                    "rir": rir,
                    "failure": failure,
                },
            )


def snapshot(engine: Engine) -> dict[str, list[dict]]:
    with engine.connect() as connection:
        return {
            table: [
                dict(row)
                for row in connection.execute(
                    text(f"SELECT {columns} FROM {table} ORDER BY 1")
                ).mappings()
            ]
            for table, columns in V01_TABLES.items()
        }


def storage_types(engine: Engine) -> dict[str, list[tuple]]:
    """SQLite storage class of every V0.1 value, so INTEGER 0 and REAL 0.0 differ."""
    with engine.connect() as connection:
        result = {}
        for table, columns in V01_TABLES.items():
            names = (
                [row[1] for row in connection.execute(text(f"PRAGMA table_info({table})")).all()]
                if columns == "*"
                else [name.strip() for name in columns.split(",")]
            )
            types = ", ".join(f"typeof({name})" for name in names)
            result[table] = [
                tuple(row)
                for row in connection.execute(
                    text(f"SELECT {names[0]}, {types} FROM {table} ORDER BY 1")
                ).all()
            ]
        return result


def column_order(engine: Engine) -> dict[str, list[str]]:
    """Column names in table order, so positional INSERT statements keep working."""
    with engine.connect() as connection:
        return {
            table: [row[1] for row in connection.execute(text(f"PRAGMA table_info({table})")).all()]
            for table in V01_TABLES
        }


def structure(engine: Engine) -> dict[str, set[str]]:
    """Named constraints and indexes per table, read from the stored SQLite schema."""
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT tbl_name, type, name, sql FROM sqlite_master WHERE sql IS NOT NULL")
        ).all()
    result: dict[str, set[str]] = {}
    for table, kind, name, sql in rows:
        names = result.setdefault(table, set())
        if kind == "index":
            names.add(f"index:{name}")
        else:
            names.update(re.findall(r"CONSTRAINT (\w+)", sql))
    return result


@pytest.fixture
def v01_database(tmp_path: Path) -> Callable[[str], tuple[Settings, Config, Engine]]:
    engines: list[Engine] = []

    def create(name: str) -> tuple[Settings, Config, Engine]:
        settings = Settings(database_url=f"sqlite:///{(tmp_path / name).as_posix()}")
        config = alembic_config(settings)
        command.upgrade(config, "0001_v01")
        engine = make_engine(settings)
        engines.append(engine)
        return settings, config, engine

    yield create
    for engine in engines:
        engine.dispose()


def test_upgrade_downgrade_upgrade_preserves_v01_history(
    v01_database: Callable[[str], tuple[Settings, Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    _settings, config, engine = v01_database("synthetic-v01.sqlite3")
    insert_v01_history(engine)
    original = snapshot(engine)
    v01_types = storage_types(engine)
    v01_structure = structure(engine)
    v01_columns = column_order(engine)
    rir_types = {row[8] for row in v01_types["workout_sets"]}
    assert rir_types == {"integer", "null"}

    caplog.set_level(logging.INFO, logger="ast.migration")
    command.upgrade(config, "head")
    report = caplog.text
    assert "'Serratus anterior' was not mapped (unrecognized)" in report
    assert "'Shoulders' was not mapped (ambiguous)" in report
    assert "'Pecs' was not mapped (duplicate)" in report
    assert "2 unmapped labels" not in report and "3 unmapped labels were kept" in report

    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM muscles")).scalar_one() == 22
        assignments = connection.execute(
            text(
                "SELECT em.exercise_id, m.slug, em.role, em.weight, em.position, em.source_label "
                "FROM exercise_muscles em JOIN muscles m ON m.id = em.muscle_id "
                "ORDER BY em.exercise_id, em.role, em.position"
            )
        ).all()
        unmapped = dict(
            connection.execute(text("SELECT id, unmapped_muscle_labels FROM exercises")).all()
        )
        sets = connection.execute(
            text("SELECT rir, typeof(rir) FROM workout_sets ORDER BY id")
        ).all()
        assert connection.execute(text("SELECT count(*) FROM body_measurements")).scalar_one() == 0
        assert (
            connection.execute(
                text("SELECT count(*) FROM workout_exercises WHERE discomfort IS NOT NULL")
            ).scalar_one()
            == 0
        )
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []
        assert connection.execute(text("PRAGMA integrity_check")).scalar_one() == "ok"
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []

    assert [row[1:] for row in assignments if row[0] == BENCH] == [
        ("pectorals", "primary", 1.0, 0, "Pectorals"),
        ("anterior_deltoids", "secondary", 0.5, 0, "Anterior deltoids"),
        ("triceps", "secondary", 0.5, 1, "Triceps"),
    ]
    assert [row[1:] for row in assignments if row[0] == CUSTOM] == [
        ("quadriceps", "primary", 1.0, 0, "quadriceps"),
        ("pectorals", "primary", 1.0, 2, "Chest"),
        ("glutes", "secondary", 0.5, 0, "glutes"),
        ("spinal_erectors", "secondary", 0.5, 3, "Lower back"),
    ]
    assert json.loads(unmapped[CUSTOM]) == [
        {"label": "Serratus anterior", "role": "primary", "position": 1, "reason": "unrecognized"},
        {"label": "Shoulders", "role": "secondary", "position": 1, "reason": "ambiguous"},
        {"label": "Pecs", "role": "secondary", "position": 2, "reason": "duplicate"},
    ]
    assert json.loads(unmapped[EMPTY]) == [] and json.loads(unmapped[BENCH]) == []
    # Whole-number RIR keeps its value. Missing RIR stays null rather than zero.
    assert [value for value, _kind in sets] == [None, 0, 0, 0, 0, 3, None]
    assert {kind for value, kind in sets if value is not None} == {"real"}

    command.downgrade(config, "0001_v01")
    assert snapshot(engine) == original
    # Values compare equal across storage classes, so the classes are compared separately.
    assert storage_types(engine) == v01_types
    assert structure(engine) == v01_structure
    assert column_order(engine) == v01_columns

    command.upgrade(config, "head")
    with engine.connect() as connection:
        again = connection.execute(
            text(
                "SELECT em.exercise_id, m.slug, em.role, em.weight, em.position, em.source_label "
                "FROM exercise_muscles em JOIN muscles m ON m.id = em.muscle_id "
                "ORDER BY em.exercise_id, em.role, em.position"
            )
        ).all()
        assert connection.execute(text("PRAGMA foreign_key_check")).all() == []
    assert again == assignments


def test_new_constraints_hold_after_upgrade(
    v01_database: Callable[[str], tuple[Settings, Config, Engine]],
) -> None:
    _settings, config, engine = v01_database("synthetic-constraints.sqlite3")
    insert_v01_history(engine)
    command.upgrade(config, "0002_v011")
    tables = structure(engine)
    assert {"ck_workout_sets_rir", "ck_workout_sets_completed_reps", "uq_workout_sets_order"} <= (
        tables["workout_sets"]
    )
    assert {
        "ck_workout_exercises_discomfort",
        "uq_workout_exercises_order",
        "index:ix_workout_exercises_exercise_id",
        "index:ix_workout_exercises_equipment_id",
    } <= tables["workout_exercises"]
    assert {"ck_exercises_merge_status", "ck_exercises_distinct_merge"} <= tables["exercises"]
    assert "ck_body_measurements_any_value" in tables["body_measurements"]
    with engine.connect() as connection:
        sql = connection.execute(
            text("SELECT sql FROM sqlite_master WHERE name = 'workout_sets'")
        ).scalar_one()
    assert "CAST(rir * 2 AS INTEGER)" in sql


def test_downgrade_refuses_half_step_rir_and_changes_nothing(
    v01_database: Callable[[str], tuple[Settings, Config, Engine]],
) -> None:
    _settings, config, engine = v01_database("synthetic-half-step.sqlite3")
    insert_v01_history(engine)
    command.upgrade(config, "0002_v011")
    with engine.begin() as connection:
        connection.execute(text("UPDATE workout_sets SET rir = 2.5 WHERE rir = 3"))
        connection.execute(
            text(
                "INSERT INTO body_measurements (id, user_id, measured_on, body_mass_kg, "
                "updated_at, created_at) VALUES ('00000000-0000-4000-8000-0000000000m1', :user, "
                "'2026-11-20', 80.5, :created, :created)"
            ),
            {"user": LOCAL_USER_ID, "created": CREATED},
        )

    def current_sets() -> list[tuple]:
        with engine.connect() as connection:
            return connection.execute(text("SELECT * FROM workout_sets ORDER BY id")).all()

    before = current_sets()
    with pytest.raises(RuntimeError, match="half-step RIR"):
        command.downgrade(config, "0001_v01")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == (
            "0002_v011"
        )
        assert connection.execute(text("SELECT count(*) FROM body_measurements")).scalar_one() == 1
        assert (
            connection.execute(
                text("SELECT count(*) FROM workout_sets WHERE rir = 2.5")
            ).scalar_one()
            == 1
        )
    assert current_sets() == before


def test_downgrade_reports_dropped_v011_data(
    v01_database: Callable[[str], tuple[Settings, Config, Engine]],
    caplog: pytest.LogCaptureFixture,
) -> None:
    _settings, config, engine = v01_database("synthetic-dropped.sqlite3")
    insert_v01_history(engine)
    original = snapshot(engine)
    command.upgrade(config, "0002_v011")
    with engine.begin() as connection:
        connection.execute(text("UPDATE workout_exercises SET discomfort = 2"))
        connection.execute(
            text("UPDATE exercise_muscles SET weight = 0.75 WHERE role = 'secondary'")
        )
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0001_v01")
    assert "3 exercise discomfort values" in caplog.text
    assert "4 non-default muscle weights" in caplog.text
    assert snapshot(engine) == original


def test_existing_foreign_key_violations_are_refused_before_migrating(
    v01_database: Callable[[str], tuple[Settings, Config, Engine]],
) -> None:
    settings, config, engine = v01_database("synthetic-orphan.sqlite3")
    insert_v01_history(engine)
    unenforced = make_engine(settings, enforce_foreign_keys=False)
    try:
        with unenforced.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO exercise_aliases VALUES ('00000000-0000-4000-8000-0000000000o1', "
                    "'00000000-0000-4000-8000-0000000000ff', 'Synthetic orphan', "
                    "'synthetic orphan', 0)"
                )
            )
    finally:
        unenforced.dispose()
    original = snapshot(engine)
    with pytest.raises(
        RuntimeError, match=r"already has 1 foreign-key violations.*exercise_aliases"
    ):
        command.upgrade(config, "0002_v011")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == (
            "0001_v01"
        )
    assert snapshot(engine) == original


def test_migration_refuses_to_rebuild_tables_with_foreign_keys_enforced(
    v01_database: Callable[[str], tuple[Settings, Config, Engine]],
) -> None:
    settings, _config, _engine = v01_database("synthetic-guard.sqlite3")
    spec = importlib.util.spec_from_file_location("migration_0002", MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = make_engine(settings)  # Application engines enforce foreign keys.
    try:
        with (
            engine.begin() as connection,
            Operations.context(MigrationContext.configure(connection)),
        ):
            with pytest.raises(RuntimeError, match="foreign-key enforcement"):
                migration.upgrade()
    finally:
        engine.dispose()
