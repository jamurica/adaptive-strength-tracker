"""Personal aliases from workout history: unambiguous names only, owner only (synthetic data)."""

import importlib.util
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest
from alembic import command
from alembic.config import Config
from ast_app.config import ROOT_DIR, Settings
from ast_app.database import make_engine
from ast_app.models import LOCAL_USER_ID, UserExerciseAlias
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from tests.conftest import OTHER_USER_ID

API = "/api/v1"
BENCH = "Barbell Bench Press"
SQUAT = "Barbell Back Squat"
CALF = "Machine Standing Calf Raise"
SMITH = "Smith Machine Bench Press"
PULL_UP = "Pull-Up"


@pytest.fixture(scope="module")
def backfill() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "backfill_personal_aliases", ROOT_DIR / "scripts" / "backfill_personal_aliases.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["backfill_personal_aliases"] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def ids(client: TestClient, run_seed: Callable[[], int]) -> dict[str, str]:
    assert run_seed() > 0
    return {
        item["canonical_name"]: item["id"]
        for item in client.get(f"{API}/exercises", params={"limit": 200}).json()
    }


def database_path(settings: Settings) -> Path:
    return Path(make_url(settings.database_url).database)


def log(client: TestClient, day: str, *entries: tuple[str, str]) -> None:
    exercises = [
        {
            "exercise_id": exercise_id,
            "original_name": original_name,
            "loading_convention": "total",
            "execution": "bilateral",
            "sets": [
                {"set_type": "working", "status": "completed", "weight_kg": 50, "repetitions": 8}
            ],
        }
        for original_name, exercise_id in entries
    ]
    response = client.post(
        f"{API}/workouts",
        json={
            "title": "Synthetic history",
            "performed_on": day,
            "status": "completed",
            "exercises": exercises,
        },
    )
    assert response.status_code == 201, response.text


def stored_aliases(settings: Settings) -> list[tuple[str, str, str, str]]:
    engine = make_engine(settings)
    try:
        with Session(engine) as session:
            return sorted(
                (alias.user_id, alias.normalized_name, alias.name, alias.exercise_id)
                for alias in session.scalars(select(UserExerciseAlias))
            )
    finally:
        engine.dispose()


def add_alias(settings: Settings, key: str, exercise_id: str, user_id: str = LOCAL_USER_ID) -> None:
    engine = make_engine(settings)
    try:
        with Session(engine) as session, session.begin():
            session.add(
                UserExerciseAlias(
                    user_id=user_id, exercise_id=exercise_id, name=key, normalized_name=key
                )
            )
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    ("original", "name"),
    [
        ("Synthetic press", "Synthetic press"),
        ("Synthetic press 70, 75x9", "Synthetic press"),
        ("Synthetic press: 80x8", "Synthetic press"),
        ("Synthetic hang 15, 20, 20(!)", "Synthetic hang"),
        ("Synthetic hang 12.5, 6", "Synthetic hang"),
        ("Row 2", "Row"),
        ("Row 2: 80x8", "Row 2"),
        ("Synthetic pulldown dropset", "Synthetic pulldown"),
        ("Synthetic extension do odciny 50x12", "Synthetic extension"),
        ("Synthetic sled 100 + back machine (2)", "Synthetic sled"),
        ("12x10", "12x10"),
    ],
)
def test_the_name_part_is_read_as_the_notebook_parser_reads_it(
    backfill: ModuleType, original: str, name: str
) -> None:
    assert backfill.logged_name(original) == name


