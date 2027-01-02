"""The database behind the online demo: artificial, the same at every build, with its clock stopped."""

import importlib.util
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest
from ast_app import catalog, models, next_workout
from ast_app.config import ROOT_DIR
from fastapi.testclient import TestClient
from plan_replay import SCENARIOS, preview, same_exercises

API = "/api/v1"


@pytest.fixture(scope="module")
def demo() -> Iterator[ModuleType]:
    folder = str(ROOT_DIR / "scripts")
    sys.path.insert(0, folder)
    try:
        spec = importlib.util.spec_from_file_location(
            "serve_online_demo", ROOT_DIR / "scripts" / "serve_online_demo.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.path.remove(folder)


@pytest.fixture(scope="module")
def client(demo: ModuleType, tmp_path_factory: pytest.TempPathFactory) -> Iterator[TestClient]:
    with demo.online_demo(tmp_path_factory.mktemp("online") / "demo.sqlite3") as application:
        yield TestClient(application, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def get(client: TestClient, path: str):
    response = client.get(API + path)
    assert response.status_code == 200, response.text
    return response.json()


def test_today_is_the_last_day_of_the_data(demo: ModuleType, client: TestClient) -> None:
    about = client.get("/online-demo").json()
    assert about["today"] == str(demo.TODAY) == "2026-12-16"
    assert get(client, f"/goals/{about['goal']}/forecast?as_of={about['today']}")
    assert get(client, "/planning/next-workout")["proposal"]["as_of"] == about["today"]
    assert get(client, "/lighter-weeks")["today"] == about["today"]


def test_the_plan_is_on_and_follows_the_workouts(client: TestClient) -> None:
    progress = get(client, "/plans/progress")
    assert (progress["next"], progress["last"]["module"]) == ("C", "B")
    assert progress["last"]["performed_on"] == "2026-12-15"
    assert progress["skipped"] == []
    assert progress["question"] is None and progress["not_counted"] is None
    proposals = get(client, "/planning/proposals?limit=10")
    assert [(item["status"], item["outcome"]["trained"]) for item in proposals] == [
        ("accepted", 4),
        ("accepted", 4),
    ]
    assert get(client, "/progression/recommendations?limit=200")
    assert get(client, "/cardio") and get(client, "/goals")


def test_the_preview_of_the_plan_begins_with_the_next_workout(client: TestClient) -> None:
    [plan] = get(client, "/plans")
    following = get(client, "/planning/next-workout")["proposal"]
    for scenario in SCENARIOS:
        found = preview(client, plan, scenario=scenario)
        assert found["workouts"][0]["module"] == following["plan"]["module"]
        assert same_exercises(following["items"], found["workouts"][0]["items"])
        assert len(found["workouts"]) == (21 if scenario == "week_off" else 24)


def test_a_prepared_search_is_the_search_of_the_application(client: TestClient) -> None:
    search = client.get("/online-demo").json()["search"]
    library = get(client, "/exercises?q=&limit=500")
    for query in ("b", "barbell b", "curl", "dip", "low", "pull up", "row", "wyc"):
        found = [item["id"] for item in get(client, f"/exercises?q={query}&limit=500")]
        assert [library[place]["id"] for place in search[query]] == found, query
    assert all(search.values())


def test_everything_is_artificial(client: TestClient) -> None:
    label = "Synthetic demo data. Not a real training log."
    workouts = [get(client, f"/workouts/{row['id']}") for row in get(client, "/workouts")]
    entries = [*workouts, *get(client, "/body-measurements"), *get(client, "/cardio")]
    assert {item["notes"] for item in entries} == {label}
    assert all(item["title"].startswith("Synthetic · ") for item in workouts)
    assert all(item["name"].startswith("Synthetic · ") for item in get(client, "/plans"))


def test_the_same_build_gives_the_same_answers_and_leaves_the_application_as_it_was(
    demo: ModuleType, client: TestClient, tmp_path: Path
) -> None:
    def replaced() -> tuple[object, ...]:
        return (next_workout.date, models.uuid4, models.datetime, catalog.fuzz.WRatio)

    paths = ("/plans", "/planning/gyms", "/planning/proposals?limit=10", "/equipment")
    first, before = [get(client, path) for path in paths], replaced()
    with demo.online_demo(tmp_path / "again.sqlite3") as application:
        again = TestClient(
            application, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)
        )
        assert [get(again, path) for path in paths] == first
    assert replaced() == before
