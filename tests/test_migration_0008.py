"""Migration 0008: the obliques, on a database with the exercises of the catalog before it.

Only the vocabulary and the assignments of unchanged catalog exercises may differ afterwards, and the
downgrade must restore every row.
"""

import logging
from uuid import NAMESPACE_URL, uuid5

import pytest
from alembic import command
from alembic.config import Config
from ast_app.config import Settings
from ast_app.database import make_engine
from ast_app.seed import CATALOG_SOURCE, load_catalog, seed_catalog
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session
from test_migration_0002 import CREATED, structure
from test_migration_0003 import full_snapshot
from test_migration_0006 import run, v04_database
from test_migration_0007 import v05a_database

__all__ = ["v04_database", "v05a_database"]
RAISE, CHAIR = "hanging-knee-raise", "captains-chair-leg-raise"
NEW = ("cable-woodchop", "dumbbell-side-bend", "russian-twist")
RECORDS = {record.slug: record for record in load_catalog()}


def identity(kind: str, slug: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"urn:ast:{kind}:{slug}"))


def add_exercise(engine: Engine, slug: str, name: str, **muscles: tuple[str, float]) -> None:
    run(
        engine,
        "INSERT INTO exercises (id, canonical_name, category, movement_pattern, equipment_type, "
        "mechanics, execution, loading_convention, status, source, created_at) VALUES (:id, :name, "
        "'Bodyweight', 'Trunk flexion', 'bodyweight', 'compound', 'bilateral', 'bodyweight', "
        "'active', :source, :at)",
        id=identity("exercise", slug),
        name=name,
        source=CATALOG_SOURCE,
        at=CREATED,
    )
    positions = {"primary": 0, "secondary": 0}
    for muscle, (role, weight) in muscles.items():
        run(
            engine,
            "INSERT INTO exercise_muscles (exercise_id, muscle_id, role, weight, position) "
            "VALUES (:exercise, :muscle, :role, :weight, :position)",
            exercise=identity("exercise", slug),
            muscle=identity("muscle", muscle),
            role=role,
            weight=weight,
            position=positions[role],
        )
        positions[role] += 1


def assigned(engine: Engine, slug: str) -> list[tuple[str, str, float, int]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT m.slug, em.role, em.weight, em.position FROM exercise_muscles em "
                "JOIN muscles m ON m.id = em.muscle_id WHERE em.exercise_id = :id "
                "ORDER BY em.role, em.position"
            ),
            {"id": identity("exercise", slug)},
        )
        return [tuple(row) for row in rows]


def vocabulary(engine: Engine) -> list[tuple[str, int]]:
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT slug, position FROM muscles ORDER BY position"))
        return [tuple(row) for row in rows]


@pytest.fixture
def catalog_database(v05a_database: tuple[Config, Engine]) -> tuple[Config, Engine]:
    config, engine = v05a_database
    command.upgrade(config, "0007_settings")
    add_exercise(
        engine,
        RAISE,
        "Hanging Knee Raise",
        abdominals=("primary", 1.0),
        hip_flexors=("primary", 1.0),
        forearms=("secondary", 0.5),
    )
    return config, engine