def test_unambiguous_names_become_aliases_and_the_rest_is_reported(
    backfill: ModuleType,
    client: TestClient,
    other_client: TestClient,
    settings: Settings,
    ids: dict[str, str],
) -> None:
    log(
        client,
        "2026-03-02",
        ("Synthetic zorb press 80x8", ids[BENCH]),
        ("Łydki synthetic dropset", ids[CALF]),
        ("Synthetic split thing", ids[BENCH]),
        ("Face pull", ids["Cable Face Pull"]),
        ("Bench press", ids[SMITH]),
        ("Synthetic moved", ids[SQUAT]),
        ("Synthetic kept", ids[SQUAT]),
        ("Synthetic hang 12", ids[PULL_UP]),
    )
    log(
        client,
        "2026-03-05",
        ("Synthetic zorb press", ids[BENCH]),
        ("Lydki synthetic", ids[CALF]),
        ("Synthetic split thing", ids[SQUAT]),
        ("Synthetic hang 15, 20, 20(!)", ids[PULL_UP]),
    )
    # Another owner's history is never read, and its aliases are never touched.
    log(other_client, "2026-03-03", ("Synthetic other owner", ids[BENCH]))
    add_alias(settings, "synthetic moved", ids[BENCH])
    add_alias(settings, "synthetic kept", ids[SQUAT])
    add_alias(settings, "synthetic zorb press", ids[SQUAT], user_id=OTHER_USER_ID)
    before = stored_aliases(settings)
    path = database_path(settings)

    plan, lines = backfill.run(path, user_id=LOCAL_USER_ID, apply=False)
    assert stored_aliases(settings) == before  # A dry run writes nothing.
    assert [(key, name, target.name) for key, name, target in plan.new] == [
        ("lydki synthetic", "Łydki synthetic", CALF),
        ("synthetic hang", "Synthetic hang", PULL_UP),
        ("synthetic zorb press", "Synthetic zorb press", BENCH),
    ]
    assert plan.already_alias == ["synthetic kept"]
    assert plan.catalog == ["face pull"]
    assert [(conflict.key, conflict.reason) for conflict in plan.conflicts] == [
        ("bench press", "the catalog gives another exercise"),
        ("synthetic moved", "remembered for another exercise"),
        ("synthetic split thing", "stored as several exercises"),
    ]
    assert "Nothing was written." in lines[-1]
    assert not any("other owner" in line for line in lines)

    plan, _lines = backfill.run(path, user_id=LOCAL_USER_ID, apply=True)
    added = {
        (LOCAL_USER_ID, "lydki synthetic", "Łydki synthetic", ids[CALF]),
        (LOCAL_USER_ID, "synthetic hang", "Synthetic hang", ids[PULL_UP]),
        (LOCAL_USER_ID, "synthetic zorb press", "Synthetic zorb press", ids[BENCH]),
    }
    assert set(stored_aliases(settings)) == set(before) | added

    # Run again: nothing new, the stored names are already remembered.
    again, _lines = backfill.run(path, user_id=LOCAL_USER_ID, apply=True)
    assert again.new == []
    assert again.already_alias == [
        "lydki synthetic",
        "synthetic hang",
        "synthetic kept",
        "synthetic zorb press",
    ]
    assert set(stored_aliases(settings)) == set(before) | added

    # The notebook import recognizes the remembered names, also with or without ł.
    preview = client.post(
        f"{API}/notebook/preview",
        json={"text": "10.03\nLYDKI synthetic 50x12\nSynthetic zorb press 80x8", "year": 2026},
    ).json()
    assert {name["name"]: name["match"] for name in preview["names"]} == {
        "LYDKI synthetic": "personal_alias",
        "Synthetic zorb press": "personal_alias",
    }


def test_a_missing_or_old_database_is_refused(backfill: ModuleType, tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    with pytest.raises(SystemExit, match="There is no database"):
        backfill.run(missing, user_id=LOCAL_USER_ID, apply=False)
    assert not missing.exists()

    old = tmp_path / "old.sqlite3"
    migration = Config(str(ROOT_DIR / "alembic.ini"))
    migration.attributes["settings"] = Settings(database_url=f"sqlite:///{old.as_posix()}")
    command.upgrade(migration, "0003_v03")
    with pytest.raises(SystemExit, match="alembic upgrade head"):
        backfill.run(old, user_id=LOCAL_USER_ID, apply=True)


def test_a_report_inside_the_repository_is_refused(backfill: ModuleType, tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="inside the repository"):
        backfill.check_report(ROOT_DIR / "docs" / "aliases.txt")
    assert backfill.check_report(ROOT_DIR / ".ast-local" / "aliases.txt").name == "aliases.txt"
    assert backfill.check_report(tmp_path / "aliases.txt") == (tmp_path / "aliases.txt").resolve()