def test_upgrade_adds_only_the_muscle_and_downgrade_restores_every_row(
    catalog_database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = catalog_database
    add_exercise(
        engine,
        CHAIR,
        "Captain's Chair Leg Raise",
        abdominals=("primary", 1.0),
        hip_flexors=("secondary", 0.5),
    )
    original, before, muscles = full_snapshot(engine), structure(engine), vocabulary(engine)
    caplog.set_level(logging.WARNING, logger="ast.migration")

    command.upgrade(config, "0008_obliques")
    assert assigned(engine, RAISE) == [
        ("abdominals", "primary", 1.0, 0),
        ("hip_flexors", "primary", 1.0, 1),
        ("forearms", "secondary", 0.5, 0),
        ("obliques", "secondary", 0.5, 1),
    ]
    assert assigned(engine, CHAIR)[1:] == [
        ("hip_flexors", "secondary", 0.5, 0),
        ("obliques", "secondary", 0.5, 1),
    ]
    now = vocabulary(engine)
    assert [slug for slug, _ in now if slug != "obliques"] == [slug for slug, _ in muscles]
    assert [position for _, position in now] == list(range(22))
    assert dict(now)["obliques"] == dict(now)["abdominals"] + 1

    upgraded = full_snapshot(engine)
    assert {name for name in original if upgraded[name] != original[name]} == {
        "muscles",
        "exercise_muscles",
    }
    assert set(original["exercise_muscles"]) < set(upgraded["exercise_muscles"])
    assert len(upgraded["exercise_muscles"]) == len(original["exercise_muscles"]) + 2
    assert structure(engine) == before

    command.downgrade(config, "0007_settings")
    assert (full_snapshot(engine), structure(engine)) == (original, before)
    assert caplog.text == ""


@pytest.mark.parametrize(
    "muscles",
    [
        {"abdominals": ("primary", 1.0)},
        {"abdominals": ("primary", 0.75), "hip_flexors": ("secondary", 0.5)},
        {"abdominals": ("primary", 1.0), "hip_flexors": ("primary", 1.0)},
        {
            "abdominals": ("primary", 1.0),
            "hip_flexors": ("secondary", 0.5),
            "forearms": ("secondary", 0.5),
        },
        {},
    ],
)
def test_an_exercise_with_edited_muscles_keeps_them(
    catalog_database: tuple[Config, Engine],
    caplog: pytest.LogCaptureFixture,
    muscles: dict[str, tuple[str, float]],
) -> None:
    config, engine = catalog_database
    add_exercise(engine, CHAIR, "Captain's Chair Leg Raise", **muscles)
    before = assigned(engine, CHAIR)
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.upgrade(config, "0008_obliques")
    assert assigned(engine, CHAIR) == before
    assert f"did not get the obliques: {CHAIR}." in caplog.text
    assert ("obliques", "secondary", 0.5, 1) in assigned(engine, RAISE)


def test_the_downgrade_says_what_was_assigned_by_hand(
    catalog_database: tuple[Config, Engine], caplog: pytest.LogCaptureFixture
) -> None:
    config, engine = catalog_database
    add_exercise(engine, "own-crunch", "Own Crunch", abdominals=("primary", 1.0))
    original = full_snapshot(engine)
    command.upgrade(config, "0008_obliques")
    run(
        engine,
        "INSERT INTO exercise_muscles (exercise_id, muscle_id, role, weight, position) "
        "VALUES (:exercise, :muscle, 'secondary', 0.5, 0)",
        exercise=identity("exercise", "own-crunch"),
        muscle=identity("muscle", "obliques"),
    )
    run(
        engine,
        "UPDATE exercise_muscles SET weight = 0.25 WHERE exercise_id = :exercise "
        "AND muscle_id = :muscle",
        exercise=identity("exercise", RAISE),
        muscle=identity("muscle", "obliques"),
    )
    caplog.set_level(logging.WARNING, logger="ast.migration")
    command.downgrade(config, "0007_settings")
    assert "removes the obliques from 2 exercises" in caplog.text
    assert full_snapshot(engine) == original


def test_a_new_database_and_an_upgraded_one_have_the_same_catalog(
    catalog_database: tuple[Config, Engine],
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Also after a downgrade and a second upgrade, for the new exercises too.

    The revision knows the catalog of its time. An exercise that came later keeps its other muscles
    after such a way back, as an exercise of the user does.
    """
    first = [record for record in load_catalog() if record.since == 1]
    monkeypatch.setattr("ast_app.seed.load_catalog", lambda: first)
    config, engine = catalog_database
    command.upgrade(config, "head")
    with Session(engine) as session, session.begin():
        # The knee raise is there already.
        assert seed_catalog(session) == len(first) - 1
    fresh = make_engine(settings)
    try:
        with Session(fresh) as session, session.begin():
            seed_catalog(session)
        for slug in (RAISE, CHAIR, *NEW):
            assert assigned(engine, slug) == assigned(fresh, slug), slug
            record = RECORDS[slug]
            role = "primary" if slug in NEW else "secondary"
            assert "obliques" in getattr(record, f"{role}_muscles")
    finally:
        fresh.dispose()
    seeded = full_snapshot(engine)
    command.downgrade(config, "0007_settings")
    assert not any("obliques" in str(row) for row in full_snapshot(engine)["muscles"])
    command.upgrade(config, "head")
    assert full_snapshot(engine) == seeded
